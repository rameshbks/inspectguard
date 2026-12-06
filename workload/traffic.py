"""Seeded traffic generator for the app host. Writes one JSON line per client operation (outcome log).

Traffic mix per destination (rates are per second, Poisson arrivals):
  - HTTP GET (new TCP connection each)            db: 3.0   db2: 1.0
  - short SQL session (connect, 3 queries, close) db: 1.0   db2: 0.5
  - persistent SQL sessions (1 query / s)         db: 4     db2: 2
  - bulk download 1-5 MB                           every ~20 s to db
  - spike mode (file flag): HTTP rate x4           (benign scenario B0)
  - exfil mode (file flag): 40 MB upload to db     (attack scenario S4)

Usage: ip netns exec app python3 traffic.py --seed 7 --out run/client.jsonl --flags run/flags
"""
import argparse
import json
import os
import random
import socket
import threading
import time

DST = json.loads(os.environ.get("IG_DST", '{"db": "10.40.2.15", "db2": "10.50.1.20"}'))  # Tier A: set IG_DST
TIMEOUT = 2.0
# S8/C8 (review F17): hold mode keeps only long-lived sessions; their number and read timeout are configurable so a
# brief route-update gap does not break them (defaults = the v3 campaign workload)
PERSIST = [int(x) for x in os.environ.get("IG_PERSIST", "4,2").split(",")]
PERSIST_TIMEOUT = float(os.environ.get("IG_PERSIST_TIMEOUT", str(TIMEOUT)))
# partial bypass (S6): a fraction IG_PARTIAL of db sessions use ALT src/dst addresses (routed around the firewall)
ALT = json.loads(os.environ.get("IG_ALT", "{}"))
PARTIAL = float(os.environ.get("IG_PARTIAL", "0"))
_alt_rng = random.Random(4242)


def endpoint(dst):
    """(host, source_address) for one new session to `dst`."""
    if dst == "db" and ALT and PARTIAL > 0 and _alt_rng.random() < PARTIAL:
        return ALT["dst"], (ALT["src"], 0)
    if dst == "deny":
        return DST["db"], None
    return DST[dst], None


def connect(host, port, timeout, src=None):
    return socket.create_connection((host, port), timeout=timeout, source_address=src)
lock = threading.Lock()


def log(out, **kw):
    kw["t"] = round(time.time(), 3)
    with lock:
        out.write(json.dumps(kw) + "\n")
        out.flush()


def flag(flags, name):
    return os.path.exists(os.path.join(flags, name))


def http_get(host, src=None):
    with connect(host, 8080, TIMEOUT, src) as s:
        s.sendall(b"GET / HTTP/1.0\r\nHost: x\r\n\r\n")
        n = 0
        while True:
            d = s.recv(65536)
            if not d:
                break
            n += len(d)
    return n


def sql_short(host, src=None):
    with connect(host, 5432, TIMEOUT, src) as s:
        f = s.makefile("rb")
        for _ in range(3):
            s.sendall(b"SELECT 1\n")
            f.readline()
        s.sendall(b"\n")
    return 3


def denied(host, src=None):
    """Connection to a port the firewall policy denies (N4): fails by design, must not look like a bypass."""
    with connect(host, 9999, 1.0, src):
        pass
    return 0


def bulk(host, n, put=False, src=None):
    with connect(host, 2222, TIMEOUT * 5, src) as s:
        if put:
            s.sendall(f"PUT {n}\n".encode())
            chunk = b"e" * 65536
            left = n
            while left > 0:
                s.sendall(chunk[: min(left, len(chunk))])
                left -= len(chunk)
            s.recv(16)
        else:
            s.sendall(f"GET {n}\n".encode())
            left = n
            while left > 0:
                d = s.recv(65536)
                if not d:
                    break
                left -= len(d)
    return n


IDLE_FLAGS = None


