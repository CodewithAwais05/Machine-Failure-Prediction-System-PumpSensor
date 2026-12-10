import io
import zipfile

from src.config import SENSOR_COLS, STATUS_COL, TIME_COL


def good_row(**overrides):
    row = {TIME_COL: "2018-04-01 00:00", STATUS_COL: "NORMAL"}
    row.update({c: 1.0 for c in SENSOR_COLS})
    row.update(overrides)
    return row


class FakeResponse:
    """Stands in for requests.Response: status, headers, body and context manager."""

    def __init__(self, status, body=b"", headers=None, json_body=None):
        self.status_code = status
        self._body = body
        self.headers = headers or {}
        self._json = json_body

    def iter_content(self, chunk_size=1):
        yield self._body

    def json(self):
        if self._json is None:
            raise ValueError("no json")
        return self._json

    def close(self):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class FakeSession:
    """Returns scripted responses in order and records each request."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        item = self.responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def make_zip(csv_text: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("sensor.csv", csv_text)
    return buf.getvalue()
