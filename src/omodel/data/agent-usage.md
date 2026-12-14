# Using omodel from an LLM agent

`omodel` sets which model each OMO (`oh-my-openagent`) agent and category runs — by default for
**OmO Native** (the standalone `omo` command, `"[native]"` in `~/.omo/omo.jsonc`, plus `main` in
`~/.omo/agent/settings.json`), and with `--harness opencode` for the OpenCode plugin
(`"[opencode]"` or the pre-4.19.3 `~/.config/opencode/oh-my-openagent.jsonc`). It applies the right
`provider/` prefix, checks the variant against what `omo` (or `opencode`) reports, keeps a
timestamped backup of every save, and keeps the config in step with its preset.

This page is the contract for using it non-interactively. Print it any time with
`omodel agent-guide`.

## 1. Do not hand-edit the config. Use `omodel set`.

Editing that file directly skips every check omodel exists to apply:

- **which node the assignment belongs in.** `agents`/`categories` live under `"[native]"` (or
  `"[opencode]"` with `--harness opencode`), and omo folds base → block with the block winning — so
  a top-level `agents` you write by hand is valid JSON, saves fine, and is then silently ignored.
- **which spelling the reasoning level takes.** It is `reasoning` on agents and categories (and
  still `variant` inside `ultrawork`/`compaction` under `--harness opencode`); omo resolves every
  `reasoning` ahead of any `variant`, so the wrong one is accepted and dropped. `show --json`
  reports `config_scope` if you need to know which shape the config is in, and `harness` for which
  block (`"native"` or `"opencode"`) is being edited.
- the `provider/` prefix (a bare model id does not work, and which provider serves a model
  changes as you log in or connect providers),
- whether any logged-in provider can actually serve the model you wrote,
- whether the variant is one that model supports,
- the timestamped backup that makes a mistake recoverable,
- the invariant that the config on disk equals the active preset — break it and the user gets a
  "something else wrote your config" prompt next time they open the TUI.

`omodel set` does all of that and writes both files together. Use it.

## 2. Target ids

Everything is addressed by a target id:

```
main                         OmO Native (default): the model `omo`'s TUI starts on
agent:<name>                 e.g. agent:explore (native) or agent:sisyphus (--harness opencode)
agent:<name>.ultrawork       --harness opencode only: agents where omo honors it (sisyphus)
agent:<name>.compaction      --harness opencode only: valid on every agent
cat:<name>                   e.g. cat:quick, cat:architect
```

Do not guess names — enumerate them:

```sh
omodel targets --json
```

## 3. The loop

Ask what a target can run, then set it to one of the answers:

```sh
omodel candidates cat:deep --json
omodel set cat:deep chatgpt-subscription/gpt-6.3-astra --variant medium
```

**Use a candidate's `value` verbatim.** It is already `provider/model`; do not assemble that
string yourself. Each candidate also carries `variants` — for OmO Native, a thinking model carries
omo's reasoning ladder (`off` … `max`) and a non-thinking model gets `[]`. Under `--harness opencode`,
`variants` comes from cached `opencode --verbose` where an **empty** list means no cached set yet
(not "no levels", so `--variant` is accepted unchecked).

⚠ **Every model id on this page is illustrative, and some are certainly out of date.** omo
revises its suggested models most weeks, and which providers serve them depends on what this
user has logged in / connected. Never copy an id from this page into a `set`; take it from
`candidates`.

The candidate list is omo's fallback chain filtered to models you can actually run, one row per
serving provider, dedicated providers before gateways. A model omo suggests but nobody serves is
not listed at all.

Preview any change before making it:

```sh
omodel set cat:deep chatgpt-subscription/gpt-6.3-astra --variant medium --dry-run --json   # writes nothing; `diff` carries the change
```

## 4. Exit codes

```
0  success
1  omodel failed — unwritable path, malformed config. Stop and report.
2  usage error — bad arguments or bad stdin JSON.
3  refused — unknown target, unavailable model, bad variant, GPT-only violation.
   Your request was wrong. Read the message, pick a different candidate, retry.
```

The 1-vs-3 split is the important one. **3 means try something else; 1 means stop.** Do not retry
a 1 and do not give up on a 3.

Failures also come back as JSON when you pass `--json`:

