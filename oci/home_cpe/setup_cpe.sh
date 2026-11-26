#!/bin/bash
# One-time setup of the on-prem site (VirtualBox Ubuntu VM behind home NAT) for the Oracle IPSec connection.
#   sudo bash setup_cpe.sh
# Asks for the two tunnel shared secrets (Oracle console: IPSec connection > Tunnels > tunnel > Shared secret).
set -euo pipefail
PUBLIC_IP=203.0.113.10                         # home router public IPv4 (the CPE object in Oracle)
LOCAL_IP=$(ip -4 route get 1.1.1.1 | awk '{for(i=1;i<NF;i++) if($i=="src") print $(i+1)}')
HEAD1=198.51.100.11                           # Oracle VPN IP, tunnel ...-1
HEAD2=198.51.100.12                            # Oracle VPN IP, tunnel ...-2
read -rsp "Shared secret for tunnel 1 (Oracle IP $HEAD1): " S1; echo
read -rsp "Shared secret for tunnel 2 (Oracle IP $HEAD2): " S2; echo

# Libreswan 5 refuses IKEv1 unless allowed globally; Oracle's Libreswan template is IKEv1.
grep -q "ikev1-policy" /etc/ipsec.conf || sed -i '/^config setup/a\        ikev1-policy=accept' /etc/ipsec.conf

# ---- IPSec (route-based VTI, Oracle's Libreswan template; IKEv1; NAT-T because the VM is behind NAT) ----
cat > /etc/ipsec.d/oci.conf <<EOF
conn oracle-tunnel-1
     left=$LOCAL_IP
     leftid=$PUBLIC_IP
     right=$HEAD1
     authby=secret
     leftsubnet=0.0.0.0/0
     rightsubnet=0.0.0.0/0
     auto=start
     mark=5/0xffffffff
     vti-interface=vti1
     vti-routing=no
     keyexchange=ikev1
     ike=aes_cbc256-sha2_384;modp1536
     phase2alg=aes_gcm256;modp1536
     encapsulation=yes
     ikelifetime=28800s
     salifetime=3600s

conn oracle-tunnel-2
     left=$LOCAL_IP
     leftid=$PUBLIC_IP
     right=$HEAD2
     authby=secret
     leftsubnet=0.0.0.0/0
     rightsubnet=0.0.0.0/0
     auto=start
     mark=6/0xffffffff
     vti-interface=vti2
     vti-routing=no
     keyexchange=ikev1
     ike=aes_cbc256-sha2_384;modp1536
     phase2alg=aes_gcm256;modp1536
     encapsulation=yes
     ikelifetime=28800s
     salifetime=3600s
EOF
cat > /etc/ipsec.d/oci.secrets <<EOF
$PUBLIC_IP $HEAD1 : PSK "$S1"
$PUBLIC_IP $HEAD2 : PSK "$S2"
EOF
chmod 600 /etc/ipsec.d/oci.secrets

# ---- kernel settings for VTI forwarding ----
cat > /etc/sysctl.d/90-oci-vpn.conf <<EOF
net.ipv4.ip_forward=1
net.ipv4.conf.all.rp_filter=0
net.ipv4.conf.default.rp_filter=0
net.ipv4.conf.all.disable_policy=1
EOF
sysctl -q --system

# ---- the "on-prem network": 192.168.50.0/24 on a dummy interface; .10 is the on-prem database server ----
cat > /etc/systemd/system/onprem-lan.service <<'EOF'
[Unit]
Description=On-prem LAN 192.168.50.0/24 (dummy) and VTI inside addresses
After=network-online.target ipsec.service
Wants=network-online.target
[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/bin/bash -c 'ip link add lan0 type dummy 2>/dev/null || true; ip addr replace 192.168.50.1/24 dev lan0; ip addr replace 192.168.50.10/24 dev lan0; ip link set lan0 up; for i in 1 2; do for t in $(seq 30); do ip link show vti$i >/dev/null 2>&1 && break; sleep 2; done; ip addr replace 10.250.$i.2/30 dev vti$i; ip link set vti$i up; sysctl -qw net.ipv4.conf.vti$i.disable_policy=1 net.ipv4.conf.vti$i.rp_filter=0; done'
[Install]
WantedBy=multi-user.target
EOF

# ---- BGP to Oracle (ASN 31898) over both tunnels; advertise the on-prem /24 ----
sed -i 's/^bgpd=no/bgpd=yes/' /etc/frr/daemons
cat > /etc/frr/frr.conf <<'EOF'
frr defaults traditional
hostname onprem-cpe
router bgp 65100
 bgp router-id 192.168.50.1
 no bgp ebgp-requires-policy
 neighbor 10.250.1.1 remote-as 31898
 neighbor 10.250.2.1 remote-as 31898
 address-family ipv4 unicast
  network 192.168.50.0/24
  maximum-paths 2
 exit-address-family
EOF
chown frr:frr /etc/frr/frr.conf

# ---- workload servers on 192.168.50.10 (same servers.py as the Oracle db VM) ----
if [ -f /home/${SUDO_USER:-ramesh}/servers.py ]; then
  cp /home/${SUDO_USER:-ramesh}/servers.py /usr/local/bin/ig_servers.py
  cat > /etc/systemd/system/ig-servers.service <<'EOF'
[Unit]
Description=InspectGuard workload servers (HTTP 8080, SQL 5432, bulk 2222)
After=onprem-lan.service
[Service]
ExecStart=/usr/bin/python3 /usr/local/bin/ig_servers.py
Restart=always
[Install]
WantedBy=multi-user.target
EOF
fi

systemctl daemon-reload
systemctl enable --now ipsec
systemctl restart ipsec
systemctl enable --now onprem-lan
systemctl restart onprem-lan
systemctl enable frr; systemctl restart frr
[ -f /etc/systemd/system/ig-servers.service ] && systemctl enable --now ig-servers
sleep 15
echo "==== tunnels ===="; ipsec trafficstatus || true; ipsec status 2>/dev/null | grep -E "established|STATE_" | head -6 || true
echo "==== interfaces ===="; ip -br addr show | grep -E "vti|lan0"
echo "==== BGP ===="; vtysh -c "show ip bgp summary" || true
