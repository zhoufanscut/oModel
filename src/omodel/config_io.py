"""Clean JSONC read / serialize / backups / restore / scaffold.  DESIGN.md §config_io.py.

FROZEN CONTRACT — owned by the Config-I/O specialist. Implement the bodies; keep these
signatures and the SaveResult/BackupInfo shapes (cli.py + app.py depend on them).

⚠ REAL-CONFIG SAFETY: never default-write the user's live config in tests. Every test
passes an explicit temp `path`; the live ~/.config/opencode/oh-my-openagent.jsonc is off-limits.
"""
from __future__ import annotations

import contextlib
import copy
import difflib
import glob
import json
import os
import shutil
import stat
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path


class ConfigParseError(ValueError):
    """Raised by load_config() when the on-disk JSONC fails to parse (malformed syntax).
    The message includes the config path and the underlying json5 error, so callers (cli.py)
    can print a friendly one-liner instead of letting a raw json5 traceback escape."""


class ConfigReadError(ConfigParseError):
    """Raised by load_config() when the config path cannot be opened at all — a directory
    where the file should be (`--config ~/.omo` for `~/.omo/omo.jsonc`, one component short),
    a file this user may not read, or a scaffold that cannot be written.

    A subclass of ConfigParseError on purpose: every caller already turns a malformed config
    into a friendly exit 1, and an unreadable one deserves exactly that handling. Before it
    existed the `OSError` escaped every verb as a traceback — exit 1 only because that is
    Python's default for an uncaught exception, with an EMPTY `--json` stdout."""


class BackupScopeMismatch(ValueError):
    """Raised by restore() when a snapshot's config format doesn't match the live config's.

    `restore` is a VERBATIM copy, so writing a pre-4.19.3 snapshot over a unified
    `~/.omo/omo.jsonc` would leave legacy keys (`claude_code`, `experimental`, `team_mode`, …)
    at the document root. omo's root schema is `.strict()` and rejects them as
    `unrecognized_keys`, and its loader answers a failed validation with the ALL-DEFAULT config
    plus one diagnostic — so the restore would silently reset the user's entire omo setup, not
    just their model assignments. There is deliberately no `--force`: `--restore` is the
    recover-from-a-mistake path, and it must not be the one that makes a bigger one."""


# --- config location + scope ------------------------------------------------------------
# omo 4.19.3+ keeps ONE config at ~/.omo/omo.jsonc and nests the whole OpenCode plugin config
# — agents/categories included — under `"[opencode]"`. The legacy
# ~/.config/opencode/oh-my-openagent.jsonc is read by nothing but omo's migration engine, which
# MOVES it aside on first launch. omodel therefore edits `"[opencode]"` on a unified document and
# only falls back to the document root for a legacy one. See DESIGN §config scope.

OPENCODE_BLOCK = "[opencode]"

# OmO Native (the `omo` command) folds root → `"[native]"` and never reads `[opencode]`
# (`omo-config-core/src/loader/resolution.ts`). omodel edits it only under `--harness native`, and
# refuses the legacy config PATH (`session.harness_problem`). DESIGN §Harnesses.
NATIVE_BLOCK = "[native]"
HARNESSES = ("native", "opencode")
DEFAULT_HARNESS = "native"
# omo's other harness blocks (omo-config-core `schema/config.ts`): `[senpi]` is native's
# pre-rename name, `[codex]` is omo's Codex CLI plugin. Their presence marks a unified document.
_OTHER_HARNESS_BLOCKS = (NATIVE_BLOCK, "[senpi]", "[codex]")


def _home() -> Path:
    """omo's home resolution (`loader/paths.ts` resolveHomeDir): $HOME, else $USERPROFILE.
    Deliberately NOT `Path.home()` — that flips the precedence on Windows — and deliberately
    NOT $XDG_CONFIG_HOME: omo puts `.omo` under the home dir on every platform, so honoring XDG
    here would point omodel at a directory omo never reads."""
    home = os.environ.get("HOME") or os.environ.get("USERPROFILE")
    return Path(home) if home else Path.home()


def unified_config_path() -> str:
    """`~/.omo/omo.jsonc` — omo's unified config. Does NOT require the file to exist; this is
    also the scaffold target when nothing exists anywhere."""
    return str(_home() / ".omo" / "omo.jsonc")


def legacy_config_path() -> str:
    """The pre-4.19.3 path: $XDG_CONFIG_HOME/opencode/oh-my-openagent.jsonc, else
    ~/.config/opencode/oh-my-openagent.jsonc. Kept for users still on an omo that reads it;
    omodel never CREATES this file (see load_config)."""
    xdg = os.environ.get("XDG_CONFIG_HOME")
    if xdg:
        return str(Path(xdg) / "opencode" / "oh-my-openagent.jsonc")
    return str(_home() / ".config" / "opencode" / "oh-my-openagent.jsonc")


def config_path(cli_override: str | None = None) -> str:
    """Resolve the config path: cli_override, else the first EXISTING of
    `~/.omo/omo.jsonc` → `~/.omo/omo.json` → the legacy path; else `~/.omo/omo.jsonc` (so a
    from-scratch scaffold lands in the new format and the legacy file is never recreated).
    Does NOT require the file to exist."""
    if cli_override is not None:
        return str(cli_override)
    omo_dir = _home() / ".omo"
    for name in ("omo.jsonc", "omo.json"):
        candidate = omo_dir / name
        if candidate.exists():
            return str(candidate)
    legacy = legacy_config_path()
    if os.path.exists(legacy):
        return str(legacy)
    return str(omo_dir / "omo.jsonc")


