# `plaud-tools` CLI reference

`plaud-tools` is the human-facing terminal entry point. `pt` is a short alias for the same tool — every command below works with either name.

```
plaud-tools --version
plaud-tools --help
plaud-tools <subcommand> --help
```

All read commands return JSON. The output is suitable for piping into `jq` or capturing for scripts.

## Exit codes

Errors go to stderr, keeping stdout clean for piping. The exit code tells a
script *why* it failed without having to match on the message:

| Code | Meaning | What a script should do |
|---|---|---|
| `0` | Success | — |
| `1` | Invalid arguments, recording not found, or an unclassified error | Fail; the message is on stderr |
| `2` | Authentication failed — no session, expired session, or HTTP 401 | For password sessions, run `plaud-tools refresh`; for Web sessions, run `plaud-tools session web`; for Desktop sessions, open Plaud Desktop |
| `3` | Transient network or server error (connection failure, 429, 5xx) | Retry with backoff |
| `4` | Timed out waiting on a job that is **still running** on Plaud's side | Poll with `status <id>` rather than re-running the command |

Code `4` matters for the long-running commands (`transcribe --wait`, `merge`,
`trim`, `upload`, `resummarize`, `add-note`): the work has not failed, it just outlived the client-side wait.
Re-running the command would start a *second* job.

One wrinkle: a malformed command line exits `2` as well, because that is
argparse's own convention for a usage error. A usage message on stderr
distinguishes it from an auth failure.

Two more outside the `0`-`4` taxonomy: Ctrl+C mid-command exits `130`, the
conventional shell code for SIGINT. Piping into something that closes early
(`plaud-tools list | head`) exits `0` — the command did its job; the reader
just stopped listening — instead of a broken-pipe traceback.

---

## Sign-in and session

### `login`

```
plaud-tools login --email you@example.com --region us
```

