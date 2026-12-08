// XDP filter: drops IPv4 packets whose source address is in the
// "blocklist" map and counts passed and dropped packets.
#include <linux/bpf.h>
#include <linux/if_ether.h>
#include <linux/ip.h>
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_endian.h>

// key: IPv4 source address (network byte order)
// value: number of packets dropped from this source
struct {
    __uint(type, BPF_MAP_TYPE_HASH);
    __uint(max_entries, 1024);
    __type(key, __u32);
    __type(value, __u64);
} blocklist SEC(".maps");

// index 0: passed packets, index 1: dropped packets (one set per CPU)
struct {
    __uint(type, BPF_MAP_TYPE_PERCPU_ARRAY);
    __uint(max_entries, 2);
    __type(key, __u32);
    __type(value, __u64);
} stats SEC(".maps");

SEC("xdp")
int xdp_blocklist(struct xdp_md *ctx)
{
    void *data = (void *)(long)ctx->data;
    void *data_end = (void *)(long)ctx->data_end;

    struct ethhdr *eth = data;
    if ((void *)(eth + 1) > data_end)
        return XDP_PASS;
    if (eth->h_proto != bpf_htons(ETH_P_IP))
        return XDP_PASS;            // ARP, IPv6, ... are not filtered

    struct iphdr *ip = (void *)(eth + 1);
    if ((void *)(ip + 1) > data_end)
        return XDP_PASS;

    __u64 *dropped = bpf_map_lookup_elem(&blocklist, &ip->saddr);
    __u32 idx = dropped ? 1 : 0;
    if (dropped)
        __sync_fetch_and_add(dropped, 1);

    __u64 *count = bpf_map_lookup_elem(&stats, &idx);
    if (count)
        *count += 1;

    return dropped ? XDP_DROP : XDP_PASS;
}

char _license[] SEC("license") = "GPL";
