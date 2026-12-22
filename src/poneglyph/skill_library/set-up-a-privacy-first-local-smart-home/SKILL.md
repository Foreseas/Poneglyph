---
name: set-up-a-privacy-first-local-smart-home
description: "use this when building or upgrading home automation (lights, sensors, thermostats, plugs, cameras) that keeps working when the internet goes down and avoids cloud lock-in or data harvesting: choosing local-first protocols (Zigbee, Thread, Matter, Z-Wave, local Home Assistant), keeping physical wall-switch fallbacks, isolating Wi-Fi IoT devices on a guest/IoT VLAN and auditing firmware/camera privacy. Not for commercial building BMS."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "household, smart-home, privacy, home-automation, security, networking"
  example-task: "Plan a local-only smart lighting, heating and door-sensor setup for an apartment using Zigbee/Matter and Home Assistant without mandatory vendor clouds."
---
# Set up a privacy-first local smart home

## When to use / not
- Use for designing reliable, privacy-respecting local home automation that survives cloud shutdowns and Wi-Fi outages.
- Not for enterprise SCADA/building management systems or debugging basic Wi-Fi dead zones alone (see troubleshoot-home-wi-fi-dead-zones-and-interference).

## Steps
1. **Follow the Local-First & Physical-Fallback Rule**: every light, heater and lock MUST still work via normal physical wall switches or keys if your server reboots, Wi-Fi drops or a vendor shuts down its cloud tomorrow.
2. **Pick local-first protocols wisely**: favor **Zigbee**, **Z-Wave** or **Thread** (or Matter-over-Thread) with a local controller for low-power sensors and switches—note that **Matter can also run over Wi-Fi** (not only Thread) and local operation still depends on verifying offline behavior per device rather than assuming automatic zero-latency or internet-free guarantees.
3. **Use one local hub (e.g. Home Assistant, Apple HomeKit local, openHAB)**: run it on a low-power box (Raspberry Pi / mini PC / dedicated hub) with automated encrypted local + off-site configuration backups.
4. **Verify true local control BEFORE buying**: check compatibility databases (e.g. Zigbee2MQTT, Home Assistant Integrations 'Local Push/Local Polling') to avoid 'Matter' or Wi-Fi devices that still require a vendor app/account for basic setup or features.
5. **Isolate any unavoidable Wi-Fi IoT devices**: put smart TVs, robot vacuums, printers and Wi-Fi plugs on a separate **IoT / Guest network** (VLAN or router guest SSID) with client isolation and blocked access to personal laptops/NAS.
6. **Apply strict privacy rules to cameras, microphones and locks**: skip indoor cloud cameras in living/sleeping areas (prefer local-only PoE/RTSP NVR with blocked WAN egress and physical privacy shutters—note **HomeKit Secure Video encrypts and stores clips in Apple iCloud**, so it is NOT strictly offline!), disable unnecessary voice-assistant history and keep exterior smart locks fail-safe with physical keys.
7. **Keep automations boring, predictable and easy for everyone in the home**: document switches/overrides clearly and test what happens after a power outage (set smart bulbs' 'power-on behavior' to OFF/last-state so a 3 a.m. power blink doesn't flood bedrooms with 100 % light).

## Pitfalls
- Replacing wall switches with smart bulbs only, so guests flick the physical switch off and break every automation.
- Buying cheap cloud-only Wi-Fi cameras or plugs whose vendor shuts down servers two years later, turning hardware into e-waste.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
