# Configure Linux nftables stateful host firewalls: background

## Notes
Atomic file loading (`nft -f`) swaps the entire ruleset in one kernel transaction, avoiding the race conditions and half-loaded states of sequential `iptables` shell scripts.

## Result format
Syntax-checked `/etc/nftables.conf`, active `nftables.service`, verified `nft list ruleset`, and confirmed fresh SSH + service reachability.

## Failure cases
- Docker containers lose outbound/forwarded traffic after `flush ruleset`—do not flush Docker's tables; scope your file to `delete table inet my_host_filter` + recreate, or configure Docker with nftables carefully.
- IPv6 stops resolving neighbors after enabling firewall—add the required ICMPv6 `nd-*` types listed in RFC 4890.
- Locked out after applying rules—wait for the 120-second safety rollback timer to restore `/root/nftables-backup.conf` cleanly, or recover via cloud serial console.

## Sources (checked 2026-12-23)
- Netfilter nftables Wiki Quick Reference: https://wiki.nftables.org/wiki-nftables/index.php/Quick_reference-nftables_in_10_minutes
- Netfilter nftables Manual Page (nft(8)): https://www.netfilter.org/projects/nftables/manpage.html
- IETF RFC 4890 Recommendations for Filtering ICMPv6 Messages: https://datatracker.ietf.org/doc/html/rfc4890
