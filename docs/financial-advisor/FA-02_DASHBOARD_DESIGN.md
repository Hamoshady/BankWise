# FA-02 cash movement dashboard design

## Placement and scope

Add a customer-only **Cash movements / حركة الأموال** page beside the existing overview. Register it using a named page key or append it without shifting positional references in `ui/app.py:PAGES` and the handler map. Preserve the existing overview, transaction table, assistant, confirmation controls and Berka workspace. The new page displays read-only EGP demo movements. External outflow and consumer spending purpose are distinct concepts.

Default to all owned accounts. Offer single-account mode only from an available owned-account list in the current session. The existing statement snapshot can supply that list when it is already present. FA-02 loading and filter changes must not call chat to populate it. With no current list, all-owned remains usable and the form explains the unavailable selection. A separate owned-account list endpoint would require a future contract if the product needs it. [Current UI](../../ui/app.py), [client](../../ui/client.py), [readiness](FA-02_INTEGRATION_READINESS.md).

## API-to-UI contract

Call `GET /api/v1/assistant/spending/movements` through the current session-local HTTP client with a bearer token, URL-encoded query parameters, and no body.

| Query input | Verified server contract | Proposed UI behavior |
|---|---|---|
| `start`, `end` | Required ISO dates, start < end, Cairo start inclusive and end exclusive. | Two date controls serialized with `isoformat()`. Suggested default is the last complete Cairo calendar month when opening the page. Label the end as exclusive and send only on submit or explicit retry. |
| `account_id` | Optional owned UUID or 12-digit public account number. Unknown or unowned selection returns 404. | Omit for all-owned. Keep the selected owned account label locally. The response reports scope without echoing the account ID. |
| Authorization and extra fields | Existing bearer guard, `assistant:use`, `rag_read` rate bucket, demo mode and verified demo customer. Extra query fields are rejected. | Reuse the OTP session. Send no owner ID, dataset, offset, locale or model-derived arguments. |

| Response group | Fields and types | UI meaning |
|---|---|---|
| Context | `start`, `end`, `timezone="Africa/Cairo"`, `currency="EGP"`, `account_scope` (`all_owned` / `single_account`), `availability` (`available` / `no_transactions`), `taxonomy_version` (currently `1.0.0`). | Match the response to the submitted dates and scope. Validate currency, timezone and a recognized taxonomy version before showing totals. |
| Base amounts | Decimal strings or null for `inflows`, `outflows`, `internal_transfers`, `net_cash_flow`. | Show external inflows, external outflows and signed net as primary cards. Put internal transfers on a separate line. Parse with finite `Decimal` at exact two-place precision; never coerce missing or malformed values to zero. |
| Base counts | Nonnegative integers `transaction_count`, `inflow_count`, `outflow_count`, `internal_transfer_count`. | Display counts with their directions. Base totals exclude internal movement from net. |
| Additional amounts | Decimal strings or null for `verified_treasury_deposits`, `unknown_movements`, `unknown_spending_purpose`. | Treasury is within inflows. The two unknown subtotals describe gross amounts across directions and can overlap. Display them underneath the totals, with a clear included-in-totals explanation. |
| `movements[]` | `movement_type`, `spending_purpose`, `rule_id`, `taxonomy_version`, `evidence_source`, `verification_status`, `original_link_status`, `explanation`, `direction`, `transaction_count`, `amount`. Count is integer, amount is a non-null decimal string, and direction is `external_inflow`, `external_outflow` or `owner_internal`. | One aggregate row per direction/rule. Show localized labels, count, amount, and evidence status, with optional rule details. No transaction drill-down. Render only localized static copy or safely escaped text. |
| `coverage` | Integer counts `eligible_count`, `classified_movement_count`, `verified_movement_count`, `unknown_movement_count`, `unknown_purpose_count`. | Show the numerator and denominator. A ratio, if displayed, is coverage rather than confidence/accuracy. Use no percentage for zero denominator. |

The demo emits `EXTERNAL_INFLOW`, `EXTERNAL_OUTFLOW`, `INTERNAL_TRANSFER`, `VERIFIED_TREASURY_DEPOSIT` and `UNKNOWN_MOVEMENT`. Refund/reversal values are reserved for verified evidence and are not emitted by the demo adapter. Current published purposes are `UNKNOWN_PURPOSE` and `NOT_APPLICABLE`. Purchase-category enum members are not evidence of coverage. Verification is `verified` or `unknown`; original linkage is `verified`, `unverified` or `not_applicable`. Evidence sources are `ledger_endpoints`, `treasury_receipt`, `insufficient_evidence`, and reserved `verified_adjustment`. [Base types](../../src/bankwise/agents/cash_flow.py), [movement types](../../src/bankwise/agents/cash_movement.py), [route](../../src/bankwise/api/routers/cash_flow.py).

