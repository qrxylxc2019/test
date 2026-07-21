from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


_ENV_PATTERN = re.compile(r"^\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-(.*))?\}$")


@dataclass(slots=True)
class Settings:
    base_url: str
    access_password: str
    browser: str = "chromium"
    browser_channel: str | None = "msedge"
    headless: bool = True
    slow_mo_ms: int = 0
    navigation_timeout_ms: int = 30_000
    answer_timeout_ms: int = 90_000
    case_source: str = "excel"
    case_file: str = "cases/automation_cases.xlsx"
    artifacts_dir: str = "artifacts"

    def __post_init__(self) -> None:
        self.base_url = str(self.base_url).strip()
        if not self.base_url:
            raise ValueError("base_url 不能为空")
        if not self.base_url.endswith("/"):
            self.base_url += "/"
        self.access_password = str(self.access_password)
        if not self.access_password:
            raise ValueError("access_password 不能为空，请设置 CS_ACCESS_PASSWORD")
        self.browser = str(self.browser).lower()
        if self.browser not in {"chromium", "firefox", "webkit"}:
            raise ValueError(f"不支持的浏览器类型: {self.browser}")
        self.case_source = str(self.case_source).lower()
        if self.case_source not in {"excel", "yaml"}:
            raise ValueError("case_source 仅支持 excel 或 yaml")


def _expand_value(value: Any, allow_missing_env: bool = False) -> Any:
    if isinstance(value, dict):
        return {key: _expand_value(item, allow_missing_env) for key, item in value.items()}
    if isinstance(value, list):
        return [_expand_value(item, allow_missing_env) for item in value]
    if not isinstance(value, str):
        return value
    match = _ENV_PATTERN.match(value.strip())
    if not match:
        return value
    name, default = match.groups()
    resolved = os.getenv(name, default)
    if resolved is None:
        if allow_missing_env:
            return ""
        raise ValueError(f"缺少环境变量 {name}")
    return resolved


def _as_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "on", "是"}


def load_settings(path: str | Path, require_password: bool = True) -> Settings:
    config_path = Path(path)
    with config_path.open("r", encoding="utf-8") as stream:
        raw = yaml.safe_load(stream) or {}
    data = _expand_value(raw, allow_missing_env=not require_password)
    if not require_password and not data.get("access_password"):
        data["access_password"] = "<COLLECTION_ONLY>"
    if "headless" in data:
        data["headless"] = _as_bool(data["headless"])
    return Settings(**data)
