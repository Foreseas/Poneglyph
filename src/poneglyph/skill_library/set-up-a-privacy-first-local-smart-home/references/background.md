# Set up a privacy-first local smart home: background

## Notes
Local-first smart homes reduce dependence on vendor clouds and shrink external attack surfaces. Replace unsupported IoT hardware that no longer receives security updates.

## Result format
Smart-home architecture plan: protocol choice (Zigbee/Thread/Matter), hub + backup design, router hardening and IoT network isolation rules, camera storage check, and device-buying checklist.

## Failure cases
- Zigbee mesh drops sensors or shows poor range: move the USB Zigbee coordinator off the host computer using a **USB extension cable of 50 cm (preferably shielded)** away from Wi-Fi routers, SSDs, and USB/HDMI ports (Zigbee2MQTT guidance), and add mains-powered Zigbee routers to extend mesh coverage.
- Router lacks VLAN support for IoT isolation: place cloud-dependent Wi-Fi gadgets on the router's Guest Wi-Fi network AND actively test isolation from the guest SSID toward main-LAN hosts, because consumer routers vary in how strictly guest isolation blocks local traffic.

## Sources
- BSI (DE), Setting up a smart home securely: https://www.bsi.bund.de/EN/Themen/Verbraucherinnen-und-Verbraucher/Informationen-und-Empfehlungen/Internet-der-Dinge-Smart-leben/Smart-Home/smart-home.html
- BSI (DE), Smarte Überwachungskamera: So nutzen Sie die Schutzvorkehrung sicher: https://www.bsi.bund.de/DE/Themen/Verbraucherinnen-und-Verbraucher/Informationen-und-Empfehlungen/Internet-der-Dinge-Smart-leben/Smart-Home/Smarte-Ueberwachungskameras/smarte-ueberwachungskameras.html
- Apple Support, HomeKit camera security (AES-256-GCM iCloud upload): https://support.apple.com/en-au/guide/security/sec525461d19/web
- Home Assistant Contributors, Document how data is updated (quality scale Gold rule): https://developers.home-assistant.io/docs/core/integration-quality-scale/rules/docs-data-update
- Zigbee2MQTT, Improve network range and stability: https://www.zigbee2mqtt.io/how_tos/how_to_improve_network_range_and_stability.html