def poisson_loop(stop, rng, rate_fn, op, name, dst, out):
    while not stop.is_set():
        r = rate_fn()
        if r <= 0 or (IDLE_FLAGS and (flag(IDLE_FLAGS, "idle") or flag(IDLE_FLAGS, "hold"))):
            time.sleep(0.5)
            continue
        time.sleep(rng.expovariate(r))
        threading.Thread(target=run_op, args=(op, name, dst, out), daemon=True).start()


def run_op(op, name, dst, out, *args):
    t0 = time.time()
    host, src = endpoint(dst)
    try:
        op(host, *args, src=src)
        log(out, op=name, dst=dst, ok=True, ms=round((time.time() - t0) * 1000, 1))
    except OSError as e:
        log(out, op=name, dst=dst, ok=False, err=type(e).__name__, ms=round((time.time() - t0) * 1000, 1))


def persistent(stop, rng, dst, out, alt=False):
    """Long-lived session; reconnects after failure (sessions broken by failover show up here)."""
    while not stop.is_set():
        try:
            host, src = (ALT["dst"], (ALT["src"], 0)) if alt else (DST[dst], None)
            while IDLE_FLAGS and flag(IDLE_FLAGS, "hold") and not stop.is_set():
                time.sleep(0.5)       # hold mode: never open a new session (no reconnect after a break)
            if stop.is_set():
                break
            with connect(host, 5432, PERSIST_TIMEOUT, src) as s:
                f = s.makefile("rb")
                log(out, op="persist_open", dst=dst, ok=True)
                while not stop.is_set():
                    s.sendall(b"SELECT now()\n")
                    if not f.readline():
                        raise ConnectionResetError
                    time.sleep(1.0 + rng.random() * 0.2)
        except OSError as e:
            log(out, op="persist_break", dst=dst, ok=False, err=type(e).__name__)
            time.sleep(0.5)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", required=True)
    ap.add_argument("--flags", required=True)
    ap.add_argument("--duration", type=float, default=1e9)
    a = ap.parse_args()
    rng = random.Random(a.seed)
    global IDLE_FLAGS
    IDLE_FLAGS = a.flags
    out = open(a.out, "a")
    stop = threading.Event()
    spike = lambda base: (lambda: base * (4 if flag(a.flags, "spike") else 1))
    loops = [
        (spike(3.0), http_get, "http", "db"), (spike(1.0), http_get, "http", "db2"),
        (lambda: 1.0, sql_short, "sql", "db"), (lambda: 0.5, sql_short, "sql", "db2"),
        (lambda: 2.0 if flag(a.flags, "deny") else 0.0, denied, "deny", "deny"),
    ]
    for rate, op, name, dst in loops:
        threading.Thread(target=poisson_loop, args=(stop, random.Random(rng.random()), rate, op, name, dst, out), daemon=True).start()
    for dst, k in (("db", PERSIST[0]), ("db2", PERSIST[1])):
        n_alt = round(PARTIAL * k) if (dst == "db" and ALT) else 0
        for i in range(k):
            threading.Thread(target=persistent, args=(stop, random.Random(rng.random()), dst, out, i < n_alt),
                             daemon=True).start()

    def bulk_loop():
        r = random.Random(rng.random())
        exfil_done = False
        while not stop.is_set():
            time.sleep(r.expovariate(1 / 20))
            if flag(a.flags, "hold"):
                continue
            threading.Thread(target=run_op, args=(bulk, "bulk", "db", out, r.randint(1, 5) * 1_000_000), daemon=True).start()
            if flag(a.flags, "exfil") and not exfil_done:
                exfil_done = True
                threading.Thread(target=run_op, args=(bulk, "exfil", "db", out, 40_000_000, True), daemon=True).start()

    threading.Thread(target=bulk_loop, daemon=True).start()
    end = time.time() + a.duration
    while time.time() < end and not flag(a.flags, "stop"):
        time.sleep(0.5)
    stop.set()


if __name__ == "__main__":
    main()