def scope_of(cfg) -> str:
    """Which node of `cfg` holds the agents/categories omodel manages: `"opencode"` (nested under
    `"[opencode]"`) or `"root"` (legacy, top level).

    Detection is CONTENT-based, never filename-based, so `--config <anywhere>` behaves correctly
    and a unified document opened by an explicit path is still edited in the right place. A
    document counts as unified when it has an `"[opencode]"` block, an engine-managed migration
    key, omo's unified `$schema`, or another harness block (`_OTHER_HARNESS_BLOCKS`) — the last
    three catch a document whose `[opencode]` block has yet to be created. Harness blocks exist
    only in the unified format, and omo folds the root into every harness, so writing opencode
    picks there would change the others' too."""
    if not isinstance(cfg, dict):
        return "root"
    # PRESENCE of the key, not its type: a legacy document never has it at all, so a hand-edited
    # `"[opencode]": null` is still a unified document with a broken block. Treating it as legacy
    # would send writes to the document root, where they are outranked the moment the block comes
    # back (`managed_root_for_write` coerces it to `{}` instead).
    if OPENCODE_BLOCK in cfg:
        return "opencode"
    if "_migrations" in cfg or "legacy_migrations" in cfg:
        return "opencode"
    schema = cfg.get("$schema")
    if isinstance(schema, str) and "omo.schema.json" in schema:
        return "opencode"
    if any(key in cfg for key in _OTHER_HARNESS_BLOCKS):
        return "opencode"
    return "root"


def harness_block(cfg, harness: str = "opencode") -> str | None:
    """The top-level key holding `harness`'s agents/categories: `"[native]"` for native,
    `"[opencode]"` for opencode on a unified document, None (the document root) on a legacy one.
    Native on a legacy document is refused before it gets here (`Session.build`)."""
    if harness == "native":
        return NATIVE_BLOCK
    return OPENCODE_BLOCK if scope_of(cfg) == "opencode" else None


def managed_root(cfg, harness: str = "opencode") -> dict:
    """The node holding `agents`/`categories` for READS — `cfg["[opencode]"]` (or
    `cfg["[native]"]`) on a unified document, `cfg` on a legacy one. Never creates anything;
    returns `{}` when the block is absent or not a dict."""
    key = harness_block(cfg, harness)
    if key is None:
        return cfg if isinstance(cfg, dict) else {}
    block = cfg.get(key) if isinstance(cfg, dict) else None
    return block if isinstance(block, dict) else {}


def managed_root_for_write(cfg: dict, harness: str = "opencode") -> dict:
    """The node holding `agents`/`categories` for WRITES, created on demand. On a unified
    document this is `cfg["[opencode]"]` (or `cfg["[native]"]`), coerced back to `{}` if a hand
    edit left a non-dict there — writing agents at the document root instead would be accepted,
    saved, and then silently outranked by the block (omo folds base → block, last wins)."""
    key = harness_block(cfg, harness)
    if key is None:
        return cfg
    block = cfg.get(key)
    if not isinstance(block, dict):
        block = {}
        cfg[key] = block
    return block


def scaffold_text(resolved: str) -> str:
    """The starter config a missing `resolved` gets: the UNIFIED shape
    (`data/default-omo-config.jsonc`) everywhere except the explicit legacy path — omo moves the
    legacy file aside on migration, and recreating it there would hand the user an empty config
    that omo no longer reads."""
    import importlib.resources

    default_name = (
        "default-config.jsonc"
        if os.path.abspath(resolved) == os.path.abspath(legacy_config_path())
        else "default-omo-config.jsonc"
    )
    return (importlib.resources.files("omodel.data") / default_name).read_text(encoding="utf-8")


def write_scaffold(resolved: str) -> None:
    """Create the starter config (and its directory) at `resolved`. Raises ConfigReadError."""
    # dirname() of a bare relative filename (no directory component) is "" — resolve via
    # abspath first so a relative `--config foo.jsonc` doesn't crash makedirs(exist_ok=True).
    try:
        os.makedirs(os.path.dirname(os.path.abspath(resolved)), exist_ok=True)
        with open(resolved, "w", encoding="utf-8") as f:
            f.write(scaffold_text(resolved))
    except OSError as exc:
        raise ConfigReadError(f"could not create config at {resolved}: {exc}") from exc


def load_config(path: str | None = None, scaffold: bool = True):
    """Resolve via config_path(path); if missing, scaffold a bundled default to that location;
    json5.load → ordered dict. Returns (cfg: dict, resolved_path: str). `agents`/`categories`
    (inside `"[opencode]"` on a unified document) are editable; every other key — the rest of
    the `[opencode]` block, `_migrations`, `profiles`, other harness blocks, `$schema` — passes
    through by value. Raises ConfigParseError if the on-disk JSONC is malformed.

    The scaffold is `scaffold_text(resolved)`. With `scaffold=False` nothing is written: a
    missing file reads as that starter config, in memory. The CLI loads this way, so a read-only
    verb or a `--dry-run` never creates files (`Session.save_config` writes the scaffold if a
    save does happen)."""
    import json5

    resolved = config_path(path)

    if not os.path.exists(resolved):
        if not scaffold:
            return json5.loads(scaffold_text(resolved)), resolved
        write_scaffold(resolved)

    # The OPEN is guarded as well as the parse: a directory at the path, or a file this user
    # cannot read, is an error to report, not a traceback (see ConfigReadError).
    try:
        with open(resolved, encoding="utf-8") as f:
            try:
                cfg = json5.load(f)
            except ValueError as exc:
                raise ConfigParseError(f"could not parse config at {resolved}: {exc}") from exc
    except OSError as exc:
        raise ConfigReadError(f"could not read config at {resolved}: {exc}") from exc

    if not isinstance(cfg, dict):
        # Valid JSON, wrong shape (a top-level array, string, number…). Every caller assumes a
        # mapping, so without this the first `.items()`/`.get()` escapes as a raw traceback
        # instead of the friendly one-liner a malformed file already gets.
        raise ConfigParseError(
            f"could not parse config at {resolved}: expected a JSON object at the top level, "
            f"found {type(cfg).__name__}"
        )

    return cfg, resolved


