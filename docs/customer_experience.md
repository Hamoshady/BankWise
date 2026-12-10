# Customer experience integration

The Mazen loan advisor was integrated into the existing authenticated assistant, rather than running a second application or database. `advisor.py` supplies cash-flow calculations and the educational loan allowance policy. Existing multi-bank comparison, owner isolation, OTP confirmation and savings planning remain the execution paths.

## Customer flow

- Arabic/English selection is available before sign-in and preserved on sign-out. Financial replies have deterministic English formatting. Original documents and quoted policy sources retain their original language.
- Registration: phone OTP → front/back images → immutable extracted identity and editable KYC answers → mandatory camera capture → unique credentials → staff review. Account purpose is daily expenses, savings, salary transfer or foreign currency. The latter is a purpose only; the sandbox account remains EGP.
- Missing identity fields block progression. Wrong values require clearer images; customers cannot correct identity fields through the API. Staff must compare the original card and selfie before approval. Re-uploading a card invalidates prior details and selfie. Refusing/denying camera cancels the draft and removes evidence; starting again requires phone OTP and its normal resend cooldown.
- Selfies use camera-only browser controls, a short-lived single-use challenge, image validation and encrypted application storage. The final review deletes both card images and selfie; existing draft retention also applies. This is **not biometric matching or liveness detection**: a modified client can fabricate camera submissions, so manual review is essential. Camera access requires localhost or HTTPS and browser/device permission.
- Usernames are normalized and checked against the database on input commit (Enter or leaving the field), with the database unique constraint still authoritative under concurrent registration.
- Password recovery matches username plus registered phone, sends a separate five-minute OTP, caps attempts, invalidates previous reset/login challenges and revokes older access tokens persistently. Unknown accounts receive the same response. The local installation uses **mock SMS**; no real message is sent. A configured provider and verified phone are required for real SMS delivery.

## Financial data and realism

Each approved customer has an owner-scoped persisted budget. New conversations use it automatically; new explicit customer input overrides stored defaults. Total expenses include existing instalments; living expenses exclude them. Loan comparison and savings share this profile. There is no assumed salary from a balance or an arbitrary deposit, and missing debt commitments are not assumed to be zero.

Ledger analysis uses three completed Cairo calendar months, all matching records (not a UI page), explicit classifications and excludes internal transfers. Shared account transfers cannot be relabelled as salary or spending. Unknown records are reported, and incomplete coverage does not replace the declared budget. These classifications are self-reported, not proof of income.

Both visible loan comparison forms read the current customer's stored profile and reviewed DOB. The customer chooses product, amount, term and optionally ranking priority. Three fictional offers per product are evaluated against product limits, debt ratio, cash surplus, age 21–60, age at maturity at most 65 and available balance for upfront fees. Missing data is distinguished from rejection. A pending loan request prevents another application. Before a database-bound quote can be submitted, its profile and available fees are checked again, alongside the existing quote expiry, policy version, ownership and OTP gates. These are project rules, not a real credit approval. The standalone legacy allowance summary retains the separate educational 12%/35% policy; it is not the rate used for all comparison offers.

## OCR limits

Onboarding returns a failure after 90 seconds instead of waiting indefinitely. The EasyOCR adapter also sets an 80-second cooperative inference budget, checked before further OCR calls. A native inference call that hangs cannot be forcibly killed by this check and retains its capacity slot until it exits; service restart may be needed in that exceptional case. This does not claim improved character accuracy across arbitrary cards. Alignment/recognition regression checks remain in place; low-confidence results are shown for review and incomplete identity cannot be submitted. A larger independently annotated card set is still required to measure accuracy.

## Verification

Tests use synthetic images, fake OCR output and disposable PostgreSQL, not customer biometrics. Coverage includes immutable identity, missing-data gates, selfie replay and refusal, duplicate usernames, phone-bound single-use reset, old-token revocation, profile isolation and reuse in new conversations, Arabic input precedence, UI navigation and schema upgrades/downgrades. Real camera capture and matching must be exercised by the account holder on their own device.
