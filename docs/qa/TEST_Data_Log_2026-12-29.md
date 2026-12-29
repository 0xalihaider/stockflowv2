# Test data created in the development project, 29 December 2026

Project `pxaylcnpmfnvkeajyaiu` (`stockflowdev`). Created with the owner's approval. Nothing was deleted or cancelled.

| Kind | Record | How | State |
| --- | --- | --- | --- |
| User | `testmanager` (TEST-Manager, Manager) | Owner, Users page | Active |
| User | `testaccountant` (TEST-Accountant, Accountant) | Owner, Users page | Active |
| User | `testviewer` (TEST-Viewer, Viewer) | Owner, Users page | **Deactivated** |
| Party | `TEST-Supplier` (P-0001) | Owner, installed app | Active |
| Party | `TEST-direct-manager` | Manager, direct server call (permission probe) | Active |
| Account | `TEST-Cash` (type Bank) | Owner, installed app | Balance -250.50 |
| Expense | `EX-0001`, Rs 1,250.50 on credit, with one WebP receipt | Manager, offline | Active |
| Payment | `PAY-0001`, Rs 250.50 from TEST-Cash | Accountant | Active |

Also: password resets on the three test users, role changes, audit log entries, failed sign-in attempts.

On the test PC: the Windows credential store holds saved sessions and offline verifiers of the test users. Their
passwords are kept encrypted (Windows DPAPI) in the session scratchpad only, not in the repository.

Cleanup not done (needs the owner's decision): cancel `PAY-0001` then `EX-0001`; deactivate the two remaining users
and the TEST parties and account.

## Added later the same day

- EX-0002, Rs 200.00 on credit to TEST-Supplier, one WebP receipt, saved by testmanager.
- PAY-0002, Rs 100.00 from TEST-Cash to EX-0001, saved by testaccountant. TEST-Cash is now -350.50.