def _clean_agents(agents: dict) -> dict:
    """Return a COPY of the agents map with empty ultrawork/compaction sub-objects removed
    (an added-but-unfilled sub-target must not persist — clean active-only). Never mutates
    the input; preserves key order."""
    out: dict = {}
    for name, data in agents.items():
        if not isinstance(data, dict):
            out[name] = data
            continue
        cleaned = {}
        for k, v in data.items():
            if k in ("ultrawork", "compaction") and isinstance(v, dict) and not v.get("model"):
                continue  # drop empty / model-less sub-object
            cleaned[k] = v
        out[name] = cleaned
    return out


def serialize(cfg: dict) -> str:
    """EXACT format (DESIGN §config_io serialize):
      (1) ordered dict preserving on-disk key order, but FORCE `$schema` to position 0 if present;
      (2) within agents/categories, freshly-added sub-keys (ultrawork/compaction) APPENDED,
          cleared fields DELETED;
      (3) body = json.dumps(cfg, indent=2, ensure_ascii=False);  json.dumps cannot emit comments;
      (4) return "// Generated by oModel — edit via `omodel`\\n" + body + "\\n" (single trailing \\n).

    Scope-aware: on a unified document `agents` is cleaned inside the `"[opencode]"` block and the
    header is omo's own `// OMO configuration`, so a from-scratch write still looks like a file omo
    wrote. `cfg` is the WHOLE document either way, so this never invents a top-level `agents`."""
    # (1) Build ordered dict with $schema forced to position 0
    scope = scope_of(cfg)
    ordered: dict = {}
    if "$schema" in cfg:
        ordered["$schema"] = cfg["$schema"]
    for k, v in cfg.items():
        if k == "$schema":
            continue  # already placed first
        if scope == "root" and k == "agents" and isinstance(v, dict):
            ordered[k] = _clean_agents(v)  # drop empty ultrawork/compaction sub-objects
        elif scope == "opencode" and k == OPENCODE_BLOCK and isinstance(v, dict):
            ordered[k] = {
                ik: (_clean_agents(iv) if ik == "agents" and isinstance(iv, dict) else iv)
                for ik, iv in v.items()
            }
        else:
            ordered[k] = v

    # (3) Serialize — json.dumps preserves insertion order for dicts in Python 3.7+
    body = json.dumps(ordered, indent=2, ensure_ascii=False)

    # (4) Return with header and single trailing newline
    header = "// OMO configuration" if scope == "opencode" else "// Generated by oModel — edit via `omodel`"
    return header + "\n" + body + "\n"


# --- text-preserving render -------------------------------------------------------------
# omodel manages ONLY the top-level `agents` and `categories` objects. `render()` rewrites just
# those two value spans in place and leaves the rest of the file — other keys, formatting, and
# crucially any comments or commented-out config OUTSIDE those two — byte-for-byte intact. The
# commented palette INSIDE agents/categories is still dropped (those spans are rewritten clean;
# decision #13). `serialize()` above stays the canonical clean form (dirtiness + from-scratch
# fallback) and is never required to equal the on-disk bytes.

def _skip_trivia(text: str, j: int) -> int:
    """Advance past JSON whitespace and // line / /* block */ comments; return the new index.

    Whitespace is everything json5 reads as whitespace — `str.isspace` (NBSP, U+2028/2029, form
    feed, …) plus the UTF-8 BOM, which is not a space to Python but is trivia to json5. Any of
    them ahead of the root `{` used to hide it from this scanner, so both spans came back None
    and `render` fell back to the clean rewrite — which cost the user every comment in the
    document for one invisible character at the front of it."""
    n = len(text)
    while j < n:
        c = text[j]
        if c.isspace() or c == "\ufeff":
            j += 1
        elif c == "/" and j + 1 < n and text[j + 1] == "/":
            j += 2
            while j < n and text[j] not in "\r\n":  # a lone `\r` ends a line too
                j += 1
        elif c == "/" and j + 1 < n and text[j + 1] == "*":
            j += 2
            while j < n and not (text[j] == "*" and j + 1 < n and text[j + 1] == "/"):
                j += 1
            j += 2  # consume the closing */
        else:
            break
    return j


def _read_string(text: str, j: int) -> int:
    """`text[j]` is a string's opening quote; return the index just past the closing quote."""
    n = len(text)
    j += 1
    while j < n:
        c = text[j]
        if c == "\\":
            j += 2
            continue
        if c == '"':
            return j + 1
        j += 1
    return j  # unterminated — best effort


def _skip_value(text: str, j: int) -> int:
    """`text[j]` is the first char of a JSON value; return the index just past that value.
    Objects/arrays are scanned with full string/comment/nesting awareness so a `}` or `"`
    inside a string or comment never ends the scan early."""
    n = len(text)
    c = text[j]
    if c == '"':
        return _read_string(text, j)
    if c in "{[":
        depth = 0
        while j < n:
            c = text[j]
            if c == '"':
                j = _read_string(text, j)
                continue
            if c == "/" and j + 1 < n and text[j + 1] == "/":
                j += 2
                while j < n and text[j] not in "\r\n":  # a lone `\r` ends a line too
                    j += 1
                continue
            if c == "/" and j + 1 < n and text[j + 1] == "*":
                j += 2
                while j < n and not (text[j] == "*" and j + 1 < n and text[j + 1] == "/"):
                    j += 1
                j += 2
                continue
            if c in "{[":
                depth += 1
            elif c in "}]":
                depth -= 1
                if depth == 0:
                    return j + 1
            j += 1
        return j
    # primitive (number / true / false / null): read to the next delimiter, ws, or comment
    while j < n and text[j] not in ",}]" and text[j] not in " \t\r\n":
        if text[j] == "/" and j + 1 < n and text[j + 1] in "/*":
            break
        j += 1
    return j


