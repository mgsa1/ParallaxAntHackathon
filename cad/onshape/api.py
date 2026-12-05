"""Minimal Onshape REST client (standard library only).

Keys are read from the repo's .env (ONSHAPE_API_KEY or ONSHAPE_ACCESS_KEY, and ONSHAPE_SECRET_KEY).
The keys are never printed or logged. Every call is appended to cad/onshape/api_calls.log
(method, path, status, rate-limit headers) so the work can be traced and the call budget watched.
"""
from __future__ import annotations

import base64
import datetime
import json
import pathlib
import re
import urllib.error
import urllib.parse
import urllib.request
import uuid

REPO = pathlib.Path(__file__).resolve().parents[2]
ENV_FILES = [REPO / ".env", REPO / "cad" / ".onshape.env"]
LOG = pathlib.Path(__file__).resolve().parent / "api_calls.log"
API_VERSION = "v17"  # the version named "Current" in https://cad.onshape.com/api/openapi on 2026-12-05


def _read_env() -> dict[str, str]:
    out: dict[str, str] = {}
    for path in ENV_FILES:
        if not path.exists():
            continue
        for line in path.read_text().splitlines():
            m = re.match(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$", line)
            if m:
                out.setdefault(m.group(1), m.group(2).strip().strip('"').strip("'"))
    return out


class OnshapeError(RuntimeError):
    def __init__(self, status: int, method: str, path: str, body: str):
        super().__init__(f"{method} {path} -> HTTP {status}: {body[:600]}")
        self.status, self.body = status, body


class Onshape:
    def __init__(self) -> None:
        env = _read_env()
        access = env.get("ONSHAPE_ACCESS_KEY") or env.get("ONSHAPE_API_KEY")
        secret = env.get("ONSHAPE_SECRET_KEY")
        if not access or not secret:
            raise SystemExit("Onshape keys not found: expected ONSHAPE_API_KEY (or ONSHAPE_ACCESS_KEY) and ONSHAPE_SECRET_KEY in .env")
        self.base = (env.get("ONSHAPE_BASE_URL") or "https://cad.onshape.com").rstrip("/")
        self._auth = "Basic " + base64.b64encode(f"{access}:{secret}".encode()).decode()
        self.calls = 0

    # ---- low level -------------------------------------------------------------------------
    def request(self, method: str, path: str, query: dict | None = None, body=None, *, raw: bool = False,
                headers: dict | None = None, data: bytes | None = None, accept: str = "application/json;charset=UTF-8; qs=0.09"):
        url = f"{self.base}/api/{API_VERSION}{path}"
        if query:
            url += "?" + urllib.parse.urlencode({k: v for k, v in query.items() if v is not None})
        hdrs = {"Authorization": self._auth, "Accept": accept}
        if body is not None:
            data = json.dumps(body).encode()
            hdrs["Content-Type"] = "application/json;charset=UTF-8; qs=0.09"
        hdrs.update(headers or {})
        req = urllib.request.Request(url, data=data, method=method, headers=hdrs)
        status, payload, resp_headers = 0, b"", {}
        try:
            with _OPENER.open(req, timeout=180) as resp:
                status, payload, resp_headers = resp.status, resp.read(), dict(resp.headers)
        except urllib.error.HTTPError as err:
            status, payload, resp_headers = err.code, err.read(), dict(err.headers)
        self.calls += 1
        limit = {k: v for k, v in resp_headers.items() if "ratelimit" in k.lower().replace("-", "")}
        with LOG.open("a") as fh:
            fh.write(f"{datetime.datetime.now().isoformat(timespec='seconds')} {method} {path} -> {status} {json.dumps(limit) if limit else ''}\n")
        if status >= 400:
            raise OnshapeError(status, method, path, payload.decode("utf-8", "replace"))
        if raw:
            return payload
        return json.loads(payload) if payload else None

    def get(self, path, **query):
        return self.request("GET", path, query or None)

    def post(self, path, body=None, **query):
        return self.request("POST", path, query or None, body if body is not None else {})

    def delete(self, path, **query):
        return self.request("DELETE", path, query or None)

    def upload(self, path: str, filename: str, content: bytes, fields: dict[str, str]):
        """multipart/form-data upload (blob elements)."""
        boundary = "----hackallax" + uuid.uuid4().hex
        parts = []
        for k, v in fields.items():
            parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{filename}"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode() + content + b"\r\n")
        parts.append(f"--{boundary}--\r\n".encode())
        return self.request("POST", path, data=b"".join(parts), headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})


class _NoAuthRedirect(urllib.request.HTTPRedirectHandler):
    """Follow redirects (downloads go to a storage host) without forwarding the Authorization header."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None and urllib.parse.urlparse(newurl).netloc != urllib.parse.urlparse(req.full_url).netloc:
            new.headers.pop("Authorization", None)
            new.unredirected_hdrs.pop("Authorization", None)
        return new


def _ssl_context():
    """python.org builds of Python on macOS ship without a CA bundle; use certifi or the system bundle. Verification stays on."""
    import ssl
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        pass
    for bundle in ("/etc/ssl/cert.pem", "/private/etc/ssl/cert.pem"):
        if pathlib.Path(bundle).exists():
            return ssl.create_default_context(cafile=bundle)
    return ssl.create_default_context()


_OPENER = urllib.request.build_opener(_NoAuthRedirect, urllib.request.HTTPSHandler(context=_ssl_context()))


if __name__ == "__main__":
    # connection check: prints only non-identifying facts
    client = Onshape()
    info = client.get("/users/sessioninfo")
    print("authenticated:", bool(info and info.get("id")))
    print("fields returned:", sorted(info.keys()))
    for key in ("planGroup", "role", "isGuest", "isLight", "companyPlan", "state"):
        if key in info:
            print(f"  {key}: {info[key]}")
