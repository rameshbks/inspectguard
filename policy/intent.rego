package inspectguard.intent

import rego.v1

# Input: {"src": "<ip>", "dst": "<ip>"}; data.zones and data.must_inspect come from intent.json.

zone_of(ip) := z if {
	some z, cidrs in data.zones
	some c in cidrs
	net.cidr_contains(c, ip)
}

src_zone := zone_of(input.src)

dst_zone := zone_of(input.dst)

default must_inspect := false

must_inspect if {
	some r in data.must_inspect
	r.src == src_zone
	r.dst == dst_zone
}
