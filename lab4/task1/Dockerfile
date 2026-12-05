# Lab 4, Task 1: a Linux container with xdp-tools built from source.
# XDP only exists in the Linux kernel, so on macOS/Windows we use Docker's Linux VM.
FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive

# compiler, eBPF toolchain (clang/llvm), libraries of xdp-tools, and the test utilities
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates git build-essential clang llvm lld pkg-config m4 \
    libelf-dev zlib1g-dev libpcap-dev libbpf-dev libcap-ng-dev \
    linux-tools-common linux-tools-generic \
    iproute2 iputils-ping tcpdump hping3 \
    && rm -rf /var/lib/apt/lists/*

# Ubuntu ships bpftool inside the kernel-tools package, outside of PATH
RUN ln -s "$(ls /usr/lib/linux-tools/*/bpftool | head -n1)" /usr/local/bin/bpftool

# download, configure, build and install xdp-tools
WORKDIR /opt
# pinned to the commit we used (v1.6.3 plus 38 commits), so that the build can be repeated
RUN git clone --recurse-submodules https://github.com/xdp-project/xdp-tools.git
WORKDIR /opt/xdp-tools
RUN git checkout db6858f && git submodule update --init --recursive
RUN ./configure 2>&1 | tee /opt/configure.log
RUN make -j"$(nproc)" 2>&1 | tee /opt/make.log
RUN make install 2>&1 | tee /opt/install.log
