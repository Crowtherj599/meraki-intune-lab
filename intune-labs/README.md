# Intune Labs

Built in my own Microsoft 365 Business Premium lab tenant, with a Windows 11 Enterprise VM and a separate test user.

- [Lab 1: Compliance & BitLocker baseline](#lab-1-compliance--bitlocker-baseline)
- [Lab 2: Conditional Access rollout](#lab-2-conditional-access-rollout)

---

## Lab 1: Compliance & BitLocker baseline

**Status:** BitLocker fixed and recovery key escrowed. Firewall and antivirus status reporting being re-checked after a reboot.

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

Firewall and antivirus briefly reported `2016345612 (SyncML 500)` right after the restart, a reporting error rather than a failed check. They were compliant before the reboot and are being re-checked.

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
