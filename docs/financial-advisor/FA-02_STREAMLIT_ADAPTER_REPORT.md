# FA-02 Streamlit adapter report

## Implementation

- [`ui/client.py`](../../ui/client.py) adds `Client.cash_movements(start, end, account_id=None)` for the existing authenticated read endpoint. Use Python `date` values for the half-open Cairo period and optionally a UUID or a 12-digit account number. The adapter uses the current client's bearer and transport settings. It sends only the date and optional account query parameters.
- [`tests/unit/test_cash_movement_client.py`](../../tests/unit/test_cash_movement_client.py) adds 25 HTTPX mock-transport cases for the request, response validation, exact values, error semantics and a failed read after a prior success.

The adapter validates returned dates, account scope, Cairo timezone, EGP, taxonomy v1.0.0, counts, enum values and bucket evidence fields. Money must be an exact two-place decimal string and is returned as `Decimal`. A successful empty period retains null money and zero counts. A populated period can return an exact zero. HTTP 401 retains the existing `APIError` status and code, service/network errors use `cash_movements_unavailable`, and malformed successful responses use `invalid_cash_movements_response`. Error JSON resilience is opt-in for this read. No amounts are recalculated, and no database or session-state access occurs in the adapter.

## Verification

```powershell
python -X utf8 -B -m pytest -p no:cacheprovider -q tests/unit/test_cash_movement_client.py tests/unit/test_cash_movement.py tests/unit/test_cash_flow.py tests/unit/test_api_transport.py
```

**46 passed**, including 25 adapter cases, 19 FA-01/FA-02 focused backend cases and two existing transport tests. One existing Starlette TestClient deprecation warning was reported. No dependencies were installed and no live database was contacted.

## Remaining integration risks

- The server does not echo the account ID. The adapter can verify that `account_scope` matches the requested mode. Authenticated ownership and identification of the selected account remain server responsibilities.
- The adapter is stateless and raises on a failed read, so it cannot replay a previously loaded financial response. The future dashboard must clear or hide its prior result when a new request fails or authorization changes. No dashboard changes were made in this phase.
- The adapter accepts taxonomy v1.0.0 and the current two-place money serialization. A changed taxonomy or wire format requires a reviewed adapter update. Browser behavior remains for the dashboard phase. [Dashboard contract](FA-02_DASHBOARD_DESIGN.md)