## Components and states

Use a single call per form submission. Render the submitted period/scope, the three primary cards, internal transfers and treasury lines, the directional breakdown table, and coverage. A chart can follow later and use only disjoint directional buckets. A short note links the unknown values to the amounts they already contribute to. Use a stable direction and rule ordering; avoid relying on color to distinguish signs or unknowns.

Validate `net = inflows − outflows`; bucket counts and amounts reconcile to each directional count/total; directional counts sum to `transaction_count` and `coverage.eligible_count`. Current `classified_movement_count + unknown_movement_count = eligible_count` and verified count equals classified count. Recompute treasury and unknown subtotals from exact bucket amounts as a contract assertion. Reject inconsistent payloads as unavailable. With an unsupported taxonomy major or unknown enum, display a safe unavailable state instead of guessing a mapping or rendering partial financial values.

| Scenario | User-visible behavior |
|---|---|
| Before submit / loading | Prompt for a date range and show a localized spinner during explicit submit. Clear previous results for the new request. Avoid showing zeros before a valid response. |
| `no_transactions` | Say no movements matched the applied period and scope. Null monetary fields stay unavailable, counts are zero and coverage ratio is N/A. |
| `available`, exact zero | Show 0.00 EGP with actual counts. A zero net can reflect offsetting inflow and outflow, or a period containing only internal transfers. |
| Unknown movement/purpose | Display “Unknown movement” and “Unknown purpose” separately, with count and amount already included in the directional totals. “Not applicable” is separate and does not reduce verified coverage. |
| 401 | Use existing clear-session and rerun behavior. Previous financial result and account selection are cleared. |
| 403 / 404 | Show access or verification guidance, or generic account unavailable. Clear stale selection/result and allow a new all-owned query. Never reveal account ownership of the attempted selection. |
| 422 | Explain invalid date/selection locally. Validate dates before the call, and preserve the draft to correct it. Do not show a stale result as current. |
| 429 | Show a cooldown and explicit retry. The client currently discards Retry-After, so use generic copy unless a reviewed client change safely preserves it. Avoid rerun-triggered retry loops. |
| 503/5xx, network, malformed JSON, or unsupported response | Show localized error/unavailable, offer explicit retry when transient, and hide money. A request ID is optional only if safely parsed and surfaced. Avoid raw backend errors or token logging. |

Use namespaced `fa02_*` session state for locale, draft, applied filter key and validated result. Keep results bound to the logged-in session and the submitted scope. Editing a draft leaves any visible cards labeled with the last applied filters. Submitting clears them until the new result is validated. A locale-only rerender must not perform a GET. Clear state on logout, expiry, token replacement and authorization loss. Do not use global caching, disk, URL serialization of financial data, or graph state. [Client behavior](../../ui/client.py), [login/logout and clear session](../../ui/app.py), [error envelopes](../../src/bankwise/api/errors.py), [transport](../../src/bankwise/api/transport.py).

## Arabic RTL and English LTR

The application shell is Arabic RTL. The toggle affects this panel only. Scope direction and alignment to a dashboard container, and verify the actual Streamlit widget selectors and DOM under the pinned UI build. Set panel language where supported. Keep financial signs, numeric dates, EGP, account numbers, and rule IDs isolated as LTR runs within either panel direction. Keep DOM/keyboard navigation order logical and check narrow layouts, focus, accessible names and status announcements. Existing login, sidebar, legacy dashboard, chat and Berka retain their direction. [Current global styles](../../ui/style.css).

| English | Arabic |
|---|---|
| Cash movements | حركة الأموال |
| External inflows / External outflows | الوارد الخارجي / الصادر الخارجي |
| Net cash flow | صافي التدفق النقدي |
| Transfers between your accounts | التحويلات بين حساباتك |
| Verified treasury deposits | إيداعات الخزينة الموثقة |
| Unknown movement / Unknown purpose | حركة غير معروفة / غرض غير معروف |
| Not applicable | غير منطبق |
| No movements in this period | لا توجد حركات في هذه الفترة |
| Results unavailable | النتائج غير متاحة |

[Integration tests and gates](FA-02_INTEGRATION_TEST_PLAN.md)
