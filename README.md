# Meraki + Intune Lab

Hands-on lab work by **Jonathan Crowther** ([Crowther Endpoint & Network](https://crowtherj599.github.io)): Cisco Meraki and Microsoft Intune setups I build and document in my own test environment.

Each lab is written up as a short case study: **the problem → the configuration → the result**.

## Labs

| Lab | What it shows | Status |
|---|---|---|
| [Meraki health report](meraki-health-report/) | Python + Meraki Dashboard API turning org data into a plain-English report and prioritized fix list | Done: tested on the Cisco DevNet sandbox |
| [Intune lab 1: compliance & BitLocker baseline](intune-labs/#lab-1-compliance--bitlocker-baseline) | Enrolling Windows devices, compliance policy, BitLocker, Windows Update rings, finding an encrypted-but-unprotected drive | Done: 10/10 compliant |
| [Intune lab 2: Conditional Access rollout](intune-labs/#lab-2-conditional-access-rollout) | MFA for all, legacy auth blocked, compliant device required; report-only first, then enforced | Done |
| [Intune lab 3: Autopilot + Win32 app](intune-labs/#lab-3-autopilot-zero-touch-setup--win32-app) | Hardware hash import, dynamic group, user-driven profile, remote wipe, silent 7-Zip install | Done |
| [Intune lab 4: locked down by default](intune-labs/#lab-4-locked-down-by-default-laps-noncompliance-actions-update-control) | Windows LAPS with one-time admin passwords, noncompliance email and grace period, feature update hold, expedited security patch | Done |

## Ground rules for this repo

- Everything here comes from **my own lab tenant and the Cisco DevNet sandbox**, never from an employer or client environment.
- No real company names, IP addresses, hostnames, serial numbers, tenant IDs or usernames.
- No API keys or passwords, ever. Scripts read secrets from environment variables. `.gitignore` blocks common secret files.
- Screenshots are checked and cropped before they're committed.

## Contact

crowtherendpoint@gmail.com · [LinkedIn](https://www.linkedin.com/in/jonathan-crowther599)
