# Challenge Manifest Consistency Audit

## Why Reserved Evaluation Changed from 10 to 8
- `challenge_allocation_proposal.json` originally listed **10** evaluation challenges by combining 3 legacy keys from the initial `challenge_manifest.json` (`loginAdminChallenge`, `sqlInjectionChallenge`, `xssTier0Challenge`) with 7 newly sampled keys.
- In OWASP Juice Shop `20.4.0-SNAPSHOT` (`GET /api/Challenges`, 118 challenges), `sqlInjectionChallenge` and `xssTier0Challenge` do not exist as challenge keys.
- When `challenge_manifest.json` v2.0 filtered against the actual 118 API keys, those 2 non-existent keys were excluded, resulting in **8** valid reserved evaluation challenges (`20` training + `8` validation + `8` evaluation + `82` unallocated = **118** total, **0** overlap).
