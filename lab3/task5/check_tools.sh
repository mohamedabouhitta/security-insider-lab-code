#!/bin/bash
# Runs inside the xdp-lab container (--privileged, lab3 folder mounted at /lab):
# lists the installed xdp-tools and exercises them on a veth pair.
echo "### installed tools"; ls /usr/local/sbin
echo "### versions"
git -C /opt/xdp-tools describe --tags --always
echo "libxdp $(pkg-config --modversion libxdp), $(bpftool version | head -1), $(clang --version | head -1)"
echo "kernel $(uname -r) $(uname -m)"

mount -t bpf bpf /sys/fs/bpf 2>/dev/null
ip netns add atk
ip link add veth-srv type veth peer name veth-atk
ip link set veth-atk netns atk
ip addr add 10.0.0.1/24 dev veth-srv && ip link set veth-srv up
ip netns exec atk ip addr add 10.0.0.2/24 dev veth-atk
ip netns exec atk ip addr add 10.0.0.3/24 dev veth-atk
ip netns exec atk ip link set veth-atk up
pingfrom() { ip netns exec atk ping -I "$1" -c "$2" -W 1 -i 0.05 10.0.0.1 2>/dev/null | grep -E "packets transmitted"; }

echo; echo "### xdp-filter: default policy allow, source 10.0.0.2 listed (= dropped)"
xdp-filter load -m native veth-srv && xdp-filter ip -m src 10.0.0.2
pingfrom 10.0.0.2 20; pingfrom 10.0.0.3 20
xdp-filter status | sed -n '3,6p;/Filtered IP/,/^$/p'
xdp-filter unload veth-srv --all

echo; echo "### xdpdump on the Task 4 program (3 pings from 10.0.0.2 and 10.0.0.3, 10.0.0.2 blocked)"
clang -O2 -g -target bpf -I/usr/include/$(gcc -dumpmachine) -c /lab/task4/xdp_blocklist.c -o /tmp/xdp_blocklist.o
xdp-loader load -m native veth-srv /tmp/xdp_blocklist.o
bpftool map update name blocklist key 10 0 0 2 value 0 0 0 0 0 0 0 0
( timeout 5 xdpdump -i veth-srv --rx-capture entry,exit -p xdp_blocklist 2>&1 | grep -E "icmp|ICMP|IP 10|xdp_blocklist" > /tmp/xdpdump.out & )
sleep 2
ip netns exec atk ping -I 10.0.0.2 -c 2 -W 1 10.0.0.1 >/dev/null 2>&1
ip netns exec atk ping -I 10.0.0.3 -c 2 -W 1 10.0.0.1 >/dev/null 2>&1
sleep 3; cat /tmp/xdpdump.out | cut -c1-160 | head -16
xdp-loader unload veth-srv --all

echo; echo "### xdp-trafficgen (UDP over IPv6, attacker namespace) -> xdp-bench drop (server), 3 s"
ip -6 addr add fd00::1/64 dev veth-srv nodad
ip netns exec atk ip -6 addr add fd00::2/64 dev veth-atk nodad
MAC=$(cat /sys/class/net/veth-srv/address)
( timeout 6 xdp-bench drop -m native -i 1 veth-srv 2>&1 | grep -E "Summary|Duration|Packets received" > /tmp/bench.out & )
sleep 1
ip netns exec atk xdp-trafficgen udp -m "$MAC" -a fd00::1 -A fd00::2 -p 9 -D 3 -I 1 veth-atk 2>&1 | tail -6
sleep 3; cat /tmp/bench.out

echo; echo "### xdp-monitor, xdp-forward"
timeout 2 xdp-monitor 2>&1 | head -3
xdp-forward load veth-srv 2>&1 | tail -2; xdp-forward unload veth-srv 2>&1 | tail -1
