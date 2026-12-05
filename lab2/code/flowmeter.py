"""Turns a stream of packets into flows with CICFlowMeter-style features.

Only the features used by the models are computed. The definitions follow what the
training data shows about CICFlowMeter (see cicflowmeter_checks in task3_preprocess.py):
- "payload" includes Ethernet padding of short frames, so padding is emulated here;
- the first packet of a flow is counted twice in the packet length statistics;
- a flow ends at its first FIN packet, or after the flow timeout;
- times are in microseconds and the flag columns are 0/1.
"""
import socket
import statistics
from dataclasses import dataclass, field

import dpkt

ETH_MIN_FRAME = 60
ETH_HEADER = 14
FLOW_TIMEOUT_S = 120.0


def _ip_str(raw):
    family = socket.AF_INET if len(raw) == 4 else socket.AF_INET6
    return socket.inet_ntop(family, raw)


def _stats(values):
    if not values:
        return 0.0, 0.0, 0.0, 0.0, 0.0
    mean = statistics.fmean(values)
    var = statistics.variance(values) if len(values) > 1 else 0.0
    return float(min(values)), float(max(values)), mean, var ** 0.5, var


@dataclass
class Flow:
    src: tuple
    dst: tuple
    proto: int
    start: float
    last: float
    fwd: list = field(default_factory=list)
    bwd: list = field(default_factory=list)
    lengths: list = field(default_factory=list)
    bwd_times: list = field(default_factory=list)
    fwd_header_min: int = 0
    urg: bool = False
    fin: bool = False

    def add(self, ts, forward, payload, header, flags):
        if not self.lengths:
            self.lengths.append(payload)
        self.lengths.append(payload)
        if forward:
            self.fwd_header_min = header if not self.fwd else min(self.fwd_header_min, header)
            self.fwd.append(payload)
        else:
            self.bwd.append(payload)
            self.bwd_times.append(ts)
        self.urg |= bool(flags & dpkt.tcp.TH_URG)
        self.fin |= bool(flags & dpkt.tcp.TH_FIN)
        self.last = ts

    def features(self):
        f_min, f_max, f_mean, f_std, _ = _stats(self.fwd)
        b_min, b_max, b_mean, b_std, _ = _stats(self.bwd)
        l_min, l_max, l_mean, l_std, l_var = _stats(self.lengths)
        packets = len(self.fwd) + len(self.bwd)
        bwd_iat = sum(b - a for a, b in zip(self.bwd_times, self.bwd_times[1:])) * 1e6
        return {
            "Destination Port": self.dst[1],
            "Flow Duration": (self.last - self.start) * 1e6,
            "Total Fwd Packets": len(self.fwd),
            "Total Backward Packets": len(self.bwd),
            "Total Length of Fwd Packets": sum(self.fwd),
            "Total Length of Bwd Packets": sum(self.bwd),
            "Fwd Packet Length Max": f_max,
            "Fwd Packet Length Min": f_min,
            "Fwd Packet Length Mean": f_mean,
            "Fwd Packet Length Std": f_std,
            "Bwd Packet Length Max": b_max,
            "Bwd Packet Length Min": b_min,
            "Bwd Packet Length Mean": b_mean,
            "Bwd Packet Length Std": b_std,
            "Bwd IAT Total": bwd_iat,
            "Min Packet Length": l_min,
            "Max Packet Length": l_max,
            "Packet Length Mean": l_mean,
            "Packet Length Std": l_std,
            "Packet Length Variance": l_var,
            "URG Flag Count": int(self.urg),
            "Down/Up Ratio": len(self.bwd) // len(self.fwd) if self.fwd else 0,
            "Average Packet Size": sum(self.lengths) / packets,
            "Avg Fwd Segment Size": f_mean,
            "Avg Bwd Segment Size": b_mean,
            "Subflow Fwd Bytes": sum(self.fwd),
            "min_seg_size_forward": self.fwd_header_min,
        }


def _transport(buf, datalink):
    """Return (ip packet, transport segment) or None for anything that is not TCP/UDP over IP."""
    if datalink == dpkt.pcap.DLT_EN10MB:
        ip = dpkt.ethernet.Ethernet(buf).data
    elif datalink in (dpkt.pcap.DLT_NULL, dpkt.pcap.DLT_LOOP):
        ip = dpkt.loopback.Loopback(buf).data
    elif datalink in (dpkt.pcap.DLT_RAW, 101):
        ip = dpkt.ip.IP(buf) if buf[0] >> 4 == 4 else dpkt.ip6.IP6(buf)
    else:
        raise ValueError(f"unsupported link type {datalink}")
    if not isinstance(ip, (dpkt.ip.IP, dpkt.ip6.IP6)) or not isinstance(ip.data, (dpkt.tcp.TCP, dpkt.udp.UDP)):
        return None
    return ip, ip.data


class FlowMeter:
    def __init__(self, idle_timeout=10.0, emulate_padding=True):
        self.flows = {}
        self.idle_timeout = idle_timeout
        self.emulate_padding = emulate_padding

    def _sizes(self, ip, seg):
        ip_len = ip.len if isinstance(ip, dpkt.ip.IP) else ip.plen + 40
        ip_header = ip.hl * 4 if isinstance(ip, dpkt.ip.IP) else 40
        if isinstance(seg, dpkt.tcp.TCP):
            header = seg.off * 4
        else:
            header = 8
        payload = ip_len - ip_header - header
        if self.emulate_padding:
            payload += max(0, ETH_MIN_FRAME - ETH_HEADER - ip_len)
        return max(payload, 0), header

    def packet(self, ts, buf, datalink):
        """Feed one packet; returns the flows that finished because of it."""
        parsed = _transport(buf, datalink)
        if parsed is None:
            return self.expire(ts)
        ip, seg = parsed
        src = (_ip_str(ip.src), seg.sport)
        dst = (_ip_str(ip.dst), seg.dport)
        proto = 6 if isinstance(seg, dpkt.tcp.TCP) else 17
        key = (proto, *sorted([src, dst]))
        flags = seg.flags if proto == 6 else 0
        payload, header = self._sizes(ip, seg)

        done = self.expire(ts)
        flow = self.flows.get(key)
        if flow is not None and ts - flow.start > FLOW_TIMEOUT_S:
            done.append(self.flows.pop(key))
            flow = None
        if flow is None:
            flow = Flow(src=src, dst=dst, proto=proto, start=ts, last=ts)
            self.flows[key] = flow
        flow.add(ts, src == flow.src, payload, header, flags)
        if flow.fin:
            done.append(self.flows.pop(key))
        return done

    def expire(self, now):
        old = [k for k, f in self.flows.items() if now - f.last > self.idle_timeout]
        return [self.flows.pop(k) for k in old]

    def flush(self):
        done = list(self.flows.values())
        self.flows.clear()
        return done


def read_pcap(stream):
    reader = dpkt.pcap.Reader(stream)
    datalink = reader.datalink()
    for ts, buf in reader:
        yield ts, buf, datalink
