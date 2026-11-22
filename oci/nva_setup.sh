#!/usr/bin/env bash
# Run ONCE on each firewall VM (nva1, nva2) in Oracle Cloud:  sudo bash nva_setup.sh
# Installs the same stateful firewall policy and session logging used in the Tier B lab.
set -euo pipefail
apt-get update -q && apt-get install -y -q conntrack nftables python3
cat > /etc/sysctl.d/90-inspectguard.conf <<'EOF'
net.ipv4.ip_forward=1
net.ipv4.conf.all.send_redirects=0
net.ipv4.conf.all.rp_filter=0
net.ipv4.conf.default.rp_filter=0
net.netfilter.nf_conntrack_tcp_loose=0
net.netfilter.nf_conntrack_acct=1
EOF
modprobe nf_conntrack; sysctl --system >/dev/null
# Ubuntu images on OCI ship iptables rules that reject forwarded traffic; remove them for the firewall role.
iptables -F FORWARD 2>/dev/null || true; iptables -P FORWARD ACCEPT 2>/dev/null || true
# ...and keep them gone after a reboot (OCI Ubuntu restores /etc/iptables/rules.v4 at boot)
[ -f /etc/iptables/rules.v4 ] && sed -i '/-A FORWARD .*REJECT/d' /etc/iptables/rules.v4
nft -f - <<'EOF'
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
nft list ruleset > /etc/nftables.conf && systemctl enable nftables >/dev/null
echo "firewall ready: $(hostname)"
