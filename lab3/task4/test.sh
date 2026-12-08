#!/bin/bash
# Runs inside the xdp-lab container (--privileged): builds the filter, loads it with
# xdp-loader on a veth pair, blocks one of two source addresses and prints the result.
set -u
MODE=${1:-native}
cd /work
ARCH_INC=/usr/include/$(gcc -dumpmachine)
echo "### compile"
clang -O2 -g -target bpf -I"$ARCH_INC" -c xdp_blocklist.c -o xdp_blocklist.o && ls -l xdp_blocklist.o

echo "### topology: veth-srv (10.0.0.1) <-> namespace atk (10.0.0.2, 10.0.0.3)"
mount -t bpf bpf /sys/fs/bpf 2>/dev/null
ip netns add atk
ip link add veth-srv type veth peer name veth-atk
ip link set veth-atk netns atk
ip addr add 10.0.0.1/24 dev veth-srv && ip link set veth-srv up
ip netns exec atk ip addr add 10.0.0.2/24 dev veth-atk
ip netns exec atk ip addr add 10.0.0.3/24 dev veth-atk
ip netns exec atk ip link set veth-atk up
ip netns exec atk ip link set lo up

echo "### load with xdp-loader (mode: $MODE)"
xdp-loader load -m "$MODE" veth-srv xdp_blocklist.o 2>&1 | tail -5
xdp-loader status veth-srv 2>&1 | grep -A3 -E "Interface|veth-srv"

pingfrom() { ip netns exec atk ping -I "$1" -c "$2" -W 1 -i 0.05 10.0.0.1 2>/dev/null | grep -E "packets transmitted"; }
echo "### before blocking"
pingfrom 10.0.0.2 20
pingfrom 10.0.0.3 20

echo "### block 10.0.0.2 (0a 00 00 02 = network byte order)"
bpftool map update name blocklist key 10 0 0 2 value 0 0 0 0 0 0 0 0
bpftool map dump name blocklist
pingfrom 10.0.0.2 20
pingfrom 10.0.0.3 20

echo "### counters"
bpftool -j map dump name blocklist | python3 -c "
import json,sys
for e in json.load(sys.stdin): print('blocklist entry dropped:', e['formatted']['value'])"
bpftool -j map dump name stats | python3 -c "
import json,sys
for e in json.load(sys.stdin):
    f=e['formatted']; print(['passed','dropped'][f['key']], sum(v['value'] for v in f['values']))"

echo "### unblock 10.0.0.2"
bpftool map delete name blocklist key 10 0 0 2
pingfrom 10.0.0.2 20

echo "### unload"
xdp-loader unload veth-srv --all 2>&1 | tail -2
xdp-loader status veth-srv 2>&1 | grep veth-srv
