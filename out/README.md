| feature | description |
|---|---|
| interval | Monotonic reporting window index starting at 0. |
| t_start | Start timestamp of the interval (seconds since epoch, float). |
| t_end | End timestamp of the interval (seconds since epoch, float). |
| pkts | Total number of packets observed in the interval. |
| bytes | Total number of bytes observed in the interval (sum of packet lengths). |
| pps | Packets per second over the interval (pkts / duration); empty if duration is 0. |
| bps | Bits per second over the interval (bytes*8 / duration); empty if duration is 0. |
| avg_pkt_size | Average packet size in bytes (bytes / pkts); empty if no packets. |
| tcp_pkts | Count of TCP packets. |
| udp_pkts | Count of UDP packets. |
| icmp_pkts | Count of ICMP packets (ICMPv4 and ICMPv6 treated as ICMP). |
| other_l4_pkts | Count of packets whose L4 is not TCP/UDP/ICMP. |
| tcp_ratio | Fraction of TCP packets among all packets (tcp_pkts / pkts); empty if no packets. |
| udp_ratio | Fraction of UDP packets among all packets (udp_pkts / pkts); empty if no packets. |
| icmp_ratio | Fraction of ICMP packets among all packets (icmp_pkts / pkts); empty if no packets. |
| syn_pkts | Count of TCP packets with SYN flag set. |
| ack_pkts | Count of TCP packets with ACK flag set. |
| fin_pkts | Count of TCP packets with FIN flag set. |
| rst_pkts | Count of TCP packets with RST flag set. |
| syn_fin_ratio | Ratio of SYN to FIN packets (syn_pkts / fin_pkts); empty if fin_pkts is 0. |
| icmp_echo_req | Count of ICMPv4 Echo Request packets (type 8). |
| icmp_unreach | Count of ICMPv4 Destination Unreachable packets (type 3). |
| active_flows | Number of active 5-tuples (src_ip, src_port, dst_ip, dst_port, proto) seen in the interval. |
| active_src_ips | Number of unique source IPs among flows in the interval. |
| active_dst_ips | Number of unique destination IPs among flows in the interval. |
| unique_dst_ports | Number of unique destination ports seen in the interval. |
| avg_pkts_per_flow | Average packets per flow (sum(flow.pkts) / active_flows); empty if no flows. |
| avg_bytes_per_flow | Average bytes per flow (sum(flow.bytes) / active_flows); empty if no flows. |
| avg_flow_duration | Mean flow duration in seconds within the interval (last_ts - first_ts per flow); empty if no flows. |
| syn_per_flow | Average SYN packets per flow (sum(flow.syn) / active_flows); empty if no flows. |
| ack_per_flow | Average ACK packets per flow (sum(flow.ack) / active_flows); empty if no flows. |
| distinct_ip_pairs | Number of unique directional (src_ip, dst_ip) pairs seen in the interval. |
