---
name: set-up-travel-esims-and-disable-expensive-roaming-charges
description: "use this when traveling outside your home roaming zone and installing a prepaid travel eSIM on iOS or Android while keeping your primary number reachable for SMS 2FA without accidentally triggering daily carrier roaming fees. Not for enterprise MDM fleets."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "travel, esim, smartphones, roaming, connectivity, mobile"
  example-task: "Install a Japan travel data eSIM before departure on an iPhone/Android phone while keeping your home SIM active for incoming SMS codes at $0 roaming cost."
---
# Set up travel eSIMs and disable expensive roaming charges

## When to use / not
- Use 1-2 days before flying outside your domestic or EU roaming zone to configure dual-SIM mobile data safely.
- Not for carrier-locked phones (unlock your device with your carrier first) or corporate managed devices with eSIM restrictions.

## Steps
1. **Verify your phone is eSIM-capable AND carrier-unlocked** before buying: check *Settings -> About -> Carrier Lock* ('No SIM restrictions' on iOS) or confirm unlock status with your carrier.
2. **Check the provider's activation policy first:** some eSIMs start their validity period immediately on installation, while others start only upon connecting to a destination network—delay installation until shortly before travel if installation triggers validity, label it clearly (`Travel Data`), and keep it off until landing.
3. **Configure Dual-SIM routing strictly before boarding:** set **Mobile/Cellular Data** to `Travel Data`, turn **OFF** *Allow Cellular Data Switching* / *Auto Data Switching*, and turn **Data Roaming OFF** on your Primary Home SIM.
4. After landing, enable **Data Roaming ON only on the Travel eSIM if that eSIM requires roaming** (local-network eSIMs may not need roaming enabled), keeping Data Roaming strictly OFF on your Primary SIM; verify the APN if data does not connect within 2 minutes.
5. **Understand residual voice, SMS, and data-switching charges on your Primary SIM:** even with Primary Data Roaming OFF, answering calls, sending outbound SMS, conditional call forwarding/voicemail, or accidentally leaving *Allow Cellular Data Switching* ON can trigger steep per-minute or daily carrier roaming passes—turn the Primary SIM line OFF entirely unless you specifically need free inbound 2FA SMS.

## Pitfalls
- Leaving 'Allow Cellular Data Switching' enabled — iOS/Android silently falls back to your home SIM when signal dips and triggers a $10-$15/day roaming charge.
- Deleting a travel eSIM to troubleshoot connectivity — most travel eSIM QR codes are single-install and cannot be re-downloaded once deleted.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
