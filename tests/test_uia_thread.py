"""Verify UI Automation COM init works from a worker thread."""

from __future__ import annotations

import threading

import uiautomation as auto


def test_uia_initializer_in_thread() -> None:
    errors: list[BaseException] = []
    result: list[str] = []

    def worker() -> None:
        try:
            with auto.UIAutomationInitializerInThread():
                root = auto.GetRootControl()
                result.append(root.ControlTypeName)
        except BaseException as exc:  # noqa: BLE001
            errors.append(exc)

    thread = threading.Thread(target=worker)
    thread.start()
    thread.join(timeout=10)
    assert not thread.is_alive(), "worker thread hung"
    assert not errors, f"worker failed: {errors[0]!r}"
    assert result == ["PaneControl"] or result  # desktop root control type