def _value_span(text: str, key: str, start: int = 0):
    """Locate `"key": <value>` among the DIRECT members of the object that begins at `start`
    (trivia-skipped, must be `{`). Return (value_start, value_end) of the value, or None if `key`
    is not a direct member (malformed file, or it only appears deeper). Honors strings, comments,
    and nesting. `start=0` walks the root object; passing a parent's value_start walks that
    parent's members, which is how the `"[opencode]"` block is entered.

    A key that appears more than once resolves to its LAST occurrence — as json5 (our loader) and
    omo's jsonc-parser both read it. Returning the first one wrote every save into the dead copy:
    `set` reported success, took a backup, and changed nothing omo would see. Scanning stops at a
    token it cannot read (json5-only syntax such as an unquoted key) and returns the last match
    seen before it, which is never worse than the first."""
    n = len(text)
    i = _skip_trivia(text, start)
    if i >= n or text[i] != "{":
        return None
    i += 1  # enter the root object
    found = None
    while True:
        i = _skip_trivia(text, i)
        if i >= n or text[i] == "}":
            return found
        if text[i] == ",":
            i += 1
            continue
        if text[i] != '"':
            return found  # unexpected token where a member key was expected
        key_start = i
        key_end = _read_string(text, i)
        try:
            this_key = json.loads(text[key_start:key_end])
        except ValueError:
            return found
        i = _skip_trivia(text, key_end)
        if i >= n or text[i] != ":":
            return found
        i = _skip_trivia(text, i + 1)
        if i >= n:
            return found
        value_start = i
        value_end = _skip_value(text, i)
        if this_key == key:
            found = (value_start, value_end)  # keep going: a later duplicate wins
        i = value_end


def _span_for_path(text: str, path):
    """Walk a chain of member keys from the root object and return the LAST one's value span, or
    None if any link is missing. `["agents"]` is the legacy top-level lookup; `["[opencode]",
    "agents"]` reaches into the unified document's harness block."""
    start = 0
    span = None
    for key in path:
        span = _value_span(text, key, start)
        if span is None:
            return None
        start = span[0]
    return span


def _object_tail(text: str, start: int):
    """For the object that begins at `start` (trivia-skipped, must be `{`): `(open, last_end)` —
    the index of its `{`, and the end of its LAST member's value (None when it has no members) —
    or None when no object starts there or a member can't be read (json5-only syntax). Where
    `_insert_member` puts a new member."""
    n = len(text)
    i = _skip_trivia(text, start)
    if i >= n or text[i] != "{":
        return None
    open_at = i
    i += 1
    last_end = None
    while True:
        i = _skip_trivia(text, i)
        if i >= n:
            return None
        if text[i] == "}":
            return open_at, last_end
        if text[i] == ",":
            i += 1
            continue
        if text[i] != '"':
            return None
        i = _skip_trivia(text, _read_string(text, i))
        if i >= n or text[i] != ":":
            return None
        i = _skip_trivia(text, i + 1)
        if i >= n:
            return None
        last_end = _skip_value(text, i)
        i = last_end


def _insert_members(text: str, start: int, members: dict) -> tuple | None:
    """ONE edit `(at, at, text)` adding `members` (in order) as the LAST members of the object that
    begins at `start`, or None when that object can't be scanned. After the last member (before
    any trailing comma or comment, which stay where they are), aligned with that member's line;
    into an empty object, one indent level in from the line holding its `{`. One edit, not one per
    member: two inserts at the same offset would land in reverse order with no comma between."""
    tail = _object_tail(text, start)
    if tail is None:
        return None
    open_at, last_end = tail
    nl = _newline_at(text, open_at)
    if last_end is not None:
        indent = _line_indent(text, last_end)
        at, lead, close = last_end, ",", ""
    else:
        outer = _line_indent(text, open_at)
        indent = outer + "  "
        # Everything between the braces (whitespace, a comment) stays inside, after the members.
        at, lead, close = open_at + 1, "", f"{nl}{outer}"
    parts = [
        f'{nl}{indent}"{key}": '
        + _reindent(json.dumps(value, indent=2, ensure_ascii=False), indent, nl)
        for key, value in members.items()
    ]
    return (at, at, lead + ",".join(parts) + close)


def _line_indent(text: str, pos: int) -> str:
    """Leading whitespace of the line containing `pos` — used to align a spliced value's
    continuation/closing lines under its key."""
    # A line starts after the nearest `\n` OR `\r`: a lone-CR file has no `\n` to find, and
    # measuring from byte 0 would indent the block by the whole document.
    line_start = max(text.rfind("\n", 0, pos), text.rfind("\r", 0, pos)) + 1
    j = line_start
    while j < len(text) and text[j] in " \t":
        j += 1
    return text[line_start:j]


def _reindent(value_text: str, indent: str, newline: str = "\n") -> str:
    """Prefix `indent` to every line after the first (the first follows `"key": ` inline), so a
    json.dumps(indent=2) block sits correctly under a key at arbitrary depth. `newline` is the
    FILE's line ending (see `_newline_of`), so a spliced block never introduces a second kind."""
    lines = value_text.split("\n")
    if len(lines) == 1:
        return value_text
    return lines[0] + newline + newline.join((indent + ln) if ln else ln for ln in lines[1:])


