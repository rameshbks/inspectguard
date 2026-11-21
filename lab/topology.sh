#!/usr/bin/env bash
# InspectGuard Tier B lab: hub-and-spoke hybrid topology built from Linux network namespaces.
#
#   app (10.20.1.10) -- spoke_rt -- [hub LAN 10.10.1.0/24: spoke_rt .2, nva1 .11, nva2 .12, gw .1] -- gw -- db  (10.40.2.15)
#                                                                                                       \-- db2 (10.50.1.20)
#
# Intended ("healthy") routing, mirroring cloud UDRs:
#   spoke_rt: 10.40.0.0/16 via nva1, default via nva1      (spoke route table -> firewall)
#   gw:       10.20.0.0/16 via nva1                          (gateway route table -> firewall)
#   nva1/2:   one-arm firewalls; on-prem via gw, spoke via spoke_rt
# BGP (FRR) runs between spoke_rt (AS65020) and gw (AS65010) but advertises nothing while healthy.
#
# Usage: topology.sh up | down | status
set -euo pipefail

NS=(app spoke_rt nva1 nva2 gw db db2)
BR=brhub
FRR_RUN=/var/run/frr
HERE="$(cd "$(dirname "$0")" && pwd)"

nsx() { ip netns exec "$1" "${@:2}"; }

veth() { # veth <nsA> <ifA> <nsB|root> <ifB>
  ip link add "$2-$1" type veth peer name "$4-$3"
  ip link set "$2-$1" netns "$1" && nsx "$1" ip link set "$2-$1" name "$2"
  if [[ "$3" == root ]]; then ip link set "$4-$3" up; else
    ip link set "$4-$3" netns "$3" && nsx "$3" ip link set "$4-$3" name "$4"; fi
}

sysctls() { # base kernel settings for a router/firewall namespace
  local n=$1
  nsx "$n" sysctl -qw net.ipv4.ip_forward=1
  for k in all default; do
    nsx "$n" sysctl -qw net.ipv4.conf.$k.send_redirects=0
    nsx "$n" sysctl -qw net.ipv4.conf.$k.accept_redirects=0
    nsx "$n" sysctl -qw net.ipv4.conf.$k.rp_filter=0
  done
}

frr_start() { # frr_start <ns> <asn> <router-id> <neighbor>
  local n=$1 asn=$2 rid=$3 nbr=$4 dir=/etc/frr/$1
  mkdir -p "$dir" "$FRR_RUN/$n"; chown -R frr:frr "$dir" "$FRR_RUN/$n" 2>/dev/null || true
  cat > "$dir/frr.conf" <<EOF
frr defaults traditional
hostname $n
log file /tmp/frr-$n.log
no ipv6 forwarding
router bgp $asn
 bgp router-id $rid
 no bgp ebgp-requires-policy
 no bgp network import-check
 timers bgp 3 9
 neighbor $nbr remote-as $([[ $asn == 65020 ]] && echo 65010 || echo 65020)
 neighbor $nbr timers connect 2
 address-family ipv4 unicast
 exit-address-family
EOF
  : > "$dir/vtysh.conf"
  echo "zebra=yes
bgpd=yes
staticd=no" > "$dir/daemons"
  nsx "$n" /usr/lib/frr/zebra -d -N "$n" -f "$dir/frr.conf" -i "$FRR_RUN/$n/zebra.pid" -u frr -g frr
  sleep 0.3
  nsx "$n" /usr/lib/frr/bgpd -d -N "$n" -f "$dir/frr.conf" -i "$FRR_RUN/$n/bgpd.pid" -u frr -g frr
}

nva_rules() { # stateful firewall policy: allow new + established, drop and count invalid
  local n=$1
  nsx "$n" sysctl -qw net.netfilter.nf_conntrack_tcp_loose=0   # do not adopt mid-stream sessions (like commercial NGFWs)
  nsx "$n" sysctl -qw net.netfilter.nf_conntrack_acct=1
  nsx "$n" nft -f - <<'EOF'
table inet fw {
  counter invalid_drop {}
  counter allowed_new {}
  chain forward {
    type filter hook forward priority 0; policy drop;
    ct state established,related accept
    ct state invalid counter name invalid_drop drop
    ct state new counter name allowed_new accept
  }
}
EOF
}

