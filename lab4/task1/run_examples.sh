#!/bin/bash
# Lab 4, Task 1: example commands of xdp-filter and xdpdump (xdp-tools).
# Runs inside the xdp-lab container (--privileged), see README.md.
# PAUSE=1 waits for Enter before every step, so that each step can be screenshotted.

show() { printf '\n$ %s\n' "$*"; eval "$*"; }
step() { echo; echo "=================== $*"; if [ -n "${PAUSE:-}" ]; then read -r -p "[Enter]" _; fi; }
udpto() { ip netns exec atk hping3 --udp -p "$1" -c 5 -i u20000 -a 10.0.0.3 10.0.0.1 2>&1 | grep 'packets transmitted'; }
brief() { sed -E '1s/^listening on //; 1s/, capture size.*//; s/ on if_index [0-9]+, rx queue [0-9]+//; s/^[0-9.]+: //' "$1"; }
pingfrom() { ip netns exec atk ping -I "$1" -c "$2" -W 1 -i 1 10.0.0.1 2>/dev/null | grep -E "packets transmitted"; }

step "Setup: veth pair, server 10.0.0.1 here, senders 10.0.0.2 and 10.0.0.3 in namespace atk"
mount -t bpf bpf /sys/fs/bpf 2>/dev/null
ip netns add atk
ip link add veth-srv type veth peer name veth-atk
ip link set veth-atk netns atk
ip addr add 10.0.0.1/24 dev veth-srv && ip link set veth-srv up
ip netns exec atk ip addr add 10.0.0.2/24 dev veth-atk
ip netns exec atk ip addr add 10.0.0.3/24 dev veth-atk
ip netns exec atk ip link set veth-atk up

step "1. xdp-filter: load and status"
show "xdp-filter load -m native veth-srv"
show "xdp-filter status | head -12"

step "2. xdp-filter: block the source address 10.0.0.2"
show "xdp-filter ip -m src 10.0.0.2"
show "pingfrom 10.0.0.2 5"
show "pingfrom 10.0.0.3 5"

step "3. xdp-filter: block the UDP destination port 5000"
show "xdp-filter port -m dst -p udp 5000"
show "udpto 5000"
show "udpto 5001"
show "xdp-filter status | sed -n '/Filtered ports/,/^\$/p'"

step "4. xdpdump: list the interfaces and the loaded XDP programs"
show "xdpdump -D"

# xdpdump captures with fentry/fexit probes, which need kernel BTF (/sys/kernel/btf/vmlinux).
if [ -e /sys/kernel/btf/vmlinux ]; then
step "5. xdpdump: capture at entry and exit (one ping from 10.0.0.2 = DROP, one from 10.0.0.3 = PASS)"
( timeout 6 xdpdump -i veth-srv --rx-capture entry,exit > /tmp/xd_exit.out 2>&1 & )
sleep 2
ip netns exec atk ping -I 10.0.0.2 -c 1 -W 1 10.0.0.1 >/dev/null 2>&1
ip netns exec atk ping -I 10.0.0.3 -c 1 -W 1 10.0.0.1 >/dev/null 2>&1; sleep 4
show "brief /tmp/xd_exit.out"
else
step "5. This kernel has no BTF, so xdpdump cannot attach to the program (entry/exit capture not possible)"
show "xdpdump -i veth-srv --rx-capture entry,exit 2>&1 | head -2"
show "uname -r; ls /sys/kernel/btf/vmlinux 2>&1"
fi

step "6. xdpdump: write the packets to a file and read it with tcpdump"
printf '\n$ xdpdump -i veth-srv -w /tmp/capture.pcap\n'
( timeout 5 xdpdump -i veth-srv -w /tmp/capture.pcap > /dev/null 2>&1 & )
sleep 2; ip netns exec atk ping -I 10.0.0.3 -c 3 -W 1 10.0.0.1 >/dev/null 2>&1; sleep 3
show "tcpdump -nr /tmp/capture.pcap -c 4 'arp or icmp' 2>/dev/null"