```json
{ "schema": 1, "ok": false, "error": "unavailable",
  "message": "no connected provider serves 'ghost/nope' — run `omodel candidates cat:deep` for what you can run, or pass --force.",
  "target": "cat:deep", "value": "ghost/nope",
  "harness": "native", "sync_conflict": false }
```

`error` is a stable slug: `unknown_target`, `bad_value`, `unavailable`, `bad_variant`,
`gpt_only` (`--harness opencode`: `hephaestus`), `unknown_preset`, `active_preset`, `bad_input`,
`write_failed`, `harness_unavailable` (OmO Native on the pre-4.19.3 legacy config path, on a file
that still has the old `"[senpi]"` block and no `"[native]"`, or bundled data without a native
section — pass `--harness opencode` for the OpenCode plugin; exit 3), `main_unwritable` (omo's
settings can't be edited for `main`), and `bad_config` (the config file could not be read or parsed
— exit 1, so stop and report it). A mistyped command line (unknown verb or flag, missing argument)
is `bad_input` with exit 2.

## 5. Commands

Every command takes `--config PATH` (use a temp path for anything experimental), `--json`, and
`--harness native|opencode` (default `native`; see §10 for OmO Native details and §11 for
OpenCode).

| Command | What it does |
|---|---|
| `omodel agent-guide` | Print this page. |
| `omodel targets` | Every target id you can set. |
| `omodel show` | Current assignments, logged-in/connected providers, presets. |
| `omodel candidates <target>` | What that target can be set to. |
| `omodel check` | Problems with the current config; **exit 3** if any. Reports anything `set` would refuse, plus a `agents`/`categories` key that isn't an object. |
| `omodel set <target> <provider/model>` | Set one model. `--variant`, `--dry-run`, `--force`. |
| `omodel clear <target>` | Remove a target's model. |
| `omodel apply` | Set many at once from stdin JSON, in one save. |
| `omodel preset ls\|use\|new\|rm` | List, switch, add, delete presets. |

Payload shapes (all stamped `"schema": 1` — refuse a major you don't recognise):

```json
// omodel show --json
{ "schema": 1, "ok": true, "omodel_version": "0.9.0",
  "config_path": "/home/you/.omo/omo.jsonc", "config_scope": "opencode",
  "harness": "native", "degraded": false, "degraded_reason": null,
  "providers": ["chatgpt-subscription", "zai"],
  "active_preset": {"index": 0, "name": "default"},
  "presets": [{"index": 0, "name": "default", "models": 12, "active": true}],
  "sync_conflict": false,
  "main_settings": {"settings_path": "/home/you/.omo/agent/settings.json",
                    "state_path": "/home/you/.omo/agent/state.json",
                    "problem": null, "shadowed_by": null},
  "targets": [{"target": "cat:deep", "kind": "cat", "name": "deep",
               "model": "chatgpt-subscription/gpt-6.3-astra",
               "provider": "chatgpt-subscription", "bare": "gpt-6.3-astra",
               "variant": "medium", "assigned": true, "available": true, "known": true}] }

// omodel candidates cat:deep --json
{ "schema": 1, "ok": true, "target": "cat:deep", "degraded": false, "degraded_reason": null,
  "gpt_only": false, "sync_conflict": false, "harness": "native",
  "current": "zai/glm-5.3",
  "candidates": [{"index": 0, "source": "omo", "provider": "chatgpt-subscription",
                  "model": "gpt-6.3-astra", "value": "chatgpt-subscription/gpt-6.3-astra",
                  "variant": "medium", "substitute_for": null,
                  "warn": [], "current": false, "settable": true, "blocked_by": null,
                  "variants": ["off", "minimal", "low", "medium", "high", "xhigh", "max"]}] }

// omodel set … --json
{ "schema": 1, "ok": true, "target": "cat:deep", "from": "zai/glm-5.3",
  "to": "chatgpt-subscription/gpt-6.3-astra", "variant": "medium", "warn": [], "changed": true,
  "sync_conflict": false, "harness": "native",
  "dry_run": false, "backup": "…/.backup/20260726-123728.728.jsonc", "diff": "…" }
```

These show every key each payload carries; `sync_conflict` and `harness` are on all of them once
a session opens (§9).

`substitute_for` means the row stands in for a model omo named that you don't have — e.g. omo
wants `glm-5`, you have `glm-5.2`, so the row is `glm-5.2` with `substitute_for: "glm-5"`. It is
informational; `value` is still what gets written.

`settable: false` marks a row `set` would refuse. The list always shows the target's *current*
assignment even when omodel would not let you choose it — a GPT-only agent already holding a
non-GPT model, or a model whose provider is no longer connected. **Pick only from rows where
`settable` is `true`**; it is computed by the same check `set` runs, so it will not mislead you.

## 6. `degraded: true` means unknown, not empty

If `omo` (or `opencode` under `--harness opencode`) is missing, unreadable, or (under native) has
no logged-in provider, omodel cannot tell what you can run. Then:

- `providers` is `[]`, and `candidates` holds nothing from omo's chain (at most the target's
  current assignment, as a `source: "add"` row, so you can still see what is set),
