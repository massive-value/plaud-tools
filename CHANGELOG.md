# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Windows users with Google accounts can import Plaud Web user and refresh
  cookies through `plaud-tools session web`. PlaudTools stores them with DPAPI
  and renews its own workspace session without Plaud Desktop.
- Windows users signed in through Google can run `plaud-tools session desktop`
  to reuse Plaud Desktop's current workspace session. PlaudTools reads the
  token without consuming Desktop's refresh tokens and reloads it when
  Desktop updates its session.

### Fixed

- Replaced the incorrect Google sign-in password-reset guidance with Web and Desktop session paths.

## [0.14.3] - 2026-11-19

### Fixed

- The Windows zip shipped FFmpeg (GPL-3.0), Python, and the bundled Python
  packages without their license texts. It now includes `LICENSE.txt` and
  `THIRD_PARTY_NOTICES.txt`, which has each one's license text plus links to
  FFmpeg's source code. The README has a License section with the copyright
  line.

## [0.14.2] - 2026-11-18

### Fixed

- In-app updates failed with "Could not extract update zip: Cannot find an
  overload for ExtractToDirectory" when the tray had been started from a
  PowerShell 7 window, for example by running `install.ps1` in Windows
  Terminal. The updater runs in Windows PowerShell 5.1 and picked up
  PowerShell 7's `Expand-Archive`, which 5.1 can't run. The updater now
  unzips with .NET directly, and the tray no longer passes PowerShell 7's
  module path to any PowerShell script it starts.

## [0.14.1] - 2026-11-17

### Fixed

- The tray's Configure AI Agents window showed Claude Desktop as "Not
  installed" after Claude Desktop 5.x moved its settings from
  `%LOCALAPPDATA%\Packages\Claude_*\LocalCache\Roaming\Claude\` to
  `%LOCALAPPDATA%\Claude-Data\<install>\`. plaud-tools now checks the new
  folder first, then the two older locations. Existing connections kept
  working because Claude Desktop copied the Plaud entry into the new folder.

## [0.14.0] - 2026-11-03

### Changed

- **BREAKING:** `process_recording`'s `template_type` parameter is renamed
  `template_id`, next to a new `template_kind` (official, community, custom or
  team_community). The MCP schema rejects the old name, so agents and scripts
  that pass `template_type` must switch. plaud-tools still works out the kind
  for official codes and community ids; custom and team templates need it
  given.
- **BREAKING:** the CLI `transcribe` output key `template_type` is renamed
  `template_id`.
- **BREAKING:** `mutate_recording`, `process_recording` and
  `upload_recording(attach_to=...)` refuse an option that belongs to another
  action instead of ignoring it. Examples: `new_name` with `trash`, `confirm`
  with `move`, `share_days` with `share_get`, `folder_id` with `attach_to`. The
  error names the action the option belongs to.
- **BREAKING:** filtering the trash by folder (`browse_recordings` with
  `trash` and `folder`) is now an error. Trashed recordings have no folder in
  Plaud 4.0, so it always came back empty.
- The MCP server has 15 tools (new `mutate_vocabulary` and
  `search_templates`). `mutate_recording` and `process_recording` are marked
  destructive, because they can publish or revoke share links and replace a
  summary.
- Summaries and notes read as prose. Plaud's hidden citation links become
  `[2:05]` timestamps, and the image and highlight card markup is dropped.
  Pass `raw_markdown=true` (MCP) or `--raw` (CLI) for Plaud's markdown as is.
  Edits always run on the raw markdown, so every `plaud://` link and `- [ ]`
  to-do survives. Find text copied from the readable form will not match a
  citation. `export_transcript` is unchanged and does not include notes.
- A folder filter (`browse_recordings` `folder`, `list --folder-id`) now
  includes recordings in that folder's subfolders.
- `trash --list` shows 20 recordings at a time, like `list`. Add `--all` for
  the whole trash.
- Listing and browsing make one request to Plaud instead of several, and the
  CLI and MCP share one list query.

### Added

- Public share links. `mutate_recording` gains `share_create`, `share_get`,
  `share_update` and `share_revoke`, and the CLI gains
  `plaud-tools share create|get|update|revoke`. A new link lasts 7 days and
  includes only the transcript unless you ask for more. Creating, updating or
  revoking a link needs `confirm=true` (MCP) or `--yes` (CLI). Plaud keeps the
  URL after a revoke, so sharing the same recording again brings the old URL
  back, and the revoke reply says so.
- Custom vocabulary. The new `mutate_vocabulary` MCP tool and
  `plaud-tools vocab list|add|edit|delete` manage the words that steer
  transcription, each with an optional misheard form Plaud corrects to the
  word. Deleting needs `confirm=true` (MCP) or `--yes` (CLI).
- Extra notes. The "Meeting Minutes", "To-do List" and similar notes Plaud 4.0
  files next to a recording now show up. `get_recording` with
  `include=["summary"]` and the CLI `summary` and `detail` commands return
  `extra_notes: [{note_id, name, content}]`. A note that fails to download
  comes back with `content: null` and an `error`, and the other notes still
  show. `edit_summary` (MCP) and `correct-summary` / `set-summary --note-id`
  (CLI) edit a note.
- Add a note from any Plaud template without touching the summary:
  `process_recording(action="add_note")`, CLI `add-note`. `note_name`
  (`--name`) names it. If it takes longer than about 90 s, the MCP returns a
  job handle with the new `note_id`.
- Re-run a recording's main summary with a different template, AI model,
  length or custom instruction: `process_recording(action="resummarize")`,
  CLI `resummarize`. This replaces the current summary, edits included, and
  Plaud may retitle the recording, so it needs `confirm=true` (MCP) or `--yes`
  (CLI).
- Template search. The new MCP tool `search_templates` and CLI `templates`
  find templates by name, such as "client needs", and return the id and kind
  to pass back. The MCP tool also lists the AI models, as CLI `models` does.
- `process_recording` and `transcribe` take `verbosity` (low, medium, high), a
  custom `instruction` of up to 300 characters, and `template_kind`. Plaud
  refuses an instruction combined with a template, so plaud-tools rejects that
  pair before sending it.
