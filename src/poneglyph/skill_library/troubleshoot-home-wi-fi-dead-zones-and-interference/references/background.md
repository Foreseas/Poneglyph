# Troubleshoot home Wi-Fi dead zones and interference: background

## Notes
Two concrete walls or a metal media cabinet can attenuate 5 GHz Wi-Fi by >20 dB; moving the router 2 meters out into the open often doubles speed for €0.

## Result format
Wi-Fi diagnostic checklist (wired baseline, placement audit, 2.4/5 GHz channel settings, wired AP vs mesh plan, bufferbloat/QoS check).

## Failure cases
- Thick reinforced-concrete European floors block Wi-Fi between stories and running Ethernet is impossible: test MoCA 2.5 over existing TV coax cables first (near-Ethernet gigabit stability), or Powerline/HomePlug AV2 only as a last resort (sensitive to electrical phases/surge strips).
- Only one specific laptop gets slow Wi-Fi while phones are fast: check whether the laptop is stuck on 2.4 GHz, update its Wi-Fi driver and verify power-saving mode isn't throttling the adapter.

## Sources (checked 2026-12-20)
- Wi-Fi Alliance, Wi-Fi 6/6E/7 & Channel Planning Basics (wi-fi.org)
- AVM / FRITZ! & OpenWrt, Home Wi-Fi Placement, Mesh Backhaul & SQM/Bufferbloat Guides (openwrt.org)
