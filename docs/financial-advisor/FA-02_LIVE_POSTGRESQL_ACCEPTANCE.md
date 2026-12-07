# FA-02 live PostgreSQL acceptance

**Final verdict: PASS.** The approved substitute image completed the live suite. Recovery verified cleanup without rerunning tests. The earlier blocked attempts below are historical.

## Recovered live execution

- The previous process had completed pytest and removed its disposable container. It exited 1 at the immediate port-release check, while pytest itself exited 0. The retained JUnit report confirms **16 passed, 0 failed, 0 skipped, 0 not run** across the approved selection. This includes eight live FA-02 cases, four synthetic adjustment cases, and four live legacy regressions. No tests were rerun during recovery.
- The local `desktop-linux` engine ran the approved `linux/amd64` image by immutable ID with `--pull=never`. Image ID was `sha256:7b822b0aac60967beb1ea5e576b8602c94c300a157d187f385ae3e0da199b90a`, with digest `pgvector/pgvector@sha256:7b822b0aac60967beb1ea5e576b8602c94c300a157d187f385ae3e0da199b90a`. The prepared Python 3.11.9 environment retained all 89 lock pins.
- The database reported PostgreSQL **16.15 (Debian 16.15-1.pgdg12+2)** and actual Alembic revision **`0012_transaction_references`** in `bankwise_test.public`. Live assertions covered exact EGP reconciliation, preview independence, Cairo boundaries, owner isolation, internal transfers, empty versus zero, and the absence of inferred adjustments. Verified refund/reversal classification was exercised with synthetic trusted evidence. Transfer, OTP replay, rollback, and pool recovery regressions passed.

| PostgreSQL fingerprint | Before and after, identical |
|---|---|
| Ledger | `1bef5ccc56d645dd868831cd1f0b76ba029d0c7c6b89c69b9adceb79c8cd0c6d` |
| Checkpoints and assistant state | `2e95e3d3c5af6858db5633cd8c4964ca3ad80b0debee2c3a91c273926b1bbd9a` |

The run used tmpfs and port `127.0.0.1:64732`. The recorded container `bankwise-tests-f77c80d34ca1`, ID `3480500c1781f93446f7797f211e9a4ea2e0220ad375385a2634a368d81b880e`, was removed by exact ID. Recovery independently confirmed the ID absent, the port released through an exclusive local bind, and the exact same **32 container IDs and 19 volume names** as the pre-run inventory. The bind was closed immediately. No new container, database, image or volume was created during recovery.

Private evidence remains in `BankWise-FA02-live-8ztrr6wz` in the Windows temporary directory. It includes `postgres.xml`, full before/after inventories in `acceptance-inventory.json`, and `recovered-cleanup.json`. No acceptance blockers remain.

## Python environment

Created an isolated Windows Python **3.11.9** environment with `include-system-site-packages = false` in the private run directory `BankWise-FA02-live-8ztrr6wz` under the Windows temporary directory. Installed the unchanged [team API lock](../../distribution/team/requirements-api.lock) only into that environment. Its SHA-256 was `58ddc59c1831945e2546441932ae93aea746ba5a9a5760fccb850c1bad6f1bba`. The first attempt could not reach PyPI from the sandbox. The approved network retry completed successfully.

- All **89** locked package versions matched installed metadata. `pip check` reported “No broken requirements found.”
- The FastAPI app factory and required modules imported. `ZoneInfo('Africa/Cairo')` loaded successfully. The resolved Alembic head from the repository scripts is `0012_transaction_references`.
- Verified versions include FastAPI 0.162.0, SQLAlchemy 2.0.55, psycopg 3.3.6, Alembic 1.20.1, pytest 9.2.0, LangGraph 1.2.22, and ReportLab 5.1.0. The installer logged a byte-compilation diagnostic for PyTorch's Python-3.12-specific internal test helper, then exited successfully. That helper was outside the acceptance imports.

## Docker and PostgreSQL preflight

The runner resolved the active context to the local Docker Desktop Linux named pipe and attempted `docker info --format '{{.OSType}}'` in that context to verify the engine before any resource operation. Docker returned exit code 1 and reported that opening `//./pipe/dockerDesktopLinuxEngine` failed because the pipe could not be found. The runner stopped at that boundary. It neither started Docker Desktop nor tried another engine.

| Required evidence | Actual result |
|---|---|
| Local `postgres:16-alpine` image | **Unverified.** Preflight stopped before image inspection. No image pull occurred. |
| Docker inventory before and after | **Unavailable.** The local engine could not be reached, so container and volume inventories were not captured. |
| Run-specific container ID and port | **None.** No container was created or port assigned. |
| Live PostgreSQL version and actual installed migration head | **Unverified.** No PostgreSQL connection or migration occurred. `0012_transaction_references` is the expected head from source inspection only. |
| Synthetic records and read-only check | No record was created or changed. The runner never initialized the disposable database. |
| Ledger and checkpoint fingerprints | **Not measured in PostgreSQL.** Matching in-memory fingerprints from the earlier phase remain separate evidence. [Backend integration evidence](FA-02_BACKEND_INTEGRATION_REPORT.md) |
| Cleanup | No test connections, containers, ports, volumes or pytest temporary directory were created. There was no disposable database resource to remove. Pre-existing resource IDs could not be independently inventoried. |

## Acceptance results and blocker

**0 tests executed, 0 passed, 0 failed, and 0 skipped.** Pytest never started. All eight FA-02 PostgreSQL cases and the four selected legacy regressions remain pending. No JUnit file was produced.

Private evidence retained in `BankWise-FA02-live-8ztrr6wz` includes `pip-install.log`, `acceptance-inventory.json`, and the dedicated environment. The inventory file records the verified pins, expected migration head, preflight failure, and absence of provisioning. No connection override value or credentials were recorded in this report.

## Resumed read-only preflight

The prepared Python 3.11.9 environment was reused without installation. All 89 pins matched again and `pip check` passed. The active context was `desktop-linux` on `npipe:////./pipe/dockerDesktopLinuxEngine`, and the server returned OS type `linux`.

Read-only image inspection exited 1 with `No such image: postgres:16-alpine`. Preflight stopped before resource inventory and provisioning. No test process, image pull, container, port, volume, or database operation followed. The initial failure evidence was retained as `blocked-inventory.json`; `acceptance-inventory.json` contains the resumed preflight. The exact image must already be present on the approved local engine before the inventory and acceptance gates can proceed.

## Repository preservation

The audit began on `main` at `7352312e8a7785e72340685aa933c1fed063bb03`. Baseline staged diff SHA-256 was `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` and unstaged tracked diff SHA-256 was `7914bc52b2b7d5e690538c5e5c0575fbadbecb032ef938d3316969b0980f4880`. All 420 pre-existing paths contributed to content fingerprint `585caaf47413fbad007152cb714797c195c4c9d61c6b4ce50d08a19a74f8a16f`. Those values matched after preflight. No application, test, dependency, or migration files were changed.
