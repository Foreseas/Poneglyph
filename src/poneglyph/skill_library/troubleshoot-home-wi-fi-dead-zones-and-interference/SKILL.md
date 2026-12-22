---
name: troubleshoot-home-wi-fi-dead-zones-and-interference
description: "use this when home Wi-Fi drops out in bedrooms, buffers on video calls or delivers far less than your ISP speed: isolating ISP/modem issues from wireless issues via a wired Ethernet test, fixing router placement, selecting clean 2.4/5/6 GHz channels, choosing wired access points or mesh nodes over cheap single-band repeaters and fixing DNS/bufferbloat stalls. Not for enterprise Cisco/BGP routing."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "household, wifi, networking, troubleshooting, home-office, internet"
  example-task: "Diagnose why a 250 Mbps fiber apartment connection drops to 12 Mbps and stalls on video calls in the home office two rooms away."
---
# Troubleshoot home Wi-Fi dead zones and interference

## When to use / not
- Use for fixing slow speeds, dropouts and dead zones on residential home Wi-Fi networks.
- Not for enterprise multi-site networking or Kubernetes/server DNS debugging (see debug-kubernetes-dns-resolution).

## Steps
1. **Isolate ISP, local LAN and Wi-Fi across multiple clients**: run a wired Ethernet speed + latency test AND a local LAN throughput test (e.g. `iperf3` to a wired host) across more than one client—note that a slow wired test shows an ISP/modem/router issue, **not** that Wi-Fi is problem-free (both can fail concurrently).
2. **Fix router placement (free, biggest single win)**: move the router out of cabinets, media consoles, floor corners and away from microwaves, cordless phone bases, aquariums and brick/concrete chimneys — place it centrally, elevated (1–1.5 m), in open air.
3. **Separate and tune frequency bands wisely**: **5 GHz / 6 GHz** deliver fast speeds and far less interference (great for laptops/TVs nearby, weak through thick concrete walls); **2.4 GHz** penetrates walls farther but is crowded — on 2.4 GHz use **20 MHz width** (never 40 MHz in apartments) and non-overlapping channels permitted in your regulatory region (commonly **1, 6 or 11**; channels 12–13 in EU/ETSI require verifying client compatibility, and check regional DFS/6 GHz rules).
4. **Scan neighbor congestion before picking channels**: use a free Wi-Fi analyzer app to pick the least crowded 2.4 GHz (1/6/11) and 5 GHz channel (watch DFS radar channels if your router randomly drops 5 GHz for 1–10 minutes near airports/weather radar).
5. **Upgrade dead zones properly — avoid cheap single-band plug-in repeaters**: cheap repeaters cut throughput in half and add latency; prefer (1) **wired Ethernet Access Points** (best — even using existing flat Cat6 cable or MoCA coax adapters), or (2) a **tri-band Mesh system** with nodes placed halfway (where signal is still strong, NOT inside the dead room!).
6. **Check for bufferbloat during video calls**: if calls stutter whenever someone uploads photos or downloads a game, run a bufferbloat test (e.g. Waveform) and enable SQM / QoS / Smart Queue Management on the router.
7. **Verify security and firmware**: update router firmware, use **WPA3-Personal** (or WPA2/WPA3 transition) with a strong passphrase and disable legacy WPS.

## Pitfalls
- Placing a mesh node or repeater inside the dead bedroom where it already gets a weak 1-bar signal to relay.
- Setting 2.4 GHz to 40 MHz channel width in an apartment building, colliding with every neighbor's router.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
