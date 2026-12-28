# Changelog

All notable changes to oModel are documented here.
Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

## [0.9.2] — 2026-12-28

### Changed

- Bundled suggestions now follow omo 5.1.200: `claude-opus-5-6` becomes the current Opus ahead
  of `claude-opus-5-5` across OpenCode (`sisyphus`, `oracle`, `prometheus`, `metis`, `momus`,
  `visual-engineering`, `unspecified-high`) and Native (`plan-consultant`, `plan-reviewer`,
  `omo-native-code-reviewer`, `omo-native-gate-reviewer`, `visual-engineering`,
  `unspecified-high`), and replaces `claude-opus-5-5` at the head of Native `main`.

## [0.9.1] — 2026-12-21

### Changed

- Bundled suggestions now follow omo 5.1.170: `librarian` is retired (10 OpenCode agents, 6 Native
  agents), `artistry`, `ultrabrain`, and `writing` are retired (5 OpenCode categories, 6 Native
  categories), `visual-engineering` drops `gemini-4-argon`, and Native `main` adds `github-copilot`
  and `opencode` providers for `gpt-6.1-sol`.
- Configs and presets carrying retired `artistry`, `git`, `ultrabrain`, or `writing` category keys
  now load under their canonical omo names (`visual-engineering`, `quick`, `deep`, and
  `unspecified-low`) without marking the config unsaved, and CLI commands targeting them refuse
  with a pointer to the replacement.
- Leftover `agents.librarian` entries stay unaliased on load (matching omo's behavior so they do
  not overwrite `agents.explore`); CLI refusals and `omodel check` now point `agent:librarian` to
  `agent:explore`.

## [0.9.0] — 2026-12-14

OmO Native (`native`) is now oModel's default harness across the TUI, CLI, and `Session.build`.
If you use the OpenCode plugin (or the pre-4.19.3 config path), pass `--harness opencode` or press
`t` in the TUI to switch between `native` and `opencode`.

### Highlights

- **OmO Native by default:** plain `omodel`, `--print`, `--check`, `--refresh-models`, and all
  JSON subcommands now target `"[native]"` in `~/.omo/omo.jsonc` (plus `main` in
  `~/.omo/agent/settings.json`), with `--harness opencode` hints on legacy-config refusals.
- **Fresher native model availability:** the cached `omo --list-models` snapshot now
  auto-invalidates when `omo`, `models-store.json`, or `models.json` updates, and `r` /
  `--refresh-models` refreshes `omo`'s catalogs before re-listing.
- **Safer GPT-6 substitution:** missing GPT-6 recommendations now stay within their tier
  (`astra`, `sol`, `terra`, `luna`) instead of falling back across tiers.

### Changed

- OmO Native (`native`) is now the default harness across the CLI, TUI, and `Session.build`,
  while keeping `t` in the TUI (`native ⇄ opencode`) and `--harness opencode|native` everywhere.
  Pass `--harness opencode` when targeting the OpenCode plugin or the pre-4.19.3 config path.

### Fixed

- Native harness (`native`) now invalidates its cached `omo --list-models` snapshot when
  `omo`'s `models-store.json`, `models.json`, or the `omo` binary updates, and `r` /
  `--refresh-models` runs `omo update --models` best-effort before re-listing so newly published
  remote models (such as `gpt-6.3-astra`) appear immediately.
- Missing GPT-6 recommendations (such as `gpt-6.3-astra`) no longer fall back across GPT-6 tiers
  to `gpt-6.1-terra`; same-line substitution now matches within the same tier (`astra`, `sol`,
  `terra`, `luna`) across omo's split `gpt-6*` families.
- `omodel show` (prose) and `omodel --print` now show retired `deep-low` / `deep-high` category
  keys under their canonical `deep` name, matching `omodel show --json` and the TUI.

## [0.8.7] — 2026-12-14

### Changed

- Bundled suggestions now follow omo 5.1.111: `deep-low` and `deep-high` collapse back into one
  `deep` category (8 OpenCode categories, 9 Native categories), Astra recommendations move to
  `gpt-6.3-astra` (dropping older `gpt-6-astra` rungs), and `multimodal-looker`'s last fallback
  moves from retired `gpt-5-nano` to `gpt-6-luna`.
- Configs and presets carrying retired `deep-low` or `deep-high` keys now load as `deep` without
  marking the config unsaved (explicit `deep` wins; when both split keys appear without `deep`,
  the first in document order wins), and CLI commands targeting `cat:deep-low` or `cat:deep-high`
  refuse with a pointer to `cat:deep`.

### Fixed

- Native's `omo-native-gate-reviewer` now keeps its own `high` variant override across its
  borrowed category rungs instead of inheriting `deep`'s `medium` or `unspecified-high`'s `max`.

## [0.8.6] — 2026-12-07

### Changed

- Bundled suggestions now follow omo 5.1.101, updating Native `unspecified-low` (and
  `omo-native-qa-executor`) recommendations from `qwen3.8-max-preview` to `qwen3.8-max`.

### Fixed

- When omo splits one model across provider-specific chain rungs with different variants
  (such as `qwen-token-plan` vs `alibaba-token-plan` or `openai` vs `github-copilot`),
  each listed provider now receives its own rung's variant instead of inheriting the first
  rung's variant; unlisted providers keep matching the highest-priority rung.

## [0.8.5] — 2026-11-23

### Changed

- Bundled suggestions now follow omo 5.1.81. The refresh adds GPT-6.2 Astra and Sol
  recommendations for OpenCode and Native, and oModel recognizes both as OpenAI models
  when ordering providers.

## [0.8.4] — 2026-11-16

### Changed

- Bundled suggestions now follow omo 5.1.72, adding Claude Fable 5.2 recommendations for
  OpenCode and Native. The weekly refresh accepts its `max` and `xhigh` recommendations.

