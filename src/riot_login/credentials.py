from __future__ import annotations

import keyring

from riot_login.config import KEYRING_SERVICE


def get_password(profile_id: str) -> str | None:
    return keyring.get_password(KEYRING_SERVICE, profile_id)


def set_password(profile_id: str, password: str) -> None:
    keyring.set_password(KEYRING_SERVICE, profile_id, password)


def delete_password(profile_id: str) -> None:
    try:
        keyring.delete_password(KEYRING_SERVICE, profile_id)
    except keyring.errors.PasswordDeleteError:
        pass
