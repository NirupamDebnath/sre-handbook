# Linux, networking and performance troubleshooting

## Linux performance workflow

| Symptom | First evidence | Next questions |
|---|---|---|
| High CPU | `top`, `pidstat`, `mpstat` | user/system/steal? run queue? hot thread? |
| Memory pressure | `free`, `vmstat`, `/proc/<pid>/status` | reclaim, swap, cgroup limit, leak or cache? |
| Disk latency | `iostat -xz`, `pidstat -d` | device queue, filesystem, remote storage? |
| Disk full | `df -h`, `df -i`, `du`, `lsof +L1` | blocks or inodes? deleted open files? |
| FD exhaustion | `lsof`, `/proc/<pid>/fd`, `ulimit -n` | leak, limit, connection lifecycle? |
| OOM kill | kernel logs, cgroup events | container vs node OOM? request/limit? |

High load average can represent runnable tasks and uninterruptible sleep; it is not a direct CPU percentage. CPU throttling in containers can cause latency even when node CPU appears available.

## Network debugging sequence

1. DNS: `dig`, `getent hosts`, resolver config, search domains and CoreDNS.
2. Routing: `ip route`, route tables, asymmetric path and source address.
3. Reachability: `curl -v`, `nc -vz`, controlled ping where allowed.
4. Transport: `ss -tan`, retransmits, resets, SYN backlog and connection tracking.
5. TLS: certificate chain, SNI, expiry, protocol/cipher and trust store.
6. Application: connection pools, DNS caching, keepalive, timeout and proxy behavior.

```bash
ip addr
ip route
ip neigh
ss -s
ss -tan state time-wait
dig +time=2 +tries=1 example.com
curl -sv --connect-timeout 2 https://example.com/health
openssl s_client -connect example.com:443 -servername example.com
tcpdump -ni any host <IP> and port <PORT>
```

Use packet captures only with authorization and scope; they can contain sensitive data. Prefer short captures and narrow filters.

## TCP concepts

- SYN/SYN-ACK/ACK establish a connection.
- Retransmissions and rising RTT can indicate loss or congestion.
- TIME_WAIT is expected after active close; high volume can expose connection churn.
- SYN backlog and accept queue are distinct.
- TLS handshake latency is separate from TCP connect latency.
- Measure DNS, connect, TLS, server processing and downstream time separately.

## Scenario: p99 latency rises

Segment latency by route, AZ, node, pod revision and dependency. Compare request rate, errors, saturation, CPU throttling, queue depth, connection-pool waits, DNS/connect/TLS timings and trace spans. Find whether one cohort or dependency explains the tail. Mitigate the narrowest confirmed cause and validate with the same percentile and user journey.
