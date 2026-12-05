# Lab 1: network monitoring

This lab was done with existing tools, so there is no program code. We captured with Wireshark 4.6.9 on the
Wi-Fi interface of a macOS machine while running:

```bash
ping -c 4 8.8.8.8
curl -v http://example.com/
dig example.com
```

Display filters used:

| Filter | Shows |
|---|---|
| `tcp.port == 80` | TCP handshake, HTTP request and response, teardown |
| `icmp` | echo requests and replies |
| `dns.qry.name == "example.com"` | DNS query and answer |

The capture file is not included, because it contains traffic of a private home network.
