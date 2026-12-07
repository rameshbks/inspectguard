"""Sanitize run directories for publication (Zenodo).

Every public IPv4 address is replaced by a pseudonym from documentation / benchmarking ranges with one mapping
for the whole dataset (the same address gets the same pseudonym in every file and run):
  - home router (on-prem public IP)            -> 203.0.113.10
  - Oracle VPN endpoints                       -> 198.51.100.11, 198.51.100.12
  - everything else (instance public IPs, Oracle service endpoints, internet hosts that scanned the VMs)
                                               -> 198.18.0.0/15, assigned in sorted order of the original address
Private (RFC 1918), loopback, link-local, CGNAT-free special, multicast and broadcast addresses are kept: the
detector and the intent policy use them. The mapping itself is NOT published.

usage: python3 -m pipeline.sanitize --map MAP.json --known KNOWN.json SRC_DIR... --out OUT_DIR
  KNOWN.json: {"<home ip>": "203.0.113.10", "<vpn1>": "198.51.100.11", ...}   (kept private)
"""
import argparse, ipaddress, json, os, re, shutil, subprocess, sys
from concurrent.futures import ProcessPoolExecutor

IP = re.compile(rb"(?<![\d.])(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})(?![\d])")
KEEP = [ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "127.0.0.0/8",
                                          "0.0.0.0/8", "169.254.0.0/16", "224.0.0.0/3")]
PSEUDO = [ipaddress.ip_network(n) for n in ("198.18.0.0/15", "198.51.100.0/24", "203.0.113.0/24", "192.0.2.0/24")]


def public(s):
    try:
        a = ipaddress.IPv4Address(s)
    except ValueError:
        return False
    return not any(a in n for n in KEEP)


def collect(paths):
    """All distinct public IPv4 strings in the files (grep is much faster than Python here)."""
    out = set()
    for p in paths:
        r = subprocess.run(f"grep -rahoE '([0-9]{{1,3}}\\.){{3}}[0-9]{{1,3}}' '{p}' | LC_ALL=C sort -u",
                           shell=True, capture_output=True)
        out |= {x for x in r.stdout.decode().split() if public(x)}
    return out


def build_map(found, known):
    for v in found:
        if any(ipaddress.IPv4Address(v) in n for n in PSEUDO):
            sys.exit(f"address {v} already lies in a pseudonym range; refusing to map")
    m = dict(known)
    used = set(m.values())                           # never hand out a pseudonym twice (mapping stays injective)
    pool = (str(a) for a in ipaddress.ip_network("198.18.0.0/15").hosts() if str(a) not in used)
    for ip in sorted((x for x in found if x not in m), key=lambda s: tuple(map(int, s.split(".")))):
        m[ip] = next(pool)
    assert len(set(m.values())) == len(m), "pseudonym collision"
    return m


def rewrite(args):
    src, dst, m = args
    mb = {k.encode(): v.encode() for k, v in m.items()}

    def sub(x):
        return mb.get(x.group(0), x.group(0))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(src, "rb") as fi, open(dst, "wb") as fo:
        for line in fi:
            fo.write(IP.sub(sub, line))
    return dst


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src", nargs="+"); ap.add_argument("--out", required=True)
    ap.add_argument("--map", required=True); ap.add_argument("--known", required=True)
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--map-only", action="store_true", help="use --map as is, do not collect addresses")
    ap.add_argument("--zip", action="store_true", help="write one zip per source dir instead of a plain tree")
    a = ap.parse_args()
    if a.map_only:                                   # reuse an existing complete map (output is scanned afterwards)
        m = json.load(open(a.map))
    elif os.path.exists(a.map):
        m = json.load(open(a.map))
        new = collect(a.src) - set(m)
        if new:
            m = build_map(collect(a.src) | set(m), {**json.load(open(a.known)), **m})
    else:
        m = build_map(collect(a.src), json.load(open(a.known)))
    if not a.map_only:
        json.dump(m, open(a.map, "w"), indent=0)
    if a.zip:                                        # one compressed archive per source directory, no plain copy
        import zipfile
        mb = {k.encode(): v.encode() for k, v in m.items()}
        os.makedirs(a.out, exist_ok=True)
        for s in a.src:
            name = os.path.basename(os.path.normpath(s)); base = os.path.dirname(os.path.abspath(s))
            zp = os.path.join(a.out, f"inspectguard_{name}.zip")
            with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as z:
                for root, _, files in sorted(os.walk(s)):
                    for f in sorted(files):
                        pth = os.path.join(root, f)
                        with open(pth, "rb") as fi, z.open(os.path.relpath(pth, base), "w", force_zip64=True) as fo:
                            for line in fi:
                                fo.write(IP.sub(lambda x: mb.get(x.group(0), x.group(0)), line))
            print("wrote", zp, os.path.getsize(zp) // 2**20, "MB", flush=True)
        return
    jobs = []
    for s in a.src:
        base = os.path.dirname(os.path.abspath(s))
        for root, _, files in os.walk(s):
            for f in files:
                p = os.path.join(root, f)
                jobs.append((p, os.path.join(a.out, os.path.relpath(p, base)), m))
    with ProcessPoolExecutor(a.jobs) as ex:
        for i, _ in enumerate(ex.map(rewrite, jobs, chunksize=4)):
            if i % 200 == 0:
                print(f"{i}/{len(jobs)}", flush=True)
    print(f"mapped {len(m)} public addresses; wrote {len(jobs)} files to {a.out}")


if __name__ == "__main__":
    main()
