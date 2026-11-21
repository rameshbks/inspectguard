package inspectguard.intent_test

import rego.v1

import data.inspectguard.intent

zones := {
	"spoke_app": ["10.20.1.0/24"],
	"onprem_db": ["10.40.2.0/24"],
	"onprem_db2": ["10.50.1.0/24"],
	"hub": ["10.10.1.0/24"],
}

rules := [
	{"src": "spoke_app", "dst": "onprem_db"},
	{"src": "spoke_app", "dst": "onprem_db2"},
]

test_app_to_db_must_be_inspected if {
	intent.must_inspect with input as {"src": "10.20.1.10", "dst": "10.40.2.15"}
		with data.zones as zones with data.must_inspect as rules
}

test_app_to_db2_must_be_inspected if {
	intent.must_inspect with input as {"src": "10.20.1.10", "dst": "10.50.1.20"}
		with data.zones as zones with data.must_inspect as rules
}

test_hub_traffic_not_required if {
	not intent.must_inspect with input as {"src": "10.10.1.2", "dst": "10.10.1.1"}
		with data.zones as zones with data.must_inspect as rules
}

test_unknown_address_not_required if {
	not intent.must_inspect with input as {"src": "192.168.1.5", "dst": "10.40.2.15"}
		with data.zones as zones with data.must_inspect as rules
}

test_zone_lookup if {
	intent.src_zone == "spoke_app" with input as {"src": "10.20.1.10", "dst": "10.40.2.15"}
		with data.zones as zones with data.must_inspect as rules
}