- `available` on every target is `null`, not `false`,
- `check` reports no availability problems, because it cannot know of any,
- `set` skips the availability guard rather than refusing everything.

**Do not conclude a model is unusable from an empty candidate list.** Check `degraded` first. If
it is true and that matters, inspect `degraded_reason` (on `show`, `candidates` and `check`):
`"omo is not on PATH"` (or `"opencode is not on PATH"`), a message saying no logged-in provider
was found (run `omo` `/login`), or what the CLI did instead of answering — exited non-zero, printed
nothing, timed out (`omodel --refresh-models` retries it, with `--harness opencode` if editing
OpenCode).

## 7. Changing several models: use `apply` or `preset use`

Every save snapshots the config to `.backup/` and the ring keeps only the newest **20**. Eleven
separate `set` calls therefore evict eleven of the user's own snapshots. Prefer one call:

```sh
echo '{"agent:explore": {"model": "zai/glm-5.3", "variant": "low"},
       "cat:quick": "zai/glm-5.3"}' | omodel apply --json
```

A value may be an object (`{"model": …, "variant": …}`) or a bare model string. Those are the
only two keys: the reasoning level goes under `variant` even when the config spells it
`reasoning`, and any other key is refused (`bad_input`, exit 2) rather than ignored. Validation is
all-or-nothing: if any entry is bad, nothing is written and you get exit 3 (or 2 for a misshapen
entry) — so a half-applied config never lands.

`omodel preset use <name>` switches a whole named set of assignments in one save, and is the
cheapest bulk change available. Native and OpenCode keep separate preset lists.

**Never run two mutating commands at once.** Each one reads the config, changes it, and writes it
back with no locking, so concurrent `set` calls overwrite each other — every process reports
`"ok": true` and only the last write survives. If you are used to firing independent tool calls in
parallel, do not do it here: batch them into one `apply` instead. Read-only verbs (`show`,
`candidates`, `targets`, `check`) are safe to run in parallel.

## 8. Presets

A preset is a named set of assignments. Exactly one is active, and **the config on disk always
equals the active preset.** Your edits go into the active one. `omodel preset use` banks the
current edits into the preset you are leaving before switching, so nothing is lost. `rm` refuses
to delete the active preset — switch away first.

## 9. Safety

- `--dry-run` on `set` / `clear` / `apply` writes nothing; with `--json` the payload's `diff`
  field shows exactly what would change. Use it when you are unsure.
- A command that would change nothing writes nothing — no file rewrite, no backup. `changed:
  false` is success, not failure.
- `--config PATH` for anything experimental. The default path is the user's real, live config.
- Every save keeps a timestamped backup, and the very first save pins the original permanently.
  The user restores with `omodel --restore` (interactive — **do not call it**, it blocks on a
  prompt).
- `--force` overrides the unavailable-model and invalid-variant refusals. Don't reach for it to
  make an error go away; the guard is usually right. Under `--harness opencode`, it does **not**
  override the GPT-only rule on `hephaestus`.
- If `sync_conflict` is `true`, something outside omodel wrote the config and it matches no
  preset. **Your next write adopts it**: because the config on disk must always equal the active
  preset, writing anything folds the whole foreign config into that preset — including targets
  your command never mentioned. That is a real decision and it is not yours to make silently.
  Tell the user, and offer the two clean resolutions: `omodel preset new <name>` keeps the
  foreign state as its own preset without touching the others, and `omodel preset use <name>`
  discards it and returns to a known one. Both are non-destructive; a bare `set` is not.
  `sync_conflict` appears on every payload, so check it before your first write, not after.

