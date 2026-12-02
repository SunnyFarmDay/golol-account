"""Vercel / Geist-inspired tokens for CustomTkinter (light + dark)."""

from __future__ import annotations

from dataclasses import dataclass

import customtkinter as ctk

FONT = "Segoe UI"
MONO = "Consolas"

RADIUS_SM = 6
RADIUS_MD = 12


@dataclass(frozen=True)
class Palette:
    primary: str
    on_primary: str
    ink: str
    body: str
    mute: str
    faint: str
    hairline: str
    hairline_soft: str
    canvas: str
    elevated: str
    error: str
    hover: str
    card_hover: str
    card_border_hover: str
    link: str


LIGHT = Palette(
    primary="#171717",
    on_primary="#ffffff",
    ink="#171717",
    body="#4d4d4d",
    mute="#8f8f8f",
    faint="#a1a1a1",
    hairline="#ebebeb",
    hairline_soft="#f2f2f2",
    canvas="#fafafa",
    elevated="#ffffff",
    error="#ee0000",
    hover="#f2f2f2",
    card_hover="#f7f7f7",
    card_border_hover="#d4d4d4",
    link="#2563eb",
)

DARK = Palette(
    primary="#ededed",
    on_primary="#0a0a0a",
    ink="#ededed",
    body="#a1a1a1",
    mute="#7a7a7a",
    faint="#5c5c5c",
    hairline="#2e2e2e",
    hairline_soft="#1f1f1f",
    canvas="#0a0a0a",
    elevated="#111111",
    error="#ff5c5c",
    hover="#1a1a1a",
    card_hover="#171717",
    card_border_hover="#3d3d3d",
    link="#60a5fa",
)

_current = DARK


def set_mode(mode: str) -> Palette:
    global _current
    _current = DARK if mode == "dark" else LIGHT
    ctk.set_appearance_mode("dark" if mode == "dark" else "light")
    return _current


def current() -> Palette:
    return _current


def font(size: int, weight: str = "normal") -> ctk.CTkFont:
    return ctk.CTkFont(family=FONT, size=size, weight=weight)


def mono(size: int = 12) -> ctk.CTkFont:
    return ctk.CTkFont(family=MONO, size=size, weight="normal")


# Back-compat module-level names (resolved dynamically via __getattr__).
def __getattr__(name: str):
    mapping = {
        "PRIMARY": "primary",
        "ON_PRIMARY": "on_primary",
        "INK": "ink",
        "BODY": "body",
        "MUTE": "mute",
        "FAINT": "faint",
        "HAIRLINE": "hairline",
        "HAIRLINE_SOFT": "hairline_soft",
        "CANVAS": "canvas",
        "ELEVATED": "elevated",
        "ERROR": "error",
        "HOVER": "hover",
    }
    if name in mapping:
        return getattr(_current, mapping[name])
    raise AttributeError(name)
