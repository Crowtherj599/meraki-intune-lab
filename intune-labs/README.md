# Intune Lab 1: Compliance & BitLocker Baseline

**Status:** In progress. 9 of 10 compliance checks passing; BitLocker diagnosed, fix pending.

**Problem:** A small business has Windows laptops with no central management: no encryption, inconsistent updates, and no way to tell if a lost device is protected.

**Goal:** Enroll Windows devices in Microsoft Intune and enforce a security baseline.

## Configuration

Built in my own Microsoft 365 Business Premium lab tenant, with a Windows 11 Enterprise VM.

1. **Enrollment:** automatic MDM enrollment turned on for all users. The VM was joined to Microsoft Entra ID and enrolled in Intune as a corporate device.
2. **Compliance policy (Windows Compliance Baseline):** requires BitLocker, Secure Boot, code integrity, TPM, firewall, antivirus, antispyware, Microsoft Defender antimalware with up-to-date security intelligence, and real-time protection.
3. **Endpoint security disk encryption policy (BitLocker Silent Encryption):** encryption required with no user prompts, standard users allowed to encrypt, OS drive recovery key backed up to Entra ID *before* encryption starts, and recovery password rotation turned on.
4. **Windows Update ring (Broad):** quality updates deferred 3 days, feature updates deferred 30 days, 3/7-day install deadlines with a 2-day grace period.

## Results so far

**First check: 8 of 10 compliant.** BitLocker and Defender security intelligence were failing.

![Compliance before](screenshots/01-compliance-before.jpg)

**After Windows Update ran: 9 of 10.** The update ring brought Defender security intelligence up to date. BitLocker was still failing, and no recovery key had reached Entra ID.

**Diagnosis:** the policy itself had applied successfully, so the problem was the device. The Intune encryption report showed *Encryption readiness: Not ready*, *TPM version: Unknown*, and the status detail **"TPM is not ready for BitLocker."** The other errors in the report (unprotected OS volume, wrong encryption method) are results of encryption never starting, not separate problems.

![Encryption report](screenshots/02-encryption-not-ready.png)

**Next step:** check the VM's virtual TPM (`Get-Tpm`), initialize it if it's present but not ready, then confirm encryption with `manage-bde -status C:`, the recovery key in Entra ID, and a Compliant device.

## What I'd do for a real client

- Check the encryption report's readiness column *before* enforcing BitLocker, so devices with TPM problems are found ahead of time, not after they fail compliance.
- Pilot group first, then roll out in waves.
- Give non-compliant devices a grace period before Conditional Access blocks them.
- Tell staff to expect restarts and encryption before enforcement starts.
- Document how the client's help desk retrieves a recovery key.