## [0.8.3] — 2026-11-12

### Fixed

- The 0.8.2 standalone Linux binary failed to open the TUI on Debian 13 with `GLIBC_2.42` not
  found. Linux release builds now use Ubuntu 24.04, and the release smoke test opens and quits
  the TUI instead of checking only headless commands.

## [0.8.2] — 2026-11-11

### Changed

- The Linux binary is about half the size: the release build now strips debug info from the
  libraries it packs (0.8.0 was 28.5 MB on Linux against 14.3 MB on macOS).

### Fixed

- Native now recommends Kimi K3.1 Pro on `kimi-code-plan-cn` and `kimi-coding`, whose catalog id
  is `k3.1-pro`; selecting it saves that provider-specific id unchanged.

## [0.8.1] — 2026-11-02

### Changed

- Bundled suggestions now follow omo 5.1.57, adding Kimi K3.1 Pro on the providers that serve
  it while keeping Kimi K3 fallbacks for the others.

### Fixed

- The weekly suggestion refresh accepts omo 5.1.57's `kimi-k3.1-pro@max` recommendation and
  keeps Native main-model recommendations instead of dropping them from the generated data.

## [0.8.0] — 2026-10-27

### Added

- OmO Native support. `--harness native` (on the TUI, `--print`, `--check`, `--refresh-models`
  and every JSON subcommand) edits the `[native]` block that the standalone `omo` command reads,
  instead of `[opencode]`. You get native's own agents and categories, its suggested models, and
  the models you are logged into in omo. Native presets are a separate list. In the TUI, `t`
  switches between opencode and native when nothing is unsaved. Without the flag your config is
  edited as before (apart from the first fix below).
- Native's main model: a `main` target sets the model `omo` starts a new session on, and its
  reasoning level. It is stored in omo's `~/.omo/agent/settings.json` and `state.json` (only those
  keys change, and both files are backed up first), not in `omo.jsonc`. Presets can hold it.
  `omodel check` warns when omo's `enabledModels` setting would override it.

### Changed

- The TUI's top line now starts with the harness you are editing: `oModel [opencode]:` (it used
  to be `oModel:`) or `oModel [native]:`.
- JSON payloads carry a new `harness` field.

### Fixed

