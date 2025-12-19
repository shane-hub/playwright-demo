from pathlib import Path
import json
from urllib.parse import urlparse, parse_qs
from typing import Any, Dict, List, Optional, Set
import os

import pytest
from playwright.sync_api import Page, Request, Response, Browser

def _load_config_env() -> None:
    try:
        p = Path("config") / "config.json"
        if not p.exists():
            return
        data = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            for k, v in data.items():
                if isinstance(k, str) and isinstance(v, str) and not os.environ.get(k):
                    os.environ[k] = v
    except Exception:
        pass

_load_config_env()


class NetworkRecorder:
    def __init__(self, include_hosts: Optional[Set[str]] = None) -> None:
        self._records: List[Dict[str, Any]] = []
        self._pending: Dict[int, Dict[str, Any]] = {}
        self._include_hosts = {h.lower() for h in include_hosts} if include_hosts else None

    @property
    def records(self) -> List[Dict[str, Any]]:
        return self._records

    def attach(self, page: Page) -> None:
        page.on("request", self._on_request)
        page.on("response", self._on_response)

    def _on_request(self, request: Request) -> None:
        rid = id(request)
        parsed = urlparse(request.url)
        host = (parsed.hostname or "").lower()
        if self._include_hosts and not self._host_allowed(host):
            return
        params = {k: v[0] if isinstance(v, list) and v else "" for k, v in parse_qs(parsed.query).items()}
        self._pending[rid] = {
            "request": {
                "method": request.method,
                "url": request.url,
                "headers": request.headers,
                "params": params,
                "post_data": request.post_data or None,
                "resource_type": getattr(request, "resource_type", None),
            }
        }

    def _on_response(self, response: Response) -> None:
        rid = id(response.request)
        parsed = urlparse(response.url)
        host = (parsed.hostname or "").lower()
        if self._include_hosts and not self._host_allowed(host):
            return
        base: Dict[str, Any] = self._pending.pop(rid, {"request": {}})
        body_text: Optional[str] = None
        json_keys: Optional[List[str]] = None
        try:
            ct = response.headers.get("content-type", "") or response.headers.get("Content-Type", "")
            if "application/json" in ct:
                try:
                    data = response.json()
                    if isinstance(data, dict):
                        json_keys = list(data.keys())
                    body_text = json.dumps(data, ensure_ascii=False)
                except Exception:
                    body_text = response.text()
            else:
                body_text = response.text()
        except Exception:
            body_text = None
        rec = {
            "request": base.get("request", {}),
            "response": {
                "status": response.status,
                "url": response.url,
                "headers": response.headers,
                "body": body_text,
                "json_keys": json_keys,
            },
        }
        self._records.append(rec)

    def _host_allowed(self, host: str) -> bool:
        if not self._include_hosts:
            return True
        for h in self._include_hosts:
            if host == h or host.endswith("." + h) or host.endswith(h):
                return True
        return False

    def flush_to_file(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        existing: List[Dict[str, Any]] = []
        if path.exists():
            try:
                existing = json.loads(path.read_text(encoding="utf-8"))
                if not isinstance(existing, list):
                    existing = []
            except Exception:
                existing = []
        merged = existing + self._records
        path.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")


@pytest.fixture(scope="function")
def network_recorder(page: Page) -> NetworkRecorder:
    include = _hosts_from_env("INTERCEPT_INCLUDE_HOSTS")
    recorder = NetworkRecorder(include_hosts=include)
    recorder.attach(page)
    yield recorder
    out_path = Path("generated") / "network_log.json"
    recorder.flush_to_file(out_path)


def _env(name: str, default: Optional[str] = None) -> Optional[str]:
    v = os.environ.get(name)
    return v if v is not None and v != "" else default

def _hosts_from_env(name: str) -> Optional[Set[str]]:
    raw = _env(name)
    if not raw:
        return None
    items = [x.strip().lower() for x in raw.split(",")]
    return {x for x in items if x}


def _perform_env_login(page: Page) -> None:
    url = _env("AUTH_LOGIN_URL")
    if not url:
        return
    page.goto(url)
    u_sel = _env("AUTH_USERNAME_SELECTOR")
    p_sel = _env("AUTH_PASSWORD_SELECTOR")
    s_sel = _env("AUTH_SUBMIT_SELECTOR")
    username = _env("AUTH_USERNAME")
    password = _env("AUTH_PASSWORD")
    try:
        if u_sel and username:
            page.locator(u_sel).fill(username)
        if p_sel and password:
            page.locator(p_sel).fill(password)
        if s_sel:
            page.locator(s_sel).click()
        page.wait_for_load_state("networkidle")
    except Exception:
        pass


def _extract_auth_headers(records: List[Dict[str, Any]]) -> Dict[str, str]:
    keys = {"authorization", "x-token", "x-auth", "x-signature", "x-api-key"}
    found: Dict[str, str] = {}
    for rec in records:
        for hdrs in (rec.get("request", {}).get("headers", {}), rec.get("response", {}).get("headers", {})):
            for k, v in hdrs.items():
                lk = k.lower()
                if lk in keys and isinstance(v, str) and v:
                    found[k] = v
    return found


@pytest.fixture(scope="session")
def auth_setup(browser: Browser) -> Path:
    out_dir = Path("generated")
    out_dir.mkdir(parents=True, exist_ok=True)
    storage_path = out_dir / "storage_state.json"
    if storage_path.exists():
        return storage_path
    ctx = browser.new_context()
    pg = ctx.new_page()
    rec = NetworkRecorder()
    rec.attach(pg)
    _perform_env_login(pg)
    try:
        ctx.storage_state(path=str(storage_path))
    except Exception:
        pass
    meta = {
        "default_headers": _extract_auth_headers(rec.records),
    }
    (out_dir / "auth_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    ctx.close()
    return storage_path


@pytest.fixture(scope="function")
def auth_context(browser: Browser, auth_setup: Path):
    ctx = browser.new_context(storage_state=str(auth_setup))
    try:
        yield ctx
    finally:
        ctx.close()


@pytest.fixture(scope="function")
def auth_page(auth_context) -> Page:
    pg = auth_context.new_page()
    try:
        yield pg
    finally:
        pg.close()