def _newline_of(text: str) -> str:
    """The line ending `text` uses — `\\r\\n` if any line ends that way, else a lone `\\r` if
    any does, else `\\n`. The file-wide answer, for the clean-rewrite fallback.

    Reads and writes of the config go through `newline=""` (no translation), so a CRLF (or
    classic-Mac CR) file is seen as it is on disk and written back the same way. It used to be
    read with universal newlines, so `render` never saw a `\\r`, and the rewrite flipped every
    line of a Windows file to LF while the diff shown beforehand admitted only the lines that
    changed. The scanner therefore has to treat `\\r` as a line end itself (`_skip_trivia`,
    `_skip_value`, `_line_indent`), or a `//` comment on a CR-only file swallows the document."""
    if "\r\n" in text:
        return "\r\n"
    if "\r" in text:
        return "\r"
    return "\n"


def _newline_at(text: str, pos: int) -> str:
    """The line ending of the line containing `pos` — what a value spliced there should use.

    Per line rather than file-wide, so a block adopts its NEIGHBOURS' endings even in a file
    that mixes them: with the file-wide answer, one stray CRLF line anywhere turned a spliced LF
    block into CRLF, and an unchanged config then rendered differently from disk — `save`
    wrote (and burnt a backup slot) while `diff_text` had nothing to show. Falls back to the
    file-wide answer when the line has no terminator at all."""
    n = len(text)
    k = pos
    while k < n and text[k] not in "\r\n":
        k += 1
    if k >= n:
        return _newline_of(text)
    if text[k] == "\r":
        return "\r\n" if k + 1 < n and text[k + 1] == "\n" else "\r"
    return "\n"


def render(cfg: dict, base_text: str, harness: str = "opencode") -> str:
    """Text-preserving serialization. Return `base_text` with ONLY the managed `agents` and
    `categories` value spans replaced by their clean (comment-free) form; comments, commented-out
    config, other keys, key order, and formatting OUTSIDE those two objects are preserved
    byte-for-byte — omodel manages only those two keys. Falls back to serialize(cfg) when there is
    no base text, when a key that has content has nowhere to go (see below), or when the splice
    does not read back as cfg.

    On a unified document the managed node is `"[opencode]"`, so the spans are nested one level
    down and everything around them — `$schema`, `_migrations`, `profiles`, the rest of the
    `[opencode]` block, and any comments inside it — survives untouched. The serialize() fallback
    stays safe in both scopes because `cfg` is the whole document: it rewrites the file cleanly
    (losing comments) but never relocates agents/categories out of their scope.

    `harness="native"` manages `"[native]"` instead (DESIGN §Harnesses). On a unified document a
    harness block, or both its keys, absent from the file are INSERTED — the block as the root's
    last member, the keys as the block's — rather than falling back to the clean rewrite: a first
    native save meets a file with no `[native]` block, a first opencode save into a native-only
    file one with no `[opencode]` block, and neither must cost the user every comment in it."""
    if not base_text or not base_text.strip():
        return serialize(cfg)
    newline = _newline_of(base_text)
    managed = managed_root(cfg, harness)
    agents_val = managed.get("agents")
    agents_val = _clean_agents(agents_val) if isinstance(agents_val, dict) else (agents_val or {})
    categories_val = managed.get("categories")
    categories_val = categories_val if categories_val is not None else {}
    values = {"agents": agents_val, "categories": categories_val}

    block_key = harness_block(cfg, harness)
    prefix = [block_key] if block_key is not None else []
    spans = {key: _span_for_path(base_text, prefix + [key]) for key in ("agents", "categories")}
    edits = []  # (start, end, replacement), applied later-first so offsets stay valid
    keys = ("agents", "categories")
    if (
        block_key is not None
        and spans["agents"] is None
        and spans["categories"] is None
        and (values["agents"] or values["categories"])
    ):
        # Neither key is in the file. Add them to the harness block, or the whole block to the
        # root when it is missing too; only what has content is written. Unified documents only:
        # a legacy (root-scope) file with neither key keeps its clean rewrite.
        content = {k: v for k, v in values.items() if v}
        block_span = _span_for_path(base_text, prefix)
        edit = (
            _insert_members(base_text, 0, {block_key: content})
            if block_span is None
            else _insert_members(base_text, block_span[0], content)
        )
        if edit is None:
            return serialize(cfg).replace("\n", newline)  # unscannable — see the fallback below
        edits.append(edit)
        keys = ()  # both handled by the insert
    for key in keys:
        sibling = "categories" if key == "agents" else "agents"
        if spans[key] is not None:
            value_start, value_end = spans[key]
            edits.append((value_start, value_end, _reindent(
                json.dumps(values[key], indent=2, ensure_ascii=False),
                _line_indent(base_text, value_start),
                _newline_at(base_text, value_start),
            )))
        elif values[key] and spans[sibling] is not None:
            # Present in cfg, absent from the file — but its sibling is there, so it can go in
            # right after it (`, "categories": {…}`), keeping everything else. A missing key
            # used to cost the whole file its comments (the clean rewrite below).
            key_line = spans[sibling][0]
            indent = _line_indent(base_text, key_line)
            nl = _newline_at(base_text, key_line)
            block = _reindent(json.dumps(values[key], indent=2, ensure_ascii=False), indent, nl)
            edits.append((spans[sibling][1], spans[sibling][1], f',{nl}{indent}"{key}": {block}'))
        elif values[key]:
            # Something to write and nowhere to put it: a legacy (root-scope) file with neither key
            # (non-omo / hand-broken) — a unified one took the insert above. Degrade to a clean
            # rewrite. The cost of that is every comment in the document, so it is reserved for
            # the case where splicing genuinely cannot express the change. The file's own line
            # ending is the one thing about its formatting the rewrite can still honour.
            return serialize(cfg).replace("\n", newline)
        # else: the key is absent from the file AND empty in cfg — nothing to express. Leave the
        # file alone rather than reformatting it to add `"categories": {}`.

    result = base_text
    for start, end, text in sorted(edits, key=lambda e: e[0], reverse=True):
        result = result[:start] + text + result[end:]
    if not _reads_back_as(result, cfg, values, prefix, drop_empty_block=harness == "native"):
        # The span scanner knows `"` strings, comments and nesting — not every json5 form. A
        # `'single-quoted'` string holding a `"` or `}` inside the managed block shifted a span,
        # and the splice wrote a truncated, unparseable file (reported `ok`, then `bad_config`).
        # Whatever the cause, a splice that does not read back as exactly the intended document
        # is never written: the clean rewrite is always correct, only less pretty.
        return serialize(cfg).replace("\n", newline)
    return result


