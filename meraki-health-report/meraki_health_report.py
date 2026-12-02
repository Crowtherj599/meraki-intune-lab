#!/usr/bin/env python3
"""
Meraki Health Report
--------------------
Pulls read-only data from the Cisco Meraki Dashboard API and writes a
plain-English HTML report: device status, firmware, licensing and Wi-Fi
(SSID) security, plus a prioritized fix list.

Usage:
    # 1. Put your API key in an environment variable (never in this file):
    #    Windows PowerShell:  $env:MERAKI_DASHBOARD_API_KEY = "your-key"
    #    macOS/Linux:         export MERAKI_DASHBOARD_API_KEY="your-key"
    # 2. Run:
    python meraki_health_report.py                # first org the key can see
    python meraki_health_report.py --org 549236   # a specific org ID
    python meraki_health_report.py --out report.html
    python meraki_health_report.py --save-json data.json   # keep the raw data
    python meraki_health_report.py --from-json data.json   # rebuild offline, no API calls

Only GET requests are made. Nothing in the dashboard is changed.
Requires: Python 3.9+, `pip install requests`
"""

import argparse
import datetime as dt
import html
import json
import os
import sys
import time

import requests

BASE_URL = "https://api.meraki.com/api/v1"
TIMEOUT = 30


class MerakiClient:
    def __init__(self, api_key: str):
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {api_key}",
            "Accept": "application/json",
        })

    def get(self, path: str, params: dict | None = None):
        """GET with simple retry on 429 rate limits (Meraki allows ~10 calls/sec per org)."""
        url = f"{BASE_URL}{path}"
        for attempt in range(5):
            resp = self.session.get(url, params=params, timeout=TIMEOUT)
            if resp.status_code == 429:
                time.sleep(int(resp.headers.get("Retry-After", 2)))
                continue
            if resp.status_code in (403, 404):
                return None  # endpoint not available for this org/license; skip it
            resp.raise_for_status()
            return resp.json()
        raise RuntimeError(f"Rate limited too many times on {path}")


def collect(client: MerakiClient, org_id: str | None) -> dict:
    orgs = client.get("/organizations") or []
    if not orgs:
        sys.exit("No organizations visible to this API key.")
    org = next((o for o in orgs if str(o["id"]) == str(org_id)), None) if org_id else orgs[0]
    if org is None:
        sys.exit(f"Org {org_id} not found. Visible orgs: " + ", ".join(f"{o['name']} ({o['id']})" for o in orgs))

    oid = org["id"]
    networks = client.get(f"/organizations/{oid}/networks", {"perPage": 1000}) or []
    devices = client.get(f"/organizations/{oid}/devices", {"perPage": 1000}) or []
    statuses = client.get(f"/organizations/{oid}/devices/statuses", {"perPage": 1000}) or []
    licensing = client.get(f"/organizations/{oid}/licenses/overview")

    ssids = []
    for net in networks:
        if "wireless" in net.get("productTypes", []):
            for s in client.get(f"/networks/{net['id']}/wireless/ssids") or []:
                if s.get("enabled"):
                    ssids.append({**s, "networkName": net["name"]})

    return {"org": org, "networks": networks, "devices": devices,
            "statuses": statuses, "licensing": licensing, "ssids": ssids}


def analyze(data: dict) -> dict:
    status_by_serial = {s["serial"]: s for s in data["statuses"]}
    net_names = {n["id"]: n["name"] for n in data["networks"]}

    rows, counts = [], {"online": 0, "alerting": 0, "offline": 0, "dormant": 0, "unknown": 0}
    for d in data["devices"]:
        st = status_by_serial.get(d["serial"], {}).get("status", "unknown")
        counts[st if st in counts else "unknown"] += 1
        rows.append({
            "name": d.get("name") or d["serial"],
            "model": d.get("model", ""),
            "network": net_names.get(d.get("networkId"), "Unassigned"),
            "status": st,
            "firmware": d.get("firmware", "unknown"),
        })

    # Firmware drift: same model family running different versions
    by_family: dict[str, set] = {}
    for r in rows:
        family = r["model"][:2] if r["model"] else "??"
        by_family.setdefault(family, set()).add(r["firmware"])
    drift = {fam: sorted(v) for fam, v in by_family.items() if len(v) > 1}

    weak_ssids = []
    for s in data["ssids"]:
        auth = s.get("authMode", "")
        enc = s.get("encryptionMode", "")
        if auth == "open" or enc in ("wep",):
            weak_ssids.append({"network": s["networkName"], "name": s["name"],
                               "issue": "Open (no password)" if auth == "open" else "Uses WEP (broken encryption)"})

    fixes = []
    lic = data["licensing"] or {}
    # Ordered by risk: licensing can shut devices off, then outages, then security, then hygiene.
    if lic.get("status") and lic["status"].upper() != "OK":
        fixes.append(f"Licensing status is '{lic['status']}'. Meraki devices stop passing traffic without valid licenses: confirm licensing before anything else.")
    if lic.get("expirationDate") and lic["expirationDate"].upper() not in ("N/A", "NA", ""):
        fixes.append(f"Licenses expire {lic['expirationDate']}. Put a renewal reminder 60 days ahead.")
    if counts["offline"]:
        fixes.append(f"Investigate {counts['offline']} offline device(s): power, uplink cable, or upstream switch port.")
    if counts["alerting"]:
        fixes.append(f"Review {counts['alerting']} alerting device(s) in Dashboard > Organization > Overview.")
    if counts["dormant"]:
        fixes.append(f"{counts['dormant']} device(s) are dormant (have never checked in or have been offline a long time). "
                     "Bring them online or remove them from inventory so licenses and monitoring stay accurate.")
    for s in weak_ssids:
        fixes.append(f"Wi-Fi '{s['name']}' at {s['network']}: {s['issue']}. Move to WPA2/WPA3 or a splash-page guest network with client isolation.")
    off_version = [r for r in rows if "not running configured" in str(r["firmware"]).lower()]
    if off_version:
        fixes.append(f"{len(off_version)} device(s) are not running their configured firmware version. "
                     "Check Organization > Firmware upgrades and schedule an upgrade window.")
    for fam, versions in drift.items():
        fixes.append(f"{fam} devices run {len(versions)} different firmware versions. Schedule an upgrade window to standardize.")
    psk_wpa2 = [s for s in data["ssids"] if s.get("authMode") == "psk" and "wpa3" not in str(s.get("wpaEncryptionMode", "")).lower()]
    for s in psk_wpa2:
        fixes.append(f"Wi-Fi '{s['name']}' uses a shared password with WPA2 only. Consider WPA2/WPA3 transition mode and rotate the password when staff leave.")
    unnamed = [d for d in data["devices"] if not d.get("name")]
    if unnamed:
        fixes.append(f"{len(unnamed)} device(s) have no name, only a serial number. Name them by site and role (e.g. BR1-MX-01) so alerts are readable.")
    if not fixes:
        fixes.append("No urgent issues found. Keep firmware on a quarterly review cycle.")

    return {"rows": rows, "counts": counts, "drift": drift, "weak_ssids": weak_ssids,
            "licensing": lic, "fixes": fixes}


