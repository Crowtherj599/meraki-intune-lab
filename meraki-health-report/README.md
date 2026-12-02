# Meraki Health Report

**Problem:** Multi-site businesses often don't know which Meraki devices are offline, which firmware versions are drifting, or whether a Wi-Fi network was left open, until something breaks.

**Solution:** A read-only Python script that pulls data from the Meraki Dashboard API and writes a one-page HTML report with a prioritized, plain-English fix list.

## What it checks

- Licensing status and expiration date (checked first: unlicensed Meraki gear stops working)
- Device status: online, alerting, offline, dormant
- Firmware: devices not on their configured version, and the same device family running different versions
- Wi-Fi security: open or WEP networks, and shared-password networks that are WPA2-only
- Hygiene: devices with no name, only a serial number

## Run it

```bash
pip install requests
# PowerShell:  $env:MERAKI_DASHBOARD_API_KEY = "your-key"
export MERAKI_DASHBOARD_API_KEY="your-key"
python meraki_health_report.py --out report.html

# Keep the raw data, or rebuild the report later without calling the API:
python meraki_health_report.py --save-json data.json
python meraki_health_report.py --from-json data.json --out report.html
```

The script only makes GET requests. It never changes anything in the dashboard. Use an API key from a read-only (Observer) account where possible.

## Result: Cisco DevNet Meraki sandbox (Dec 1, 2026)

Run against a DevNet sandbox org with four virtual devices (MX100 firewall, MS250-24 switch, MR20 access point, MV12W camera). Read-only Observer access. Serial numbers and org IDs are masked in the published files.

![Sample report](examples/devnet-sandbox-report.png)

**Findings, most important first:**

1. **Licensing shows "License Required."** In a real network this comes first: Meraki devices stop passing traffic without valid licenses.
2. **All 4 devices are dormant.** Expected here, because sandbox devices are virtual and never check in. In a real org, dormant devices inflate license counts and hide real outages, so bring them online or remove them.
3. **All 4 devices are not on their configured firmware.** Schedule an upgrade window from Organization > Firmware upgrades.
4. **The Wi-Fi uses a shared password with WPA2 only.** Recommend WPA2/WPA3 transition mode and a password rotation process.
5. **No device has a name.** Naming by site and role (e.g. `BR1-MX-01`) makes alerts readable at 2 AM.

**What changed after the first run:** the original checks missed three of these (dormant devices, off-version firmware and unnamed devices) and printed "Licenses expire N/A" as a fix. I added those checks, ordered the fix list by risk, and added `--save-json` / `--from-json` so a client's data can be re-reported without new API calls.

Files: [`examples/devnet-sandbox-data.json`](examples/devnet-sandbox-data.json) (raw data) · [`examples/devnet-sandbox-report.html`](examples/devnet-sandbox-report.html) (report)