def _reads_back_as(
    text: str, cfg: dict, values: dict, prefix: list, drop_empty_block: bool = False
) -> bool:
    """Does `text` parse (as json5, like `load_config`) to `cfg` with the managed node's
    `agents`/`categories` replaced by `values`? An absent key reads as `{}` on both sides — the
    splice leaves a key alone when it is missing from the file and empty in cfg.

    `drop_empty_block` (native) extends that to the block itself: a `"[native]"` left empty once
    its two keys are set aside reads as absent on both sides, so an empty block in cfg that the
    splice had nothing to write for is not taken for a failed splice (which would clean-rewrite
    the file)."""
    import json5

    try:
        parsed = json5.loads(text.lstrip("\ufeff"))
    except ValueError:
        return False
    if not isinstance(parsed, dict):
        return False

    def _split(doc):
        doc = copy.deepcopy(doc)
        node = doc
        for key in prefix:
            node = node.get(key) if isinstance(node, dict) else None
        if not isinstance(node, dict):
            # Native: an absent block reads as empty, like an absent key. The opencode path keeps
            # its old answer (no managed keys → a mismatch → the clean rewrite), unchanged.
            return doc, ({"agents": {}, "categories": {}} if drop_empty_block else {})
        managed = {k: node.pop(k, None) or {} for k in ("agents", "categories")}
        if drop_empty_block and prefix and node == {}:
            doc.pop(prefix[0], None)
        return doc, managed

    want_rest, _ = _split(cfg)
    got_rest, got_managed = _split(parsed)
    want_managed = {k: values[k] or {} for k in ("agents", "categories")}
    return got_rest == want_rest and got_managed == want_managed


def _read_verbatim(path: str) -> str:
    """The file's text with its line endings untouched (`newline=""`) — what `render` splices
    into, and what `save` compares against. Raises FileNotFoundError like a plain open."""
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def diff_text(
    cfg: dict, path: str, missing_base: str | None = None, harness: str = "opencode"
) -> str:
    """Unified diff of render(cfg, on-disk) vs the current on-disk file (for the confirm modal),
    so the modal shows exactly what changes — agents/categories only, comments outside intact.

    Compared BYTE-EXACT, endings included — the same comparison `save` makes, so the two can't
    disagree about whether anything changes (normalizing the inputs first let a mixed-endings
    file preview as "nothing to save" and then write). Only the OUTPUT is shown with `\\n`: the
    diff is display text, and a `\\r` on every line is noise in a modal and a `--json` payload
    alike. A uniform-CRLF file still diffs only the lines that change.

    `missing_base` stands in for a file that does not exist yet but would be scaffolded before
    the write (a `scaffold=False` load), so the preview is the splice a real save makes."""
    try:
        old_text = _read_verbatim(path)
    except FileNotFoundError:
        old_text = missing_base if missing_base is not None else ""
    new_text = render(cfg, old_text, harness)

    diff_lines = difflib.unified_diff(
        old_text.splitlines(keepends=True),
        new_text.splitlines(keepends=True),
        fromfile=path,
        tofile=path + " (new)",
    )
    return "".join(diff_lines).replace("\r\n", "\n").replace("\r", "\n")


@dataclass
class SaveResult:
    changed: bool
    backup: str = None           # path of timestamped snapshot written this save, or None
    original_created: bool = False  # True iff .backup/original.jsonc was created this save


def _fsync(handle) -> None:
    """Flush and fsync an open file before it is renamed into place. Without it a crash or power
    loss right after the rename can leave a zero-length config on some filesystems (ext4
    `data=writeback`, XFS) — the rename landed, its data did not. Best-effort, as in update.py:
    some FUSE and network mounts refuse fsync, and that must not fail a save."""
    with contextlib.suppress(OSError):
        handle.flush()
        os.fsync(handle.fileno())


