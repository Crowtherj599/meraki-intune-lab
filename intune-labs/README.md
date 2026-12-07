# Intune Labs

Built in my own Microsoft 365 Business Premium lab tenant, with a Windows 11 Enterprise VM and a separate test user.

- [Lab 1: Compliance & BitLocker baseline](#lab-1-compliance--bitlocker-baseline)
- [Lab 2: Conditional Access rollout](#lab-2-conditional-access-rollout)
- [Lab 3: Autopilot zero-touch setup + Win32 app](#lab-3-autopilot-zero-touch-setup--win32-app)

---

## Lab 1: Compliance & BitLocker baseline

**Status:** Complete. 10 of 10 compliance checks passing.

**Problem:** A small business has Windows laptops with no central management: no encryption, inconsistent updates, and no way to tell if a lost device is protected.

**Goal:** Enroll Windows devices in Microsoft Intune and enforce a security baseline.

### Configuration

1. **Enrollment:** automatic MDM enrollment turned on for all users. The VM was joined to Microsoft Entra ID and enrolled in Intune as a corporate device.
2. **Compliance policy (Windows Compliance Baseline):** requires BitLocker, Secure Boot, code integrity, TPM, firewall, antivirus, antispyware, Microsoft Defender antimalware with up-to-date security intelligence, and real-time protection.
3. **Endpoint security disk encryption policy (BitLocker Silent Encryption):** encryption required with no user prompts, standard users allowed to encrypt, OS drive recovery key backed up to Entra ID *before* encryption starts, and recovery password rotation turned on.
4. **Windows Update ring (Broad):** quality updates deferred 3 days, feature updates deferred 30 days, 3/7-day install deadlines with a 2-day grace period.

### First results

**First check: 8 of 10 compliant.** BitLocker and Defender security intelligence were failing.

![Compliance before](screenshots/01-compliance-before.jpg)

**After Windows Update ran: 9 of 10.** Defender caught up. BitLocker still failed and no recovery key had reached Entra ID. The Intune encryption report said **"TPM is not ready for BitLocker."**

![Encryption report](screenshots/02-encryption-not-ready.png)

### Root cause

Once the TPM was ready (`Get-Tpm`: present, ready, owned) and the Windows Recovery Environment confirmed enabled (`reagentc /info`), `manage-bde -status C:` showed the real state:

- Percentage encrypted: **100%**
- Protection status: **Protection Off**
- Key protectors: **None found**

Windows had encrypted the drive on its own, but Intune's policy never finished adding the TPM protector and backing up the key, because the TPM wasn't ready when the policy first ran. The drive was encrypted but not protected, with no recoverable key.

### Fix

1. Added the missing protectors and created a new recovery password without printing it to the screen.
2. Backed the key up to Entra ID with `BackupToAAD-BitLockerKeyProtector`.
3. Restarted Windows so the device health report refreshed, then synced with Intune.

Result: **Protection On** with one TPM and one recovery password protector. Intune shows BitLocker **Compliant**, and the recovery key is on the device record.

![Recovery keys escrowed](screenshots/04-recovery-keys-escrowed.png)

![Compliance after BitLocker fix](screenshots/05-compliance-after-bitlocker.png)

Firewall and antivirus briefly reported `2016345612 (SyncML 500)` right after the restart, a reporting error rather than a failed check. The next check-in cleared it: **10 of 10 compliant.**

![10 of 10 compliant](screenshots/09-compliance-10of10.png)

### What I'd do for a real client

- Check the encryption report's readiness column *before* enforcing BitLocker.
- Check **protection status and key escrow**, not just "encrypted." A 100% encrypted drive can still have protection off and no saved key.
- A green overall "Compliant" isn't proof. Check the per-setting report.
- Old recovery keys stay in Entra ID after rotation; only the newest works. Add a cleanup step to the runbook.
- Pilot group first, then roll out in waves, and document how the help desk retrieves a recovery key.

---

## Lab 2: Conditional Access rollout

**Status:** Complete.

**Problem:** Security defaults are all or nothing. A business can't say "company data only on company devices," and a badly built Conditional Access policy can lock everyone out.

### Policies

| Policy | Applies to | Control |
|---|---|---|
| CA001 Require MFA for all users | All users, admins included | Require MFA |
| CA002 Block legacy authentication | All users | Block |
| CA003 Require compliant device for Office 365 | Test user (pilot) | Require device marked compliant |

### Report-only first

All three ran in report-only mode first. The test user signed in from an unmanaged personal PC:

- CA001: **Success** (user completed MFA)
- CA003: **Failure** (would have blocked: device not managed)
- CA002: **Not applied** (modern sign-in, nothing to block)

![Report-only results](screenshots/06-ca-report-only-results.png)

### Enforcing

1. Removed the templates' default exclusion of the admin account, after confirming the admin already had MFA registered.
2. Turned off security defaults (Microsoft requires this before Conditional Access can enforce).
3. Switched all three policies to **On**.

![Policies on](screenshots/07-ca-policies-on.png)

### Result

The same sign-in from the unmanaged PC is blocked. No one was locked out.

![Blocked on unmanaged device](screenshots/08-ca-blocked-unmanaged.png)

### What I'd add for a client

- **Break-glass accounts:** two cloud-only emergency admins excluded from every policy, phishing-resistant sign-in, alert on any use, tested regularly.
- **Roll out by group:** IT first, then department by department, reviewing report-only results for each.
- **Restrict the Entra admin center** for non-admins.
- **Self-service password reset** with MFA, so stricter sign-in rules don't flood the help desk.

---

## Lab 3: Autopilot zero-touch setup + Win32 app

**Status:** Complete.

**Problem:** Setting up or reassigning a laptop takes a technician an hour or more, and every machine ends up slightly different.

### Autopilot

1. Collected the hardware hash in the VM with `Get-WindowsAutopilotInfo -OutputFile` and imported the CSV in Intune (Devices > Windows > Enrollment > Devices).
2. Dynamic device group **LAB - Autopilot Devices**: `(device.devicePhysicalIDs -any (_ -startsWith "[ZTDid]"))`.
3. Deployment profile (user-driven, Microsoft Entra joined): license and privacy screens hidden, **standard user**, name template `LAB-%RAND:5%`.

![Autopilot profile](screenshots/10-autopilot-profile.png)

![Device assigned](screenshots/11-autopilot-device-assigned.png)

### Win32 app (7-Zip)

- Packaged the MSI with Microsoft's Win32 Content Prep Tool: `IntuneWinAppUtil.exe -c .\source -s 7z2606-x64.msi -o .\output -q`.
- Install `msiexec /i "7z2606-x64.msi" /qn` as System; uninstall by product code; x64 only; restart behavior from return codes.
- Detection: MSI product code.
- Assigned **Required** to the Autopilot device group.
- Why Win32 and not a plain MSI line-of-business app: Microsoft advises against mixing the two during Autopilot, and Win32 adds detection, requirements and supersedence.

![Program settings](screenshots/13-win32-program.png)

![Detection rule](screenshots/14-win32-detection.png)

### Test

Remote **Wipe** from Intune. The VM reset, picked up its Autopilot profile, and the test user signed in with MFA. Result: Entra joined, enrolled with the test user as primary user, named **LAB-09347**, user is not a local admin, and 7-Zip installed silently by the Intune Management Extension.

![Setting up](screenshots/12-autopilot-setting-up.png)

![Device name](screenshots/15-autopilot-device-name.png)

![7-Zip installed](screenshots/16-win32-installed-start.png)

### Lessons

- Wait for **Profile status: Assigned** before wiping, or the device gets plain Windows setup.
- Device names are limited to 15 characters, so `%SERIAL%` didn't fit a VirtualBox serial; used `%RAND:5%`.
- Win32 apps come after the Intune Management Extension installs; a device sync speeds up the first check.
- A freshly rebuilt device shows Noncompliant until BitLocker finishes and a new health report arrives.
- Push the time zone by policy; the rebuild defaulted to Pacific.
- Intune's profile name field rejected parentheses, hyphens and `%`.

---

## Lab 4: Locked down by default (LAPS, noncompliance actions, update control)

**Status:** Complete.

**Problem:** With users as standard users, IT still needs a safe way to get admin rights on a PC. Users also need warning before Conditional Access cuts them off, and IT needs control over Windows versions and emergency patches.

### Windows LAPS

Intune account protection policy (Local admin password solution):

- Backup directory: Microsoft Entra ID only. Password age: 7 days.
- Automatic account management: a new custom admin account named `lapsadmin`, enabled, managed by Windows.
- Post-authentication action: reset the password and sign out the managed account, with a 1-hour delay.

![LAPS policy](screenshots/17-laps-policy.png)

**Test:** On LAB-09347 (standard user), read the password in Intune and used it to open an elevated PowerShell as `lapsadmin`. `manage-bde -status C:` showed Protection On with TPM and recovery password protectors.

![Elevated as lapsadmin](screenshots/19-laps-elevated-bitlocker.png)

### Noncompliance actions

On the compliance policy: email the end user immediately using a notification template, and mark the device noncompliant after a 1-day grace period.

![Noncompliance actions](screenshots/18-noncompliance-actions.png)

### Update control

- **Feature update policy:** `LAB - Feature Update - Hold on Windows 11 26H2`, required. Holds devices on 26H2 until IT approves the next version; monthly security updates still come through the update ring.
- **Expedited quality update:** `LAB - Expedite 2026.11 B Security Update`, restart enforced after 1 day. Only acts on devices below that patch level.
- Both require the tenant's Windows diagnostic data setting (Tenant administration > Connectors and tokens > Windows data). Without it, the policies save but don't apply.

![Feature update](screenshots/20-feature-update-policy.png)

![Expedite](screenshots/21-expedite-policy.png)

### Lessons and next steps

- Treat a LAPS password as single-use; the post-authentication reset enforces it.
- Restrict who can read LAPS passwords and BitLocker keys, and block users from viewing their own recovery keys in the self-service portal.
- Review the Entra audit log for password reads.
- Pilot feature updates with a small IT group before the whole fleet. Save expedite for actively exploited flaws, because it forces restarts during the workday.
