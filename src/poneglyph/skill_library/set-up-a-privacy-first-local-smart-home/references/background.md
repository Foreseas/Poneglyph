# Set up a privacy-first local smart home: background

## Notes
Local-first smart homes generally respond more consistently, reduce dependence on vendor clouds and shrink external attack surfaces.

## Result format
Smart-home architecture plan: protocol choice (Zigbee/Thread/Matter), hub + backup design, IoT network isolation rules and device-buying checklist.

## Failure cases
- Zigbee mesh drops sensors at the far end of an apartment: add 2–3 mains-powered Zigbee routers (smart plugs or bulbs) halfway to strengthen the mesh, and move the Zigbee coordinator onto a short USB extension cable away from USB 3.0 interference and Wi-Fi channel 1/6/11 overlap.
- Router lacks VLAN support for IoT isolation: place cloud-dependent Wi-Fi gadgets on the router's Guest Wi-Fi network AND actively test isolation (try pinging/connecting to a main-LAN host from the guest SSID, because consumer routers vary in how strictly guest isolation blocks LAN traffic).

## Sources (checked 2026-12-20)
- Home Assistant, Local Control & Integration Quality Scale Documentation (home-assistant.io)
- BSI (DE), Smart Home — Sicherheit und Datenschutz im vernetzten Zuhause (bsi.bund.de)
- Connectivity Standards Alliance, Matter & Zigbee Local Protocol Overview (csa-iot.org)
- Primary guidance reference: https://csa-iot.org/wp-content/uploads/2023/10/Matter-1.2-Core-Specification.pdf#page=54