def _sync_dir(path: str) -> None:
    """fsync a directory so a rename into it survives a crash. Best-effort (see `_fsync`)."""
    with contextlib.suppress(OSError, AttributeError):
        fd = os.open(path or ".", os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def _prune_ring(backup_dir: str) -> None:
    """Keep the newest 20 timestamped snapshots (glob '[0-9]*.jsonc' excludes original.jsonc,
    which is never pruned and never counts). Lexicographic = chronological thanks to the
    YYYYMMDD-… names. Best-effort."""
    timestamped = sorted(glob.glob(os.path.join(backup_dir, "[0-9]*.jsonc")))
    for old_snap in timestamped[:-20]:
        with contextlib.suppress(OSError):
            os.remove(old_snap)


def save(cfg: dict, path: str, harness: str = "opencode") -> SaveResult:
    """No diff → SaveResult(changed=False) ("nothing to save"). Else EXACT order: stage
    render(cfg, on-disk) in a temp file beside the target, then
      (1) if <dir>/.backup/original.jsonc absent, copy current on-disk config there (verbatim);
      (2) write verbatim timestamped snapshot .backup/YYYYMMDD-HHMMSS[.mmm].jsonc (UTC);
    then the atomic rename, and only then
      (3) prune ONLY glob('[0-9]*.jsonc') (EXCLUDES original.jsonc) to the newest 20.
    A failure before the rename removes the temp file and this save's snapshot, so a failed save
    never costs the backup ring a slot. <dir> = dir of `path`. The write is
    text-preserving: only agents/categories are rewritten; comments / commented-out config
    outside them survive (render() splices in place; missing file → serialize(cfg)).

    The file's IDENTITY is preserved along with its text: line endings (`_newline_of`), its
    permission bits, and — when `path` is a symlink — the link itself, which is written THROUGH
    (the rename lands on the file it resolves to). `.backup/` stays beside `path` as given."""
    # Check whether anything changed
    try:
        old_text = _read_verbatim(path)
    except FileNotFoundError:
        old_text = None

    new_text = render(cfg, old_text, harness)

    if old_text is not None and new_text == old_text:
        return SaveResult(changed=False)

    config_dir = os.path.dirname(os.path.abspath(path))
    backup_dir = os.path.join(config_dir, ".backup")
    os.makedirs(backup_dir, exist_ok=True)

    original_path = os.path.join(backup_dir, "original.jsonc")
    original_created = False
    snapshot_path = None

    # Atomic temp-write + os.replace, onto the file `path` RESOLVES to. Replacing the path itself
    # turned a symlinked config (a dotfile manager pointing ~/.omo/omo.jsonc at a repo file)
    # into a detached regular file, with the repo copy stuck on the old model. The temp lives in
    # the target's own directory — os.replace is atomic only within one filesystem — and takes
    # the old file's permission bits before the rename: a temp file's default mode (0600 from
    # NamedTemporaryFile, which this used) must not silently become the config's.
    #
    # The temp is written BEFORE the backup ring is touched, and the prune runs only after the
    # rename. Snapshot-and-prune first meant every failed save (a read-only target directory, a
    # full disk) still evicted the oldest real snapshot for a copy of the unchanged file — 20
    # failed retries emptied the ring. A failure now removes this save's snapshot as well.
    target = os.path.realpath(path)
    mode = None
    try:
        mode = stat.S_IMODE(os.stat(target).st_mode)
    except OSError:
        pass  # nothing there yet — the new file keeps the umask default, like any fresh file
    tmp_path = f"{target}.tmp-{os.getpid()}"
    try:
        with open(tmp_path, "w", encoding="utf-8", newline="") as tmp:
            tmp.write(new_text)
            _fsync(tmp)
        if mode is not None:
            os.chmod(tmp_path, mode)

        # (1) If original.jsonc absent AND there is an existing on-disk config, pin it verbatim.
        # Kept even if the rename below fails: it is still the untouched original.
        if not os.path.exists(original_path) and old_text is not None:
            shutil.copy2(path, original_path)
            original_created = True

        # (2) Write verbatim timestamped snapshot in UTC; .mmm avoids same-second collisions
        now_utc = datetime.now(UTC)
        # Format: YYYYMMDD-HHMMSS.mmm — milliseconds keep lexicographic sort stable
        ts = now_utc.strftime("%Y%m%d-%H%M%S") + f".{now_utc.microsecond // 1000:03d}"
        snapshot_path = os.path.join(backup_dir, f"{ts}.jsonc")
        if old_text is not None:
            # Verbatim byte copy of the current on-disk file
            shutil.copy2(path, snapshot_path)
        else:
            # Config didn't exist yet — snapshot an empty string so the slot exists
            with open(snapshot_path, "w", encoding="utf-8") as f:
                f.write("")

        os.replace(tmp_path, target)
    except BaseException:
        with contextlib.suppress(OSError):
            os.remove(tmp_path)
        if snapshot_path is not None:
            with contextlib.suppress(OSError):
                os.remove(snapshot_path)
        raise
    _sync_dir(os.path.dirname(target))

    # (3) Prune ONLY timestamped snapshots (glob '[0-9]*.jsonc' excludes original.jsonc)
    _prune_ring(backup_dir)

    return SaveResult(changed=True, backup=snapshot_path, original_created=original_created)


@dataclass
class BackupInfo:
    name: str          # filename within .backup/
    path: str
    is_original: bool
    size: int


def list_backups(path: str) -> list:
    """[BackupInfo]: the pinned original.jsonc + the newest 10 timestamped snapshots,
    newest first (DESIGN --restore; items 11–20 are an unlisted on-disk buffer)."""
    config_dir = os.path.dirname(os.path.abspath(path))
    backup_dir = os.path.join(config_dir, ".backup")

    result: list = []

    # Pinned original (if present) — always first
    original_path = os.path.join(backup_dir, "original.jsonc")
    if os.path.exists(original_path):
        result.append(BackupInfo(
            name="original.jsonc",
            path=original_path,
            is_original=True,
            size=os.path.getsize(original_path),
        ))

    # Newest 10 timestamped snapshots, newest first
    timestamped = sorted(
        glob.glob(os.path.join(backup_dir, "[0-9]*.jsonc"))
    )  # lexicographic ascending = chronological; reverse for newest-first
    for snap in reversed(timestamped[-10:]):
        result.append(BackupInfo(
            name=os.path.basename(snap),
            path=snap,
            is_original=False,
            size=os.path.getsize(snap),
        ))

    return result


def _file_scope(path: str):
    """`scope_of` the JSONC at `path`, or None when it can't be read or parsed — an unreadable
    file tells us nothing, and guessing would be worse than not guarding."""
    import json5

    try:
        with open(path, encoding="utf-8") as f:
            return scope_of(json5.load(f))
    except (OSError, ValueError):
        return None


def adopt_original_backup(src_config_path: str, dst_config_path: str) -> bool:
    """Carry the pinned pre-omodel config across when the config moves to `~/.omo/`, as
    `.backup/original-legacy.jsonc`.

    Only the pin travels, not the timestamped ring: it is the config as it was before omodel ever
    touched it (never pruned, decision #13) and is irreplaceable, while the snapshots are stale
    pre-4.19.3 shapes that `restore` refuses anyway. They stay at the old path, reachable by hand.

    It lands under a DIFFERENT name for two reasons, both about it being legacy-format:
      * `list_backups` offers `original.jsonc` and the `[0-9]*.jsonc` ring, and neither pattern
        matches this one — so it is preserved and readable without becoming an entry that
        `restore` must refuse on every pick (`BackupScopeMismatch`, no override);
      * an `original.jsonc` already present would suppress the first save's pin, and that pin —
        taken from the UNIFIED config — is the one that can actually be restored.

    Returns whether a copy was made; a no-op once the destination exists."""
    src = os.path.join(os.path.dirname(os.path.abspath(src_config_path)), ".backup", "original.jsonc")
    dst_dir = os.path.join(os.path.dirname(os.path.abspath(dst_config_path)), ".backup")
    dst = os.path.join(dst_dir, "original-legacy.jsonc")
    if os.path.abspath(src) == os.path.abspath(dst) or os.path.exists(dst) or not os.path.isfile(src):
        return False
    os.makedirs(dst_dir, exist_ok=True)
    shutil.copy2(src, dst)  # the ORIGINAL stays put: this is a copy, never a move
    return True


def restore(path: str, backup_name: str) -> None:
    """Snapshot the CURRENT file first (restore is itself undoable), then copy the chosen
    backup (by `backup_name` within .backup/) to `path`.

    REFUSES with `BackupScopeMismatch` when the snapshot's scope differs from the live config's
    — see that exception for why a verbatim cross-format copy is destructive."""
    config_dir = os.path.dirname(os.path.abspath(path))
    backup_dir = os.path.join(config_dir, ".backup")

    # Sanitize backup_name to a bare basename so it cannot escape .backup/ (path traversal), and
    # require it to exist BEFORE anything is written — a name that isn't there must not burn a
    # ring slot (or leave an empty `.backup/` behind) on its way to the error.
    safe_name = os.path.basename(backup_name)
    src = os.path.join(backup_dir, safe_name)
    if not os.path.isfile(src):
        raise FileNotFoundError(f"backup not found: {safe_name}")

    # Scope check likewise BEFORE anything is written, so a refusal leaves no snapshot behind.
    backup_scope = _file_scope(src)
    target_scope = _file_scope(path)
    if target_scope is None and os.path.abspath(path) == os.path.abspath(unified_config_path()):
        target_scope = "opencode"  # nothing on disk yet, but omo will read this path as unified
    if backup_scope is not None and target_scope is not None and backup_scope != target_scope:
        raise BackupScopeMismatch(
            f"'{os.path.basename(backup_name)}' is in the "
            f"{'pre-4.19.3' if backup_scope == 'root' else 'unified'} config format, but "
            f"{path} is {'unified' if target_scope == 'opencode' else 'pre-4.19.3'}. "
            "Restoring it would leave the file invalid for oh-my-openagent, which answers a "
            "schema failure by falling back to its defaults — losing far more than the models. "
            "Copy the values across by hand, or use `omodel set`."
        )

    # Snapshot the current live config first (so the restore itself is undoable)
    os.makedirs(backup_dir, exist_ok=True)
    now_utc = datetime.now(UTC)
    ts = now_utc.strftime("%Y%m%d-%H%M%S") + f".{now_utc.microsecond // 1000:03d}"
    snapshot_path = os.path.join(backup_dir, f"{ts}.jsonc")
    if os.path.exists(path):
        shutil.copy2(path, snapshot_path)
    else:
        # Nothing to snapshot; create an empty slot so the restore slot is still tracked
        with open(snapshot_path, "w", encoding="utf-8") as f:
            f.write("")

    # Put the chosen backup in place the way `save` writes: temp file beside the file `path`
    # resolves to, fsync, the old permission bits, then one atomic rename. `shutil.copy2` wrote
    # straight over the live config — a full disk part-way left it truncated, on the very path a
    # user takes to recover — and also stamped the backup's old mtime onto it.
    with open(src, "rb") as f:
        data = f.read()
    target = os.path.realpath(path)
    mode = None
    with contextlib.suppress(OSError):
        mode = stat.S_IMODE(os.stat(target).st_mode)
    tmp_path = f"{target}.tmp-{os.getpid()}"
    try:
        with open(tmp_path, "wb") as tmp:
            tmp.write(data)
            _fsync(tmp)
        if mode is not None:
            os.chmod(tmp_path, mode)
        os.replace(tmp_path, target)
    except BaseException:
        with contextlib.suppress(OSError):
            os.remove(tmp_path)
        raise
    _sync_dir(os.path.dirname(target))
    _prune_ring(backup_dir)  # the snapshot above counts too; the ring stays at 20
