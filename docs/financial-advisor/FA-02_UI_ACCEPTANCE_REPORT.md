# FA-02 Streamlit UI acceptance

**UI acceptance verdict — PASS for the requested synthetic scope.** The prepared Streamlit environment ran 53 tests successfully. A headless Chrome run verified both languages and viewport widths using the actual Streamlit application and a loopback-only synthetic API. No live BankWise backend or PostgreSQL connection was made.

## Verified UI environment

| Check | Result |
|---|---|
| Environment | `C:\Users\TECH FAZ\AppData\Local\Temp\BankWise-FA02-ui-9c86d2210b31457ebc1166fe2d2461d8\venv` |
| Python executable | `C:\Users\TECH FAZ\AppData\Local\Temp\BankWise-FA02-ui-9c86d2210b31457ebc1166fe2d2461d8\venv\Scripts\python.exe` |
| Python version | 3.11.9 |
| Installed dependencies | 41 approved pins, plus the virtual environment's bootstrap pip 24.0 and setuptools 65.5.0 |
| UI lock | All 36 installed versions matched exactly |
| Streamlit | 1.67.0, confirmed by import |
| AppTest | All five approved package versions matched and `streamlit.testing.v1.AppTest` imported successfully |
| `pip check` | Exit code 0, no broken requirements found |

The prepared API environment was inspected without modification and remains separate. The first restricted PyPI resolution attempt reported no available versions for `pytest==9.2.0`. With PyPI access, the resolver succeeded for all 41 approved pins. Installation used wheels with dependency expansion disabled after that resolution. There were no final installation warnings or dependency conflicts. Python reported the short Windows profile path resolving to the canonical path recorded above.

## Dependency and authorization

The team pins **`streamlit==1.67.0`** in [requirements-ui.lock](../../distribution/team/requirements-ui.lock). The lock lists package versions and has no index override, URL, or artifact hashes. The [team UI Dockerfile](../../distribution/team/Dockerfile.ui) installs the full UI lock with pip using its configured index, ordinarily PyPI.

The approved installation used PyPI over HTTPS. AppTest verification included `pytest==9.2.0`, `iniconfig==2.3.1`, `pluggy==1.7.0` and `Pygments==2.21.0` from the team API lock, plus `colorama==0.4.6` from the prepared Windows environment.

Installation and dependency check inside the new environment, with `$uiPython` pointing to its interpreter:

```powershell
$env:PIP_CONFIG_FILE = 'nul'
& $uiPython -I -B -m pip --isolated --disable-pip-version-check install --no-deps --progress-bar off --no-input --no-cache-dir --retries 0 --timeout 15 --only-binary=:all: --index-url https://pypi.org/simple -r distribution/team/requirements-ui.lock pytest==9.2.0 iniconfig==2.3.1 pluggy==1.7.0 Pygments==2.21.0 colorama==0.4.6
& $uiPython -I -B -m pip --disable-pip-version-check check
```

## Documented launch and isolated acceptance setup

The [Streamlit runbook](../streamlit.md) documents a native loopback launch of the existing `ui/app.py`. The following is the proposed launch from the repository root after dependency approval. First reserve an unused loopback port for a synthetic API fixture and verify UI port 8501 is free.

```powershell
$env:BANKWISE_API_URL = "http://127.0.0.1:$syntheticApiPort"
& $uiPython -m streamlit run ui/app.py --server.address=127.0.0.1 --server.port=8501 --server.headless=true --browser.gatherUsageStats=false
```

The server-side client reads `BANKWISE_API_URL` and otherwise defaults to loopback port 8000. Explicitly set it in the dedicated launch process to avoid using any existing listener. The app uses a login challenge, OTP verification, an access token containing role claims for navigation, a session expiry interval, and bearer authentication on subsequent API calls. The real movements route requires `assistant:use` and demo mode. The synthetic fixture should provide a verified customer, two owned accounts from the legacy statement response, and controlled end-to-end response scenarios. Use a loopback-only synthetic API with in-memory state for browser acceptance and the existing fake transports for AppTest. This requires no database, migrations, or shared service. Count and inspect GETs at the fixture because Streamlit makes API calls server-side.

```powershell
& $uiPython -X utf8 -B -m pytest -p no:cacheprovider -q -rs tests/ui/test_cash_movements.py tests/ui/test_streamlit.py tests/ui/test_onboarding_ui.py
```

## Tests and evidence

The AppTest command above ran with `BANKWISE_API_URL=http://127.0.0.1:0` as a guard against accidental real API access. The result was **53 passed, 0 failed, 0 skipped, 0 deselected** in 36.34 seconds. This included 31 dashboard cases and 22 existing UI cases.

| Area | Verified result |
|---|---|
| Explicit submission and account switching | No movement request before submission. One GET per valid submission, with the selected account sent when applicable. Switching accounts cleared the result without issuing a GET. Locale-only and ordinary reruns issued no GET. |
| Authentication and stale results | Expiry, logout, token replacement and local permission changes removed visible figures. A 401 returned to login. A failed refresh cleared the last result. Denied or unavailable accounts reset the selection and no automatic retry occurred. |
| Financial states | Empty periods showed no monetary totals. Zero-net and internal-only periods retained exact EGP values and counts. Unknown purpose and internal transfers appeared separately. |
| Errors | AppTest distinguished unavailable service and invalid responses, plus access denial, missing account, invalid input and rate limiting. |
| Legacy UI | The existing login/OTP, overview, navigation, transfer approval and rerun guards, onboarding, and historical workspace tests passed. |

Headless Chrome entered Cash movements through the existing sidebar from the synthetic customer overview. The fixture counted one authenticated movement GET across submission, language changes and viewport changes. At **1440 × 1050**, both languages displayed three financial cards in a row. At **390 × 844**, both languages stacked the cards and kept the main page within the viewport. The classification table scrolled within its own 358 px region. The dashboard switched between Arabic RTL and English LTR while the sidebar stayed RTL. Mobile screenshots were taken after collapsing the legacy sidebar through its existing control. With the sidebar left open during a desktop-to-mobile resize, it overlaid the page.

Synthetic screenshots and launch logs are preserved in `%TEMP%\BankWise-FA02-browser-027cf2e3199a4998963b71ff8a9ac3c7`. The screenshot filenames are `arabic-desktop.png`, `english-desktop.png`, `arabic-mobile.png` and `english-mobile.png`.

No blockers remain for this synthetic UI acceptance scope. The browser run covered headless Chrome at the two stated sizes. Other browsers and physical devices were outside the verification. Session, financial-state and error variants were covered by AppTest. No live backend verification was needed for this phase.

## Preservation

This report was the only repository edit. Existing team changes were preserved, staging remained empty, and `git diff --check` passed. The browser, Streamlit process and in-memory fixture were disposable and shut down after the run. No dependency, code, lockfile, API environment, Docker resource or database was modified.