- On a `~/.omo/omo.jsonc` with no `[opencode]` section but an OmO Native section (`[native]`, or
  its old name `[senpi]`) or omo's Codex section (`[codex]`), plain `omodel` took the file for the
  pre-4.19.3 format: it wrote your picks at the top level, which those harnesses read too, and
  showed a "pre-4.19.3 config path" notice. It now writes them into `[opencode]` (adding that
  section and keeping the file's comments), and `show --json` reports `config_scope: "opencode"`
  for that file. Picks an earlier omodel wrote at the top level stay there and still apply to
  every harness unless its own section sets the same agent; move them under `[opencode]` by hand.
- The first save into an `omo.jsonc` whose `[opencode]` section had no agents or categories yet
  (or that had no `[opencode]` section) rewrote the whole file and dropped its comments. It now
  adds them in place.
- `omodel show` printed a model-list problem twice (a `[note]` and a `[warn]`), and when
  `opencode` failed it ran it a second time.

## [0.7.3] — 2026-10-26

Bundled suggestions now follow oh-my-openagent 5.1.48.

### Changed

- Bundled suggestions now come from omo 5.1.48. The unspecified-low category now tries
  `glm-5.3` (reasoning `high`) after `grok-4.7` and before `gpt-6.1-sol`.

## [0.7.2] — 2026-10-19

Bundled suggestions now follow oh-my-openagent 5.1.35.

### Changed

- Bundled suggestions now come from omo 5.1.35. It adds `gemini-4-argon` to four lists: oracle
  and momus try it (reasoning `high`) just before `gemini-3.1-pro`, and the visual-engineering
  and writing categories now try it first (reasoning `low`), ahead of Claude.

## [0.7.1] — 2026-10-12

Bundled suggestions now follow oh-my-openagent 5.1.30.

### Changed

- Bundled suggestions now come from omo 5.1.30. Explore, librarian and the quick category now
  suggest `claude-haiku-5-5` (reasoning `medium`) in place of `claude-haiku-4-5`, and try it
  earlier in their lists. The unspecified-low category now suggests `gpt-6.1-sol` and
  `gpt-5.6-sol` (both `medium`) in place of `gpt-5.6-terra` (`high`).

## [0.7.0] — 2026-10-05

Installs with pipx, uv or pip now need Python 3.11 or newer. Bundled suggestions now follow
oh-my-openagent 5.1.19, and this release fixes many bugs.

### Fixed

- When omodel starts and your config matches no preset, it asks whether to keep the config or
  go back to the preset. Your answer was lost on the next preset switch: after "keep", the
  preset went back to its old models, and after "go back", any edit you made next was dropped.
  Both answers now stick, and so does saving after `esc`.
- Under that same prompt, `a` (add preset) also overwrote the preset you were on with the
  changed config. It now puts the config into the new preset only, like `omodel preset new`.
- Undo could leave an undone edit in another preset. After editing preset B and switching back,
  undoing all of it left the edit in B: it came back the next time you opened B, the app said
  there were unsaved changes, and `s` would have saved it. Undo now takes it out of B too.
- A broken `opencode` (one that is on your PATH but can't run, for example built for another CPU)
  made omodel crash: `omodel --check` exited 1 with a traceback, the `--json` commands printed
  nothing, and pressing `r` closed the app. omodel now treats it like an `opencode` that can't
  read models: it shows the "couldn't read models" banner and keeps working.
- A `"model"` that isn't text in a hand-edited config (`"model": 5`, or a list) crashed the app
  when you moved onto that agent, and made `omodel show`, `check` and `candidates` fail with no
  output. It now reads as unset, and `omodel check` reports it as `malformed_model`.
- A save that failed (for example, the config's folder was read-only) still used up a backup
  slot, pushing out your oldest real backup each time; 20 failed tries left none. A failed save
  now leaves the backups as they were.
- If your config had the same key twice (two `"agents"` blocks, or two `"[opencode]"` blocks),
  saving changed the first copy, but omo reads the last one. omodel reported success and omo
  kept the old models. Saves now go into the copy omo reads.
- `omodel preset use <name>` did nothing when `<name>` was already the active preset, even when
  something outside omodel had changed the config. That is the documented way to throw such a
  change away, and with a single preset it was the only one. It now restores the preset.
- `omodel set` with the value already set (or an empty `omodel apply`) still rewrote the config
  when it had comments or its own formatting inside `"agents"` or `"categories"`: it took a
  backup and deleted those comments. It now leaves the file alone.
- When fetching a model's details from opencode kept failing, the app retried about five times a
  second on its own, starting a new `opencode` each time. It now tries again only when you move
  to another agent and back, or press `r`.
- A model whose opencode details had an unexpected shape (for example the context size as text)
  could close the app when you moved onto it. Those details are now shown as unknown.
- Pressing `s` closed the app, losing your unsaved changes, if the config file had become
  unreadable since launch. It now says the save failed and keeps your changes.
- `omodel check` passed a model written without its provider (`"gpt-5.5"` instead of
  `"openai/gpt-5.5"`), which `omodel set` refuses. When opencode was available it blamed the
  providers instead ("no connected provider serves"). It now reports `bad_value`.
- `omodel apply` ignored keys it didn't know, so `{"model": …, "reasoning": "high"}` (the config's
  own spelling) answered `ok` and set no reasoning level. It now refuses the entry and says the
  level goes under `"variant"`. A wrongly typed `variant` now exits 2 like every other bad input
  (it was 3).
- A suggestions file saved by `omodel --refresh-omo` that omodel could not read stopped every
  command, including `omodel --check`, until you deleted it. omodel now falls back to its built-in
  suggestions, and `--refresh-omo` checks the new data before it saves it.
- `omodel show`, `check`, `candidates`, `--print` and any `--dry-run` created a starter config file
  (and its folders) when the config didn't exist yet, so a mistyped `--config` path quietly became
  a new empty config. They now create nothing; the file is written on the first real save.
- A provider that spells a model differently from the others (`claude-haiku-4.5` instead of
  `claude-haiku-4-5`, or a dated build like `claude-haiku-4-5-20251001`) was missing from the
  model list. Every provider now shows, each with its own spelling, and the model's own provider
  still comes first.
- omo's own suggestions with reasoning `off` (librarian, explore, quick) were marked `⚠` as an
  unsupported variant until opencode's model details had been fetched once. They no longer are.
- The `omodel preset` replies and every error reply were missing `sync_conflict`, which is meant
  to be on every reply, so an agent refused while the config had changed outside omodel never
  found out. They now carry it.
- If `omodel preset use` switched the config but then failed to save the presets file, it only
  said "could not write", so an agent couldn't tell the config had already changed. It now says
  so (`config_written: true`), like `omodel set`, and reports the backup it took.
- A mistyped command (an unknown subcommand or flag, a missing argument) printed nothing on
  stdout even with `--json`. It now prints a `bad_input` JSON reply too, still with exit code 2.
- `omodel candidates` labelled every model you couldn't pick as "GPT-only agent", even when the
  real reason was that no connected provider serves it. It now gives the real reason, and the
  JSON rows carry it as `blocked_by`.
- Adding the same model twice with `+ add model…` listed it twice, and `x` on one of the two
  cleared the model but left the other row showing. It now keeps one row.
- Closing the variant picker with `esc` could leave the model list's `⚠` marks out of date for
  the rest of the session, if the model's details had arrived while the picker was open.
- A provider whose name has capitals or a dot (`lm.studio`, `MyGateway`) never got a model detail
  line or a variant picker. Any line from `opencode models` that contained a `/` (a warning that
  named a file path, a URL) was read as a provider. Both are fixed.
- `omodel --update` reported a connection that dropped during the download as "could not write"
  the file, pointing you at your disk. It now reports it as a network error.
- A cached model list with a time in the future (after the clock was set back) was used forever
  instead of for 24 hours. It is now treated as expired.
- A config with a single-quoted string (`'…'`, which omodel can read but omo can't) holding a `"`
  or a brace inside `"agents"` could be saved as a broken file. Every save is now checked to read
  back as intended, and falls back to a clean rewrite if it doesn't.
- When your config had `"agents"` but no `"categories"` (or the other way round), the first
  category you set made omodel rewrite the whole file and drop all its comments. The missing
  block is now added next to the other one, and the comments stay.
- `omodel --restore` copied the backup straight over your config, so a full disk part-way could
  leave it cut short, and the backups could grow past 20. It now writes the way a save does, in
  one step, and keeps 20. Saves also flush the file to disk before replacing the old one.
- If `.omodel-presets.json` was a symlink (a dotfile manager), saving replaced it with a plain
  file, so the managed copy stopped updating. It now writes through the link.
- A presets file omodel couldn't use was only kept as `.corrupt` when it wasn't valid JSON; one
  with the right version but the wrong shape was overwritten without a copy, and a second broken
  file replaced the first one's copy. Both are now kept (`.corrupt`, `.corrupt.1`, …).
- `install.sh` and `omodel --update` installed a release anyway when its checksum file was
  missing, empty, or (for `install.sh`) failed to download for any reason. They now stop with
  nothing installed. Every release since 0.2.0 has a checksum. For `install.sh`,
  `OMODEL_SKIP_VERIFY=1` skips the check on purpose.
- `install.sh` now runs the downloaded binary before installing it, so on a system whose glibc is
  too old it stops and points you to pipx instead of installing a binary that can't start. It also
  installs in one atomic step, and a partly downloaded copy of the script runs nothing.

### Changed

- Bundled suggestions now come from omo 5.1.19. The only change: for momus, `gpt-6-astra`
  through `opencode` now suggests reasoning `high` instead of `xhigh`.
- Installing with pipx, uv or pip now needs Python 3.11 or newer (it was 3.9). Python 3.9 is no
  longer supported upstream and 3.10 stops this month. The prebuilt binaries are not affected.
  If your pipx uses an older Python, reinstall with
  `pipx install --force --python python3.12 git+https://github.com/zhoufanscut/oModel`.
- Updated Textual to 8.2.8. It fixes a crash when clicking the screen's padding. In the
  add-model and preset-name text fields, `alt+backspace` now deletes the word before the cursor
  and `super+backspace` deletes back to the start of the line.

## [0.6.2] — 2026-10-01

Bundled suggestions now follow oh-my-openagent 5.1.7, plus two fixes.

### Changed

- Bundled suggestions now come from omo 5.1.7. The model suggestions are the same as 5.1.5.
  omo 5.1.7 now stops with an error when Hephaestus is given a non-GPT model, where it used to
  switch to Sisyphus quietly. omodel already blocked that pick, so nothing changes in use.

### Fixed

- `omodel --update` from the standalone binary failed on macOS with `CERTIFICATE_VERIFY_FAILED`
  (`unable to get local issuer certificate`). The binary couldn't find any CA certificates; it
  now falls back to the system's own bundle (`/etc/ssl/cert.pem` on macOS).
- The cursor in the candidate list could vanish when a model's detail line finished loading
  right after you moved it, and `v` then did nothing, with no message. The cursor now stays
  where you put it.

## [0.6.1] — 2026-09-30

Bundled suggestions now follow oh-my-openagent 5.1.5.

### Changed

- Bundled suggestions now come from omo 5.1.5. `deep-low` now suggests `gpt-6.1-sol` and
  `gpt-6.1-sol-fast` first, `quick` adds `glm-5.3-flash` and `mimo-v2.6-flash`, and
  `unspecified-low` now suggests `claude-sonnet-5-5` first. `gpt-6.1-sol` is known as its own
  model family, so its variant list (`low` to `max`, no `minimal`) is checked correctly.

## [0.6.0] — 2026-09-28

Support for oh-my-openagent 5.0.x. omo 5.0 split the `deep` category into `deep-low` and
`deep-high`, and the bundled suggestions now follow omo 5.0.1. If you are still on omo 4.19,
stay on omodel 0.5.1 — a 4.19 omo does not read `deep-low`.

### Added

- `show`, `candidates` and `check` (`--json`) carry `degraded_reason`: why availability is
  unknown — `opencode is not on PATH`, or what `opencode models` did instead of answering
  (exited non-zero, printed nothing, timed out). `degraded: true` alone read the same for a
  missing opencode and a broken one, and only the first is fixed by installing it. Every verb
  now also says so on stderr.

### Changed

- Bundled suggestions now come from omo 5.0.1. omo split the `deep` category into `deep-low`
  and `deep-high`, so there are 9 categories now, not 8. The fallback chains follow omo's new
  models (`gpt-6-astra`, `gpt-6-luna-fast`, `claude-fable-5-1`, `claude-opus-5-5`, …), and the
  `vercel` and `quotio-openai` providers are no longer suggested (`chatgpt-subscription` is new).
- A `deep` category in your config or in a saved preset now shows up as `deep-low`, the same way
  omo 5.0 reads it (if `deep-low` is also set, the old `deep` is dropped, as omo does). The new
  name is written with your next save. `omodel set cat:deep` is refused with a message that
  points to `cat:deep-low`.

### Fixed

- A provider's `-thinking`, `-free`, `-base`, `-instruct`, `-chat` or `-draft` build no longer
  stands in for the bare model omo named as if it were that model. `glm-5.2-thinking` filled a
  `glm-5.2` slot as an exact match — no `≈`, no warning — the same hole `mini` fell through in
  0.5.1, one suffix family over. Such a build now shows as a marked `≈` substitute when it is
  the same family as the model omo named, and is not offered at all when it is not (omo files
  `kimi-*-thinking` as its own family; `big-pickle` has none) — never as the model itself.
- Saving no longer changes what kind of file your config is. A save used to reset its permission
  bits to 0600, replace a symlinked config (a dotfile manager pointing `~/.omo/omo.jsonc` at a
  repo file) with a detached copy, turn every CRLF line ending into LF, and — for a file with a
  UTF-8 byte-order mark — drop every comment in the document. Bits, link, endings and comments
  all survive now (a file that mixes endings keeps each line's own), and the preview diff
  compares exactly what the save compares, listing only the lines that change.
- `--json` always answers with JSON. A config that could not be parsed — or could not be opened
  at all: `--config ~/.omo`, one component short of the file, or a file you cannot read — made
  every verb exit 1 with an empty stdout (the unreadable case as a raw traceback). Both now
  return the standard failure payload with `error: bad_config`.
- `omodel preset use +-1` (any preset reference `int()` refuses) is an `unknown_preset` refusal
  instead of a traceback.
- `--dry-run` reports `changed: true` whenever the real run would write. It looked at the config
  diff alone, so a write that only adopts a foreign config into the active preset (a sync
  conflict) previewed as a no-op and then wrote.
- `apply --json` reports the reasoning level it actually wrote: asked for `none`, it echoed
  `none` back for a file that now said `off`.
- `omodel --check` counts the targets omo actually defines (31), not an `ultrawork` sub-target
  on every agent (41) — ten of which every other verb refuses.
- `omodel --restore` no longer burns a backup slot when asked for a backup that does not exist.

## [0.5.1] — 2026-08-03

Catches up with oh-my-openagent 4.19.4, which moved a number of model ids and
renamed its lowest reasoning level. If you are on 4.19.4, this is the release
that stops omodel suggesting models omo no longer recommends.

### Fixed

- You can set a model's reasoning to **off** again. omo 4.19.4 renamed its lowest reasoning level
  from `none` to `off` and made it a real setting; opencode still calls it `none`, and omodel sat
  between the two spellings. It treated `none` as "no setting at all", so the pickers hid it and
  saving quietly removed the key — turning *reasoning off* into *use the model's default*, which
  on a reasoning model is the opposite. Asking for it by omo's name (`--variant off`) was refused
  outright, leaving `--force` as the only way to write a level omo recommends itself (its `quick`
  category asks for it on two models). omodel now translates between the two, so `off` shows up
  in the pickers, `--variant off` and `--variant none` both work, and a config that already said
  `none` is updated to `off` the next time you save it — the same thing omo was already reading
  it as.
- Keep a cheaper size/tier model out of a full-size slot. Whether a trailing token like `mini`
  or `nano` marks a genuinely different model was decided purely from the ids omo currently
  recommends, so when omo 4.19.4 dropped its last id containing `mini`, a provider's
  `gpt-5.4-mini` started filling a `gpt-5.4` slot as an exact match — presented as the model
  itself, with no `≈` and no warning. Those words are now always treated as a distinct model.

### Changed

- Refresh the bundled omo suggestions to oh-my-openagent 4.19.4. Notable id moves: `glm-5` →
  `glm-5.2`, `claude-sonnet-4-6` → `claude-sonnet-5`, `gemini-3-flash` → `gemini-3.6-flash`,
  `gpt-5.6-luna` → `gpt-5.6-luna-fast`, `qwen3.5-plus` → `qwen3.7-plus`; new `deepseek-v4-flash`,
  `deepseek-v4-pro`, `mimo-v2.5-pro`, `qwen3.6-flash`, `qwen3.8-max-preview` and
  `grok-4.20-0309-non-reasoning`. omo also renamed its `none` reasoning level to `off` and
  retired `thinking`.
- The pickers' "no reasoning level" row is now labelled `(default)` rather than `(none)`. It sits
  next to a real `off` that does the opposite thing, and the old name matched neither.

## [0.5.0] — 2026-08-03

Support for oh-my-openagent 4.19.3+, which moved its configuration to
`~/.omo/omo.jsonc` and nested the model assignments under `"[opencode]"`.
If you have upgraded omo, this release is what makes `omodel` work again.

### Fixed

- Read and write oh-my-openagent's unified config at `~/.omo/omo.jsonc`. Since omo 4.19.3 the
  legacy `~/.config/opencode/oh-my-openagent.jsonc` is moved aside on first launch and read by
  nothing but the migration engine, so omodel was showing every model as unset, reporting saves
  that changed nothing, and recreating the legacy file it had just lost. Assignments now go to
  the `"[opencode]"` block omo actually resolves — a top-level `agents` is valid JSON and saves
  fine, but omo folds base → `[opencode]` with the block winning, so it never took effect.
  (#12)
- Write the reasoning level as `reasoning`, not `variant`, in unified configs. omo resolves
  every source's `reasoning` before any source's `variant`, and a category's `reasoning`
  outranks an agent's `variant` — so a `variant` written into a migrated config was accepted,
  saved, and then silently overridden, sometimes by a different object entirely. `ultrawork` and
  `compaction` keep `variant`: that is the only spelling their override reads. Existing configs
  are unchanged; all three spellings are still read, in omo's own order.
- Keep comments and surrounding config intact on a unified document. Rewriting only the
  `agents`/`categories` spans now works at `"[opencode]"` depth — previously the missing
  top-level key sent the whole file through a clean rewrite, dropping comments and reflowing
  everything around them.
- Never recreate the legacy config file. A fresh scaffold lands at `~/.omo/omo.jsonc` in the new
  shape; the old path is used only when it is the only config that exists, with a one-line
  notice that omo no longer reads it.

### Changed

- Presets and backups follow the config to `~/.omo/`. A presets file left beside the old config
  is adopted once and the original removed, so upgrading does not start you over from a single
  default. The original is deleted only after the copy has been written and read back intact.
- `omodel --restore` refuses a backup whose format doesn't match the live config, and exits 3
  instead. Restoring is a verbatim copy, so putting a pre-4.19.3 snapshot back over
  `~/.omo/omo.jsonc` would leave keys at the document root that omo's schema rejects — and omo
  answers a rejected config by falling back to its defaults, which would have wiped far more
  than your model assignments. There is no override for this one.
- The pinned pre-oModel config is carried over to `~/.omo/.backup/original-legacy.jsonc` when the
  config moves, so it stays readable. It is not offered as a restore candidate (it is in the old
  format), and it leaves `original.jsonc` free for the first save at the new location to pin your
  unified config — a snapshot you *can* restore. The older timestamped snapshots stay where they
  are.
- `omodel show --json` reports `config_scope` (`"opencode"` or `"root"`), so an agent can tell
  which shape the config is in.
- A config that spells the reasoning level differently from the one omodel writes no longer
  reports a sync conflict on every launch. `variant`, `reasoning` and `reasoningEffort` mean the
  same thing to omo, so they now compare equal when checking whether the config still matches a
  preset — previously a config nobody had edited could look permanently unsaved, and repeated
  no-op saves each claimed to have changed something.
- A config file whose top level is not a JSON object (an array, say) reports the same readable
  parse error as any other malformed file instead of a stack trace.
- `--refresh-omo` works against oh-my-openagent 4.19.3+ again. omo's reasoning-vocabulary change
  removed the module the extractor read its variant list from, so the refresh had been failing —
  and, because it treated that as non-fatal, reporting success while regenerating nothing. It now
  exits non-zero when the extractor runs and fails, so the weekly refresh goes red instead of
  green. A missing omo checkout or missing `bun` is still non-fatal, as before.

## [0.4.0] — 2026-08-01

### Added
- `omodel --update` — update omodel itself to the latest GitHub release. It tells you what's
  available and asks before installing anything, so it doubles as "is there a newer version?"
  and saying no costs nothing; `--yes` skips the prompt for scripts, and with `--json` or no
  terminal to answer on it reports and stops. If you installed the standalone binary (the
  `install.sh` path), saying yes replaces it in place: it downloads the release tarball, checks
  it against the published sha256, and **runs the new binary and asks it for its version before
  swapping it in**, so a download that arrived truncated — or a linux build that needs a newer
  glibc than your machine has — leaves your working omodel exactly where it was. If you
  installed with pipx, uv or pip instead, it prints the exact command for your install and exits
  3 rather than writing into a tree another tool owns. This is the only time omodel talks to the
  network; launching it still doesn't.

### Changed
- Bundled omo suggestions refreshed to v4.19.2 (from v4.19.1): `claude-opus-4-8` → `claude-opus-5`
  throughout, `claude-fable-5` and `kimi-for-coding-highspeed` join the chains, `gpt-5.4-mini` →
  `gpt-5.4-mini-fast`. Still 11 agents, 8 categories, 15 families.
- Documentation accuracy pass. The README's screenshot is now captured from a real render rather
  than drawn by hand — it was showing a column of model names beside each agent that the app has
  never had, and was missing the presets card entirely. Its providers are also generic now, so the
  picture doesn't advertise whichever ones the author happens to use. Alongside that: pointers to
  `_GPT_ONLY_AGENTS` / `_ULTRAWORK_AGENTS` "in `app.py`" now name `session.py`, where they actually
  moved in 0.3.0; the release matrix no longer claims a `darwin-x64` binary that 0.2.0 stopped
  building; and the model ids in `omodel agent-guide` are refreshed, with the warning that they are
  illustrative moved up to the first example an agent reads. The docs also stop claiming the `?`
  key overlay fits without scrolling — it needs a 30-row terminal and never did fit an 80x24 one.
  The overlay is unchanged and scrolls fine; only the claim was wrong.
- `omodel agent-guide`'s JSON examples now show every field the payloads actually carry. They were
  missing `sync_conflict` on all three — the one the guide tells an agent to check before its first
  write — and `settable` on a candidate row, two lines above the paragraph explaining what
  `settable: false` means.

### Fixed
- Candidate rows no longer flag `⚠ variant` on omo's own suggestion and then drop the flag the
  moment you pick something. Variant sets were being discarded once the 24h cache expired, which
  doesn't get you fresher data — it gets you none, leaving a coarse guess in its place. They're
  read at any age now, and the background fetch re-renders the candidate list when it lands
  instead of leaving the rows stale until your next edit. A fetch that landed while the `?` overlay
  was open used to skip that re-render with nothing ever retrying it, so the rows stayed wrong for
  the rest of the session.
- A variant chosen with `v` on a row that isn't the currently-set model no longer reverts to omo's
  suggested variant when a background fetch happens to land. The pick could vanish with no action
  on your part, and a later `Enter` then wrote the wrong variant. The same pick also outlived
  deleting and re-adding a sub-target, and would then be written on the next `Enter`.
- `omodel candidates --json` can no longer advertise a variant that `omodel set --variant` then
  refuses with exit 3. The two read the same providers in the same order now; only the verdict is
  age-gated, not which provider answers it. An agent following the documented loop could hit this
  whenever a gateway's cached data and a dedicated provider's had drifted apart in age.
- The `ctrl+c` hint showed its own `[b]` markup as literal text, and pointed at a key that exits
  without offering to save. It names `q` now, which is the quit that asks.

## [0.3.0] — 2026-07-26

### Added
- **oModel can now be driven by an LLM agent.** New subcommands emit JSON and return meaningful
  exit codes, so an agent can ask what's set, ask what you can run, and change it — through the
  same rules the TUI applies. Previously the only way to change a model without the TUI was to
  hand-edit `oh-my-openagent.jsonc`, which skips the `provider/` prefix, the variant check, the
  backup and the preset invariant.
  ```sh
  omodel agent-guide                          # the whole contract, in one call
  omodel candidates agent:sisyphus --json     # what this agent can run
  omodel set agent:sisyphus opencode/gpt-5.5 --variant medium
  ```
  Also `targets`, `show`, `check`, `clear`, `apply` (many assignments, one save) and
  `preset ls|use|new|rm`. Every one takes `--json` and `--config`; the mutating ones take
  `--dry-run` and `--force`. Exit `3` means "refused — pick something else", `1` means "oModel
  failed". `--force` writes despite an unavailable model or an invalid variant; it never
  overrides the GPT-only lock on `hephaestus`, because omo's own hook would reassign the session
  and the config could not take effect anyway.
  One limitation worth knowing before you parallelise: the mutating verbs are an unlocked
  read-modify-write, so two `set` calls running at once can lose one of the two writes — both
  still report success. Batch them into a single `apply` instead. Documented in
  `omodel agent-guide` §7 rather than fixed.
- `omodel agent-guide` prints the agent contract — target ids, the candidates→set loop, the JSON
  shapes, the exit codes, and what oModel won't do. It ships inside the binary, so an agent that
  finds `omodel` on `PATH` can read it without the repo.
- Named **presets** in a card under the agent list — and they're what you edit. One is always
  active (`●`): your model changes go into it, and `s` writes it to your config. `Enter` switches
  presets (your edits stay in the one you leave), `a` adds one holding the models you're looking at
  (so does `Enter` on the last row, `+ add preset…`), `r` renames one, `x` deletes one — keep **as
  many as you like**; `tab` / `shift+tab` reach the card. `a` never replaces a preset, whatever row
  the cursor is on. First run seeds a `default` preset from the config you
  already have, so **your config always matches one of your presets** — never a state you can't get
  back to.
- Presets live next to your config in `.omodel-presets.json` (a `--config` override keeps its own
  set). Nothing is written until you press `s`, which writes the config and the presets file
  together — so quitting without saving leaves both exactly as they were.
- Deleting a preset closes the gap, and undo keeps up: models restored from a preset you deleted
  say where they landed instead of quietly ending up in a different one.
- If your config changed outside oModel — a hand edit, another tool — the next launch says so and
  asks which way to sync: adopt the config into the preset you were using, or put the preset's
  models back. Nothing is written either way until you press `s`, and `esc` leaves the question
  for later. The JSON surface reports the same thing as `sync_conflict` on every payload.

### Changed
- Internally, the editable state moved into a new headless `session.py` that both the TUI and the
  CLI edit through, so the two can't drift on what a model may be set to or what a save writes.
  No change to how the TUI behaves. Every existing flag (`--print`, `--check`, `--restore`,
  `--refresh-omo`, `--refresh-models`, `--version`) works exactly as before; `omodel --check`
  still always exits 0 for CI, while the new `omodel check` exits 3 when it finds a problem.
- Quitting with unsaved work now offers **save & quit / discard / cancel** instead of a bare
  yes/no, since discarding drops preset changes as well as config changes.
- The `?` overlay now lists `Tab`, which cycles all three panes and is the way to reach the presets
  card. It always worked; it was just never written down.
- The `?` overlay is about half as long. It's grouped by pane, so you can see at a glance that
  `enter`, `a`, `r` and `x` do different things on a preset row, and it no longer repeats what's
  already on screen (`s` / `q` / `?` sit on the hint bar, and every dialog states its own keys) or
  what needs no telling (`esc` cancels, `y`/`n` answer). It fits a 30-row terminal without
  scrolling, and scrolls with `↑↓`/`jk` below that. *(Corrected after release: this line originally
  claimed it "fits an ordinary terminal without scrolling", which was never true — the body gets
  14 rows on an 80×24 and the text is 20 lines.)*
- The hint bar reads `s save · q quit · ? help` — save and quit next to each other, `?` at the end
  as the pointer to everything else.
- Confirmation dialogs now take `←`/`→` (and `h`/`l`) to move between buttons, not just `Tab`, and
  the highlight actually moves with you — previously one button stayed coloured whichever was
  selected, so it was easy to confirm the wrong thing.
- Bundled omo suggestions refreshed to v4.19.1 (from v4.13.0), so the suggested chains now carry
  omo's current picks — `gpt-5.6-sol` / `-terra` / `-luna`, `claude-opus-4-8`, `kimi-k3` and
  `glm-5.2`. Still 11 agents, 8 categories, 15 families.
- Housekeeping with no change in behaviour: the ruff version cap was lifted and its 0.16 default
  rule set adopted (two exclusions, each explained in `pyproject.toml`); the test suite lost its
  vacuous and duplicated cases and two sources of flakiness; and the weekly suggestion-refresh PR
  no longer carries a stale "tests failed" banner after the failure has been fixed.

### Fixed
- Piping a JSON verb into something that stops reading — `omodel show --json | head`, or a pager
  you quit early — no longer exits `120` with `Exception ignored on flushing sys.stdout` on
  stderr. It reads like a crash, and `120` is a fifth exit code on a surface whose contract says
  there are four. The reader stopping is not a failure: you get `0`, and nothing on stderr.
- `x` on a model you added now deletes that row, instead of clearing whichever model happened to
  be set. Adding a model, picking a different one, then pressing `x` on the row you added used to
  unset the model you'd just picked and leave the added row in place — and there was no way to get
  rid of that row at all. `x` reads the row under the cursor now: on a row you added it removes it
  (and unsets the model too, if that's the one that was set — `u` brings both back); on any other
  row it clears the target as before.
- A model id containing square brackets no longer crashes oModel. Typing one in the add-model box
  took the app down on the keystroke, and one saved in your config (or a preset) took it down on
  every launch, before anything was drawn. Ids are now shown exactly as they are, brackets and all.

## [0.2.0] — 2026-07-04

### Added
- Press `?` for a full key-reference overlay — every keybinding, grouped (Navigate / Edit / Undo /
  Models & file / In dialogs) — so the on-screen hint bar can stay minimal.
- Add-model modal: fuzzy `provider/model` picker with an inline variant-selection step and
  Emacs-style list navigation (`Ctrl-P`/`Ctrl-N`), replacing the old free-text input.
- The candidate list now surfaces a target's current off-chain (non-omo) assignment as its own
  pickable, ●-marked row, so a hand-set model — or one that dropped off the chain — is no longer
  invisible.
- `x` on an `ultrawork`/`compaction` sub-target now deletes the whole row (undoable) instead of
  leaving an empty, unsavable placeholder behind; non-sisyphus agents can add their only sub-kind
  (`compaction`) directly, skipping the redundant one-option chooser.

### Changed
- The bottom hint bar is now a fixed, minimal `s save · ? help · q quit` (previously it was
  pane-aware and changed with focus / highlighted row / undo state). Every other key — navigation,
  `enter`/`v`/`x`/`a`, undo/redo, refresh — is documented in the new `?` overlay instead.
- The `Providers:` header now shows just the connected list; the `(cached Nh ago · r to refresh)`
  suffix was dropped (the served list is already bounded-fresh, and `r` is documented under `?`).
- Save is now **edit-in-place / text-preserving**: only the top-level `agents` and `categories`
  objects are rewritten clean; everything else in the file — other keys, formatting, and any
  comments or **commented-out config outside those two** — is preserved byte-for-byte. (Previously
  the whole file was re-emitted, dropping all comments everywhere.) The commented palette *inside*
  agents/categories is still dropped, and the full original is still pinned verbatim to
  `.backup/original.jsonc`. The save header (`// Generated by oModel`) is no longer injected over an
  existing file's own top matter.
- Variant choices (add-model modal and the `v` key) now come from cached `opencode --verbose`
  (`Catalog.variants_for`) instead of the heuristic family registry, so a model with no real
  variants (e.g. `kimi-k2.5`) no longer offers fake ones; the registry is now used only as a
  fallback for the omo-suggestion variant `⚠` warn when opencode reports nothing for that model.
- Same-line substitution is more precise: model ids carrying a trailing date stamp or sub-version
  tag now match their bare omo equivalent instead of falling through to a substitute, and Claude
  substitution is guarded by product line (haiku/sonnet/fable/mythos/…) rather than a fixed set of
  known sizes.
- `detect_family` now checks a family's `includes` even when it also has a `pattern`, matching
  omo's heuristic exactly (no effect on the current bundled data, but keeps future `--refresh-omo`
  runs correct).
- The `ultrawork` sub-target is now offered for `sisyphus` only, matching omo's actual behavior —
  it never honors the ulw swap on any other agent.
- The save-confirmation diff modal is now scrollable (previously clipped at 20 rows).
- Bundled omo suggestions refreshed to v4.13.0 (adds a `qwen` → `alibaba` family mapping; 15
  families total, up from 14).
- `install.sh` now prints a clear pipx-install hint for Intel Macs instead of failing on a missing
  asset; the release matrix no longer builds a `darwin-x64` binary (GitHub is retiring those
  runners).
- Docs housekeeping: README trimmed to user-facing content (design detail moved to DESIGN.md) and
  aligned with the chain-only picker; GLOSSARY.md added; `AGENTS.md` adopted with a `CLAUDE.md`
  shim; stale `master`-branch references retargeted to `main`; the UI pattern renamed
  master-detail → list-detail; `refresh-suggestions.yml` hardened (correct omo checkout
  branch/sparse-checkout, scoped PR permissions, only opens a PR when suggestion data — not just
  metadata — changes).

### Fixed
- `action_variant` (the `v` key) restage now matches on the full `provider/model`, not model
  alone, and survives a background refresh clearing the row cache mid-edit.
- Undoing an add-model now drops its typed candidate row too, not just the assignment.
- The add-model modal's backspace-after-tab-fill now falls back to fuzzy matching instead of
  surfacing a spurious `⚠ unavailable` row.
- Fixed a crash on hand-edited configs with a null `agents` or `categories` value.
- Quitting no longer blocks on an in-flight `opencode` fetch/refresh.
- The add-model modal now works in catalog-error degraded mode.
- `--refresh-omo` no longer silently discards its output when run from the packaged binary — it
  now writes to the XDG data dir.
- Malformed configs now show a friendly error instead of a raw traceback.
- `--restore` no longer crashes on Ctrl-D/Ctrl-C.
- `--config` with a bare relative filename no longer crashes.
- A stale user-local `omo-suggestions.json` no longer shadows newer bundled data.
- The detail pane now describes the assignment's own `(provider, model)` pair — an
  `opencode/…` assignment shows the gateway's context/cost record, not silently the dedicated
  provider's.
- Release pipeline hardening: the smoke test now also runs `--check` (catches PyInstaller
  data-bundling breakage that `--version` alone can't), release tarballs include `LICENSE`/
  `NOTICE`, a tag/version consistency gate runs before publishing, tests run before the build, and
  published checksums are verified by `install.sh`.

## [0.1.0] — 2026-06-20

### Added
- Initial release.
- Textual two-pane TUI: agents + categories (left) / candidate list (right).
- Candidate list merges omo's fallback-chain suggestions with the models you actually have
  (from `opencode models`), filtered to what you can run.
- Dedicated-first prefix resolution: every serving provider is shown as its own row (a gateway
  serves ≥ 2 vendors; a single-vendor dedicated provider sorts first) — pick the row to choose
  the prefix.
- Variant defaulting from the bundled family registry; `v` to override.
- In-session **undo/redo** for mis-press recovery: `u` undoes the last edit
  (set / clear / variant / add-model / add sub-target), `ctrl+r` redoes it — a snapshot stack
  (`history.py`) recorded on every config mutation. Each notifies what changed; the hint bar
  shows `u undo` / `⌃r redo` only when available.
- Vim navigation: `h`/`j`/`k`/`l` alongside the arrow keys.
- Clean JSONC rewrite on save (comments dropped by design); timestamped `.backup/` each save;
  pinned `original.jsonc` (never pruned, never counts toward the 20-snapshot buffer).
- `omodel --restore` — list newest 10 backups + pinned original; restore interactively.
- `omodel --refresh-omo [--omo-src P]` — regenerate `omo-suggestions.json` via bun + an omo
  checkout; non-fatal if omo source or bun is absent.
- `omodel --refresh-models` — force `opencode models --refresh` + rebuild the local cache (the
  in-TUI `r` key does the same).
- `omodel --print` — print current resolved agent/category models, no UI.
- `omodel --check` — dry-run CI-safe resolve for every target (exits 0; degrades if no opencode).
- `omodel --version`.
- `install.sh` — POSIX-sh curl|sh installer (linux-x64, darwin-arm64; Intel macs via pipx).
- GitHub Actions: `ci.yml` (matrix 3.9–3.13), `release.yml` (PyInstaller one-file binaries
  on tag push), `refresh-suggestions.yml` (weekly omo snapshot → PR on change).
- Bundled `omo-suggestions.json` from oh-my-openagent v4.11.1 @ b949c34:
  11 agents, 8 categories, 14 families, 9 known variants.
