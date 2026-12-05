FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates git build-essential clang llvm lld pkg-config m4 \
    libelf-dev zlib1g-dev libpcap-dev libbpf-dev libcap-ng-dev \
    linux-tools-common linux-tools-generic \
    iproute2 iputils-ping tcpdump netcat-openbsd python3 hping3 \
    && rm -rf /var/lib/apt/lists/*
# Ubuntu ships bpftool inside the kernel-tools package, outside of PATH
RUN ln -s "$(ls /usr/lib/linux-tools/*/bpftool | head -n1)" /usr/local/bin/bpftool && bpftool version
WORKDIR /opt
RUN git clone --recurse-submodules https://github.com/xdp-project/xdp-tools.git
WORKDIR /opt/xdp-tools
# pinned to the commit we used (v1.6.3 plus 38 commits)
RUN git checkout db6858f && git submodule update --init --recursive
RUN ./configure 2>&1 | tee /opt/configure.log
RUN make -j"$(nproc)" 2>&1 | tee /opt/make.log
RUN make install 2>&1 | tee /opt/install.log
