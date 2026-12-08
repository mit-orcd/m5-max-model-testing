- **NFS with TLS support (new feature)** – RHEL 10 adds full Transport Layer Security (TLS) for NFS RPC traffic, enabled via kernel TLS (kTLS). This encrypts client‑server communication, enhancing security while adding a modest, predictable overhead.

- **IPv6 address parsing in `nfs://` URLs (bug fix)** – The ReaR tool now correctly interprets IPv6 addresses enclosed in square brackets in `sshfs://` or `nfs://` URLs. Previous versions aborted when encountering such URLs, breaking backups or restores that rely on IPv6 NFS endpoints.

- **Increased default `rsize`/`wsize` maximum (performance change)** – RHEL 10 sets the client‑server maximum transfer size to 1,048,576 bytes for NFS mounts. Larger block transfers reduce the number of round‑trips and can significantly improve throughput on high‑speed networks.

- **FS‑Cache client‑side caching for NFS (performance feature)** – RHEL 10 supports the FS‑Cache mechanism for NFS, with the `cachefiles` backend and `cachefilesd` daemon. When enabled, NFS reads can be satisfied from a local cache (ext3/ext4/xfs), lowering latency and reducing server/network load.