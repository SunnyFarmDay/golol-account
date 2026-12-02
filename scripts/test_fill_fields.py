"""Live test: resolve login form by PID/HWND and fill username only."""

from __future__ import annotations

import threading
import traceback

import uiautomation as auto

from riot_login.riot import (
    _get_edit_value,
    _set_edit_value,
    find_login_form,
    wait_for_login_form,
)


def main() -> None:
    logs: list[str] = []
    errors: list[str] = []

    def worker() -> None:
        try:
            with auto.UIAutomationInitializerInThread():
                hwnd, _window, user, password = wait_for_login_form(
                    timeout_seconds=20,
                    status=logs.append,
                )
                logs.append(
                    f"hwnd={hwnd} user={user.AutomationId!r} pass={password.AutomationId!r}"
                )
                marker = "uia-probe-user"
                user.Click(simulateMove=False)
                _set_edit_value(user, marker)
                value = _get_edit_value(user)
                logs.append(f"username_value={value!r}")
                if value != marker:
                    raise RuntimeError(f"username fill failed: {value!r}")
                _set_edit_value(user, "")
                logs.append("cleared username probe")
                assert find_login_form() is not None
        except Exception:  # noqa: BLE001
            errors.append(traceback.format_exc())

    thread = threading.Thread(target=worker)
    thread.start()
    thread.join(timeout=45)

    print("LOGS:")
    for line in logs:
        print(f"  {line}")
    if thread.is_alive():
        raise SystemExit("worker hung")
    if errors:
        print("ERRORS:")
        for err in errors:
            print(err)
        raise SystemExit(1)
    print("PASS")


if __name__ == "__main__":
    main()
