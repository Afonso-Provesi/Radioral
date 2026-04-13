from __future__ import annotations

from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path
import platform
import sys


APP_FOLDER_NAME = "RadioralMonitor"


@dataclass(slots=True)
class AppSettings:
    watch_dir: str
    state_file: str
    log_file: str
    scan_interval: int = 30


def application_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def data_dir() -> Path:
    if platform.system() == "Windows":
        roaming_appdata = os.environ.get("APPDATA")
        if roaming_appdata:
            return Path(roaming_appdata) / APP_FOLDER_NAME
        return Path.home() / "AppData" / "Roaming" / APP_FOLDER_NAME
    return application_dir()


def default_config_path() -> Path:
    return data_dir() / "config.json"


def normalize_path(value: str) -> str:
    expanded = os.path.expandvars(value)
    expanded = os.path.expanduser(expanded)
    return str(Path(expanded))


def default_settings(watch_dir: str = "") -> AppSettings:
    base_dir = data_dir()
    return AppSettings(
        watch_dir=watch_dir,
        state_file=str((base_dir / "state.json").resolve()),
        log_file=str((base_dir / "monitor.log").resolve()),
        scan_interval=30,
    )


def load_settings(config_path: str | Path | None = None) -> tuple[AppSettings, Path]:
    path = Path(config_path).expanduser() if config_path else default_config_path()
    if not path.exists():
        return default_settings(), path

    data = json.loads(path.read_text(encoding="utf-8"))
    defaults = default_settings()
    settings = AppSettings(
        watch_dir=normalize_path(str(data.get("watch_dir", defaults.watch_dir))),
        state_file=normalize_path(str(data.get("state_file", defaults.state_file))),
        log_file=normalize_path(str(data.get("log_file", defaults.log_file))),
        scan_interval=int(data.get("scan_interval", defaults.scan_interval)),
    )
    return settings, path


def save_settings(settings: AppSettings, config_path: str | Path | None = None) -> Path:
    path = Path(config_path).expanduser() if config_path else default_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    sanitized = AppSettings(
        watch_dir=normalize_path(settings.watch_dir),
        state_file=normalize_path(settings.state_file),
        log_file=normalize_path(settings.log_file),
        scan_interval=int(settings.scan_interval),
    )
    path.write_text(json.dumps(asdict(sanitized), indent=2, ensure_ascii=False), encoding="utf-8")
    return path