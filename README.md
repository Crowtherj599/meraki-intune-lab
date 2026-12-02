# Meraki + Intune Lab

Hands-on lab work by **Jonathan Crowther** ([Crowther Endpoint & Network](https://crowtherj599.github.io)): Cisco Meraki and Microsoft Intune setups I build and document in my own test environment.

Each lab is written up as a short case study: **the problem → the configuration → the result**.

## Labs

| Lab | What it shows | Status |
|---|---|---|
| [Meraki health report](meraki-health-report/) | Python + Meraki Dashboard API turning org data into a plain-English report and prioritized fix list | Done: tested on the Cisco DevNet sandbox |
| [Intune lab 1: compliance & BitLocker baseline](intune-labs/) | Enrolling Windows devices, compliance policy, BitLocker, Windows Update rings, troubleshooting a failed compliance check | In progress: 9/10 compliant |
| Intune lab 2: Conditional Access & Autopilot | Requiring compliant devices + MFA, zero-touch device setup | Planned |

## Ground rules for this repo

- Everything here comes from **my own lab tenant and the Cisco DevNet sandbox**, never from an employer or client environment.
- No real company names, IP addresses, hostnames, serial numbers, tenant IDs or usernames.
- No API keys or passwords, ever. Scripts read secrets from environment variables. `.gitignore` blocks common secret files.
- Screenshots are checked and cropped before they're committed.

## Contact

crowtherendpoint@gmail.com · [LinkedIn](https://www.linkedin.com/in/jonathan-crowther599)