Prompts for your Plaud password and stores the resulting access token in your OS keyring. On Windows, a DPAPI-encrypted shadow copy is also written to `%LOCALAPPDATA%\PlaudTools\session.dat` so the token can still be read if the Credential Manager is having a bad day; a plaintext file at `%LOCALAPPDATA%\PlaudTools\session.json` (macOS/Linux: your platform's per-user data directory) is the last-resort fallback, used only when both the keyring and DPAPI are unavailable. `--region` is `us` or `eu`; if you pick the wrong one, the client auto-detects and switches on the first API call.

Accounts created with Google cannot add email/password sign-in later, according to [Plaud's current sign-in rules](https://support.plaud.ai/hc/en-us/articles/63429904519065-Sign-in-methods-for-v4-0-x-or-later). Use `session web` or `session desktop` on Windows.

### `session web` (Windows)

Create a separate Chrome profile, then sign in to [Plaud Web](https://web.plaud.ai/) with Google in that profile. Open [Plaud's refresh URL](https://api.plaud.ai/auth/refresh-user-token) in the same profile, then in Chrome DevTools open **Application → Cookies → `https://api.plaud.ai`** and find the `pld_ut` and `pld_urt` cookies. (For regional accounts, the API cookie host may differ.) Run this command in a local terminal and paste each cookie **value** into its hidden prompt:

```powershell
plaud-tools session web
```

Do not paste the cookies into chat, command arguments, or a repository file. Keep the separate Chrome profile closed after import so it does not refresh the same `pld_urt` independently. PlaudTools stores the imported pair in a DPAPI-encrypted file and renews its own user and workspace tokens. The Plaud Desktop app is not needed afterward. When the refresh token expires or Plaud revokes the session, repeat the import with a fresh Google sign-in. `session clear` removes PlaudTools' copy.

### `session desktop` (Windows)

```powershell
plaud-tools session desktop
```

Sign in to Plaud Desktop with Google (or another supported method) first. This command selects Desktop's current workspace session for the CLI, MCP server, and tray. PlaudTools reads Desktop's encrypted workspace token when needed; it does not use its refresh tokens, modify Desktop's files, or copy the token into PlaudTools' credential store. Desktop must stay signed in and run periodically to renew its workspace token. If Desktop signs out or its token expires, open Desktop and sign in again. `session clear` stops using Desktop without signing out of it.

The `PLAUD_DESKTOP_SESSION=1` environment variable also selects this mode for one process without changing the saved mode. An active Web session takes precedence over Desktop mode; `PLAUD_ACCESS_TOKEN` takes precedence over both.

### `refresh`

```
plaud-tools refresh
plaud-tools refresh --email you@example.com --region us
```

Re-authenticates a password session using the email/region already saved (no need to retype them) and prompts for the password. This is a full credential re-auth, just without retyping email/region. `--email` and `--region` override the stored values if given. For Web mode, run `session web` with fresh cookies; for Desktop mode, open Plaud Desktop.

**Avoid `--password` in scripts.** Passing `--password` on the command line exposes it via process listings (`ps`, Task Manager) and shell history. Omit the flag to be prompted securely instead. For scripting and CI, use the safer alternatives described below.

### `session show`

```
plaud-tools session show
```

Prints the stored email, region, masked token, source, and days until expiry. Use this to debug session-loading issues. Pass `--show-token` to print the full token (handle with care).

For Web sessions, `days_until_expiry` refers to the refresh token; the shorter-lived workspace token is renewed automatically.

`source` is one of:

| Source | Meaning |
|---|---|
| `env` | `PLAUD_ACCESS_TOKEN` (see below) — never persisted |
| `web` | Independently renewable Plaud Web session in a Windows DPAPI-encrypted file |
| `desktop` | Current Plaud Desktop workspace token (Windows only) |
| `keyring` | OS credential store (Windows Credential Manager, macOS Keychain, ...) |
| `legacy_keyring` | Found under the predecessor tool's keyring entry and migrated on the spot |
| `dpapi_file` | Windows DPAPI-encrypted shadow file, used when the keyring read failed |
| `file` | Plaintext fallback file, used when both the keyring and DPAPI are unavailable |
| `missing` | No session found anywhere |

### `session set`

```
plaud-tools session set --token <token> --region us --email you@example.com
```

Write a session entry without going through `login`. Useful for CI or for transferring a session between machines. Like `login`, this goes through the keyring/DPAPI/file fallback chain above; the output's `source` field says where it actually landed, and `path` is only included when that source has one (`dpapi_file` or `file` — `keyring` has none to report).

### `session clear`

```
plaud-tools session clear
```

Removes the stored session from the keyring, the DPAPI shadow file, the Web session file, and the plaintext file store, and stops using Web and Desktop modes. It does not sign out of Plaud Web or Plaud Desktop.

### Environment variable injection

```
PLAUD_ACCESS_TOKEN=<token> PLAUD_REGION=us plaud-tools list
```

Both the CLI and `plaud-mcp` server honour `PLAUD_ACCESS_TOKEN` and `PLAUD_REGION` — they take precedence over any stored session and are never written to disk.

### Recommended scripting and CI auth paths

When automating `plaud-tools` in scripts or CI pipelines, avoid `login --password`: the password is visible in process listings and shell history. Use one of these safer alternatives instead:

**Environment variable (one-shot or ephemeral):**

```
PLAUD_ACCESS_TOKEN=<token> PLAUD_REGION=us plaud-tools list
```

The token is injected per-invocation and never stored.

**Stored session without a password (persistent):**

```
plaud-tools session set --token <token> --region us --email you@example.com
```

Writes a session entry directly to the keyring / file store without going through `login` at all. Obtain a token by running `plaud-tools login` interactively once and then copying it with `plaud-tools session show --show-token`.

---

## Browsing recordings

### `list`

```
plaud-tools list
plaud-tools list --limit 10
plaud-tools list --since 2025-01-01 --until 2025-02-01
plaud-tools list --query "tax planning"
plaud-tools list --folder-id <folder-id>
plaud-tools list --unfiled
```

Defaults to 20 most recent recordings. `--since` and `--until` accept ISO 8601 dates (`2025-01-01`) or datetimes (`2025-01-01T09:30`) — no relative offsets like `7d`. `--query` is case-insensitive substring matching against titles. `--folder-id` includes recordings in that folder's subfolders; each result's `folder_id` shows the exact folder it is in.

`--all` returns every matching recording instead of one page. `--all` and `--limit` can't be combined. `search` and `trash --list` take `--all` too. Every listing reads your whole library from Plaud in one request and filters it locally, so a filter never misses an older recording.

```
plaud-tools list --all --folder-id <folder-id> > recordings.json
```

### `search`

```
plaud-tools search "henderson account"
plaud-tools search "tax" --since 2025-01-01
```

Shorthand for `list --query QUERY` — identical filtering, just with `query` as a positional argument instead of a flag. No separate ranking.

Add `--content` to search what was said instead of titles:

```
plaud-tools search --content "rollover"
plaud-tools search --content "roth conversion" --since 2026-01-01 --until 2026-03-31
```

This uses Plaud's own full-text search over transcripts and summaries. Each result has a `snippet` around the hit, a `source` (`transcript` or `summary`), and `start_ms`, the hit's position in the audio (transcript hits only). Results come best match first. Plaud stems words ("retire" also finds "retirement") and does not match exact phrases.

Plaud returns 20 matches at most. If you get exactly 20, older or less relevant recordings may match too. Narrow `--since`/`--until` to see them. `--folder-id` and `--unfiled` don't work with `--content`.

### `show`

```
plaud-tools show <recording-id>
```

Compact summary: title, date, duration, folder, speakers.

### `detail`

```
plaud-tools detail <recording-id>
plaud-tools detail <recording-id> --include-transcript
```

Lower-level dump of the recording's API fields. Always includes the AI summary (`null` if none exists yet). Use `--include-transcript` to also fetch the linked transcript content. `transcript` is `null` when the recording has no transcript, and `""` only when it has one that is empty.

### `transcript`

```
plaud-tools transcript <recording-id>
plaud-tools transcript <recording-id> --polish
plaud-tools transcript <recording-id> --segments
```

Prints the full transcript text. By default this is the raw diarized transcript.

`--polish` returns Plaud's AI-cleaned pass instead — filler words removed and
punctuation repaired, with the same speakers and timestamps. Not every recording
has one; when it's missing the command errors and names the blocks that are
available rather than printing nothing.

`--segments` prints JSON instead of text, with one record per utterance and a
fingerprint of the whole transcript:

```json
{
  "recording_id": "<recording-id>",
  "transcript_block": "transaction",
  "utterance_count": 2,
  "fingerprint": "sha256:9f2c...",
  "segments": [
    {"index": 0, "speaker": "Speaker 1", "text": "Morning, let's start.", "start_ms": 1510, "end_ms": 11430},
    {"index": 1, "speaker": "Speaker 2", "text": "Sounds good.", "start_ms": 11430, "end_ms": null}
  ]
}
```

`start_ms`/`end_ms` are milliseconds from the start of the recording, as Plaud
sent them. They are `null` when Plaud sent none. `index` counts utterances from
0 and matches the MCP `get_recording` `transcript_segments` indexes. The
fingerprint is a SHA-256 of the transcript content (not a Plaud revision
number), so any edit changes it. Indexes stay valid only while the fingerprint
stays the same; after an edit, re-export.

Note that the editing commands (`rename-speaker`, `correct-transcript`) always
operate on the raw transcript, whichever block you read.

#### Exporting transcripts from a script

Redirect stdout to a file. Output is UTF-8 on every platform, including a
Windows console redirect, and errors go to stderr, so the file holds only the
transcript.

```
plaud-tools transcript <recording-id> > meeting.txt
plaud-tools transcript <recording-id> --segments > meeting.json
```

| Outcome | Exit code | stdout |
|---|---|---|
| Transcript exported | `0` | The transcript |
| Transcript exists but is empty | `0` | Empty |
| No transcript yet, or `--polish` with no polished block | `1` | Empty (reason on stderr) |
| Unknown recording ID | `1` | Empty |
| Session expired | `2` | Empty |
| Network or Plaud server error, including a failed transcript download | `3` (or `1` for a non-retryable HTTP error) | Empty |

To export a whole folder, list it with `--all` and loop over the IDs:

```
plaud-tools list --all --folder-id <folder-id> | jq -r '.[].id' |
  while read -r id; do plaud-tools transcript "$id" --segments > "$id.json" || echo "failed: $id" >&2; done
```

### `summary`

```
plaud-tools summary <recording-id>
```

Prints the AI-generated summary if one exists (`null` for recordings that haven't been processed yet) and `extra_notes`, the recording's other summaries as `{note_id, name, content}`. Plaud's citation links read as `[2:05]` timestamps and the image and highlight card markup is dropped; `--raw` prints Plaud's markdown unchanged. `detail` takes the same `--raw` flag.

### `audio`

```
plaud-tools audio <recording-id>
plaud-tools audio <recording-id> -o meeting.mp3
plaud-tools audio <recording-id> -o ./downloads/
```

Without `-o`, prints a temporary download URL for the recording's audio plus its
lifetime in seconds. **The URL expires after one hour** — don't store it or reuse
it later in a script; ask for a fresh one.

With `-o`, downloads the audio to that path instead. Pass a directory to save it
there as `<recording-id>` plus the audio's own extension (`.mp3` or `.ogg`). Errors if Plaud has no audio for the recording,
which usually means it hasn't finished syncing from the device.

### `export`

```
plaud-tools export <recording-id>
plaud-tools export <recording-id> -f pdf -o ./meetings/
plaud-tools export <recording-id> -f docx --no-timestamps -o "Annual Review.docx"
```

Saves the whole transcript as a file and prints its path, byte size, SHA-256
and the transcript fingerprint. It doesn't print the transcript itself.

`-f/--format` picks the file type. `json` (the default) is the archive format
described in [transcript-export.md](transcript-export.md). `txt`, `srt`, `docx`
and `pdf` are the same files the Export button in Plaud's web app makes,
rendered by Plaud.

- `--no-speakers` and `--no-timestamps` drop speaker labels or times from
  the Plaud formats. JSON always keeps both. SRT always keeps timestamps,
  because Plaud writes every cue as `00:00:00,000` without them.
- `--polish` exports the AI-cleaned transcript. It errors if the recording
  has none and never falls back to the raw one.
- `-o/--output` takes a file path, or a directory (one that exists, or has a
  trailing slash) to save `<recording-id>.<block>.<format>` in. Without it the
  file goes to `%LOCALAPPDATA%\PlaudTools\exports\`, where the next export
  of the same recording and format replaces it.
- An existing file at `-o` is never replaced unless you add `--overwrite`.
- `--expect-fingerprint` refuses the export if the transcript changed since
  you read that fingerprint from `transcript --segments`.

---

## Folders

### `folders`

```
plaud-tools folders
```

Lists all folders with `id`, `name`, `color`, `icon` and `parent_id`. Folders can sit inside other folders. `parent_id` is `root` for a top-level folder, otherwise the id of the folder it is in.

### `folder create` / `folder edit` / `folder move` / `folder delete`

```
plaud-tools folder create "Client Meetings"
plaud-tools folder create "Prospects" --parent-id <client-meetings-id>
plaud-tools folder create "Client Calls" --color folder-color-green --icon e627
plaud-tools folder edit <folder-id> --name "Renamed folder"
plaud-tools folder edit <folder-id> --color folder-color-blue
plaud-tools folder move <folder-id> <parent-id>
plaud-tools folder move <folder-id> root
plaud-tools folder delete <folder-id> --yes
```

`create` requires a name. `--color` (a Plaud color name, e.g. `folder-color-green`), `--icon` (glyph codepoint, e.g. `e627`) and `--parent-id` (create it inside that folder) are optional. `edit` requires at least one of `--name`, `--color`, `--icon`. `move` puts a folder, with everything in it, inside another folder; `root` moves it to the top level. Plaud refuses a move into the folder itself or one of its subfolders, and a move next to a folder with the same name. `delete` can't be undone and requires `--yes`. What was inside moves up one level: a top-level folder's recordings go to Plaud's main Recordings list and its subfolders go to the top level.

### `folder nest-colon-names`

```
plaud-tools folder nest-colon-names
plaud-tools folder nest-colon-names --yes
```

Before Plaud had subfolders, a folder name like `Client Meetings:Prospects` stood in for one. This command turns each of those into a real subfolder: `Prospects` inside `Client Meetings`. The folder keeps its id, color, icon and recordings. A missing parent folder is created, and an existing one with that name is reused.

Without `--yes` it changes nothing and prints the plan: `folders_to_convert`, the parent folders it would `create`, each `convert` from the old name to the new place, and any folders `skipped` with the reason. A folder is skipped when another folder already has its new place. Run it again with `--yes` to make the changes. It is safe to run again if it stops partway.

### `vocab list` / `vocab add` / `vocab edit` / `vocab delete`

```
plaud-tools vocab list
plaud-tools vocab add "Zentrix" --heard-as "Zen tricks"
plaud-tools vocab edit <word-id> --heard-as ""
plaud-tools vocab delete <word-id> [<word-id> ...] --yes
```

Manages Plaud's account-wide custom vocabulary, which steers transcription of future recordings. `--heard-as` is a misheard form Plaud corrects to the word. `--language` defaults to `en`. `edit` takes `--word`, `--heard-as` (empty string clears it) and `--language`. `delete` is irreversible and requires `--yes`. Plaud allows 2000 words.

### `share create` / `share get` / `share update` / `share revoke`

```
plaud-tools share create <recording-id> --yes
plaud-tools share create <recording-id> --days 30 --audio --summary --yes
plaud-tools share get <recording-id>
plaud-tools share update <recording-id> --days 14 --yes
plaud-tools share update <recording-id> --never-expires --no-audio --yes
plaud-tools share revoke <recording-id> --yes
```

Makes, reads, changes and ends a recording's public link. `create` defaults to a 7-day link with the transcript only; `--audio`, `--summary` and `--no-transcript` change what it includes (`--never-expires` skips the expiry; it and `--days` cannot be combined). `update` changes the expiry (`--days` counts from now, or `--never-expires`) and/or the included content, keeping anything you leave out. `create`, `update` and `revoke` require `--yes`, because each changes who can see the recording. `get` prints `"shared": false` when there is no link. Plaud does not rotate the URL: sharing the same recording again after a revoke brings back the same URL.

### `move`

```
plaud-tools move <recording-id> <folder-id>
plaud-tools move <recording-id> -
```

Moves a recording into a folder. Use `-` as the folder ID to clear (move out of any folder).

`move-to-folder` is an alias for `move`.

---

## Editing recordings

### `rename`

```
plaud-tools rename <recording-id> "New title"
```

### `rename-speaker`

```
plaud-tools rename-speaker <recording-id> <original-label> "New name"
```

`<original-label>` is the speaker label as shown in the transcript. This can
be a generic label (`Speaker 1`) **or** a name Plaud already resolved from an
enrolled voice or a prior rename (e.g. `Benjamin Everitt`) — either matches.

### `correct-transcript`

```
plaud-tools correct-transcript <recording-id> "<find>" "<replace>"
```

Literal (case-sensitive) find-and-replace across every transcript segment —
useful for fixing a misheard word or name. Reports the number of occurrences
replaced and segments changed. Speaker labels are not affected; use
`rename-speaker` for those. Pass an empty `<replace>` to delete the matched
text.

### `correct-summary`

```
plaud-tools correct-summary <recording-id> "<find>" "<replace>"
```

Literal (case-sensitive) find-and-replace on a recording's AI summary text. Requires a summary to already exist. Pass an empty `<replace>` to delete the matched text. It works on Plaud's raw markdown, so citation links survive, and `[2:05]` as printed by `summary` is not searchable text. Add `--note-id <id>` to edit an extra note.

### `set-summary`

```
plaud-tools set-summary <recording-id> --content "New summary markdown"
plaud-tools set-summary <recording-id> --content-file summary.md
```

Overwrites a recording's AI summary entirely with new markdown. `--content` and `--content-file` are mutually exclusive; exactly one is required. Add `--note-id <id>` (from `summary`) to overwrite an extra note instead. Include any `plaud://` links you want to keep; the new text replaces everything.

### `trash` / `restore` / `delete`

```
plaud-tools trash <recording-id>
plaud-tools trash --list
plaud-tools trash --list --since 2026-09-01 --limit 5
plaud-tools restore <recording-id>
plaud-tools delete <recording-id> --yes
```

`trash` (with a recording ID) is reversible — it moves the recording to the trash folder. `trash --list` lists recordings currently in trash, 20 at a time like `list`; it takes `--limit`/`--all`, `--since`/`--until` and `--query` too. Trashed recordings have no folder, so there is no folder filter. A bare `trash` with neither a recording ID nor `--list` is rejected (a dropped argument used to silently turn the mutation into a listing). `delete` is permanent and requires `--yes`.

### `trash-move` / `trash-restore`

```
plaud-tools trash-move <id1> <id2> <id3>
plaud-tools trash-restore <id1> <id2> <id3>
```

Bulk variants of `trash` and `restore`.

---

## Audio

### `upload`

```
plaud-tools upload /path/to/file.m4a
plaud-tools upload file.wav --title "Client meeting"
plaud-tools upload file.mp3 --folder-id <folder-id>
plaud-tools upload file.wav --detach
plaud-tools upload file.wav --skip-summary
plaud-tools upload file.wav --start-time 2025-03-15T14:30 --timezone-offset -7
plaud-tools upload statement.pdf --attach-to <recording-id>
```

Uploads a local audio file. Native formats: `.mp3`, `.opus`, `.ogg`, `.oga`. Other formats (`.m4a`, `.mp4`, `.wav`, `.aac`, `.flac`, `.wma`, `.amr`) are transcoded to MP3 via ffmpeg.

`--timezone-offset` takes whole hours only. Without it the recording gets this machine's timezone. With `--folder-id` the recording goes straight into that folder; without it, Plaud puts it in its Import folder.

By default the command waits for transcription and summary to finish. `--detach` returns immediately. `--skip-summary` waits for transcript only.

With `--attach-to <recording-id>` the file is attached to that existing recording as a document instead of uploaded as audio. It sits next to the recording in Plaud and shows in the web app and in `show`. Accepted: PDF, Word, Excel, PowerPoint (15 MB), TXT/MD/CSV (2 MB), PNG/JPG (20 MB). `--title` names the attachment; the audio-only options (`--folder-id`, `--start-time`, `--timezone-offset`, `--detach`, `--skip-summary`) are refused. A recording with no container folder of its own (its file sits straight in a folder) cannot take attachments.

### `transcribe`

```
plaud-tools transcribe <recording-id>
plaud-tools transcribe <recording-id> --template <template-id>
plaud-tools transcribe <recording-id> --language en --diarization --llm <llm-id>
plaud-tools transcribe <recording-id> --verbosity low --instruction "List action items first"
plaud-tools transcribe <recording-id> --wait transcript
plaud-tools transcribe <recording-id> --wait summary
```

Triggers transcription + summarization on an existing recording. `--language` is a language code (default: auto-detect); `--diarization`/`--no-diarization` enables/disables speaker diarization (default: Plaud's default); `--llm` selects the summarization model (default: auto, see `models`). `--wait` controls how long to block before returning: `none` (default — accept and return immediately), `transcript`, or `summary`.

The summary options are shared with `resummarize` and `add-note`:

- `--template` takes a template id from `templates`. `--template-kind` is that template's kind (`official`, `community`, `custom`, `team_community`). Official codes and 32-character community ids are recognized on their own, so the kind is only needed for custom and team templates.
- `--instruction` is a custom instruction for the AI, 300 characters at most. Plaud applies it only to its default template, so it can't be combined with `--template`.
- `--verbosity` is `low`, `medium` (default) or `high`.

If the recording already has a transcript, Plaud keeps the existing transcript and summary and ignores these options. The command then exits `0` with `"accepted": false, "already_processed": true`. Use `resummarize` for a new summary, `add-note` for an extra note, or `set-summary`/`correct-summary` to edit the text.

### `resummarize`

```
plaud-tools resummarize <recording-id> --template <template-id> --verbosity high --yes
plaud-tools resummarize <recording-id> --instruction "Focus on decisions" --detach --yes
```

Replaces the recording's summary, hand edits included, with a newly generated one. Plaud drops the old summary as soon as the job starts and may also retitle the recording. Neither can be undone, so the command refuses to run without `--yes`. It waits up to 10 minutes for the new summary unless you pass `--detach`. Exit code `4` means the job is still running.

### `add-note`

```
plaud-tools add-note <recording-id> --template <template-id> --name "Client Needs"
plaud-tools add-note <recording-id> --instruction "List open questions"
```

Adds an extra note to the recording and keeps the summary. `--name` is the note's title and is required with `--template` (use the template's name from `templates`). Without a template the note uses Plaud's default template and is called "Intelligent Generation". The command prints the new `note_id` to stderr, then waits up to 10 minutes for the note. `--detach` returns without waiting.

### `templates`

```
plaud-tools templates "client needs"
```

Searches Plaud's official, community and custom summary templates by name and prints each one's `template_id`, `template_kind` and `name`. Plaud returns at most 20 matches.

### `models`

```
plaud-tools models
```

Lists the AI models `--llm` accepts.

### `status`

```
plaud-tools status <recording-id>
plaud-tools status
```

Returns the task list for a recording (transcription, summary, etc.). With no argument, returns all in-flight tasks.

---

## Merging

### `merge`

```
plaud-tools merge <id1> <id2> --title "Combined call"
plaud-tools merge <id1> <id2> <id3> <id4> --title "Day-long session"
```

Merges two or more recordings into a single new recording. The source recordings are not modified.

### `trim`

```
plaud-tools trim <recording-id> 0:00-1:00
plaud-tools trim <recording-id> 0:00-1:00 5:00-6:30 1:05:00-1:10:00
```

Cuts a recording down to the ranges you keep (`mm:ss-mm:ss` or `h:mm:ss`, up to 100) and saves the result as a new "<name> copy" recording. The original is not modified. The copy carries over the transcript for the kept ranges but has no summary yet; run `transcribe` on it for one. The command waits for the copy and prints its `new_recording_id`. If it times out (exit `4`), the id printed on stderr is the copy: check it with `show` instead of trimming again.

---

## Diagnostics

### `doctor`

```
plaud-tools doctor
```

Prints a JSON self-diagnosis document: version, install mode (frozen vs pip), executable paths, session status (masked), AI client wiring, and tray log path. Attach the output to bug reports.

### `ping`

```
plaud-tools ping
```

Hits Plaud's user-info endpoint and confirms the session is live.

### `dump`

```
plaud-tools dump <recording-id>
```

Prints the raw `files/detail` API response. For debugging — not part of the stable interface.

---

## Updating

### `update`

```
plaud-tools update
```

Runs `pip install --upgrade plaud-tools` in the current Python environment and prints a reminder that pipx, uv, and conda users should use their own upgrade command. Windows tray-bundle users should use the in-tray updater instead — see the main [README](../README.md#keeping-plaudtools-up-to-date).
