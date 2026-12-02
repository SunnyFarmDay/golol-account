# golol (Riot Login)

[![License: Non-Commercial](https://img.shields.io/badge/License-Non--Commercial-orange.svg)](LICENSE)
[![Release](https://img.shields.io/github/v/release/SunnyFarmDay/golol)](https://github.com/SunnyFarmDay/golol/releases)

Multi-profile Riot Client auto-login for League of Legends on **Windows 10/11 (x64)**.

Pick a profile → force-close Riot/League → launch the client → autofill login → click **Play**.

Passwords are stored in **Windows Credential Manager**. Profile settings live in `%APPDATA%\riot-login\config.json`.

**License:** free for personal use. Commercial use, ads, and monetization are reserved for SunnyFarmDay — see [LICENSE](LICENSE).

## Download (end users)

1. Grab the latest `golol` zip from [GitHub Releases](../../releases).
2. Extract the folder somewhere (keep `golol.exe` next to its `_internal` folder).
3. Run **`golol.exe`**.
4. If **Run as administrator** is checked (default), approve the UAC prompt so Riot/League can be closed cleanly. Uncheck it to skip admin on the next launch; checking it again relaunches elevated immediately.
5. Confirm the Riot Client path (auto-detected when possible), or click **Browse** and select `RiotClientServices.exe`.
6. Click **Add**, save a profile, then click a profile card to sign in. Use **Cancel** on the status line to stop a login mid-flow.

Captcha / email / 2FA challenges still need to be completed in the Riot Client if they appear.

### Build it yourself

```powershell
uv sync --group build
.\scripts\build_windows.ps1
```

Output: `dist\golol\golol.exe` (zip that folder for distribution).

### GitHub Release workflow

Push a version tag to build and attach `golol-windows-x64.zip` to a GitHub Release:

```powershell
git add .
git commit -m "Prepare release"
git tag v0.1.1
git push origin main
git push origin v0.1.1
```

CI (`.github/workflows/release.yml`) runs on `windows-latest`, builds with PyInstaller, and publishes the zip on tags matching `v*`. You can also run **Actions → Release → Run workflow** manually.

## Developer run

```powershell
uv sync
uv run riot-login
```

## Disclaimer

- **Not affiliated with Riot Games.**
- Automating the Riot Client may violate Riot’s Terms of Service. Use at your **own risk**; accounts can be restricted.
- This is local UI automation only. It does not bypass captcha, 2FA, or account security.
- Unsigned builds may trigger Windows SmartScreen until reputation is established or the binary is code-signed.
- Login UI labels can change with Riot Client updates; English/common layouts are the tested target.

## Notes

- Default launch args: `--launch-product=league_of_legends --launch-patchline=live`
- Launch diagnostics: `%APPDATA%\riot-login\launch.log`

## License

[golol Non-Commercial License](LICENSE) © 2026 SunnyFarmDay.

- Personal / non-commercial use: allowed  
- Selling, ads, or other monetization by others: **not allowed**  
- Commercial rights (including future ads) are reserved for SunnyFarmDay
