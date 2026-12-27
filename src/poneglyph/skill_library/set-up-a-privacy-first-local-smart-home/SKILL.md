---
name: set-up-a-privacy-first-local-smart-home
description: "use this when building or upgrading home automation (lights, sensors, thermostats, plugs, cameras) that keeps working when the internet goes down and avoids cloud lock-in or data harvesting: choosing local-first protocols (Zigbee, Thread, Matter, Z-Wave, local Home Assistant), keeping physical wall-switch fallbacks, isolating Wi-Fi IoT devices on a guest/IoT VLAN and auditing firmware/camera privacy. Not for commercial building BMS."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "Security, update, password, camera storage, HomeKit Secure Video iCloud behavior, Home Assistant data-update documentation, and Zigbee2MQTT interference rules checked against BSI, Apple Support, Home Assistant, and Zigbee2MQTT docs on 2026-12-25. Physical-fallback layout and architecture checklist are general engineering practice."
  not-checked: "examples were not executed in a live smart-home setup"
  resources: "references/background.md"
  tags: "household, smart-home, privacy, home-automation, security, networking"
  example-task: "Plan a local-only smart lighting, heating and door-sensor setup for an apartment using Zigbee/Matter and Home Assistant without mandatory vendor clouds."
---
# Set up a privacy-first local smart home

## When to use / not
- Use for designing reliable, privacy-respecting local home automation that survives cloud shutdowns and Wi-Fi outages.
- Not for enterprise SCADA/building management systems or debugging basic Wi-Fi dead zones alone (see troubleshoot-home-wi-fi-dead-zones-and-interference).

## Steps
1. **Follow the Local-First & Physical-Fallback Rule**: keep critical lights, heating and exterior locks usable via normal physical wall switches or keys if the hub reboots, Wi-Fi drops, or a vendor shuts down its cloud.
2. **Pick local-first protocols wisely**: favor **Zigbee**, **Z-Wave**, or **Thread** (or Matter-over-Thread) with a local controller for low-power sensors and switches. Note that **Matter can also run over Wi-Fi** (not only Thread); verify offline behavior per device instead of assuming zero-cloud operation.
3. **Use one local hub (e.g. Home Assistant, Apple Home, openHAB)**: run it on local hardware with encrypted local and off-site configuration backups.
4. **Verify true local control and update support BEFORE buying**: check whether the vendor commits to security updates over the device's expected lifespan (BSI recommends replacing IoT devices that no longer receive security updates) and inspect integration docs (such as Home Assistant's data-update classification for local push vs. polling) so you avoid devices that require a vendor cloud for core functions.
5. **Harden the router and isolate Wi-Fi IoT devices**: enable the router's built-in firewall, install latest firmware, change every default password immediately (BSI recommends at least 8 characters for device passwords and at least 20 characters for WLAN; enable 2FA where available), and place unavoidable Wi-Fi IoT devices on a separate IoT VLAN or Guest Wi-Fi network with client isolation tested against the main LAN.
6. **Check camera storage and privacy honestly**: verify where video clips are stored—local NAS/NVR vs. vendor cloud (BSI notes storage paths vary by model). Note that **HomeKit Secure Video encrypts clips with AES-256-GCM and uploads them to iCloud**, so it is end-to-end encrypted in the cloud, NOT strictly offline/local-only.
7. **Keep automations predictable and test outages**: document physical overrides and test power-loss behavior (configure smart bulbs' power-on behavior to avoid unwanted full-brightness restarts after a brief power cut).

## Pitfalls
- Replacing wall switches with smart bulbs only, so flipping the physical switch cuts power and breaks every automation.
- Leaving default passwords on IoT devices or keeping unsupported devices without security updates online (BSI warns they are prime targets for malware/botnets).

Background, result format, failure cases and sources: [references/background.md](references/background.md).
