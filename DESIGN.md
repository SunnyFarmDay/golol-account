---
version: alpha
name: Vercel Analysis
description: Geist system — near-black ink on near-white canvas, hairline borders, square 6px app controls, pill marketing CTAs only when needed.

colors:
  primary: "#171717"
  on-primary: "#ffffff"
  ink: "#171717"
  body: "#4d4d4d"
  mute: "#8f8f8f"
  faint: "#a1a1a1"
  hairline: "#ebebeb"
  hairline-soft: "#f2f2f2"
  canvas: "#fafafa"
  canvas-elevated: "#ffffff"
  link: "#0070f3"
  error: "#ee0000"
  error-deep: "#c50000"

typography:
  heading-md:
    fontFamily: Segoe UI, Arial, sans-serif
    fontSize: 20px
    fontWeight: 600
  label-sm:
    fontFamily: Segoe UI, Arial, sans-serif
    fontSize: 14px
    fontWeight: 500
  body-md:
    fontFamily: Segoe UI, Arial, sans-serif
    fontSize: 14px
    fontWeight: 400
  body-sm:
    fontFamily: Segoe UI, Arial, sans-serif
    fontSize: 12px
    fontWeight: 400
  button-md:
    fontFamily: Segoe UI, Arial, sans-serif
    fontSize: 14px
    fontWeight: 500
  mono-eyebrow:
    fontFamily: Consolas, ui-monospace, monospace
    fontSize: 12px
    fontWeight: 500

rounded:
  sm: 6px
  md: 12px
  pill: 100px

spacing:
  xs: 8px
  sm: 12px
  md: 16px
  lg: 24px
  xl: 32px
---

# Riot Login UI rules

- Light canvas `#fafafa`, white elevated cards, 1px `#ebebeb` hairlines.
- Ink `#171717` for headings and primary actions; body `#4d4d4d`; mute `#8f8f8f` for metadata.
- App buttons use 6px radius (not marketing pills).
- One job: pick a profile and login. No side panels, no dense toolbars.
- Status is a single line, not a console dump.
