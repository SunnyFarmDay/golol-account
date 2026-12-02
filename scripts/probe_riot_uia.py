"""Probe Riot Client login fields from a worker thread (COM-safe)."""

from __future__ import annotations

import threading
import traceback

import uiautomation as auto

from riot_login.riot import _find_login_fields, _find_riot_window


def main() -> None:
    errors: list[str] = []
    info: list[str] = []

    def worker() -> None:
        try:
            with auto.UIAutomationInitializerInThread():
                root = auto.GetRootControl()
                info.append(f"root={root.ControlTypeName}")
                window = _find_riot_window()
                if window is None:
                    info.append("riot_window=missing")
                    return
                info.append(f"riot_window={window.Name!r} pid={window.ProcessId}")
                try:
                    user, password = _find_login_fields(
                        window,
                        timeout_seconds=8.0,
                        status=info.append,
                    )
                    info.append(f"username_automation_id={user.AutomationId!r}")
                    info.append(f"password_is_password={password.IsPassword}")
                except Exception as exc:  # noqa: BLE001
                    info.append(f"fields_error={exc}")
        except Exception:  # noqa: BLE001
            errors.append(traceback.format_exc())

    thread = threading.Thread(target=worker)
    thread.start()
    thread.join(timeout=20)

    print("INFO:")
    for line in info:
        print(f"  {line}")
    print("ERRORS:")
    for err in errors:
        print(err)
    if thread.is_alive():
        raise SystemExit("worker hung")
    if errors:
        raise SystemExit(1)
    print("PASS")


if __name__ == "__main__":
    main()
