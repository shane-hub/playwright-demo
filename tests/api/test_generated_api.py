import pytest
import requests
from tests.api.case_factory import load_cases, ApiCase
import json
from pathlib import Path
from urllib.parse import urlparse


cases = load_cases()


@pytest.mark.api
@pytest.mark.parametrize("case", cases, ids=lambda c: f"{c.method} {c.url}")
def test_api_case(case: ApiCase):
    if not case.url.startswith("http"):
        pytest.skip("Non-http request")
    headers = dict(case.headers or {})
    auth_meta_path = Path("generated") / "auth_meta.json"
    if auth_meta_path.exists():
        try:
            meta = json.loads(auth_meta_path.read_text(encoding="utf-8"))
            for k, v in (meta.get("default_headers") or {}).items():
                headers.setdefault(k, v)
        except Exception:
            pass
    storage_path = Path("generated") / "storage_state.json"
    if storage_path.exists():
        try:
            state = json.loads(storage_path.read_text(encoding="utf-8"))
            cookies = state.get("cookies") or []
            host = urlparse(case.url).hostname or ""
            pairs = []
            for c in cookies:
                dom = str(c.get("domain", ""))
                name = str(c.get("name", ""))
                val = str(c.get("value", ""))
                if not name:
                    continue
                if dom.startswith("."):
                    if not host.endswith(dom.lstrip(".")):
                        continue
                else:
                    if host != dom:
                        continue
                pairs.append(f"{name}={val}")
            if pairs and "Cookie" not in headers and "cookie" not in headers:
                headers["Cookie"] = "; ".join(pairs)
        except Exception:
            pass
    resp = requests.request(case.method, case.url, params=case.params, headers=headers, data=case.data, timeout=30)
    assert resp.status_code == case.expected_status
    ct = resp.headers.get("Content-Type", "")
    if "application/json" in ct and case.expected_json_keys:
        body = resp.json()
        if isinstance(body, dict):
            for k in case.expected_json_keys:
                assert k in body
