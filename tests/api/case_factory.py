import json
from dataclasses import dataclass
from typing import Any, Dict, List, Optional
from pathlib import Path


@dataclass
class ApiCase:
    method: str
    url: str
    params: Optional[Dict[str, Any]]
    headers: Optional[Dict[str, Any]]
    data: Optional[Any]
    expected_status: int
    expected_json_keys: List[str]


def load_cases() -> List[ApiCase]:
    path = Path("generated") / "network_log.json"
    if not path.exists():
        return []
    try:
        items = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return []
    out: List[ApiCase] = []
    if isinstance(items, list):
        for c in items:
            if not isinstance(c, dict):
                continue
            req = c.get("request") or {}
            resp = c.get("response") or {}
            url = str(req.get("url", ""))
            method = str(req.get("method", "GET")).upper()
            params = req.get("params") or None
            headers = req.get("headers") or None
            data = req.get("post_data") or None
            status = int(resp.get("status", 200))
            keys = resp.get("json_keys") or []
            out.append(ApiCase(method, url, params, headers, data, status, keys))
    return out