- Trim a recording into a new copy (#258).
  `mutate_recording(action="trim", keep=["0:00-1:00", "5:00-6:30"])`, or
  `plaud-tools trim <id> 0:00-1:00 5:00-6:30`, keeps only those ranges as a new
  "<name> copy" recording with the matching transcript. The original stays. A
  slow trim returns a `still_processing` result with the copy's id instead of
  an error, so nothing gets trimmed twice. Run `process_recording` on the copy
  for a summary.
- Attach documents to a recording (#259). `upload_recording(attach_to=<id>)`,
  or `plaud-tools upload <file> --attach-to <id>`, files a PDF, Word, Excel,
  PowerPoint, text, CSV or image next to the recording, where the Plaud web app
  shows it. `get_recording(include=["attachments"])` and `show` list them. A
  recording whose file sits straight in a folder, with no container folder of
  its own, cannot take attachments, and plaud-tools says so.
- Nested folders. `mutate_folder` takes `parent_id` to create a folder inside
  another, and its new `move` action puts a folder and its contents under
  another folder (`"root"` for the top level). The CLI has
  `folder create --parent-id` and `folder move <folder-id> <parent-id>`.
- `folder nest-colon-names` turns colon-named folders such as
  `Client Meetings:Prospects` into real subfolders. It prints the plan and
  changes nothing until you re-run it with `--yes`.
- `trash --list` takes the same filters as `list`: `--since`, `--until`,
  `--query`, `--limit` and `--all`.
- Progress while waiting (#221). When the MCP client asks for it, the server
  sends progress notifications during uploads, merges, trims, transcription,
  summaries and note generation, so a long call no longer looks frozen.
  Nothing changes for clients that don't ask.

### Fixed

- Deleting a folder right after deleting a folder inside it failed with "node
  version conflict". Plaud's folder listing shows the outer folder's new
  version about a second late, so the client now uses the version from
  Plaud's reply to the earlier delete.
- The folder delete warning said recordings inside "become unfiled". They move
  up one level, as they have since 0.13.1, and the warning now says so.
- Running the test suite no longer sends sign-in toasts to a running tray app
  (#228).

## [0.13.1] - 2026-11-03

### Fixed

- Trash, restore and permanent delete failed for recordings that have extra
  notes, with "recording ... is not in the trash". Plaud 4.0 keeps notes in
  the same folder as the recording, and the lookup picked up a note instead
  of the recording. About 18% of a real library had notes.
- Deleting a folder that held subfolders moved those subfolders into the
  Recordings folder. Contents now move up one level. A subfolder's contents
  go to its parent folder. A top-level folder's subfolders go to the top
  level, and its recordings go to Recordings as before.
- Transcribing or summarizing with a named template (`--template MEETING`,
  or `template_type` in `process_recording`) failed with Plaud error -400.
  Plaud needs the template's kind next to its id, and it now gets it.

## [0.13.0] - 2026-11-02

plaud-tools works again for accounts Plaud moved to its 4.0 app. Accounts not
yet moved are no longer supported. See docs/adr/008-plaud-4-protocol.md.

### Fixed

- On 2026-11-02 Plaud turned off its old API for accounts moved to 4.0. Every
  tool except search failed with "Account migrated to 4.0. Please update and
  reinitialize." The client now uses the 4.0 API for listing, reading,
  editing, uploading, merging, trash and folders.
- Plaud's batch move, trash, restore and delete calls can report success while
  rejecting an item. plaud-tools now checks each item and raises the error
  instead of reporting success.

### Changed

- Recording ids are Plaud 4.0 file ids: `of_<hex>` for recordings made before
  the move, `f_<hex>` for newer ones. Old bare hex ids are still accepted
  everywhere. Systems that stored ids from earlier exports will see the same
  recording as `of_<hex>`.
- `browse_recordings` and CLI `list` items no longer include `has_transcript`
  or `has_summary`. The 4.0 list doesn't carry them. `get_recording` still
  returns `is_trans` and `is_summary`.
- `get_recording` no longer returns `headline` or `used_template`, and now
  returns `audio_mime_type`. Audio can be `.ogg` as well as `.mp3`; CLI
  `audio -o <dir>` names the file with the right extension.
- Folder colors are Plaud color names such as `folder-color-green` instead of
  hex. Folders now include `parent_id`.
- Uploads go straight into the chosen folder in the same request, so
  `folder_error` is gone from `upload_recording` and CLI `upload` output.
  Without a folder, Plaud puts uploads in its Import folder.
- `--timezone-offset` / `timezone_offset` take whole hours only. The default
  is this machine's timezone, read with the new `tzlocal` dependency.
- CLI `status` prints each running job's stages instead of the old status
  fields.
- Deleting a folder moves its recordings to Plaud's main Recordings list.

## [0.12.1] - 2026-10-01

In-app updates are harder to break: the tray now runs the updater that ships
with the new version, and it no longer gives up on a slow PowerShell start.

### Fixed

- The tray waited only 20 seconds for the updater's PowerShell to start, then
  killed it and reported "The updater did not start within the expected
  time." Defender for Endpoint can hold PowerShell startup for up to two
  minutes, so about 1 in 50 healthy updates on work machines failed this way.
  The wait is now 150 seconds (#239).

### Changed

- The in-app updater runs the `update.ps1` from the new release, copied out of
  the checksum-verified zip, instead of the copy bundled with the installed
  version. Fixes to the updater now apply on the same update they ship in. If
  the new copy cannot start, the installed copy runs, and the update log shows
  a `Fallback = ...` line with the reason (#239). This starts with updates
  made from 0.12.1. Updating to 0.12.1 still uses the installed updater.
- Docs: new troubleshooting entry for "Could not extract update zip" when
  updating from 0.9.x or earlier (fix: re-run the installer with `-Repair`).

## [0.12.0] - 2026-09-30

Agents and the CLI can now save a whole transcript as a file without the
model retyping it.

### Added

- Transcript export (#237). New MCP tool `export_transcript` and CLI `export` save a
  recording's whole transcript to a file and return its path, byte size,
  SHA-256 and transcript fingerprint, not the text. `json` is a versioned
  archive format for SWIRL (see docs/transcript-export.md). `txt`, `srt`,
  `docx` and `pdf` come from Plaud's own exporter, with optional speaker
  labels and timestamps. Pass a reviewed fingerprint to refuse a transcript
  edited since, and an output path to choose where the file goes. An existing
  file there is only replaced with `overwrite`. MCP tool count goes from 12
  to 13.

### Changed

- `transcript_fingerprint` (MCP `get_recording`, CLI `transcript --segments`)
  now hashes the block name along with the utterances, so a raw and a polished
  transcript never share a fingerprint. Every fingerprint value changes once.

## [0.11.0] - 2026-09-24

Agents and the CLI can now search what was said in a recording, not just its
title.

### Added

- Search inside recordings (#217). New MCP tool `search_recordings` and CLI
  `search --content` find recordings whose transcript or summary mentions a
  phrase, using Plaud's own full-text search. Each hit has a snippet, a
  `source` (`transcript` or `summary`), and `start_ms` for transcript hits.
  Plaud returns 20 matches at most, so `capped: true` tells the caller to
  narrow `since`/`until` for the rest. MCP tool count goes from 11 to 12.

## [0.10.1] - 2026-09-24

Three fixes since 0.10.0: two live-tested login/processing bugs (#225) and a
CPU-spin bug in the MCP server (#226), plus the Windows bundles moving to
Python 3.14 (#227), which also picks up the real upstream fix for the CPU
bug.

### Fixed

- `process_recording` / `plaud-tools transcribe` on an already-processed
  recording no longer fails with "Plaud API error: success". Plaud keeps the
  existing transcript and summary and ignores the new template; the result now
  says so with `already_processed: true`.
- Login follows Plaud's `-302` region redirect to the API host Plaud names and
  stores that region. Region redirects on normal API calls also use the
  returned host instead of assuming "not EU means US".
- The tray sign-in window shows the Google sign-in hint on Plaud's real
  wrong-password reply (HTTP 200, status -2), not only on an HTTP 401.
- `plaud-mcp.exe` could burn about two CPU cores for its whole life when an
  AI client started several servers at once. Python 3.12's WMI helper (used
  by `platform.system()`) can close a random handle after a timeout, and it
  sometimes hit the Windows thread pool's own handle. The MCP server now
  keeps `platform` off WMI.

### Changed

- The Windows bundles (MCP server, CLI, tray) now run on Python 3.14
  instead of 3.12, which also carries the upstream fix for the WMI bug
  above. The tray and CLI bundles get the same WMI guard.
- The bundles no longer ship setuptools, mypy or pytest, and the MCP and
  CLI bundles no longer ship Pillow. The MCP bundle drops from 64 MB to
  46 MB.

## [0.10.0] - 2026-09-24

Audit remediation across the whole stack: core and MCP (#212), CLI (#213),
tray/installer/updater (#214), and CI/dependencies/tests (#215), plus two
routine CI Action bumps (#203, #209). One breaking section for MCP response
shapes; everything else is a fix or internal cleanup.

### Breaking (MCP)

- **`get_recording`'s `note` field is now `notes`**, a list of strings.
  Several notes can apply to one recording at once; before, a later one
  silently overwrote an earlier one.
- **`list_folders` returns `{"folders": [...]}`** instead of a bare list,
  because `structuredContent` has to be an object.
- **`upload_recording` no longer returns `{status: "still_processing",
  retryable: true}`.** It waits until Plaud confirms the upload and returns
  the recording id.
- **`still_processing` results from `merge_recordings` and
  `process_recording` gain `job` (kind, id, poll_with), `retryable: false`,
  and `message`.** The old fields are kept alongside them.
- **An undeclared argument now fails as `invalid_arguments`** instead of a
  generic `validation` error.
- **`edit_summary` and `edit_transcript` are now annotated
  `destructiveHint: true`.**

### Fixed

- Upload and transcribe sent the wrong sign on the timezone offset (US
  Central went out as +6 instead of -6). Both now send the same plain UTC
  offset Plaud's own web app sends.
- A network blip during a poll (a socket timeout, a dropped connection) was
  reported as a hard failure: `still_processing` on the MCP, exit 4 on the
  CLI. It's now a retryable transient, so the poll loop skips the bad
  attempt instead of giving up.
- `RemoteDisconnected`, `ConnectionResetError`, `IncompleteRead`, and SSL
  errors from a dropped connection now come back as retryable transients
  too, instead of aborting the request outright.
- If a keyring save failed but DPAPI succeeded, the old keyring entry could
  shadow the new login on the next start. It's now deleted when that
  happens. A region redirect no longer overwrites a stored login with the
  redirect's env token.
- `upload` and `merge` print the recording id, or the ids being merged, to
  stderr before the long wait. A timeout or Ctrl+C used to leave nothing to
  go on but a guess and a re-run that would duplicate the job.
- `main()` no longer leaks a raw traceback for Ctrl+C (exits 130), a broken
  pipe like `plaud-tools list | head` (exits 0), or a filesystem error
  (prints the message, exits 1).
- The bash, PowerShell, and zsh completions were about 9 subcommands behind
  the real CLI. They're regenerated, and a new test diffs each file against
  the parser so they can't drift again silently.
- `doctor` reported a healthy pip install as stale, because it resolved
  bare commands like `plaud-mcp` against the current directory instead of
  PATH, and it choked on BOM-prefixed config files. Both are fixed.
- On OneDrive machines, the PowerShell completion line never loaded because
  the tray wrote it to the wrong Documents folder. It now finds the real
  one through the Windows known-folder API.
- Uninstall's "delete log files" option could delete the saved Plaud
  sign-in along with the logs. It now only removes `tray.log*` and
  `mcp.log*`, and never touches the session files or Plaud's own app
  folder.
- The updater could overwrite a live install with no rollback and leave
  behind files from removed dependencies. It now extracts to a staging
  folder, renames the live install to `.old`, renames staging to live, and
  puts `.old` back if anything fails before the swap finishes, with
  per-file fallback if one file can't be moved.
- `install.ps1 -Repair` crashed on the exact broken installs it exists to
  fix. An exe whose version can't be read now counts as a broken install
  and gets reinstalled instead of crashing.
- SHA256SUMS parsing and the redirect host allowlist are both hardened,
  including `release-assets.githubusercontent.com`, the host GitHub now
  serves assets from.

### Added

- `outputSchema` and `structuredContent` on `browse_recordings`,
  `get_recording`, and `list_folders`.
- `call_tool` validates arguments against each tool's schema before running
  it.
- One INFO line in `mcp.log` per negotiated protocol version.
- Python 3.14 support.
- `mcp` 2.2, the SDK version this release is built and tested against.
- Build provenance attestation for the release zip.

### Removed

- `cli/process_probe.py`, `doctor`'s `mcp_lifecycle` field, the `psutil`
  tray dependency, and the `--diagnose-enum` flag. Nothing in production
  still called any of them.

If you're on 0.9.0 or earlier, the in-app updater should still get you to
0.10.0. It extracts the new zip over the current install and only checks
the host of the first download URL, not every redirect hop, so this
release's new `release-assets.githubusercontent.com` allowlist entry (which
only the *new* updater checks) doesn't affect it. Once you're on 0.10.0,
the new staged, rollback-capable updater takes over for the next update.

## [0.9.0] - 2026-09-23

Transcript export and paging you can script against (#210). Additive except
for two small contract changes, listed under *Changed*.

### Added

- **`plaud-tools transcript <id> --segments`** prints JSON with one record per
  utterance (`index`, `speaker`, `text`, `start_ms`, `end_ms`) and a
  `fingerprint` of the whole transcript. Timings are milliseconds from the
  start of the recording, passed through from Plaud, and `null` when Plaud
  sent none.
- **`list --all` / `search --all`** return every matching recording. They page
  through the library 200 at a time until Plaud runs out, and honor
  `--folder-id`, `--since`, `--until`, `--query` and `--unfiled`. Before this,
  the most you could get was whatever `--limit` you guessed.
- **MCP `get_recording` paging fields.** `transcript_has_more`,
  `transcript_page_start`, `transcript_page_end` (end-exclusive) and
  `transcript_fingerprint` are now on every transcript response.
  `transcript_fingerprint` is the same on every page of one version and
  changes after any edit, so a caller can tell when to restart instead of
  splicing two versions. It is `null` when the requested block doesn't exist.
- **MCP `include=["segments"]`** returns `transcript_segments` for the page,
  with the same records and fingerprint the CLI export produces. The default
  response is still text-only.
- `docs/CLI.md` documents the export commands and their exit codes.

### Changed

- **`transcript_next_after` is always present** in MCP transcript responses,
  `null` on the last page. It used to be left out. `transcript_truncated`
  keeps its old meaning ("this page is not the whole transcript"). Use
  `transcript_has_more` to decide whether to keep paging.
- **`plaud-tools transcript <id>` exits 1 when the recording has no
  transcript**, with the reason on stderr, instead of printing an empty
  string and exiting 0. A transcript that exists but is empty still exits 0.
  `detail --include-transcript` reports a missing transcript as `null`
  rather than `""`.

### Fixed

- A transcript file that failed to download from Plaud's storage (for example
  an HTTP 403) came back as an empty transcript. It now raises an API error,
  so the CLI exits non-zero and the MCP returns a structured error.

## [0.8.2] - 2026-07-31

Maintenance release. No functional or behavioral changes.

### Changed

- **Migrated to `mcp` SDK v2.0.0** (closes #200, previously declined in
  0.8.1). `Server` registration moves from `@list_tools()`/`@call_tool()`
  decorators to `on_list_tools=`/`on_call_tool=` constructor callables, and
  every SDK type's camelCase fields (`isError`, `inputSchema`,
  `destructiveHint`, etc.) are now snake_case. No behavior change — verified
  against a live Plaud session (`list_folders` round-trip through the real
  `plaud-mcp` subprocess).

## [0.8.1] - 2026-07-31

Maintenance release. No functional or behavioral changes.

### Changed

- **Dependency and CI Action bumps.** Worked through the nine open Dependabot
  PRs: `pydantic-settings` 2.14.1→2.14.2, `certifi` 2026.5.20→2026.6.17,
  `librt` 0.11.0→0.13.0, `typing-extensions` 4.15.0→4.16.0, and the
  `actions/setup-python`, `actions/checkout`, `actions/upload-artifact`,
  `pypa/gh-action-pypi-publish`, and `softprops/action-gh-release` CI Action
  pins.
- **Declined the `mcp` v2.0.0 bump.** v2 is a breaking SDK release (`Server`
  drops `list_tools`/`call_tool`, `CallToolResult.isError` renamed
  `is_error`); merging it broke lint and every test job. `pyproject.toml`
  already pins `mcp>=1.0,<2.0`, so it won't resurface until the migration in
  #200 is done deliberately.

## [0.8.0] - 2026-07-31

This is a **breaking** release for one MCP parameter pair — see *Changed*.
Everything else is additive. The work comes from an audit of Plaud's own
official MCP and CLI (shipped 2026-05-12); the full comparison, including what
we deliberately did *not* copy, is in
[docs/plans/2026-07-31-official-plaud-mcp-cli-competitive-audit.md](docs/plans/2026-07-31-official-plaud-mcp-cli-competitive-audit.md).

### Added

- **Audio download.** `GET /file/temp-url/{id}` returns a presigned mp3 URL,
  reached via `get_recording(include=["audio_url"])` on the MCP and
  `plaud-tools audio <id>` on the CLI (`-o PATH` saves the file instead of
  printing the URL). The URL is valid for **one hour** — the response reports
  `audio_url_expires_in_s` so callers know not to cache it. Nothing in
  PlaudTools could retrieve original audio before this.
- **A `plaud-tools` agent skill** at `skills/plaud-tools/SKILL.md`: a briefing
  covering transcript pagination, `dry_run` before bulk text edits, the confirm
  gates, and the structured error codes. Optional and manually installed for
  now; see [docs/AI-CLIENTS.md](docs/AI-CLIENTS.md#optional-install-the-agent-skill).

- **AI-polished transcripts.** Plaud generates a cleaned-up pass over the raw
  transcript (filler words removed, punctuation repaired, speakers and
  timestamps preserved) that PlaudTools previously ignored entirely — the
  transcript fetch hardcoded the raw `transaction` block. Now selectable via
  `get_recording(transcript_block="transaction_polish")` on the MCP and
  `plaud-tools transcript <id> --polish` on the CLI. The raw block stays the
  default, and the transcript-editing paths (`rename_speaker`,
  `correct_transcript`) always read and write the raw block regardless.
- **`annotations.title` on all 11 MCP tools.** A human-readable label
  (`"Browse recordings"`, `"Merge recordings"`, …) that clients use in tool
  UIs; the other annotation hints were already set.
- **Actionable notes on degraded `get_recording` responses.** An empty
  transcript now explains itself: never transcribed (pointing at
  `process_recording`), or the requested block does not exist for that
  recording (naming the blocks that do). A summary Plaud claims exists but
  cannot be fetched now returns `null` plus a retry hint instead of a
  parenthetical placeholder.

### Changed

- **BREAKING (MCP): transcripts now paginate by utterance, not by character.**
  `get_recording`'s `transcript_offset` and `transcript_max_chars` are
  **removed** and replaced by `transcript_after` (utterance index) and
  `transcript_limit` (utterance count, default 200, max 1000). A character
  window cut mid-word — a paged read handed the model fragments like
  `…and then Sar` — and forced it to do offset arithmetic to continue. The
  response now carries `transcript_next_after` (feed it straight back as
  `transcript_after`), `transcript_utterance_count`, and the existing
  `transcript_truncated` flag.

  Note the new default: a transcript longer than 200 utterances is now truncated
  where it previously returned whole. `transcript_truncated: true` and
  `transcript_next_after` both signal there is more to fetch. No CLI change —
  `plaud-tools transcript` still prints the full transcript.
- **CLI exit codes now distinguish failure kinds.** Previously every failure
  returned `1`, so a script had to match stderr text to decide whether to
  retry. Now: `2` authentication failed, `3` transient network/server error,
  `4` timed out while a job is still running server-side, `1` everything else.
  Full table in [docs/CLI.md](docs/CLI.md#exit-codes). Scripts that only check
  `!= 0` are unaffected.
- **Removed `PlaudClient.fetch_transcript()`.** A one-line wrapper over
  `get_recording(include_transcript=True)` with no remaining callers once the
  CLI needed the block parameter. Internal API — not part of the CLI or MCP
  surface.
- **Moved transcript formatting to `core/query.py`** as `format_transcript()`.
  It was a private `PlaudClient` method, but it is a pure function of the
  segment list and both surfaces now need it (the MCP formats a single page).
  Internal API.
- **Internal: reorganized `src/plaud_tools/` by surface instead of a flat file list.**
  New packages `core/` (shared client/session/auth/transport/etc., used by all
  three surfaces), `cli/`, `mcp_pt/` (named to avoid shadowing the `mcp` SDK
  package), and consolidated `assets/completions/scripts` PS1-template data
  into `tray/` where they're actually consumed. `mcp_lifecycle.py` renamed to
  `cli/process_probe.py` (its name had outlived a prior dead-code removal).
  No behavior, CLI/MCP surface, or entry-point change — pure module reorg for
  maintainability.

## [0.7.1] - 2026-07-07

Follow-up patch that formally closes the last open items from the #138–#164
audit. All 27 findings were fixed in 0.7.0, but the remediation PRs omitted
`Closes #` keywords so 26 stayed open on the tracker; each was re-verified
against `main` and closed. Two needed a small amount of additional code
(below); the rest were already shipped.

### Fixed

- **Windows uninstall/toast now run under a stock execution policy (#142).**
  `-NonInteractive -ExecutionPolicy Bypass` is injected once in the shared
  `launch_hidden_powershell` helper, so the uninstall-helper (`-File`) and
  toast (`-Command`) launches no longer risk failing on a machine with the
  default `Restricted` policy — previously only the updater passed the flags.
- **MCP `merge_recordings` and `upload_recording` waits are now bounded (#151).**
  The 90 s soft-deadline 0.7.0 added to `process_recording` now also caps these
  two handlers, shrinking the worst-case orphaned-process window after a client
  disconnect. A timed-out upload returns `still_processing` but is not resumable
  server-side (retry). Full cancel-on-disconnect is intentionally not
  implemented (YAGNI).

### Changed

- CI: the PS 5.1 parse gate's `TODO(Wave 3)` comment is settled as a deliberate
  scope decision — the parse gate plus manual frozen-e2e is the accepted updater
  coverage (#186). Comment-only; no behavior change.

## [0.7.0] - 2026-07-06

Consolidated release from a full second-engineering audit (27 findings, #138–#164).
It folds in the fixes originally planned as 0.6.1 (session/protocol) and 0.6.2
(Windows tray/installer) plus a breaking MCP/CLI surface pass. **This is a breaking
release** — see _Changed_ and _Removed_ for the MCP tool-shape changes; the tool
count goes from 12 to 11.

### Added

- **`edit_transcript` MCP tool** unifying the former `rename_speaker` and
  `correct_transcript` under one `action` discriminator (`action="rename_speaker"`
  / `action="correct"`), mirroring `edit_summary`.
- **Discover and act on trashed recordings.** `browse_recordings` gains `trash:
  true` to list the trash (the client could restore by ID but not discover trashed
  IDs); `mutate_recording` accepts a `recording_ids` array for batch trash/restore.
- **`dry_run: true`** on the correcting operations (`edit_transcript(action="correct")`
  and `edit_summary(action="correct")`) — returns the match count without mutating.
- **Bounded `wait`.** `process_recording` with `wait="summary"` no longer blocks
  indefinitely; at a soft deadline it returns `{ "status": "still_processing" }`
  so MCP clients that time out at 60–120 s don't abort a job that is still running
  server-side (#151).
- **Cheaper browse/get payloads.** `browse_recordings` items include `has_summary`
  (no per-item `get_recording` needed to answer "which have a summary"); 
  `get_recording` accepts `transcript_offset` / `transcript_max_chars` and reports
  `transcript_truncated`, so a multi-hour transcript can be paged instead of
  returned whole.
- **CLI `transcribe`** gains `--wait {none,transcript,summary}` and the
  `--language` / `--diarization` / `--llm` flags the client and MCP already
  supported.

### Changed

- **BREAKING — MCP action discriminator standardized to `action`.** Tools that
  used `mutation` / `operation` (e.g. `mutate_recording`, `mutate_folder`,
  `edit_summary`) now use `action`.
- **BREAKING — slimmer responses.** `merge_recordings` returns
  `{ ok, recording_id, title }` (the old detail dict was all-nulls on a fresh
  merge); `edit_transcript` / `edit_summary` no longer echo the `find`/`replace`
  strings back (they return counts only). All MCP responses are now emitted as
  compact JSON (no indentation whitespace), cutting tokens on every call.
- **BREAKING — CLI `trash` split.** Listing now requires `trash --list`; a bare
  `trash <id>` still mutates. Previously a dropped argument silently turned a
  mutation into a listing.
- **`browse_recordings` default `limit` lowered 50 → 20** (`next_after` paginates).
- **Expiry runway widened so warnings precede breakage.** The MCP refuse buffer
  (`TOKEN_REFRESH_BUFFER_SECONDS`) shrank from 3 days to 24 h, and the tray's
  "expiring soon" warning widened from 3 days to 5 (`TRAY_EXPIRY_WARNING_DAYS`) —
  previously the warning and the refusal began on the same day, and the Home
  window could claim a token was "valid" while MCP was already refusing it.
- **CLI `detail`** now fetches and shows the summary (and transcript when present)
  instead of always emitting `null`. `move` / `move-to-folder` are a single
  command via an alias.
- **Error messages name the remedy.** CLI session-expired output points at
  `plaud-tools refresh` / the tray; MCP session errors instruct the AI client to
  relay "open the PlaudTools tray and sign in"; the login window shows a
  Google-SSO / app-password hint on `401` instead of a bare `HTTP 401`.

### Removed

- **BREAKING — `rename_speaker` and `correct_transcript` MCP tools**, merged into
  `edit_transcript` (see _Added_).
- The `winrt` toast code path (never available in the shipped bundle) and a batch
  of dead/duplicated internal code — ~1,400 net lines removed with no user-visible
  change (dead `mcp_lifecycle` module, a test-only tray module shim, duplicated
  upload/transcode and result-shaping blocks).

### Fixed

- **Session/token (the "bricked MCP" class):** a cached session served an expired
  token because the expiry re-check was unreachable in the cache path, and the
  failure misclassified as a generic API error so the tray was never told to
  re-auth (#138); HTTP 401 now classifies as `session_expired`. `clear()` (sign-out)
  now also deletes the legacy session file (#144); the session store tolerates
  BOM/corrupt/partial JSON and writes atomically (#145).
- **Transport:** network timeouts / connection failures are now retryable, so a
  brief blip no longer aborts a long merge/transcription poll that succeeds
  server-side (#143); a 2xx response with a non-JSON body is reported as an
  upstream error instead of leaking as a caller "validation" error (#146);
  non-idempotent POSTs are no longer blindly retried on 429/5xx (#147).
- **MCP correctness:** tool errors now propagate `isError` to clients — previously
  **every** error (including refused deletes and session-expired) was delivered as
  a successful call (#139); `mutate_recording(move)` without a `folder_id` now errors
  instead of silently unfiling (#140); `browse_recordings` rejects `limit <= 0`
  (previously an infinite cursor loop) (#148); a failed post-upload folder move no
  longer loses the new recording ID, preventing duplicate re-uploads (#149);
  `OSError` and ffmpeg failures now map to the structured error contract (#150).
- **CLI:** `transcript` / `summary` output no longer crashes with
  `UnicodeEncodeError` on non-Latin-1 characters (e.g. a full-width character)
  under a redirected/piped Windows stdout (#155); the frozen-bundle `update`
  command no longer tries to `pip`-install itself (#158).
- **Windows tray / installer:** toasts and the uninstaller now actually run in the
  no-console frozen bundle (a `DETACHED_PROCESS` launch was killing PowerShell
  instantly, so no toast — including session-expired — ever appeared, and uninstall
  silently no-op'd) (#142); a single-entry user `PATH` is no longer corrupted on a
  fresh profile (#141); runtime dispatcher scripts and profile I/O are BOM-safe for
  non-ASCII usernames under PowerShell 5.1 (#153, #154); destroyed-widget async
  callbacks are guarded at every site (#157); the repair-failure path no longer
  raises `NameError` and hangs on "Repairing setup…" (#152); login runs off the Tk
  main thread (#161); the event file is claimed atomically so `session_expired`
  events aren't dropped (#162); the uninstaller retries the kill loop against a
  respawning process (#156); the installer no longer silently routes an installed >
  latest version into the `-Force` wipe branch (#159); autostart Run values are
  quoted (#160); the first-run welcome banner shows for actual first-run users (#163).

### CI / release integrity

- The release pipeline now **runs the full check suite and exercises the assembled
  bundle** (tray exe + shipped ffmpeg) before it can build or publish — previously a
  tag build+publish ran zero tests. A tag whose version differs from `pyproject`
  fails the workflow; the CI smoke bundle is built from the pinned constraints; and
  `update.ps1` / `install.ps1` are parse-gated under Windows PowerShell 5.1. Added
  `dependabot`, a weekly (secrets-gated, read-only) live-read canary, and non-gating
  coverage.

## [0.6.0] - 2026-07-04

### Added

- **Summary editing (`edit_summary` MCP tool / `correct-summary` + `set-summary`
  CLI).** Previously AI summaries were read-only. You can now fix text in a
  generated summary — the reported case being correcting a misspelled name.
  `operation="correct"` does a literal, case-sensitive find-and-replace (the
  summary counterpart of `correct_transcript`); `operation="replace"` overwrites
  the whole summary with new markdown. Backed by Plaud's
  `POST /ai/update_note_info`. The recording must already have a generated
  summary (this edits the existing note; it does not create one).
- **Folder management (`mutate_folder` MCP tool / `folder create|edit|delete`
  CLI).** Previously folders could only be listed and moved between; there was
  no way to create, rename/recolor, or delete a folder from the tools.
  `mutate_folder` adds all three via Plaud's `POST/PATCH/DELETE /filetag/`.
  `edit` sends only the fields you supply (name/color/icon), preserving the
  rest. `delete` is irreversible for the folder itself — recordings inside are
  kept but become unfiled — so it is gated behind a required `confirm=true`
  (MCP) / `--yes` (CLI), mirroring `delete_recording`. New folders default to a
  standard icon/color when omitted.

The MCP surface grows from 10 to 12 tools.

## [0.5.0] - 2026-06-21

### Fixed

- **MCP refused every call (`session_expired`) after Plaud shortened token
  lifetimes to 30 days.** `SessionManager.require()` rejects any token within
  `TOKEN_REFRESH_BUFFER_SECONDS` of expiry; that buffer was **30 days**, sized
  for the old ~291-day tokens. Once Plaud began issuing 30-day tokens, every
  freshly-issued token was already inside the buffer, so `require()` raised
  `PlaudSessionExpiredError` on every call — even immediately after signing in.
  The buffer is now **3 days**, enough lead time to prompt a re-sign-in without
  refusing otherwise-valid tokens. The tray's "expiring soon" warning threshold
  moved from 30 to 3 days for the same reason (it would otherwise show
  permanently on a healthy fresh token).

### Added

- **`plaud refresh` CLI command.** Re-authenticates the stored session,
  reusing the saved email and region so only the password is needed
  (`--email` / `--region` / `--password` override). Plaud has no
  refresh-token grant, so this is a full credential re-auth — the same flow as
  `plaud login`, minus retyping. No MCP equivalent is provided by design:
  routing a password through an AI client's context is avoided.

## [0.4.1] - 2026-06-15

### Fixed

- **In-app updater falsely reported "Update to vX did not complete — still on
  vX" after a successful update.** The updater writes the
  `plaud_just_updated.txt` success sentinel via Windows PowerShell 5.1
  `Set-Content -Encoding UTF8`, which prepends a UTF-8 BOM (`EF BB BF`). The
  tray read it with `encoding="utf-8"` and `.strip()` — but `str.strip()` does
  not remove U+FEFF (it is not whitespace), so the version became `"﻿0.4.0"`
  and the `updated_to == APP_VERSION` check failed even though the update had
  succeeded. The BOM also broke `json.loads` of the failure sentinel, silently
  swallowing genuine failure reports. Same root-cause family as the v0.3.4
  PowerShell 5.1 encoding bug, relocated to the sentinel files.
  - Reader: the tray now reads both sentinels with `utf-8-sig`, which strips a
    leading BOM. This is the load-bearing fix — the reader is always the
    landing version, so any update onto v0.4.1+ reports correctly regardless of
    which (BOM-writing) version it came from.
  - Writer: `update.ps1` now writes all sentinels (success, failure, heartbeat)
    BOM-less via `[System.IO.File]::WriteAllText(..., UTF8Encoding($false))`,
    validated to emit no BOM and to parse cleanly under Windows PowerShell 5.1.

## [0.4.0] - 2026-06-15

### Added

- **`correct_transcript` MCP tool / `correct-transcript` CLI command.** Fixes
  transcript text by literal find-and-replace across every segment (e.g.
  correcting a misheard word or name), then PATCHes the full transcript back —
  the same operation the Plaud web app performs for text corrections. Returns
  the number of occurrences replaced and segments changed; speaker labels are
  untouched. Previously there was no API surface for transcript text
  corrections, so agents reported them as impossible.

### Fixed

- **`rename_speaker` now matches the *displayed* speaker label, not just the
  original `Speaker N`.** Plaud auto-resolves enrolled voices, so a
  never-renamed segment can already display `speaker: "Benjamin Everitt"`
  while `original_speaker` stays `"Speaker 1"`. The tool matched only
  `original_speaker`, so renaming by the label a caller actually sees (a name,
  or a `[Bracketed]` label) found zero segments and failed with *"no segments
  found"* — for every recording with an enrolled or previously-renamed
  speaker. It now matches against either `speaker` or `original_speaker`, so a
  caller can rename by the current display name or the generic original
  interchangeably.

## [0.3.4] - 2026-06-14

### Fixed

- **In-app update no longer reports "Updated successfully" while staying on
  the old version (#131).** Three independent defects, each sufficient to
  cause the symptom, were found and fixed:
  1. **`update.ps1` failed to parse under Windows PowerShell 5.1.** The script
     was UTF-8 without a BOM and contained em-dashes (`—`). The updater
     launches Windows PowerShell 5.1, which reads a BOM-less `.ps1` as the
     ANSI codepage (Windows-1252), not UTF-8. The em-dash inside the
     `"Tray exe missing at $trayExe — cannot restart"` string literal
     misdecoded — its trailing byte read as a closing quote — so the whole
     script failed to parse and silently never ran. `update.ps1` and
     `install.ps1` are now pure ASCII, with regression guards. (PowerShell 7,
     used in development, defaults to UTF-8 and masked this.)
  2. **False success reporting.** The success sentinel was pre-written before
     the updater launched and only cleared on explicit failure. It is now
     written by `update.ps1` only *after* a successful extraction, the tray
     waits for the updater's heartbeat before quitting (reporting an honest
     failure if it never starts), and the success banner is shown only when
     the running version actually matches the installed target.
  3. **Stale `dist-info` left the wrong version reported.** Overlay extraction
     (`Expand-Archive -Force`) never deletes orphaned files, so the previous
     version's `plaud_tools-*.dist-info` survived next to the new one and
     `importlib.metadata` resolved the old version. `update.ps1` now prunes
     stale `dist-info` after extracting.
- The updater also now launches the helper with `CREATE_BREAKAWAY_FROM_JOB`
  (graceful fallback when the job forbids it) so it survives the tray exiting.

> **Note:** because the in-app updater runs the *currently installed*
> `update.ps1`, users on **v0.3.3 or earlier cannot reach v0.3.4 via the in-app
> button** — the broken script parse-fails the same way. Reinstall with the
> `install.ps1` one-liner (now ASCII-fixed) to land on v0.3.4; updates work
> in-app from v0.3.4 onward.

## [0.3.3] - 2026-06-13

### Fixed

- **Tray no longer crashes when an update is detected after the Home window
  has been opened and closed.** Two stacked bugs:
  1. `HomeWindow._refresh_update_btn` is the one refresh invoked
     asynchronously from the background update-poll thread (via
     `root.after(0, ...)`). It could fire after the user closed the Home
     window, which destroys the underlying Tk button but leaves
     `self._update_btn` non-`None`. Configuring the dead widget raised
     `_tkinter.TclError: invalid command name`. It now guards on
     `winfo_exists()` and skips a destroyed widget.
  2. `_setup_logging` assigned the global Tk exception handler `_tk_error`
     to the **class** `tk.Tk`, so Tk invoked it as a bound method with four
     args (`self, exc, val, tb`) while it was defined with only three. The
     reporter raised `TypeError: takes 3 positional arguments but 4 were
     given` *inside itself* — meaning it had never logged a single Tk
     callback error and turned every otherwise-recoverable error (including
     the `TclError` above) into a hard process crash. The handler now
     accepts `self`.

## [0.3.2] - 2026-06-13

### Security

- **SHA256SUMS verification is now unconditionally fail-closed (#113).** The
  installer (`install.ps1`) and the in-app updater (`tray/updater.py`)
  previously warn-and-proceeded when a release had no `SHA256SUMS` asset
  (a soft-fail for pre-wave-0 releases). That branch is removed: an absent
  `SHA256SUMS` asset now aborts the install/update, the same as a hash
  mismatch. Every release from v0.3.0 onward publishes the asset (v0.3.0 and
  v0.3.1 both shipped it), so the soft-fail is no longer needed and an absent
  asset now signals a malformed release or tampered asset list. (#113)

## [0.3.1] - 2026-06-13

Maintenance release. No functional or behavioral changes.

### Changed

- **Soft-fail TODO comments now reference issue #113.** The
  warn-and-proceed-when-`SHA256SUMS`-is-absent branches in `install.ps1` and
  `tray/updater.py` carry `TODO(#113)` markers documenting the fail-closed
  cleanup and its release gate (remove once `SHA256SUMS` has shipped in ≥2
  tagged releases). v0.3.0 was the first release to publish the asset; this
  release is the second, satisfying that gate. Comment-only — verification
  behavior is unchanged. (#113)

## [0.3.0] - 2026-06-13

Audit remediation release: closes every finding (Critical → Low) from the
v0.2.11 principal audit across four waves — transport resilience, supply-chain
integrity, MCP/process-lifecycle hardening, incremental browse, streaming
uploads, and a documentation sync. No breaking changes (CLI flags, MCP
response shapes, and `doctor` JSON are preserved/additive).

### Polish & low-priority (audit remediation, wave 4)

- **`layout.py` honors its documented contract.** Bundle `mcp_exe` /
  `ffmpeg_exe` now return `None` when the candidate path doesn't exist
  (previously returned the path regardless); `doctor` still reports the
  expected path with `exists: false` for diagnostics. (#122)
- **Tray single-instance mutex hardened.** Uses
  `WinDLL(use_last_error=True)` + `get_last_error()` (no longer vulnerable
  to the last-error being clobbered between calls), and a NULL
  `CreateMutexW` handle now fails open so an OS-level mutex error can't
  block the tray from launching. (#120)
- **Keyring retry delays cleaned up (internal).** Replaced the
  `_KEYRING_RETRY_DELAY_S` truthiness hack with an explicit
  `_KEYRING_RETRY_DELAYS_S` sequence; retry shape (attempt counts) is
  unchanged. (#124)
- **Installer version comparison is pre-release-safe.** `install.ps1`
  compares the numeric version prefix via `[version]` casts (stripping any
  `-suffix`), so a pre-release tag is never reported as newer than its
  release. (#121)
- **`login --password` warns about exposure.** Its help text now flags that
  passing a password on the command line leaks via process listings and
  shell history, and points to `PLAUD_ACCESS_TOKEN` and `session set
  --token` for scripting/CI. The flag is unchanged. (#123)
- **`doctor` reports the active process enumerator.** Adds an
  `mcp_lifecycle.enumerator` field (`psutil`/`wmic`/`powershell`/`none`) and
  makes the dev-fallback MCP path platform-aware (no `.exe` on POSIX).
  Additive — no output fields removed. (#125)

### High-leverage (audit remediation, wave 3)

- **Filtered browse pages incrementally instead of fetching everything.**
  `browse_recordings` / CLI `list`/`search` now page the upstream API with
  `skip`/`limit` and filter each page, stopping once enough matches are
  collected to answer `has_more` honestly — no more pulling the entire
  library into memory to filter client-side. Response shape (`items`,
  `next_after`) unchanged. (#117)
- **Uploads stream from disk instead of buffering whole files in memory.**
  `upload_recording` now accepts a filesystem `Path` and reads 5 MiB chunks
  from disk per multipart part (the `bytes` form is preserved for compat),
  and transcoding writes the MP3 straight to a temp file
  (`transcode_to_mp3_path`) rather than holding it in memory — so large
  recordings no longer scale memory with file size. The presign → multipart
  → complete protocol is unchanged. (#118)
- **Config TOML editing no longer corrupts sections with arrays.** AI-client
  connect/disconnect now edits `mcp_servers.plaud` via `tomlkit` (style- and
  comment-preserving) instead of a `[^\[]*` regex that truncated sections
  containing inline arrays such as `args = ["-m", "x"]`. (#114)
- **Session cache revalidates when the store changes.** `SessionManager`
  now detects an out-of-band session update — via a cheap mtime probe on the
  backing file when available, or a 5-minute TTL otherwise — instead of
  serving a stale in-memory session indefinitely. The within-window hot path
  stays allocation-free and skips keyring reads. (#116)
- **CLI command dispatch refactored to a registry (internal).** `run_cli`'s
  long if/elif chain is now a typed `dict[str, Callable]` of per-command
  handlers. No user-visible change — the full `test_interfaces.py` contract
  passes unmodified. (#119)
- **Tray updater/toasts hardening.** Update downloads are restricted to an
  allowlist of `github.com` / `objects.githubusercontent.com` (exact host
  match), and PowerShell is invoked by absolute path
  (`%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe`) across the
  tray and lifecycle helpers. (#115)

### Reliability & supply chain (audit remediation, wave 2)

- **MCP server no longer blocks on slow tools.** Tool handlers run via
  `asyncio.to_thread`, so a long upload/transcribe/merge wait no longer
  freezes the whole server — concurrent requests (e.g. `list_tools`) stay
  responsive. (#111)
- **Install/update integrity verification.** The installer and the in-app
  updater now download the release `SHA256SUMS` and verify `PlaudTools.zip`
  before extracting or launching — fail-closed on mismatch when the sums
  asset is present, warn-and-proceed when absent (older releases). Pairs
  with the publisher-side hashes from wave 0. (#110)
- **`psutil` bundled for reliable process scoping (decision C4).** `psutil`
  is now a real `[tray]` dependency and bundled into the frozen tray
  (proven by a CI frozen-import check), rather than relied upon
  opportunistically; the PowerShell enumeration fallback remains as
  defense-in-depth. ADR 003 amended. (#112)
- **Polite retry/backoff on the API client (owner decision D3).** Transient
  failures (HTTP 429 and 5xx) are retried up to twice with exponential
  backoff + jitter, honoring a `Retry-After` header when present; the
  transcription/summary/merge poll loops now treat a transient error as a
  skipped poll and keep waiting until their deadline instead of aborting.
  (#109)

### MCP & release (audit remediation, wave 2)

- **MCP tool annotations + delete confirmation (owner decision D4).** All
  nine MCP tools now carry `ToolAnnotations` capability hints
  (`readOnlyHint` on browse/get/list_folders; `destructiveHint=false` on
  the reversible/additive writers; `destructiveHint=true` on
  `delete_recording`). `delete_recording` additionally requires an explicit
  `confirm: true` argument — without it the tool returns a `validation`
  error instructing the agent to confirm with the user first. The CLI
  continues to gate destructive ops with `--yes`; the asymmetry (servers
  declare, clients enforce) is documented in `CONTEXT.md`. (#108)
- **Tri-platform dependency lockfiles (owner decision D2).** New
  `constraints/{windows,macos,linux}.txt` pin the dependency closure per
  platform (compiled with `uv pip compile`). The release build installs
  with `-c constraints/windows.txt` and publishes that file as a
  lightweight SBOM asset; a CI job verifies all three install on their
  native OS. Refresh procedure documented in `docs/agents/lockfiles.md`.
  (#107)

### Developer tooling & CI (audit remediation, wave 1)

Quality-baseline work. No runtime behaviour change; raises the floor for
every future change.

- **Ruff lint + format** adopted repo-wide (line-length 110; rules
  E/F/W/I/UP/B). A `lint` CI job enforces `ruff check` and
  `ruff format --check`. (#102)
- **Mypy baseline.** Lenient global config with stricter per-module
  opt-ins for `session`, `client`, `layout`, `appdata`; a `py.typed`
  marker now ships in the wheel/sdist; mypy runs in the `lint` CI job.
  Type-checking is pinned to `platform = "win32"` (Windows-first bundle)
  for deterministic cross-runner results. (#106)
- **Tri-platform CI matrix (owner decision D2).** Tests now run on
  windows + ubuntu + **macOS** × Python 3.11–3.13. Fixed a handful of
  tests that assumed a Windows/Linux-only world. (#105)
- **Real-ffmpeg transcode smoke.** The Windows bundle-smoke CI job now
  generates a WAV and round-trips it through the real `transcode_to_mp3`
  ffmpeg subprocess, asserting MP3 output — catching ffmpeg-integration
  regressions the stubbed unit tests can't. (#103)
- **`query.py` unit tests.** Direct coverage for `parse_isoish`,
  `filter_recordings` (incl. the unfiled vs `folder_id=""` equivalence),
  and `summarize_recording`. (#104)

### Hardening (audit remediation, wave 0)

Robustness and supply-chain quick wins from the v0.2.11 principal audit.
No user-facing behaviour change in normal operation; each item closes a
failure mode that previously surfaced only under timeouts, hostile servers,
or broken tooling.

- **Network calls now time out.** `UrllibTransport` gained a configurable
  request timeout (30 s default; 120 s for S3 chunk PUTs on slow links).
  A previously hung `urlopen` could wedge a CLI or MCP call indefinitely;
  timeouts now surface as `PlaudApiError`. (#99)
- **Region-redirect recursion is bounded.** A Plaud `-302` region redirect
  now retries at most once; a server that returns `-302` forever raises
  `PlaudApiError("region redirect loop")` instead of recursing without
  limit. The first-redirect `update_region` persistence is unchanged. (#97)
- **Release-pipeline integrity.** ffmpeg is downloaded from a pinned
  versioned URL and verified against a hardcoded SHA-256; releases now
  publish a `SHA256SUMS` asset alongside `PlaudTools.zip`; and all GitHub
  Actions are pinned to full commit SHAs in both workflows. (#100)
- **`events.jsonl` rotation.** The MCP event log rotates to
  `events.jsonl.1` once it passes ~1 MB, so it can no longer grow without
  bound. The write path remains never-raising and the tray reader tolerates
  rotation. (#98)
- **Honest process enumeration.** `mcp_lifecycle` now falls back to a
  PowerShell `Get-Process` enumerator when `psutil` is absent (WMIC is gone
  from current Windows 11), instead of silently finding no processes, and
  logs a WARNING when enumeration yields nothing. ADR 003 amended. (#96)
- **Structured MCP argument errors.** A bad tool argument now returns the
  standard `{error_code: "validation", retryable: false}` payload instead
  of leaking a raw `TypeError` to the MCP framework. (#101)

## [0.2.11] - 2026-05-24

One latent bug fix and a behind-the-scenes refactor cluster (ADR 004)
preparing for Mac/Linux bundles.

1. **Bundles extracted to a non-canonical path wrote the autostart registry
   entry to the wrong location.** The canonical install path
   `%LOCALAPPDATA%\Programs\PlaudTools\` was hardcoded inside the Python
   tray setup, so a user who manually extracted the bundle to a custom
   directory (e.g. `C:\Tools\PlaudTools\`) ended up with an autostart entry
   pointing at the empty canonical location, and the tray failed to start
   on the next reboot.  Install layout is now derived entirely from
   `sys.executable` via the new `InstallLayout.detect()`; the canonical
   path lives only in `scripts/install.ps1` and never leaks into Python.
   (`src/plaud_tools/layout.py`, `src/plaud_tools/tray/setup.py`; #89)

Architectural cleanup per ADR 004 — no user-visible behaviour change, but
the path layer is now ready to grow Mac and Linux variants when those
distribution channels are built:

- New `appdata.py` module owns the per-user data directory and known files
  inside it (session, tray log, MCP log, events).  Windows path is
  byte-identical to the previous inline reconstructions; macOS/Linux paths
  come from `platformdirs.user_data_dir`.  Replaces 9+ inline
  `%LOCALAPPDATA%\PlaudTools\` reconstructions across the tree.  (#88, #90)
- New `layout.py` module owns install-layout detection (`InstallLayout`
  with `bundle`/`pip`/`dev` channels) and executable resolution.  Replaces
  five independent install-dir computations in `doctor`, tray setup,
  updater, uninstaller, and `mcp_lifecycle`.  (#89)
- HTTP-error translation and retryability classification move from
  `transport.py` and `mcp.py` onto `PlaudApiError.from_http_error()` and
  `.classify()`.  `transport.py` now carries zero Plaud-domain knowledge.
  (#86)
- JWT header decoding and the session-diagnostic snapshot move from
  `mcp.py` into `session.py` behind `SessionManager.diagnose()`.  The
  on-the-wire `session_expired` event payload is unchanged field-for-field.
  (#87)

### Fixed

- **Autostart registry entry now points at the running install dir**, not
  the hardcoded canonical path.  Bundles relocated by manual extraction
  (rather than via `install.ps1`) start cleanly on the next reboot.
  (`src/plaud_tools/layout.py`, `src/plaud_tools/tray/setup.py`)

### Changed

- **`FileSessionStore` default path** moves from
  `~/.config/plaud-tools/session.json` to
  `%LOCALAPPDATA%\PlaudTools\session.json` (via `appdata.session_path()`).
  A one-shot read-only legacy fallback reads from the old location if the
  new path does not exist; the next `save()` writes to the new path.
  Affects only the rare case where both the keyring and DPAPI shadow had
  failed.  (`src/plaud_tools/session.py`)
- **`platformdirs` added as a runtime dependency** for cross-platform
  data-directory resolution.  (`pyproject.toml`)

## [0.2.10] - 2026-05-23

Three bug fixes targeting uninstall reliability and tray UI.

1. **Uninstaller left files behind when plaud-mcp or ffmpeg were running.**
   Both `uninstall.ps1` and `update.ps1` killed processes by name (`plaud-mcp`)
   and missed child processes such as `ffmpeg` spawned during audio work.
   `Stop-Process` on a parent does not kill its children on Windows, so orphaned
   processes kept `_internal` DLLs locked and `Remove-Item` failed silently.
   Both scripts now enumerate processes by install-directory path so every
   executable under the install tree is caught regardless of name.

2. **Uninstaller silently left the directory intact on a timing race.**
   A single `Remove-Item -ErrorAction SilentlyContinue` with no retry meant
   that if any file handle was transiently held (even briefly after process
   exit), the whole directory was silently left behind.  `uninstall.ps1` now
   sleeps 2 seconds after the tray PID exits (lets Windows release PyInstaller
   DLL handles) and retries `Remove-Item` up to 5 times with 2-second gaps.

3. **Version label clipped off the bottom of the home window on first install.**
   The welcome banner shown on fresh install added ~60 px of content that the
   hardcoded `400×460` geometry could not accommodate, pushing `v0.2.x` below
   the window boundary.  The geometry is now computed dynamically via
   `update_idletasks()` + `winfo_reqheight()` so the window always fits its
   content.

   Also adds `Press Enter to close…` pauses to all early-exit paths in
   `install.ps1` (error, already-up-to-date, upgrade-via-tray) so messages are
   readable when the script runs in a new PowerShell window that auto-closes.

### Fixed

- **Uninstall / update now kill all install-dir processes by path**, not just
  `plaud-mcp` by name — catches ffmpeg children and any future executables.
  (`src/plaud_tools/scripts/uninstall.ps1`, `src/plaud_tools/scripts/update.ps1`)
- **Uninstall directory removal is now retried** with a 2 s post-exit sleep and
  up to 5 attempts (2 s apart) so transient file-lock races no longer silently
  leave the install directory intact.
  (`src/plaud_tools/scripts/uninstall.ps1`)
- **Home window auto-sizes its height** to content via `winfo_reqheight()`,
  fixing the version label being clipped when the welcome banner is shown.
  (`src/plaud_tools/tray/windows/home.py`)
- **Install script pauses on all early exits** so messages are readable in
  auto-closing PowerShell windows.  (`scripts/install.ps1`)

## [0.2.9] - 2026-05-23

Two fixes targeting post-install reliability of the frozen tray bundle.

1. **Silent PowerShell crash when launching the updater from a no-console app.**
   `subprocess.Popen` with `DETACHED_PROCESS` from a PyInstaller GUI (no-console)
   frozen app passes `NULL`/invalid stdio handles to the child process.
   PowerShell crashes immediately on startup before any script code runs —
   leaving no transcript, no sentinel, and the tray closed with no recovery path.
   Switched to `CREATE_NO_WINDOW` with explicit `DEVNULL` handles so PowerShell
   gets valid (NUL) stdio regardless of the parent console state.  Also adds
   `-ExecutionPolicy Bypass` (enterprise policy cannot silently block the
   dispatcher), `-NonInteractive` (suppresses prompts), and a 0.5 s post-launch
   poll that writes a failure sentinel and logs the exit code if PowerShell exits
   immediately.  `update.ps1` gains a heartbeat marker written before
   `Start-Transcript` so future failures can distinguish "PowerShell never ran
   the script" from "script ran but failed mid-way".

2. **Stale dist-info in the bundle causes the tray to report the wrong version
   and loop forever on update checks.**  `copy_metadata('plaud-tools')` in
   `plaud-tray.spec` collects whatever `dist-info` `importlib.metadata` resolves
   in the build environment.  Without `--force-reinstall`, `pip install` leaves
   old dist-info on disk alongside the new one; PyInstaller bundles both, and at
   runtime `importlib.metadata` picks the lower version.  The CI release step now
   passes `--force-reinstall` to guarantee a single canonical dist-info in the
   bundle.

### Fixed

- **Updater no longer silently crashes on enterprise or no-console machines.**
  `CREATE_NO_WINDOW` + explicit `DEVNULL` handles replace the old
  `DETACHED_PROCESS` launch; `-ExecutionPolicy Bypass -NonInteractive` flags
  added; 0.5 s launch-health poll writes a sentinel on immediate exit.
  `update.ps1` heartbeat marker added before `Start-Transcript`.
  (`src/plaud_tools/tray/updater.py`, `src/plaud_tools/scripts/update.ps1`)
- **Release CI bundles the correct dist-info version.**
  `pip install --force-reinstall` in the release workflow removes stale
  dist-info before building, preventing the tray from reporting the previous
  version at runtime.  (`.github/workflows/release.yml`)

## [0.2.8] - 2026-05-22

Follow-up to v0.2.7's DPAPI shadow fix.  Two narrow but biting issues:

1. **The very first MCP call right after a v0.2.6 → v0.2.7 upgrade could
   still hit `session_expired`.**  v0.2.7 self-heals the shadow file inside
   the tray's `_load_session()`, but in the frozen bundle that runs after
   ~3-5 s of `pystray` / `PIL` imports — long enough for an AI client to
   notice its MCP child died during the bundle swap and respawn it before
   the shadow exists on disk.  v0.2.8 prises that work out of the import
   path so it runs at process start.
2. **`pytest` locally would overwrite the user's real session.dat.**  One
   v0.2.6-era test in `tests/test_client.py` constructed `SessionStore`
   with no `dpapi_path=`, which post-v0.2.7 silently DPAPI-encrypted
   synthetic test data straight into the production
   `%LOCALAPPDATA%\PlaudTools\session.dat`.  The next MCP call read the
   3-byte test token, failed JWT decode, and the tray prompted for sign-in.
   Pure-developer regression (CI was unaffected — `LOCALAPPDATA` is unset
   on Linux), but it cost real sign-ins on Kadin's dev machine while
   working v0.2.8.  Fixed plus belt-and-braces.

### Added

- **Eager DPAPI shadow self-heal in the tray entry script.**
  `SessionStore.prime_dpapi_shadow()` — a single, non-retrying keyring read
  that writes the shadow if and only if the read succeeded and the shadow
  is missing.  Called from `scripts/plaud_tray_entry.py` *before*
  `from plaud_tools.tray_app import main` so it runs ahead of the pystray /
  PIL import chain, tightening the window between tray-launch and
  shadow-existence to a fraction of the previous ~3-5 s.  Signed-out users
  pay no retry budget here (single read, no backoff loop); the existing
  `load_with_source()` self-heal remains as the slower-path safety net.
  Skipped on the `--com-activate` toast-handler path so short-lived helper
  processes don't pay the keyring cost.  Five new tests in
  `tests/test_auth.py` covering the healthy / already-primed / signed-out /
  keyring-raises / dpapi-disabled cases.
- **Conftest trip-wire against real-path DPAPI writes.**
  `tests/conftest.py` now monkeypatches
  `plaud_tools.session._default_dpapi_path` to `None` for every test
  (autouse), so any future regression that forgets `dpapi_path=` writes
  *nothing* instead of corrupting the user's session.  A second autouse
  fixture snapshots the real shadow's mtime around each test and raises
  loudly if it changed.  The path snapshot is captured at module import
  time so the redirect fixture cannot shadow the trip-wire.

### Fixed

- **`test_session_store_prefers_keyring_when_available` no longer writes
  to the user's real `%LOCALAPPDATA%\PlaudTools\session.dat`.**  The test
  now pins `dpapi_path` under `tmp_path` like every other DPAPI-aware
  test in the suite.  Comment in-place documents the regression so it
  doesn't get reintroduced.

## [0.2.7] - 2026-05-22

The headline change is a **DPAPI shadow-file fallback** that finally closes
out the recurring `session_expired` events seen by MCP clients on cold-start.
Two earlier patches (v0.2.3 single-retry, v0.2.6 progressive 3.6 s budget)
narrowed the window but never eliminated it: the root cause is a
Windows-side cold-start race inside `vaultcli.dll` / `win32ctypes` where
`keyring.get_password` returns `None` for hundreds of milliseconds despite
the credential being present (confirmed in production: the *same* MCP
process firing `session_expired` reports `days_until_expiry=291`,
`store_source='keyring'` from a diagnostic call milliseconds later).  Rather
than continue tuning retries against an undocumented internal state machine,
v0.2.7 sidesteps the Credential Manager service entirely on the fallback
path by reading a user-DPAPI-encrypted shadow file written alongside every
keyring save.

This release also folds in the unreleased post-v0.2.6 work that was sitting
on `main`: tray Help affordances, login form hardening, one-shot
plaud-toolkit credential migration, the progressive-backoff retry shape
itself, and a tray auto-heal pass at startup.

### Added

- **DPAPI shadow-file fallback for session storage (Windows).**
  `SessionStore` now writes a `%LOCALAPPDATA%\PlaudTools\session.dat` file
  alongside every `set_password` call.  The file is encrypted via
  `Crypt32.CryptProtectData` in user scope — same primitive Credential
  Manager uses internally, but invoked directly so spawned MCP processes
  have a path to the session that does not depend on the credential
  service's cold-start settling window.  On load, the retry budget against
  the keyring is exhausted first (preserving today's healthy-keyring fast
  path); only if every keyring read still returns `None` does
  `_load_from_dpapi` decrypt the shadow file.  A telemetry-grade warning
  fires when the fallback path succeeds so we can see in `mcp.log` /
  `tray.log` how often the underlying Windows bug is biting users.  The
  feature is gated to `service_name == "plaud-tools"` and to
  `sys.platform == "win32"`; tests opt in explicitly via the new
  `dpapi_path=` constructor parameter or opt out with `dpapi_path=None`.
  Eight new tests in `tests/test_auth.py`, including a Windows-only live
  `_dpapi_protect`/`_dpapi_unprotect` roundtrip so the ctypes signature
  is exercised on `windows-latest` CI instead of only at user runtime.
- **Tray Help / Visit website button.**  A new menu item (just above
  Uninstall/Quit) and matching `HomeWindow` button (below "View Logs")
  both open the GitHub repo via a single `REPO_URL` constant in
  `tray/app.py`.  `HomeWindow` geometry bumped 420→460 to fit the extra
  button.
- **One-shot migration from the predecessor `plaud-toolkit` credential
  scheme.**  `SessionStore._load_from_legacy_keyring()` +
  `_migrate_legacy_session()` read the two Windows Credential Manager
  entries that `plaud-toolkit` (the TypeScript predecessor) wrote
  (`jwt.plaud-toolkit`/`jwt` and `profile.plaud-toolkit`/`profile`),
  rewrite them under the canonical `plaud-tools`/`session` JSON shape,
  and delete the legacy entries.  Returns `source="legacy_keyring"` from
  `load_with_source()` so MCP diagnostics surface the migration.  Gated
  to the canonical service name so test fixtures with synthetic service
  names never touch the user's real vault.  Four regression tests in
  `tests/test_auth.py`.
- **Tray auto-heal at startup.**  `_BackgroundMixin._run_verify_env` now
  silently calls a new `_auto_repair_env` pass when `_verify_env` reports
  any missing slot (PATH, shell completions, autostart), then re-verifies
  before deciding whether to surface the yellow setup-failures banner.
  Restores PATH / completions / autostart in the frozen-bundle context so
  users no longer have to click "Repair setup" after a state-degrading
  scenario (in-app upgrades, system cleanup tools, weird Windows resets).
  Gated on `sys.frozen`.  Respects an explicit user opt-out via a marker
  file `<install_dir>\.autostart_disabled` written by `_set_autostart
  (False)` and cleared by `_set_autostart(True)`; the marker lives in the
  install dir so it survives `Expand-Archive -Force` upgrades but is wiped
  by uninstall.  `_verify_env` treats `autostart_ok = _autostart_enabled()
  or _autostart_opted_out()`, so the banner stays hidden when a user has
  deliberately turned off "Start with Windows".  Eight new tests in
  `tests/test_tray_env.py` covering opt-out semantics, dev-mode no-op,
  frozen-mode restore-all, and the banner-stays-hidden invariant.

### Changed

- **Keyring retry — progressive backoff.**  The fixed-count
  `_KEYRING_RETRY_ATTEMPTS` retry has been replaced with
  `_KEYRING_RETRY_DELAYS_S = (0.1, 0.1, 0.2, 0.4, 0.8, 1.0, 1.0)`
  (8 attempts, ~3.6 s worst case).  Fixed 100 ms × N hammered the
  credential service every 100 ms while it was still warming up; the
  bumped budget wasn't enough on the second observed cold-start
  (`session_expired` fired at T+500 ms while a diagnose ~50 ms later
  found `days_until_expiry=291`).  Exception and `None` paths are
  unified.  `_KEYRING_RETRY_DELAY_S` is retained as the base unit so
  tests can monkeypatch it to 0 for instant runs — an autouse fixture in
  `tests/conftest.py` does this for the whole suite (~10 s saved across
  the few tests that hit the real keyring with synthetic service names).
  Note: this is no longer the *primary* defense against the cold-start
  race — DPAPI fallback is — but it still smooths the healthy-keyring
  path through transient blips.
- **LoginWindow hardening.**  Explicit empty-email/password validation
  with an inline message; broad `except Exception` around `auth.login()`
  so transient/unexpected errors log a full traceback to `tray.log` but
  show a short friendly message inline.  Closes the "full stack trace
  shown in the UI on empty-field submit" report.
- **Startup session-load retry path.**  An earlier attempt added an outer
  poll loop in `tray/app.py`; that was folded back into the inner
  `_get_password_with_retry` progressive backoff so there is exactly one
  retry layer to reason about.  `_load_session()` also single-passes the
  store now, so the legitimate signed-out case pays one retry budget
  instead of two.
- README rewritten to lead with the Windows tray bundle install +
  lifecycle (install → sign in → wire AI clients → restart → updates →
  uninstall) for non-technical users. Quickstart is GUI-only after the
  install one-liner; the only CLI command shown in the README is the
  PowerShell `irm | iex` installer. PyPI and manual-zip install paths
  moved out of the README into `docs/INSTALL-METHODS.md`.
- `docs/INSTALL.md` renamed to `docs/INSTALL-METHODS.md` and split into
  four focused documents:
  - `docs/INSTALL-METHODS.md` — pip install, manual zip extraction,
    install from source, shell completions.
  - `docs/AI-CLIENTS.md` — manual JSON/TOML wiring for Claude Desktop,
    Claude Code, and Codex across Windows, macOS, and Linux. Source of
    truth for what the tray wizard writes.
  - `docs/CLI.md` — curated `plaud-tools` CLI reference grouped by
    workflow (sign-in, browse, edit, audio, diagnostics).
  - `docs/TROUBLESHOOTING.md` — ffmpeg setup, region mismatches,
    antivirus quarantine, PATH issues, session storage location,
    multi-account.
- `docs/adr/002-updater-uninstaller-install-script.md` updated to
  reference the renamed install-methods doc.

### Security

- When DPAPI fallback handles a save (because the keyring backend
  raised), the plaintext JSON `~/.config/plaud-tools/session.json`
  fallback no longer fires.  Previously a keyring-write failure on
  Windows would silently drop the token to plaintext on disk; now the
  DPAPI-encrypted shadow absorbs the save and the plaintext file stays
  empty.  Pinned by `test_save_succeeds_when_keyring_fails_but_dpapi_works`.

## [0.2.6] - 2026-05-22

Completes the toast-click activation story started in v0.2.4/v0.2.5, and
hardens the keyring read path against a second class of transient Windows
Credential Manager failure.

### Added

- Clicking a PlaudTools toast notification now opens the tray's home or login
  window directly.  A new ``INotificationActivationCallback`` COM server
  (``comtypes``) is registered at tray startup under
  ``HKCU\Software\Classes\CLSID\{DC6F6422-E7ED-4F4E-BBDE-8332A399DBD5}\LocalServer32``
  pointing at ``PlaudTools.exe --com-activate``.  When the user clicks a
  toast, Windows launches that process, ``Activate()`` signals the named
  Win32 event ``Global\PlaudToolsActivate``, and the running tray's
  ``_watch_activate_event`` thread opens the home or login window as
  appropriate.  Closes #83.
- ``HKCU\Software\Classes\AppUserModelId\PlaudTools.TrayApp`` now includes a
  ``CustomActivator`` value wiring every PlaudTools toast to the COM activator
  above.  The CLSID keys are removed on uninstall.
- ``comtypes>=1.4`` added to the ``tray`` optional-dependency group and to the
  PyInstaller hidden-imports list.

### Changed

- Update-available notification switched from ``pystray.icon.notify()``
  (``Shell_NotifyIcon`` balloon) back to the WinRT/PowerShell
  ``CreateToastNotifier`` path so that ``CustomActivator`` is honoured on
  click.
- Toast messages updated: "click here to sign in again" / "click here to
  install" instead of directing users to the tray menu.

### Fixed

- ``SessionStore._get_password_with_retry`` now retries once on a transient
  ``None`` result in addition to exceptions.  Observed in production
  (post-v0.2.5): ``keyring.get_password`` returned ``None`` while the entry
  existed; a diagnostic call 50 ms later returned the same session with 299
  days remaining.  Two consecutive ``None`` results are still treated as a
  genuine absent entry; the retry adds at most 100 ms to the signed-out path.

## [0.2.5] - 2026-05-22

Fixes the update notification introduced in v0.2.4, which was silently dropped
by Windows because the ``PlaudTools.TrayApp`` AUMID was not registered as a
COM-activatable server.

### Fixed

- Update notifications now actually appear.  Switched from the
  winrt/PowerShell ``CreateToastNotifier`` path (which Windows 11 silently
  drops for unpackaged apps without full COM registration) to pystray's
  ``icon.notify()`` (``Shell_NotifyIcon``), which uses the already-running
  tray icon and requires no AUMID registration.  The PowerShell toast path is
  retained as a fallback if pystray notify raises.

### Added

- Tray now registers ``HKCU\Software\Classes\AppUserModelId\PlaudTools.TrayApp``
  at startup (``DisplayName`` + ``IconUri``).  This is the prerequisite for the
  COM click-to-install follow-on (#83) and makes the existing session-expired
  toast path viable on Windows 11.

## [0.2.4] - 2026-05-22

### Added

- Tray now shows a Windows toast notification when an update is detected, and
  again on each subsequent startup while the update remains uninstalled.
  Previously the tray menu and home window updated silently, so users only saw
  the new version if they happened to open the tray menu.  The toast fires via
  the existing winrt/PowerShell fallback path used by session-expired
  notifications.  Within a single session the same version is only toasted
  once to avoid repetition during the 20–28 h re-check interval; a fresh
  startup always toasts if an update is waiting.  Clicking the toast is not
  yet actionable — see #83 for the COM activation follow-on.

## [0.2.3] - 2026-05-22

A two-bug patch release shipped within an hour of v0.2.2, driven by the very
first diagnostic ``mcp.log`` / enriched ``session_expired`` payload that
v0.2.2 captured in real-world use.

### Fixed

- ``SessionStore._load_from_keyring`` swallowed transient
  ``keyring.get_password`` exceptions and returned ``None``.  The MCP server
  then treated that ``None`` as ``no_session`` and surfaced a sign-in prompt
  to the user — even though the very next keyring read returned the same
  session cleanly (caught in the v0.2.2 diagnostic: ``store_source='keyring'
  days_until_expiry=299 token_typ='UT'`` immediately after a ``no_session``
  fire).  Windows Credential Manager has occasional transient failures
  under load.  ``_get_password_with_retry`` now retries once on exception
  with a 100 ms backoff before falling back to the file store.  Clean
  ``None`` payloads (legitimate "no entry exists") still propagate
  immediately so signed-out states aren't slowed.  Regression coverage in
  ``tests/test_auth.py``. (#81, partial fix for #80)
- ``_setup_mcp_logging`` used ``logging.basicConfig`` which is documented
  as a no-op when the root logger already has handlers.  The frozen
  plaud-mcp wrote its mcp.log banner fine; the pip-installed plaud-mcp
  v0.2.2 did not, because something in the pip-launch import chain
  configured a root handler first.  Attach the rotating file handler
  directly via ``logging.getLogger().addHandler(handler)``; pre-existing
  handlers are preserved, not replaced.  Regression coverage in
  ``tests/test_server.py``. (#81, partial fix for #80)

## [0.2.2] - 2026-05-22

A bundle-correctness and observability release shaking out three issues that
surfaced during the v0.2.1 in-app upgrade flow.

### Fixed

- In-app updater would silently abort and leave the user stranded with no tray
  running when `Expand-Archive` hit a locked DLL (Claude Desktop respawning
  `plaud-mcp.exe` mid-extraction is the common trigger).  `update.ps1` now
  retries the scoped MCP kill with respawn detection (`MaxAttempts=8`,
  `StableMs=500`), writes a structured failure sentinel to `%TEMP%` on any
  abort, restarts the tray from a `finally` block so the user is never left
  without a tray, and surfaces the failure as a tkinter `messagebox.showerror`
  on next launch — pointing at the transcript log that the rewritten script
  now keeps in `%TEMP%\plaud_update_<TrayPid>.log`.  The dispatcher path is
  cleaned up via an explicit `-DispatcherPath` parameter rather than the
  self-deleting `Remove-Item $MyInvocation.MyCommand.Path` line that was
  itself a hazard.  Regression coverage in `tests/test_ps1_templates.py`. (#76, closes #75)
- `tray/toasts.py` was attempting to import `winrt` on every toast call and
  catching the `ModuleNotFoundError` at DEBUG level, which produced a
  multi-line traceback in `tray.log` for every notification on the shipped
  bundle (which doesn't ship `winrt`).  Detection now happens once at module
  load via `_WINRT_AVAILABLE`; the per-call helpers `_show_winrt_toast` and
  `_show_powershell_toast` are silent on the expected "not installed" path
  and only log when an installed `winrt` blows up at runtime.  Regression
  coverage in `tests/test_tray_first_run.py` and `tests/test_mcp_error_codes.py`. (#77)

### Added

- MCP server now writes a rotating log to `%LOCALAPPDATA%\PlaudTools\mcp.log`
  (mirrors the tray log path).  Without this, every `logging.*` call inside
  the MCP code path went nowhere unless the parent client captured stderr —
  Claude Desktop did, Codex did not, and neither persisted across sessions,
  which made the recurring "session expired" toast in #78 impossible to
  diagnose.  `_setup_mcp_logging` is wired into `server.main()` after argparse
  so `--version` stays side-effect-free. (#79, partial fix for #78)
- `session_expired` events in `events.jsonl` and the corresponding MCP/tray
  log lines now carry safe diagnostic metadata: `store_source` (env / keyring
  / file / missing), `env_token_present`, `mcp_pid`, `mcp_version`, plus
  `region`, `token_typ`, and `days_until_expiry` when a session is loadable.
  Token bytes never appear.  The tray log line changes from "session_expired
  event received from MCP" to one that includes all keys, sorted for stable
  diff-able output via the extracted `_format_session_expired_diag` helper.
  Regression coverage in `tests/test_mcp_error_codes.py` and
  `tests/test_tray_correctness.py`. (#79, partial fix for #78)

## [0.2.1] - 2026-05-22

A small follow-up release covering two install/session correctness fixes
that landed after v0.2.0.

### Fixed

- `install.ps1` was writing the HKCU autostart registry value under the
  name `PlaudTools` (no space), while the tray reads/writes under
  `_AUTOSTART_NAME = APP_NAME = "Plaud Tools"` (with a space).  Every
  fresh install left the tray reporting "missing autostart" in
  HomeWindow's setup-failures banner, and clicking Repair wrote a
  *second* Run entry under the correct name — so users ended up with
  both keys firing on login.  install.ps1 now writes the correct name
  and also strips the legacy `PlaudTools` value on every run so users
  who upgraded through the buggy script get auto-cleaned the next time
  they reinstall.  Regression coverage in
  `tests/test_tray_env.py` pins both behaviors against the Python
  `APP_NAME` constant. (#73)
- MCP server constructed a fresh `SessionManager(store)` on every tool
  call from inside `get_client`, defeating the in-memory keyring cache
  added in v0.1.22 (#43) and forcing the 30-day buffer check to
  re-validate from cold state every call.  `_make_server` now builds
  one `SessionManager` per process and reuses it across all
  `get_client` invocations.  Regression coverage in
  `tests/test_server.py` pins the singleton. (#74)

### Added

- `SessionStore._save_to_keyring`, `_load_from_keyring`, and
  `_load_keyring_module` now log a `WARNING` with `exc_info` on every
  silent-fallback path.  The prior bare `except Exception: return False`
  made "saved keyring OK but session is gone next launch" symptoms
  impossible to diagnose from `tray.log`.  We still fall back to the
  file store on failure — just no longer in silence.  Regression
  coverage in `tests/test_auth.py`. (#74)

## [0.2.0] - 2026-05-22

The v0.2.0 milestone consolidates the bundle/install/MCP-stability cycle. The
patch releases on the v0.1.x line (v0.1.20–v0.1.22) shipped the user-visible
work incrementally; v0.2.0 promotes the cumulative set and lands two final
internal-quality changes that close out the milestone:

### Changed

- Tray code reorganized: the 2,127-line `tray_app.py` is split into focused
  submodules under `src/plaud_tools/tray/` (`app`, `setup`, `updater`,
  `uninstaller`, `background`, `icons`, `toasts`, plus a `windows/` package
  for `LoginWindow`, `WizardWindow`, and `HomeWindow`). `tray_app.py` is now a
  ~250-line compatibility shim that re-exports every public symbol the rest
  of the codebase and tests rely on; external imports
  (`from plaud_tools.tray_app import main`) continue to work unchanged. (#38)

### Removed

- Dead code: `_fetch_transcript` private method on `PlaudClient`, the
  `build_read_handlers` alias in `mcp.py`, the unreachable `return ""` after
  `sys.exit(...)` in CLI `update`, and the redundant client rebuild in CLI
  `ping`. (#39)

### Internal

- Shared query helpers (`_parse_isoish`, `_filter_recordings`,
  `_summarize_recording`) deduplicated into a new `plaud_tools/query.py`
  module; previously the CLI and MCP layers each carried their own copies
  that had drifted in subtle ways (parameter naming, sort order, unfiled-
  filter semantics). Both call sites now import from `query.py` and the
  reconciled implementation supports both prior conventions. (#39)
- CLI `transcript` subcommand handler is now explicit; the previous accidental
  fall-through is replaced by an `if args.command == "transcript"` branch plus
  an `AssertionError` for any unrecognized command so future subcommands fail
  loudly when added without a handler. (#39)
- `transcribe_and_summarize` no longer computes `utcoffset()` twice. (#39)
- `_acquire_instance_lock` carries an inline comment explaining why the
  `Global\` named-event prefix is required (cross-session activation per the
  v0.1.18 single-instance fix). (#39)

### Milestone summary (work shipped during the v0.2.0 cycle)

For full detail see the v0.1.20–v0.1.22 sections below. Headline items:

- MCP: pagination (#30), structured error codes + `session_expired` tray
  toast (#33), split `delete_recording`/`rename_speaker` and `clear_folder`
  flag (#32), 7-tool description tighten (#30).
- Install: idempotent install-time tray setup (#23), `--repair`/`--force`
  switches with robust zip probe (#24), update/uninstall scripts shipped as
  bundle assets (#25), graceful scoped MCP shutdown (#22).
- Tray: first-run welcome toast and HomeWindow banner (#27), setup-failures
  banner (#46), log rotation + bounded `_test_connection` (#44), uninstall
  dialog polish + dangling AI-client config warning (#28).
- Client: `-302` region redirect now forwards request body on POST/PATCH/DELETE
  (#34), `PlaudApiError` carries structured fields (#42), `SessionManager`
  in-memory keyring cache (#43), bundled ffmpeg fallback for the CLI (#41).
- Diagnostics: `plaud-tools doctor` self-check command (#45).
- CI: bundle-smoke gate runs PyInstaller `--version` on every PR and before
  every release tag (#36).
- Tests: new lifecycle helper suite (#35), MCP tool-description golden
  snapshot (#37); coverage grew from ~270 to ~450 tests across the milestone.
- Build: UPX compression disabled across PyInstaller specs (#26).

## [0.1.22] - 2026-05-21

### Added

- Tray: `HomeWindow` now shows a yellow setup-failures banner when `_verify_env`
  reports any missing PATH, shell completions, or autostart entries; the banner
  transitions to green "Setup complete" and auto-dismisses on success, or shows
  the error and rebinds to open the log folder on failure. (#46)
- Install (`install.ps1`): `--repair` and `--force` switches plus a robust
  zip-layout probe that handles archives with or without a top-level directory.
  (#24)
- Install: setup helpers (PATH entry, PowerShell completions, autostart) are
  now idempotent and run at install time, not first launch. Stale `plaud.ps1`
  completion sourcing lines from older builds are stripped automatically. (#23)
- Install: `update.ps1` and `uninstall.ps1` are now shipped as bundle assets
  under `mcp/scripts/` instead of generated at runtime from string templates,
  which makes them auditable and code-signable. (#25)
- MCP: tool handlers now return structured `api_error` results with stable
  error codes (`session_expired`, `rate_limited`, `not_found`, `invalid_input`,
  `network`, `api_error`) instead of bare strings, and the tray shows a toast
  when a `session_expired` error is observed. (#33)
- CI: new `bundle-smoke` job on `windows-latest` that builds the PyInstaller
  bundle and runs `--version` on the frozen `plaud-tools.exe` and
  `plaud-mcp.exe`; the same smoke runs in `release.yml` before publishing. (#36)

### Changed

- Tray: `_test_connection` is bounded by a 15-second timeout via
  `_TEST_CONNECTION_TIMEOUT`; previously the call could hang the tray UI
  indefinitely on a slow Plaud API response. (#44)
- Tray uninstall dialog: uninstall buttons are now disabled while uninstall is
  in progress, and the dialog warns when AI-client configs still reference the
  installed paths after removal. (#28)

### Fixed

- Tray: `tray.log` now rotates via `RotatingFileHandler` (1 MB × 3 backups)
  instead of a single ever-growing `FileHandler`. (#44)
- MCP: `_call` no longer catches `RuntimeError` blindly; ffmpeg-not-found
  errors raised from `transcode_to_mp3` are now caught explicitly by
  `upload_recording` and surfaced as MCP error results. (#44)

### Performance

- Session: `SessionManager` now caches the loaded session in memory after the
  first keyring read, eliminating repeated keyring lookups on every API call.
  Cache is invalidated on `save()` and `clear()`. (#43)

### Tests

- New: `test_lifecycle_helpers.py` (433 tests) covering `_setup_ps_completions`,
  `_remove_ps_completions`, PATH setup/removal, and the bundled PS1 templates.
  (#35)
- New: `test_mcp_golden.py` golden-snapshot test pinning MCP tool descriptions
  to a JSON file under `tests/data/`. (#37)

## [0.1.21] - 2026-05-21

### Added

- `mcp_lifecycle.py` — scoped, graceful MCP child shutdown helper.
  `shutdown_mcp_children(install_dir)` kills only `plaud-mcp` processes
  whose executable path is inside the given install directory, attempts a
  graceful signal first (CTRL_BREAK on Windows, SIGTERM on POSIX), then
  polls until the process exits before force-killing after a configurable
  grace period (default 3 s). `mcp_shutdown_ps1_snippet(install_dir)` emits
  the equivalent PowerShell block for use in detached PS1 helpers. Both the
  update and uninstall PS1 generators now embed this snippet, replacing the
  previous blanket `Stop-Process -Name plaud-mcp -Force` and fixed
  `Start-Sleep -Seconds 2` race. `docs/adr/003-mcp-process-lifecycle.md`
  documents the tray↔MCP lifecycle contract. (#22)
- MCP `process_recording` accepts a `wait` mode: `none` returns immediately
  after the transcribe/summarize request is accepted, `transcript` waits only
  for transcript readiness, and `summary` preserves the previous blocking
  behavior. Thanks to first-time contributor @Baijack-star. (#31)
- First-run welcome: on first launch after `install.ps1`, a Windows toast
  notification appears explaining where the tray icon lives.  `HomeWindow`
  also shows a one-time blue banner directing the user to "Configure AI
  Agents…"; the banner is dismissed when that button is clicked.  The
  `plaud_just_installed.txt` sentinel is consumed immediately so neither
  surface repeats on subsequent launches.  Falls back gracefully when the
  toast API is unavailable. (#27)
- `plaud-tools doctor` — self-diagnosis CLI subcommand that prints a JSON
  document covering version, frozen/pip install mode, executable paths,
  session status (token masked), AI client MCP wiring, and the tray log
  path. (#45)
- MCP: `delete_recording` and `rename_speaker` are now top-level tools,
  separated from the generic `mutate_recording`. (#32)
- `PlaudApiError` now carries `http_status`, `plaud_code`, `plaud_msg`, and
  `raw_body` attributes when the API returns a structured error. Transport
  layer captures the error body before raising. (#42)

### Changed

- MCP `process_recording` now defaults to `wait="transcript"` so MCP clients
  do not block on long-running summary generation unless they explicitly
  request it. (#31)
- MCP `mutate_recording` enum is narrowed to `rename`, `trash`, `restore`,
  `move`; gains a `clear_folder: bool` flag that replaces the
  `folder_id="-"` sentinel. (#32)
- PyInstaller UPX compression disabled for `plaud-mcp.spec` and `plaud.spec`,
  matching the tray spec. (#26)

### Fixed

- `TrayApp._quit()` no longer calls `icon.stop()` synchronously on the
  tkinter main thread; the deadlock-prone path is replaced with a scheduled
  `root.destroy()` and a post-mainloop `icon.stop()`. (#22)

## [0.1.20] - 2026-05-21

### Changed

- `browse_recordings` MCP response is now `{"items": [...], "next_after": int|null}` — `next_after` is `null` when the page is short of `limit` and is the cursor to pass as `after` on the next call otherwise. (#30, #51)
- All 7 MCP tool descriptions tightened to one sentence each; total description token count reduced by ~37%. (#30, #51)
- README "Token & secrets" now correctly notes that plaud-tools surfaces a session-expired error when the Plaud token lapses and the user must re-run `plaud-tools login`; folder/file-tag semantics on MCP tools are clarified ("Folder ID (from `list_folders`)"). (#40, #50)

### Fixed

- `_request_json` now passes `body` through the `-302` region-redirect recursive retry, preventing POST/PATCH/DELETE requests from silently dropping their payload on a region mismatch. (#34, #48)
- Bundled CLI (`plaud-tools.exe`) can now transcode and upload `.wav`/`.m4a`
  files without ffmpeg on PATH. `_find_ffmpeg` falls back to the sibling
  `../mcp/ffmpeg.exe` when frozen and no ffmpeg is found beside the CLI exe. (#41, #49)

## [0.1.19] - 2026-05-21

### Fixed

- In-app update now kills `plaud-mcp.exe` before extracting the zip. The MCP
  process holds a file lock on `mcp/plaud-mcp.exe` while running; `Expand-Archive`
  threw a terminating error when it hit that locked file, leaving the zip
  in place, the PS1 script not self-deleted, and the installed binary unchanged.
  The update PS1 helper now mirrors the uninstall helper: it sends
  `Stop-Process -Name plaud-mcp -Force` after the tray exits and before
  extraction. The downloaded zip is also cleaned up after extraction.

## [0.1.18] - 2026-05-21

### Added

- Double-clicking `PlaudTools.exe` when the tray is already running now brings
  `HomeWindow` to the front. The second instance signals the running one via a
  named Windows event (`Global\PlaudToolsActivate`) and exits cleanly.
- `PlaudTools.exe` always opens `HomeWindow` on launch when signed in (or
  `LoginWindow` when not), so double-clicking the exe when it is not yet
  running also surfaces the UI immediately.
- Custom app icon applied to all tkinter title bars and the Windows taskbar
  (`SetCurrentProcessExplicitAppUserModelID`).
- Fresh install via `install.ps1` auto-opens `HomeWindow` after launch when
  credentials are already present.

### Fixed

- `UpdateDialog` no longer shows only a Close button when the background
  poller cached a `None` zip URL (race between poller startup and CI asset
  upload). The dialog now re-fetches and enables the install button once the
  asset is available.
- Uninstall helper no longer opens a blank cmd prompt window. Switched to a
  hidden PowerShell script, matching the in-app updater approach.
- `HomeWindow` "Check for Updates" button no longer stays grayed out after a
  manual check finds a new version.

## [0.1.17] - 2026-05-21

### Fixed

- Uninstall helper no longer opens a blank cmd prompt window. Switched from
  a `.bat` launched via `cmd /c start` to a hidden PowerShell script
  (`-WindowStyle Hidden`), matching the approach used by the in-app updater.

## [0.1.16] - 2026-05-21

### Fixed

- `HomeWindow` "Check for Updates" button no longer stays grayed out after a
  manual check finds a new version. The `_done` callback now calls
  `_refresh_update_btn()` on success, which re-enables the button as
  "Update available: vX.X.X — Install".
- Background update poller now refreshes the `HomeWindow` button in-place
  when it detects a new version while the window is already open, so the
  button updates without requiring the window to be closed and reopened.

## [0.1.15] - 2026-05-21

### Fixed

- In-app update now launches a hidden PowerShell script instead of a
  minimised cmd window, so no console window appears during extraction
  and relaunch.
- After a successful in-app update, the relaunched tray auto-opens
  HomeWindow with an "Updated to vX.X.X successfully." status message
  so users get clear confirmation the update completed.
- `HomeWindow` "Check for Updates" button now shows
  "Update available: vX.X.X — Install" and opens the UpdateDialog
  directly when the background poller has already detected a newer
  version, instead of being silently grayed out.

### Changed

- `pyproject.toml` is now the sole source of truth for the version.
  `plaud-tray.spec` reads it directly at build time and generates the
  PE VERSIONINFO resource itself; running `version_info.py` separately
  is no longer required. Build steps: `pip install -e . --no-deps` →
  `pyinstaller pyinstaller/plaud-tray.spec --noconfirm`.

## [0.1.14] - 2026-05-21

### Fixed

- In-app update bat helper now waits 2 seconds after the old tray
  process exits before launching the new exe. Without the delay the
  new process could start while the OS had not yet released the old
  process's single-instance mutex handle, causing the new exe to
  exit silently without ever appearing in the tray.

## [0.1.13] - 2026-05-21

### Changed

- `scripts/install.ps1` extraction step now uses a .NET `ZipFile` loop
  with the same inline `[===---]` progress bar as the download step.
  `Expand-Archive` rendered an ugly Windows Terminal overlay; the new
  approach is visually consistent end-to-end.
- In-app update bat helper now passes `$ProgressPreference='SilentlyContinue'`
  to its `Expand-Archive` call so the same overlay is suppressed during
  the self-update extraction step.
- `WizardWindow` (Configure AI Agents) cleaned up: removed the session
  header ("Signed in as…"), **Test Connection** button, **Sign out**
  button, and version footer. All of these now live exclusively on
  `HomeWindow`. The dialog title is updated to "Configure AI Agents"
  and the window is sized to fit its reduced content.

## [0.1.12] - 2026-05-21

### Added

- Tray `HomeWindow` — left-clicking the tray icon now opens a dashboard
  window instead of doing nothing. Contains: session header ("Signed in as
  {email}. Token valid for {N} days."), **Configure AI Agents…** (opens the
  existing `WizardWindow`), **Test Connection**, **Check for Updates**
  (runs the update check inline; auto-opens `UpdateDialog` if a newer
  version is found; disabled when the background poller has already
  detected an update), **Sign out**, and **Uninstall…**. Version footer
  matches the `WizardWindow` style.

### Fixed

- Tray `HomeWindow` button order corrected: Configure AI Agents → Test
  Connection → Check for Updates.
- `HomeWindow` window height increased to 400×420 so all buttons are
  fully visible without scrolling.
- `HomeWindow` "Uninstall…" no longer destroys `HomeWindow` before the
  `UninstallDialog` is shown, preventing accidental uninstalls when the
  window was too small to read button labels.
- Disabled UPX compression in `pyinstaller/plaud-tray.spec`. The
  UPX-compressed bootloader was triggering Windows Defender's
  `Trojan:Win32/Bearfoos.A!ml` ML heuristic, causing Defender to
  quarantine and delete `PlaudTools.exe` silently during normal use.

## [0.1.11] - 2026-05-21

### Added

- `plaud-tools update` CLI subcommand for pip users. Wraps
  `sys.executable -m pip install --upgrade plaud-tools` with inherited
  stdio for live pip output and propagates pip's exit code. Prints a
  trailing reminder that pipx, uv, and conda users should use their own
  upgrade command instead. (#10)
- `scripts/install.ps1` one-liner installer for bundle users. Resolves
  the latest GitHub release, downloads `PlaudTools.zip` to temp,
  extracts to `%LOCALAPPDATA%\Programs\PlaudTools\`, and launches
  `PlaudTools.exe`. Refuses to overwrite an existing install (points the
  user to the tray updater). No admin elevation required. `docs/INSTALL.md`
  now leads with the one-liner; manual zip extraction is retained as the
  advanced path. (#13)
- Tray in-app updater. When an update is available the tray now shows an
  `UpdateDialog` with current/available versions and an "Install update
  and restart" button. The button downloads `PlaudTools.zip` with live
  byte-count progress, writes a `.bat` helper that waits for the tray
  PID to exit, expands the zip over the install directory, relaunches
  `PlaudTools.exe`, and self-deletes. Download failures re-enable the
  button with an error label. In dev mode the install action is
  unavailable; the existing browser-fallback menu item is preserved.
  `_check_for_update` now also returns the zip asset URL. (#14)
- Tray uninstaller. New "Uninstall…" tray menu item opens a checklist
  dialog with six items: remove from user PATH, remove autostart
  registry key, remove PowerShell profile sourcing lines, delete install
  directory (default checked); delete session/credentials, delete log
  files (default unchecked). Install directory deletion uses a `.bat`
  helper that waits on the tray PID, removes the directory, and
  self-deletes — Windows cannot remove a running `.exe` in place. In dev
  mode the install-dir step is skipped with a log warning. (#12)

### Changed

- Tray update check is now wake-aware with jittered cadence. The
  fire-and-forget `_poll_update` call is replaced by `_update_poll_loop`
  which runs the first check immediately, then sleeps in 5-minute
  chunks comparing wall-clock elapsed time against a random
  `[20h, 28h]` interval (re-rolled per check). Wall-clock comparison
  catches checks missed during laptop sleep within 5 minutes of waking;
  the jitter spreads GitHub API hits across the user fleet. (#11)
- Tray log directory moved from `%LOCALAPPDATA%\Plaud\` to
  `%LOCALAPPDATA%\PlaudTools\` so we no longer share a directory with
  the official Plaud desktop app. `_open_log_folder` updated to match.
  (#9)

## [0.1.10] - 2026-05-19

### Fixed

- Python 3.11 / 3.10 syntax error in `client.py`: a nested f-string reusing
  the same quote type is only valid in Python 3.12+. Extracted the inner
  expression to a local variable so all supported Python versions parse
  correctly.
- `release.yml` publish job now explicitly declares `contents: read` alongside
  `id-token: write`. When a job overrides `permissions`, all unlisted
  permissions default to `none`; the omission caused `actions/checkout` to
  fail with "repository not found" on the first tag push.

## [0.1.9] - 2026-05-19

### Added

- `CONTRIBUTING.md` covering dev setup, the `PLAUD_LIVE_READS=1` live-test
  gate, branching, and the GitHub Issues tracker.
- `.github/` issue and pull request templates: `bug_report.md`,
  `feature_request.md`, `config.yml` (blank issues disabled, security
  contact link), and `PULL_REQUEST_TEMPLATE.md`.
- `.github/workflows/ci.yml` running `pytest -q` on every PR and push to
  `master` across a 3×2 matrix (Python 3.11/3.12/3.13 × windows-latest /
  ubuntu-latest, `fail-fast: false`).
- `publish` job in `.github/workflows/release.yml` that builds the sdist and
  wheel and uploads them to PyPI via Trusted Publishing (OIDC) on every `v*`
  tag push. Depends on the existing `build` job and uses the `pypi`
  environment.
- CI status badge in `README.md`.

### Changed

- Migrated the issue tracker from local markdown files under `docs/issues/` to
  GitHub Issues at https://github.com/massive-value/plaud-tools/issues. Agent
  conventions in `CLAUDE.md` and `docs/agents/issue-tracker.md` updated to
  match.
- Rewrote `README.md` to describe the current Python package — alpha and
  trademark disclaimers, `pip install plaud-tools` quickstart, the 7-tool MCP
  surface, and `plaud-tools` / `pt` / `plaud-mcp` / `plaud-tray` entry
  points. Dropped the stale TypeScript / `npm` / `tsx` / 18-tool sections.
- `docs/INSTALL.md`: removed an internal employer reference from the
  intro and expanded the MCP tools table to all 7 tools.
- `CLAUDE.md`: corrected the stale "5 tools" claim for `mcp.py` to reflect
  the actual 7-tool surface (`browse`, `get`, `mutate`, `upload`, `process`,
  `list_folders`, `merge_recordings`).
- `.gitignore`: narrowed the blanket `.claude/` ignore to
  `.claude/settings.local.json` and `.claude/worktrees/` so shareable
  project settings can be tracked.

### Removed

- `docs/python-rewrite-status.md` — superseded by the new README and
  CONTRIBUTING.md.

### Fixed

- `tests/test_ai_clients.py` no longer hard-codes a personal Windows
  username in the sample MCP exe path.

## [0.1.8] - 2026-05-19

### Added

- `wait_for_summary()` on `PlaudClient`. `process_recording` and the
  non-detach upload path now wait for summary completion after transcription
  finishes.
- `--skip-summary` flag on the CLI `upload` command for transcript-only
  workflows.
- ISO 8601 string support for `--start-time` on the CLI and `start_time` on
  the MCP `upload_recording` tool.
- `plaud dump <id>` CLI command for raw `/file/detail` debug inspection.

### Fixed

- `body_decoded` bug in `_fetch_summary_from_data_link` — now correctly uses
  `response.text()`.
- `_extract_inline_summary` is more robust: handles `dict` `data_content`,
  tries multiple key names, and falls back to `data_type` matching when
  `data_id` does not find the item.
- CLI `summary` command now passes `include_summary=True` so the data-link
  fetch is actually attempted.

## [0.1.7] - 2026-05-19

### Added

- `--version` flag on the CLI.
- PATH setup helper and shell completions for bash and PowerShell, installed
  alongside the CLI.
- `pt` short alias as a second CLI entry point.

### Changed

- Renamed the primary CLI entry point from `plaud` to `plaud-tools`. The
  PyInstaller specs, tray app, and install docs have been updated to match.

### Fixed

- Release workflow updated for the `plaud-tools` rename and the new
  `pt.cmd` shim.

## [0.1.6] - 2026-05-19

### Fixed

- Frozen builds now bundle `dist-info` metadata so the tray version footer
  renders the real version instead of `v0.0.0+dev`. `copy_metadata('plaud-tools')`
  is now applied to all three PyInstaller specs.
- Frozen `plaud.exe` no longer crashes at startup with
  `attempted relative import with no known parent package`. A new
  `scripts/plaud_entry.py` wrapper mirrors the existing
  `plaud_mcp_entry.py` / `plaud_tray_entry.py` pattern.

[Unreleased]: https://github.com/massive-value/plaud-tools/compare/v0.14.3...HEAD
[0.14.3]: https://github.com/massive-value/plaud-tools/compare/v0.14.2...v0.14.3
[0.14.2]: https://github.com/massive-value/plaud-tools/compare/v0.14.1...v0.14.2
[0.14.1]: https://github.com/massive-value/plaud-tools/compare/v0.14.0...v0.14.1
[0.14.0]: https://github.com/massive-value/plaud-tools/compare/v0.13.1...v0.14.0
[0.13.1]: https://github.com/massive-value/plaud-tools/compare/v0.13.0...v0.13.1
[0.13.0]: https://github.com/massive-value/plaud-tools/compare/v0.12.1...v0.13.0
[0.12.1]: https://github.com/massive-value/plaud-tools/compare/v0.12.0...v0.12.1
[0.12.0]: https://github.com/massive-value/plaud-tools/compare/v0.11.0...v0.12.0
[0.11.0]: https://github.com/massive-value/plaud-tools/compare/v0.10.1...v0.11.0
[0.10.1]: https://github.com/massive-value/plaud-tools/compare/v0.10.0...v0.10.1
[0.10.0]: https://github.com/massive-value/plaud-tools/compare/v0.9.0...v0.10.0
[0.9.0]: https://github.com/massive-value/plaud-tools/compare/v0.8.2...v0.9.0
[0.8.2]: https://github.com/massive-value/plaud-tools/compare/v0.8.1...v0.8.2
[0.8.1]: https://github.com/massive-value/plaud-tools/compare/v0.8.0...v0.8.1
[0.8.0]: https://github.com/massive-value/plaud-tools/compare/v0.7.1...v0.8.0
[0.7.1]: https://github.com/massive-value/plaud-tools/compare/v0.7.0...v0.7.1
[0.7.0]: https://github.com/massive-value/plaud-tools/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/massive-value/plaud-tools/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/massive-value/plaud-tools/compare/v0.4.1...v0.5.0
[0.4.1]: https://github.com/massive-value/plaud-tools/compare/v0.4.0...v0.4.1
[0.4.0]: https://github.com/massive-value/plaud-tools/compare/v0.3.4...v0.4.0
[0.3.4]: https://github.com/massive-value/plaud-tools/compare/v0.3.3...v0.3.4
[0.3.3]: https://github.com/massive-value/plaud-tools/compare/v0.3.2...v0.3.3
[0.3.2]: https://github.com/massive-value/plaud-tools/compare/v0.3.1...v0.3.2
[0.3.1]: https://github.com/massive-value/plaud-tools/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/massive-value/plaud-tools/compare/v0.2.11...v0.3.0
[0.2.11]: https://github.com/massive-value/plaud-tools/compare/v0.2.10...v0.2.11
[0.2.10]: https://github.com/massive-value/plaud-tools/compare/v0.2.9...v0.2.10
[0.2.9]: https://github.com/massive-value/plaud-tools/compare/v0.2.8...v0.2.9
[0.2.8]: https://github.com/massive-value/plaud-tools/compare/v0.2.7...v0.2.8
[0.2.7]: https://github.com/massive-value/plaud-tools/compare/v0.2.6...v0.2.7
[0.2.6]: https://github.com/massive-value/plaud-tools/compare/v0.2.5...v0.2.6
[0.2.5]: https://github.com/massive-value/plaud-tools/compare/v0.2.4...v0.2.5
[0.2.4]: https://github.com/massive-value/plaud-tools/compare/v0.2.3...v0.2.4
[0.2.3]: https://github.com/massive-value/plaud-tools/compare/v0.2.2...v0.2.3
[0.2.2]: https://github.com/massive-value/plaud-tools/compare/v0.2.1...v0.2.2
[0.2.1]: https://github.com/massive-value/plaud-tools/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/massive-value/plaud-tools/compare/v0.1.22...v0.2.0
[0.1.22]: https://github.com/massive-value/plaud-tools/compare/v0.1.21...v0.1.22
[0.1.21]: https://github.com/massive-value/plaud-tools/compare/v0.1.20...v0.1.21
[0.1.20]: https://github.com/massive-value/plaud-tools/compare/v0.1.19...v0.1.20
[0.1.19]: https://github.com/massive-value/plaud-tools/compare/v0.1.18...v0.1.19
[0.1.18]: https://github.com/massive-value/plaud-tools/compare/v0.1.17...v0.1.18
[0.1.17]: https://github.com/massive-value/plaud-tools/compare/v0.1.16...v0.1.17
[0.1.16]: https://github.com/massive-value/plaud-tools/compare/v0.1.15...v0.1.16
[0.1.15]: https://github.com/massive-value/plaud-tools/compare/v0.1.14...v0.1.15
[0.1.14]: https://github.com/massive-value/plaud-tools/compare/v0.1.13...v0.1.14
[0.1.13]: https://github.com/massive-value/plaud-tools/compare/v0.1.12...v0.1.13
[0.1.12]: https://github.com/massive-value/plaud-tools/compare/v0.1.11...v0.1.12
[0.1.11]: https://github.com/massive-value/plaud-tools/compare/v0.1.10...v0.1.11
[0.1.10]: https://github.com/massive-value/plaud-tools/compare/v0.1.9...v0.1.10
[0.1.9]: https://github.com/massive-value/plaud-tools/compare/v0.1.8...v0.1.9
[0.1.8]: https://github.com/massive-value/plaud-tools/compare/v0.1.7...v0.1.8
[0.1.7]: https://github.com/massive-value/plaud-tools/compare/v0.1.6...v0.1.7
[0.1.6]: https://github.com/massive-value/plaud-tools/compare/v0.1.5...v0.1.6
