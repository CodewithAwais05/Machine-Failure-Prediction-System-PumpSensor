"""
Shared HTTP helper with retries (used for the Kaggle download and for the FastAPI service).

Status-code policy:
    200                      success
    401, 403, 404, 422       the request itself is wrong: fail at once, no retry
    429                      rate limited: wait (Retry-After header, else backoff), retry
    500, 502, 503, 504       server problem: wait with backoff, retry
    connection / timeout     wait with backoff, retry
After MAX_ATTEMPTS the helper raises ApiError with the last status code.
"""

import time
from typing import Optional

import requests

CONNECT_TIMEOUT_S = 10
READ_TIMEOUT_S = 120
MAX_ATTEMPTS = 4
RETRY_STATUSES = {429, 500, 502, 503, 504}
BACKOFF_BASE_S = 2.0
MAX_BACKOFF_S = 60.0


class ApiError(RuntimeError):
    """A request failed for good. The message says why and includes the status code if there was one."""

    def __init__(self, message: str, status: Optional[int] = None):
        super().__init__(message)
        self.status = status


def _delay(response: Optional[requests.Response], attempt: int) -> float:
    if response is not None:
        retry_after = response.headers.get("Retry-After", "")
        if retry_after.isdigit():
            return min(float(retry_after), MAX_BACKOFF_S)
    return min(BACKOFF_BASE_S ** attempt, MAX_BACKOFF_S)


def get_with_retries(
    session: requests.Session,
    url: str,
    *,
    headers: Optional[dict] = None,
    params: Optional[dict] = None,
    stream: bool = False,
    describe: str = "request",
) -> requests.Response:
    """GET url, retrying transient failures. Returns the 200 response (not yet read)."""

    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = session.get(
                url,
                headers=headers,
                params=params,
                stream=stream,
                timeout=(CONNECT_TIMEOUT_S, READ_TIMEOUT_S),
            )
        except requests.RequestException as exc:
            if attempt == MAX_ATTEMPTS:
                raise ApiError(f"{describe}: network error after {attempt} attempts: {exc}") from exc
            time.sleep(_delay(None, attempt))
            continue

        if response.status_code == 200:
            return response

        if response.status_code not in RETRY_STATUSES or attempt == MAX_ATTEMPTS:
            detail = _server_detail(response)
            response.close()
            raise ApiError(
                f"{describe} failed with HTTP {response.status_code} after {attempt} attempt(s)"
                f"{': ' + detail if detail else ''}",
                status=response.status_code,
            )

        delay = _delay(response, attempt)
        response.close()
        time.sleep(delay)

    raise ApiError(f"{describe}: gave up after {MAX_ATTEMPTS} attempts")  # pragma: no cover


def _server_detail(response: requests.Response) -> str:
    try:
        body = response.json()
        return str(body.get("detail", ""))[:200]
    except ValueError:
        return ""