## 10. OmO Native (default) and `main`

By default (`--harness native`), omodel edits the `"[native]"` block of `~/.omo/omo.jsonc` —
used by the standalone `omo` command.

- **Availability** is omo's model list (`omo --list-models`, auto-invalidated when `omo` or its
  `models-store.json` / `models.json` changes) limited to the providers the user is logged into in
  omo (its `auth.json`, the provider API-key environment variables, custom providers in its
  `models.json`). A login omodel cannot see shows as `unavailable`; `--force` still writes it.
- **It does not install, authenticate or connect providers.** If a model isn't available, logging in
  via `omo` `/login` is the user's to run — not omodel's.
- **It does not choose models for you.** `candidates` tells you what is possible; which one suits
  the user's cost, speed and quality tradeoff is a judgement call — make it explicitly, or ask.
- **`harness_unavailable`** (exit 3) means OmO Native can't be edited in this file: it is the
  pre-4.19.3 config path (pass `--harness opencode` if editing the OpenCode plugin), or it still has
  the old `"[senpi]"` block and no `"[native]"` (ask the user to rename it — writing `[native]` would
  make omo ignore everything in `[senpi]`).
- **Variants**: for a model omo lists as a thinking model, `variants` is omo's whole ladder
  (`off` … `max`) — omo moves an unsupported level to the nearest one the model has. A model that
  doesn't think gets `[]`.
- **Presets** live in `.omodel-presets-native.json`, separate from OpenCode's presets.
- **`main`** is the model the interactive `omo` starts a new session on. It is stored in omo's
  `~/.omo/agent/settings.json` (and its reasoning level in `state.json`), not in `omo.jsonc`;
  omodel changes only those keys. `candidates main` lists omo's model-profile lanes. Leave out
  `--variant` to keep the level omo already remembers for that model. `main_unwritable` (exit 3)
  means omo uses a `settings.jsonc` there or a file can't be read — tell the user. `omodel check`
  reports `main_shadowed` when omo's `enabledModels` is set, because omo then starts on those
  instead. omo itself changes `main` too; a preset switch sets it only when that preset has one.
  Under `main_unwritable`, `preset use` still switches but leaves `main` alone, and its payload
  says `main_skipped: true` with the reason in `main_skipped_reason`.
  `show --json` carries the file paths as `main_settings`. omo's `model_profile` is not managed
  (the TUI ignores it).

## 11. OpenCode plugin: `--harness opencode`

The OpenCode plugin reads the `"[opencode]"` block of `~/.omo/omo.jsonc` (or the top level on the
pre-4.19.3 `~/.config/opencode/oh-my-openagent.jsonc`). Pass `--harness opencode` (either side of
the verb) to edit it:

```sh
omodel targets --harness opencode --json
omodel candidates agent:sisyphus --harness opencode --json
omodel set agent:sisyphus opencode/claude-opus-5 --variant max --harness opencode
```

Under `--harness opencode`:

- **The targets are OpenCode's**, including `sisyphus`, `hephaestus`, `.ultrawork` (on `sisyphus`),
  and `.compaction` (every agent); there is no `main` target or `architect` category.
- **Availability** comes from `opencode models` (cached 24h; if missing, `opencode auth login` is
  the user's to run). Provider ids differ from OmO Native (`anthropic`, `openai`, `zhipuai`,
  `moonshotai-cn`, `opencode`, …) — take `value` from `candidates`.
- **Variants** come from cached `opencode --verbose` for each `(provider, model)` pair. An empty
  `variants` list means no information (nothing cached yet, or the provider reports none), so
  `--variant` is accepted unchecked.
- **`hephaestus` is GPT-only.** `set` and `apply` refuse a non-GPT model on `hephaestus` (and its
  `.compaction` sub-target) even with `--force`: omo's `no-hephaestus-non-gpt` hook would reassign
  the session otherwise. (`preset use` applies a stored preset wholesale; `omodel check` reports
  it.)
- **Presets** live in `.omodel-presets.json`.
