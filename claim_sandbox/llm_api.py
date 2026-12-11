from __future__ import annotations

import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from typing import Any, Dict, Optional, Tuple


BASE_URL = os.environ.get("AIGC_BASE_URL", "")
API_KEY = os.environ.get("AIGC_APP_ID", "")
MODEL = os.environ.get("FILL_THOUGHT_MODEL", "")


def chat_json(system_prompt: str, user_prompt: str, temperature: float = 0.2, timeout: int = 60) -> Optional[Dict[str, Any]]:
    result = chat_json_detailed(system_prompt, user_prompt, temperature=temperature, timeout=timeout)
    data = result.get("data")
    return data if isinstance(data, dict) else None


def chat_json_detailed(system_prompt: str, user_prompt: str, temperature: float = 0.2, timeout: int = 60) -> Dict[str, Any]:
    payload = {
        "model": MODEL,
        "temperature": temperature,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }
    content, error = _request_chat(payload, timeout=timeout)
    if error:
        return {"ok": False, "data": None, "raw_text": content, "error": error}
    if not content:
        return {"ok": False, "data": None, "raw_text": content, "error": "empty_response"}
    try:
        data = json.loads(content)
    except Exception:
        return {"ok": False, "data": None, "raw_text": content, "error": "invalid_json_text"}
    if not isinstance(data, dict):
        return {"ok": False, "data": None, "raw_text": content, "error": "non_object_json"}
    return {"ok": True, "data": data, "raw_text": content, "error": ""}


def _request_chat(payload: Dict[str, Any], timeout: int) -> Tuple[Optional[str], str]:
    if not BASE_URL or not MODEL:
        return None, "model_endpoint_not_configured"
    url = BASE_URL.rstrip("/") + "/chat/completions"
    headers = {"Content-Type": "application/json"}
    if API_KEY:
        headers["Authorization"] = f"Bearer {API_KEY}"
    request = Request(url, json.dumps(payload, ensure_ascii=False).encode(), headers)
    try:
        with urlopen(request, timeout=max(1, int(timeout))) as response:
            stdout = response.read().decode()
    except HTTPError as exc:
        return None, f"http_{exc.code}"
    except TimeoutError:
        return None, "client_timeout"
    except (URLError, OSError, ValueError):
        return None, "request_failed"

    if not stdout.strip():
        return None, "empty_http_body"
    try:
        data = json.loads(stdout)
        if isinstance(data, dict) and data.get("error"):
            return None, "api_error"
        content = data["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError):
        return None, "invalid_response_shape"
    if isinstance(content, str):
        return content, ""
    if isinstance(content, dict):
        return json.dumps(content, ensure_ascii=False), ""
    return None, "invalid_response_shape"
