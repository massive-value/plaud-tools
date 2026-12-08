# Troubleshooting

Two common issues are documented in the main [README](../README.md#troubleshooting). Everything else lives here.

---

## AI client doesn't see Plaud after wiring

MCP servers are loaded once at client startup. Closing the window isn't enough — the client must be fully quit.

- **Claude Desktop** — **File → Exit**, then reopen.
- **Claude Code** — `/exit` in the session, then run `claude` again in a new terminal.
- **Codex** — `Ctrl+C`, then run `codex` again in a new terminal.

If you've restarted and still don't see Plaud, run:

```
plaud-tools doctor
```

The output includes which clients are wired and where their config files live. Confirm:

1. The `plaud` entry is present in the config file.
2. The `command` field points at `plaud-mcp` (or an absolute path that exists).
3. `plaud-mcp --version` runs successfully from a fresh terminal.

---

## Broken or partial install

If the tray fails to start, files were quarantined by antivirus, or the install directory is inconsistent, re-run the installer with `-Repair`:

```powershell
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/massive-value/plaud-tools/main/scripts/install.ps1))) -Repair
```

`-Repair` shuts down every process running from the install directory (the tray, `plaud-mcp`, ffmpeg, the CLI), retrying if Claude Desktop restarts `plaud-mcp`, wipes the existing install directory, and reinstalls from the latest release. It does not need to read the old version, so it also works when `PlaudTools.exe` is corrupt. Your saved sign-in is preserved.

If it reports that a file is still in use, close Claude Desktop (and any other AI client that uses Plaud Tools) and run it again.

`-Force` does the same thing but also bypasses the "already up to date" guard, useful when you want a clean reinstall of the current version:

```powershell
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/massive-value/plaud-tools/main/scripts/install.ps1))) -Force
```

---

## Stuck on v0.3.3 or earlier — in-app update button does nothing

The in-app updater runs the *currently installed* `update.ps1`. On v0.3.3 and
earlier, that script fails to parse under Windows PowerShell 5.1 (a BOM/em-dash
encoding bug, fixed in v0.3.4) and the update silently does nothing. If your
tray footer shows v0.3.3 or older and clicking **Install update and restart**
never progresses:

1. Re-run the install one-liner from the [README Quickstart](../README.md#quickstart):
   ```powershell
   irm https://raw.githubusercontent.com/massive-value/plaud-tools/main/scripts/install.ps1 | iex
   ```
   This bypasses the broken in-app updater entirely and installs the latest
   release fresh. Your saved sign-in is preserved.
2. Once on v0.3.4 or later, the in-app updater works normally for all future
   updates.

---

## Install / update SHA256 verification failure

Starting with wave 0, every release publishes a `SHA256SUMS` asset. The installer and the in-app updater verify the downloaded `PlaudTools.zip` against this hash before extracting. A mismatch causes a hard failure:

**Installer error (PowerShell):**
```
SHA256 mismatch — the downloaded zip may be corrupt or tampered.
  Expected: <HEX>
  Actual:   <HEX>
Please retry; if the mismatch persists report it at https://github.com/massive-value/plaud-tools/issues
```

**In-app updater (tray):** the update is refused and the tray surfaces a **"PlaudTools — Update failed"** notification whose body carries the mismatch reason; the failure is also logged to `tray.log`.

**What to do:**

1. Try again — the mismatch is most often caused by a partial or interrupted download. Click the Install button again (tray) or re-run `install.ps1`.
2. If the mismatch persists across multiple attempts, the release asset on GitHub may be corrupt. Check the [GitHub releases page](https://github.com/massive-value/plaud-tools/releases) and compare the hash in `SHA256SUMS` against `Get-FileHash -Algorithm SHA256 <path>` on the downloaded file.
3. File a bug with `plaud-tools doctor` output and the hash values from the error message: <https://github.com/massive-value/plaud-tools/issues>

**Missing `SHA256SUMS` asset:** verification is fail-closed (#113) — if a release has no `SHA256SUMS` asset, the installer and updater abort rather than proceeding unverified ("integrity cannot be verified"). Every release from v0.3.0 onward publishes the asset, so this should only occur against a malformed/incomplete release or a tampered asset list. Releases predating wave 0 (≤ v0.2.11) have no `SHA256SUMS`; install/update always targets the latest release, which does.

---

## In-app updater host-allowlist refusal

The tray updater restricts downloads (the zip and `SHA256SUMS`) to `github.com`, `objects.githubusercontent.com` and `release-assets.githubusercontent.com`. Every redirect hop and the final download URL are checked. If any of them has a different hostname, the tray refuses the download and logs:

```
Refusing to download update from untrusted host '<host>'. Allowed hosts: ['github.com', 'objects.githubusercontent.com', 'release-assets.githubusercontent.com']
```

The update is refused; the tray surfaces a **"PlaudTools — Update failed"** notification whose body carries this refusal reason, and the message is also logged to `tray.log`.

**What to do:**

1. This is a safety guard — it fires only when the resolved download host is not GitHub. Under normal circumstances it should never trigger.
2. If you see this error consistently, it may indicate a proxy or CDN redirect in your network. Check whether your network routes GitHub traffic through a transparent proxy. If so, you can install manually:
   - Download `PlaudTools.zip` directly from the [releases page](https://github.com/massive-value/plaud-tools/releases).
   - Re-run the installer with `-Repair`: `& ([scriptblock]::Create((irm https://raw.githubusercontent.com/massive-value/plaud-tools/main/scripts/install.ps1))) -Repair`
3. File a bug with the URL from the log message if the host looks unexpected: <https://github.com/massive-value/plaud-tools/issues>

---

## In-app update failed or was interrupted

The in-app updater extracts the new version next to your install (`PlaudTools.staging`), checks it, then swaps it in by renaming the old install to `PlaudTools.old`. If anything goes wrong before the swap finishes, the old install is put back and the tray restarts on the old version. The reason is shown on the next tray launch and written to `%TEMP%\plaud_update_<pid>.log`.

- **"keeps respawning" or "a file is probably still in use"**: close Claude Desktop (and any other AI client that uses Plaud Tools) and run the update again.
- **A leftover `PlaudTools.old` or `PlaudTools.staging` folder** next to your install: safe to delete. The next update also removes it.
- **"could not be restored automatically"**: the previous version is in `PlaudTools.old`. Re-run the installer with `-Repair` (see [Broken or partial install](#broken-or-partial-install)).
- **"Could not extract update zip" when updating from v0.9.x or earlier**: those versions unzip the update over the live install, so a file that is briefly locked or missing (often antivirus) stops the update halfway and leaves a mix of old and new files. Re-run the installer with `-Repair`. Updates after that use the staged swap above.

Starting with the version after v0.12.0, the tray runs the `update.ps1` that ships inside the new release, so a fix to the updater applies on the same update it ships in. If that copy cannot start, the tray falls back to the installed copy, and the log shows a `Fallback = ...` line with the reason.

---

## PowerShell tab-completion not working

The tray adds this line to the profiles PowerShell really loads (found through the Windows Documents folder, which OneDrive may redirect):

```powershell
if (Test-Path '<install>\_internal\completions\plaud-tools.ps1') { . '<install>\_internal\completions\plaud-tools.ps1' }
```

Check with `Get-Content $PROFILE` in a new PowerShell window. If the line is missing, click **Repair setup** on the PlaudTools home window. Older versions wrote the line to `~\Documents` even when OneDrive redirected Documents, so completion never loaded there; current versions move it and remove the old line.

---

## Antivirus quarantine

PyInstaller-built executables occasionally trip antivirus heuristics. If `PlaudTools.exe`, `plaud-tools.exe`, or `plaud-mcp.exe` disappears from the install directory shortly after install:

1. Check the antivirus quarantine — look for `Trojan:Win32/Bearfoos.A!ml` or similar generic ML-based detections.
2. Restore the file and add an exclusion for `%LOCALAPPDATA%\Programs\PlaudTools\`.
3. Re-run `install.ps1 -Repair` to restore any missing files.

---

## Session expired

The Plaud access token lasts about 30 days. Starting 5 days before it expires, the tray menu and home window show **Session expires in N days — sign in again**. `plaud-tools`/the MCP server actually refuse the token roughly 24 hours before it expires (`SessionManager`'s refresh buffer), so the warning gives real lead time to react before calls start failing.

```
plaud-tools refresh
```

is the quickest fix — it reuses the email/region already on file and only prompts for your password. `plaud-tools login --email you@example.com --region us` works the same way if you need to change the stored email or region. Either way, the new token overwrites the stored one and your AI client wiring continues to work — no need to re-wire.

If you waited until *after* expiry, the AI client will report it can't reach Plaud. Sign in again via `plaud-tools refresh`, the tray menu, or `plaud-tools login`, then restart the AI client (see "AI client doesn't see Plaud after wiring" above).

---

## ffmpeg not found

```
RuntimeError: Could not locate ffmpeg.
```

Required only for uploads of non-native formats (`.m4a`, `.mp4`, `.wav`, `.aac`, `.flac`, `.wma`, `.amr`). The Windows tray bundle ships ffmpeg internally; this error only happens with pip-installed `plaud-tools` on a machine without ffmpeg installed.

Install ffmpeg and confirm it's on `PATH`:

```
ffmpeg -version
```

Or point directly at the binary:

```
FFMPEG_BIN=/usr/local/bin/ffmpeg plaud-tools upload file.wav
```

---

## "Account migrated to 4.0. Please update and reinitialize."

Plaud moved accounts to its 4.0 app on 2026-11-02 and turned off the old API for every account it moved. plaud-tools 0.12 and earlier use that old API, so browsing, reading and editing recordings all fail with this message. Search still works, which makes it look like a partial outage.

Update to plaud-tools 0.13.0 or later. Use the tray's update button, or re-run the install script if the button does nothing. You don't need to sign in again.

Recording IDs changed with 4.0. An ID you saved from an older version, such as `d48edd585ca134b19580ce827752925b`, still works, because plaud-tools converts it. New output shows the same recording as `of_d48edd585ca134b19580ce827752925b`.

---

## Wrong region

If your recordings don't appear, try the other region:

```
plaud-tools login --email you@example.com --region eu
```

The client also auto-detects region by following Plaud's `-302` redirect, so an initial mismatch corrects itself on the first API call. Manual region override is only needed if the auto-detection fails (rare).

---

## Google Sign-In users

The CLI `login` command requires a Plaud password. [Plaud does not allow accounts created with Google to add a password afterward](https://support.plaud.ai/hc/en-us/articles/63429904519065-Sign-in-methods-for-v4-0-x-or-later), so password reset is not a solution. On Windows, use `plaud-tools session web` with a separate Plaud Web browser profile (see [CLI instructions](CLI.md#session-web-windows)), or sign in to Plaud Desktop with Google and run `plaud-tools session desktop`. Web mode renews its own session; Desktop mode needs Desktop to remain signed in and renew its workspace token.

---

## PATH not picked up

The Windows tray bundle adds `PlaudTools\cli\` to your user PATH via `HKCU\Environment` on first launch. PATH changes only take effect in **new** shells — any PowerShell or cmd window opened before the install will not see `plaud-tools` on PATH.

Workaround: close and reopen your terminal. Or check PATH manually:

```powershell
[Environment]::GetEnvironmentVariable("Path", "User") -split ";" | Where-Object { $_ -like "*PlaudTools*" }
```

If the entry is missing, click **Repair setup** on the PlaudTools home window — it re-runs the first-launch environment setup.

---

## Session storage location

Sessions are stored in your OS keyring when available, with a DPAPI-encrypted shadow file as a secondary fallback, and a plain file store as the last resort.

- **Keyring** — managed by your OS (Windows Credential Manager, macOS Keychain, Linux Secret Service). Inspect via your OS's credential management tool.
- **DPAPI shadow** (Windows only) — `%LOCALAPPDATA%\PlaudTools\session.dat`, encrypted with `CryptProtectData`. Written alongside every keyring save to survive keyring cold-start races.
- **File store** — `%LOCALAPPDATA%\PlaudTools\session.json` (Windows) or per `platformdirs.user_data_dir` on macOS/Linux (mode `600`). Last-resort fallback only.

To see which source is active:

```
plaud-tools session show
```

The `source` field reports `env`, `keyring`, `dpapi`, `file`, or `missing`.

---

## Multi-account

`plaud-tools` stores one session at a time. To switch accounts:

```
plaud-tools session clear
plaud-tools login --email other@example.com --region us
```

For concurrent multi-account use, inject the access token per-invocation via environment variables:

```
PLAUD_ACCESS_TOKEN=<token-a> plaud-tools list
PLAUD_ACCESS_TOKEN=<token-b> plaud-tools list
```

This bypasses the stored session entirely.

---

## Logs

- **Tray log:** `%LOCALAPPDATA%\PlaudTools\tray.log` (rotates at 1 MB × 3 backups)
- **MCP server log:** `%LOCALAPPDATA%\PlaudTools\mcp.log` (rotates at 1 MB × 3 backups)
- **Update transcripts:** `%TEMP%\plaud_update_<pid>.log` (one per in-tray update attempt)

Open the tray log folder directly from the tray menu: **Open log folder**.

Attach relevant log excerpts to bug reports along with `plaud-tools doctor` output.

---

## Still stuck

File an issue with `plaud-tools doctor` output and the relevant log excerpts: <https://github.com/massive-value/plaud-tools/issues>
