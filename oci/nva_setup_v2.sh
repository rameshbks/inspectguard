#!/usr/bin/env bash
# Protocol v2 firewall setup. Run once on EACH firewall VM (safe to re-run):
#   sudo bash nva_setup_v2.sh <peer-firewall-private-ip>
#     on nva1: sudo bash nva_setup_v2.sh 10.0.2.12
#     on nva2: sudo bash nva_setup_v2.sh 10.0.2.11
# Adds to the v1 policy:
#   conn_new        unique new connections (first packet only; retransmitted SYNs are not counted)
#   inv_<pair>      invalid-state drops per zone pair (both directions)
#   deny            policy denies (port 9999 in scenario N4), each also logged to the kernel log as IG-DENY
#   conntrackd      FTFW session-state sync with the peer firewall (used only by the synced-failover scenario N1)
# and installs tcpdump for the ground-truth captures.
set -euo pipefail
PEER=${1:?usage: sudo bash nva_setup_v2.sh <peer firewall private IP>}
APP=10.0.1.0/24; DB=10.0.3.0/24; ONPREM=192.168.50.0/24
apt-get update -q && apt-get install -y -q conntrack conntrackd nftables tcpdump python3
cat > /etc/sysctl.d/90-inspectguard.conf <<'EOF'
net.ipv4.ip_forward=1
net.ipv4.conf.all.send_redirects=0
net.ipv4.conf.all.rp_filter=0
net.ipv4.conf.default.rp_filter=0
net.netfilter.nf_conntrack_tcp_loose=0
net.netfilter.nf_conntrack_acct=1
net.netfilter.nf_conntrack_timestamp=1
EOF
modprobe nf_conntrack; sysctl --system >/dev/null
iptables -F FORWARD 2>/dev/null || true; iptables -P FORWARD ACCEPT 2>/dev/null || true
[ -f /etc/iptables/rules.v4 ] && sed -i '/-A FORWARD .*REJECT/d' /etc/iptables/rules.v4
nft delete table inet fw 2>/dev/null || true
nft -f - <<EOF
table inet fw {
  counter invalid_drop {}
  counter allowed_new {}
  counter conn_new {}
  counter inv_app_db {}
  counter inv_app_onprem {}
  counter deny {}
  chain forward {
    type filter hook forward priority 0; policy drop;
    ct state established,related accept
    ct state invalid ip saddr $APP ip daddr $DB counter name inv_app_db
    ct state invalid ip saddr $DB ip daddr $APP counter name inv_app_db
    ct state invalid ip saddr $APP ip daddr $ONPREM counter name inv_app_onprem
    ct state invalid ip saddr $ONPREM ip daddr $APP counter name inv_app_onprem
    ct state invalid counter name invalid_drop drop
    tcp dport 9999 counter name deny log prefix "IG-DENY " drop
    ct state new ct original packets 1 counter name conn_new
    ct state new counter name allowed_new accept
  }
}
EOF
nft list ruleset > /etc/nftables.conf && systemctl enable nftables >/dev/null

# conntrackd: FTFW sync with the peer over UDP 3780 on the primary interface; external cache, committed on failover
IF=$(ip -4 route show default | awk '{print $5; exit}')
ME=$(ip -4 -o addr show dev "$IF" | awk '{print $4}' | cut -d/ -f1 | head -1)
cat > /etc/conntrackd/conntrackd.conf <<EOF
Sync {
  Mode FTFW { DisableExternalCache Off }
  UDP {
    IPv4_address $ME
    IPv4_Destination_Address $PEER
    Port 3780
    Interface $IF
    Checksum on
  }
}
General {
  Systemd off
  HashSize 32768
  HashLimit 131072
  LogFile on
  LockFile /var/lock/conntrack.lock
  UNIX { Path /var/run/conntrackd.ctl }
  NetlinkBufferSize 2097152
  NetlinkBufferSizeMaxGrowth 8388608
  Filter From Userspace {
    Protocol Accept { TCP }
    Address Ignore { IPv4_address 127.0.0.1 IPv4_address $ME IPv4_address $PEER }
  }
}
EOF
systemctl restart conntrackd && systemctl enable conntrackd >/dev/null
# the sync traffic must reach the peer: allow UDP 3780 from it on the host firewall, if one is active
iptables -C INPUT -p udp --dport 3780 -s "$PEER" -j ACCEPT 2>/dev/null || iptables -I INPUT -p udp --dport 3780 -s "$PEER" -j ACCEPT
echo "firewall v2 ready on $(hostname): counters $(nft -j list counters | python3 -c 'import json,sys;print(sorted(c["counter"]["name"] for c in json.load(sys.stdin)["nftables"] if "counter" in c))'); conntrackd $(systemctl is-active conntrackd)"
