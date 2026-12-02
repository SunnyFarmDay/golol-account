from __future__ import annotations

import json
import os
import string
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path

DEFAULT_RIOT_ARGS = [
    "--launch-product=league_of_legends",
    "--launch-patchline=live",
]

_CLIENT_RELATIVE = (
    Path("Riot Games") / "Riot Client" / "RiotClientServices.exe",
    Path("Riot Games TW") / "Riot Client" / "RiotClientServices.exe",
)

LOCKFILE_PATH = (
    Path.home()
    / "AppData"
    / "Local"
    / "Riot Games"
    / "Riot Client"
    / "Config"
    / "lockfile"
)

CONFIG_DIR = Path.home() / "AppData" / "Roaming" / "riot-login"
CONFIG_PATH = CONFIG_DIR / "config.json"

KEYRING_SERVICE = "riot-login"


def _env_roots() -> list[Path]:
    roots: list[Path] = []
    for key in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA", "PROGRAMDATA"):
        value = os.environ.get(key)
        if value:
            roots.append(Path(value))
    # Common drive roots (Riot often installs at <drive>:\Riot Games\...).
    for letter in string.ascii_uppercase:
        drive = Path(f"{letter}:\\")
        if drive.exists():
            roots.append(drive)
    # Deduplicate while preserving order.
    seen: set[str] = set()
    unique: list[Path] = []
    for root in roots:
        key = str(root).lower()
        if key in seen:
            continue
        seen.add(key)
        unique.append(root)
    return unique


def detect_riot_client_path() -> str:
    """Return the first existing RiotClientServices.exe, or '' if none found."""
    for root in _env_roots():
        for relative in _CLIENT_RELATIVE:
            candidate = root / relative
            try:
                if candidate.is_file():
                    return str(candidate)
            except OSError:
                continue
    return ""


@dataclass
class Profile:
    id: str
    name: str
    username: str

    @staticmethod
    def create(name: str, username: str) -> Profile:
        return Profile(id=str(uuid.uuid4()), name=name.strip(), username=username.strip())


@dataclass
class AppConfig:
    riot_client_path: str = ""
    riot_args: list[str] = field(default_factory=lambda: list(DEFAULT_RIOT_ARGS))
    profiles: list[Profile] = field(default_factory=list)
    theme: str = "dark"
    run_as_admin: bool = True

    def find_profile(self, profile_id: str) -> Profile | None:
        return next((p for p in self.profiles if p.id == profile_id), None)

    def upsert_profile(self, profile: Profile) -> None:
        for index, existing in enumerate(self.profiles):
            if existing.id == profile.id:
                self.profiles[index] = profile
                return
        self.profiles.append(profile)

    def remove_profile(self, profile_id: str) -> None:
        self.profiles = [p for p in self.profiles if p.id != profile_id]


def load_config() -> AppConfig:
    if not CONFIG_PATH.exists():
        return AppConfig(riot_client_path=detect_riot_client_path())

    raw = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    profiles = [
        Profile(
            id=item.get("id") or str(uuid.uuid4()),
            name=item["name"],
            username=item["username"],
        )
        for item in raw.get("profiles", [])
    ]
    theme = raw.get("theme", "dark")
    if theme not in {"dark", "light"}:
        theme = "dark"

    saved_path = (raw.get("riot_client_path") or "").strip()
    if saved_path and Path(saved_path).is_file():
        path = saved_path
    else:
        path = detect_riot_client_path()

    return AppConfig(
        riot_client_path=path,
        riot_args=list(raw.get("riot_args", DEFAULT_RIOT_ARGS)),
        profiles=profiles,
        theme=theme,
        run_as_admin=bool(raw.get("run_as_admin", True)),
    )


def save_config(config: AppConfig) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    payload = {
        "riot_client_path": config.riot_client_path,
        "riot_args": config.riot_args,
        "theme": config.theme,
        "run_as_admin": config.run_as_admin,
        "profiles": [asdict(profile) for profile in config.profiles],
    }
    CONFIG_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