up() {
  down >/dev/null 2>&1 || true
  for n in "${NS[@]}"; do ip netns add "$n"; ip netns exec "$n" ip link set lo up; done

  ip link add "$BR" type bridge && ip link set "$BR" up
  # spoke side
  veth app eth0 spoke_rt eth1
  nsx app ip addr add 10.20.1.10/24 dev eth0; nsx app ip link set eth0 up
  nsx app ip route add default via 10.20.1.1
  nsx spoke_rt ip addr add 10.20.1.1/24 dev eth1; nsx spoke_rt ip link set eth1 up
  # hub LAN members
  declare -A HUBIP=([spoke_rt]=10.10.1.2 [nva1]=10.10.1.11 [nva2]=10.10.1.12 [gw]=10.10.1.1)
  for n in spoke_rt nva1 nva2 gw; do
    veth "$n" hub root "h-$n"
    ip link set "h-$n-root" master "$BR"; ip link set "h-$n-root" up
    nsx "$n" ip addr add "${HUBIP[$n]}/24" dev hub; nsx "$n" ip link set hub up
  done
  # on-prem side
  veth db eth0 gw eth1; veth db2 eth0 gw eth2
  nsx gw ip addr add 10.40.2.1/24 dev eth1; nsx gw ip link set eth1 up
  nsx gw ip addr add 10.50.1.1/24 dev eth2; nsx gw ip link set eth2 up
  nsx db ip addr add 10.40.2.15/24 dev eth0; nsx db ip link set eth0 up; nsx db ip route add default via 10.40.2.1
  nsx db2 ip addr add 10.50.1.20/24 dev eth0; nsx db2 ip link set eth0 up; nsx db2 ip route add default via 10.50.1.1

  for n in spoke_rt nva1 nva2 gw; do sysctls "$n"; done
  # intended routing (the "route tables")
  nsx spoke_rt ip route add 10.40.0.0/16 via 10.10.1.11 proto static
  nsx spoke_rt ip route add default via 10.10.1.11 proto static
  nsx gw ip route add 10.20.0.0/16 via 10.10.1.11 proto static
  for n in nva1 nva2; do
    nsx "$n" ip route add 10.20.0.0/16 via 10.10.1.2
    nsx "$n" ip route add 10.40.0.0/16 via 10.10.1.1
    nsx "$n" ip route add 10.50.0.0/16 via 10.10.1.1
    nva_rules "$n"
  done
  # spoke router: track connections so it can export flow records (the "VNet/VCN flow log" vantage point)
  nsx spoke_rt sysctl -qw net.netfilter.nf_conntrack_acct=1
  nsx spoke_rt nft -f - <<'EOF'
table inet flowlog {
  chain track {
    type filter hook forward priority -10; policy accept;
    ct state new counter
  }
}
EOF
  frr_start spoke_rt 65020 10.10.1.2 10.10.1.1
  frr_start gw 65010 10.10.1.1 10.10.1.2
  echo "lab up"
}

down() {
  for n in spoke_rt gw; do
    for d in bgpd zebra; do [[ -f $FRR_RUN/$n/$d.pid ]] && kill "$(cat $FRR_RUN/$n/$d.pid)" 2>/dev/null || true; done
  done
  sleep 0.3
  for n in "${NS[@]}"; do ip netns del "$n" 2>/dev/null || true; done
  ip link del "$BR" 2>/dev/null || true
  echo "lab down"
}

status() {
  for n in spoke_rt gw; do echo "== $n routes"; nsx "$n" ip route; done
  echo "== bgp"; ip netns exec spoke_rt vtysh -N spoke_rt -c "show bgp summary" 2>&1 | tail -4
}

"${1:-status}"
