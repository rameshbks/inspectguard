"""Parse conntrack event logs (`conntrack -E -o timestamp,extended,id`) into per-flow records.

The same record shape is produced from cloud flow logs by pipeline/oci_flowlogs.py (Tier A), so the
feature builder and models never see which tier the data came from.
"""
import re
from dataclasses import dataclass, field

LINE = re.compile(r"^\[(?P<ts>\d+\.\d+)\]\s+\[(?P<ev>NEW|UPDATE|DESTROY)\]\s+ipv4\s+\d+\s+(?P<proto>\w+)\s+\d+\s+(?:\d+\s+)?(?P<rest>.*)$")
KV = re.compile(r"(\w+)=(\S+)")


@dataclass
class Flow:
    key: tuple            # (src, dst, sport, dport, proto) of the original direction
    t_new: float
    t_last: float
    assured: bool = False
    replied: bool = False
    bytes_orig: int = 0
    bytes_reply: int = 0
    states: list = field(default_factory=list)


def parse_line(line):
    m = LINE.match(line.strip())
    if not m:
        return None
    rest = m.group("rest")
    first = rest.split()[0]
    state = first if "=" not in first else None
    kvs = KV.findall(rest)
    # first src/dst/sport/dport belong to the original direction; second set (if any) to the reply direction
    orig, reply = {}, {}
    for k, v in kvs:
        tgt = orig if k not in orig else reply
        tgt[k] = v
    if "sport" not in orig:  # ICMP and other port-less protocols are ignored
        return None
    return {
        "t": float(m.group("ts")), "ev": m.group("ev"), "proto": m.group("proto"), "state": state,
        "key": (orig["src"], orig["dst"], int(orig["sport"]), int(orig["dport"]), m.group("proto")),
        "id": orig.get("id") or reply.get("id"),
        "assured": "[ASSURED]" in rest, "unreplied": "[UNREPLIED]" in rest,
        "bytes_orig": int(orig.get("bytes", 0)), "bytes_reply": int(reply.get("bytes", 0)),
    }


def flows_from_events(lines):
    """Fold NEW/UPDATE/DESTROY events into Flow records keyed by conntrack id (falls back to 5-tuple)."""
    flows = {}
    for line in lines:
        e = parse_line(line)
        if not e:
            continue
        fid = e["id"] or e["key"]
        f = flows.get(fid)
        if f is None:
            if e["ev"] != "NEW":
                # event for a flow that started before logging began: start it at this event
                pass
            f = flows[fid] = Flow(key=e["key"], t_new=e["t"], t_last=e["t"])
        f.t_last = e["t"]
        if e["state"]:
            f.states.append(e["state"])
        f.assured |= e["assured"]
        f.replied |= (e["ev"] != "NEW" and not e["unreplied"]) or e["assured"]
        if e["ev"] == "DESTROY":
            f.bytes_orig, f.bytes_reply = e["bytes_orig"], e["bytes_reply"]
            f.replied |= e["bytes_reply"] > 0
    return list(flows.values())


def read_flows(path):
    with open(path, errors="replace") as fh:
        return flows_from_events(fh)
