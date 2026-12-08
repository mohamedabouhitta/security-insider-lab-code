#!/bin/bash
# Test network, xdp-filter and normal traffic (used by run_realtime.sh and by the interface of Task 3).
# test network: server 10.0.0.1 here, senders 10.0.0.2 and 10.0.0.3 in the namespace atk
mount -t bpf bpf /sys/fs/bpf 2>/dev/null || true
ip netns add atk
ip link add veth-srv type veth peer name veth-atk
ip link set veth-atk netns atk
ip addr add 10.0.0.1/24 dev veth-srv && ip link set veth-srv up
ip netns exec atk ip addr add 10.0.0.2/24 dev veth-atk
ip netns exec atk ip addr add 10.0.0.3/24 dev veth-atk
ip netns exec atk ip link set veth-atk up

# kernel part of the cycle: xdp-filter on the server interface (no rules yet)
xdp-filter load -m native veth-srv

# normal traffic: a small web server, web requests from .2 and pings from .3
mkdir -p /srv/www && echo "hello" > /srv/www/index.html
(cd /srv/www && python3 -m http.server 8000 --bind 10.0.0.1 >/dev/null 2>&1 &)
sleep 1
(ip netns exec atk bash -c 'while true; do curl -s -o /dev/null --interface 10.0.0.2 http://10.0.0.1:8000/index.html; sleep 1; done' >/dev/null 2>&1 &)
(ip netns exec atk ping -I 10.0.0.3 -i 1 10.0.0.1 >/dev/null 2>&1 &)

