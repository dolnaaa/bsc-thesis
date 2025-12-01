{pkgs ? import <nixpkgs> {config.allowUnfree = true;}}:
pkgs.mkShell {
  name = "szakdoga-shell";

  packages = with pkgs; [
    libpcap
    tcpdump
    tshark

    dpdk

    gcc
    pkg-config
    jq

    iproute2
    nmap
    iperf3
    tcpreplay
    netsniff-ng

    hping

    # tmux is system-wide with custom config
  ];
}