def render(data: dict, result: dict) -> str:
    e = html.escape
    org = data["org"]
    now = dt.datetime.now().strftime("%B %d, %Y %I:%M %p")
    c = result["counts"]
    color = {"online": "#0F766E", "alerting": "#B45309", "offline": "#B91C1C", "dormant": "#6B7280", "unknown": "#6B7280"}

    device_rows = "\n".join(
        f"<tr><td>{e(r['name'])}</td><td>{e(r['model'])}</td><td>{e(r['network'])}</td>"
        f"<td style='color:{color.get(r['status'], '#6B7280')};font-weight:600'>{e(r['status'])}</td>"
        f"<td>{e(str(r['firmware']))}</td></tr>"
        for r in sorted(result["rows"], key=lambda r: (r["status"] == "online", r["network"], r["name"]))
    ) or "<tr><td colspan='5'>No devices found.</td></tr>"
    fixes = "\n".join(f"<li>{e(f)}</li>" for f in result["fixes"])
    lic = result["licensing"]
    lic_line = e(f"Status: {lic.get('status', 'n/a')} · Expires: {lic.get('expirationDate', 'n/a')}") if lic else "Licensing data not available for this org."

    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Meraki Health Report: {e(org['name'])}</title>
<style>
body{{font-family:Inter,system-ui,sans-serif;color:#13201C;background:#F6F7F5;margin:0;line-height:1.5}}
main{{max-width:1000px;margin:0 auto;padding:40px 20px}}
h1{{margin:0 0 4px}} .muted{{color:#5B6B65}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:24px 0}}
.card{{background:#fff;border:1px solid #DDE2DE;border-radius:12px;padding:16px}}
.card b{{display:block;font-size:30px}}
table{{width:100%;border-collapse:collapse;background:#fff;border:1px solid #DDE2DE}}
th,td{{text-align:left;padding:8px 10px;border-bottom:1px solid #E6EAE7;font-size:14px}}
th{{background:#EEF2EF}} .wrap{{overflow-x:auto}}
</style></head><body><main>
<h1>Meraki Health Report</h1>
<p class="muted">{e(org['name'])} · {len(data['networks'])} network{'s' if len(data['networks']) != 1 else ''} · generated {e(now)}</p>
<div class="cards">
<div class="card"><b style="color:#0F766E">{c['online']}</b>Online</div>
<div class="card"><b style="color:#B45309">{c['alerting']}</b>Alerting</div>
<div class="card"><b style="color:#B91C1C">{c['offline']}</b>Offline</div>
<div class="card"><b style="color:#6B7280">{c['dormant'] + c['unknown']}</b>Dormant / unknown</div>
</div>
<h2>Fix list (most important first)</h2><ol>{fixes}</ol>
<h2>Licensing</h2><p>{lic_line}</p>
<h2>Devices</h2><div class="wrap"><table>
<tr><th>Name</th><th>Model</th><th>Network</th><th>Status</th><th>Firmware</th></tr>
{device_rows}
</table></div>
<p class="muted" style="margin-top:24px">Read-only report built with the Cisco Meraki Dashboard API.</p>
</main></body></html>"""


def main():
    ap = argparse.ArgumentParser(description="Read-only Meraki health report")
    ap.add_argument("--org", help="Organization ID (default: first visible org)")
    ap.add_argument("--out", default="meraki_health_report.html", help="Output HTML file")
    ap.add_argument("--save-json", help="Also save the raw API data to this file (for offline re-runs)")
    ap.add_argument("--from-json", help="Build the report from a saved data file instead of calling the API")
    args = ap.parse_args()

    if args.from_json:
        with open(args.from_json, encoding="utf-8") as f:
            data = json.load(f)
    else:
        api_key = os.environ.get("MERAKI_DASHBOARD_API_KEY")
        if not api_key:
            sys.exit("Set MERAKI_DASHBOARD_API_KEY first (see the top of this file).")
        data = collect(MerakiClient(api_key), args.org)
        if args.save_json:
            with open(args.save_json, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)

    result = analyze(data)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(render(data, result))
    print(f"Report written to {args.out}: {len(result['rows'])} devices, {len(result['fixes'])} fix-list items.")


if __name__ == "__main__":
    main()
