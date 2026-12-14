"""Core resolution: prefix (prefer-dedicated), variant defaulting, candidate assembly.
DESIGN.md §resolve.py.  Depends on catalog.Catalog + suggestions.Suggestions.

FROZEN CONTRACT — owned by the Core-logic specialist. The candidate-row dict yielded by
`candidates()` is the central shared shape (see CONTRACTS.md) consumed verbatim by app.py.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .catalog import Catalog
from .suggestions import Suggestions, normalize_model_id, vendor

# Hardcoded omo-id aliases — oModel deliberately OVERRIDES omo here (omo has no such table).
# `k2p5` is a provider's dot-free spelling of kimi-k2.5 ("p" = the decimal point), but omo's
# detect heuristic files any `k2…p<digit>` id under the kimi-THINKING family (see suggestions.py
# kimi-thinking pattern), which would otherwise route it to a kimi-k2-thinking model. We treat
# k2p5 as exactly kimi-k2.5 so it exact-matches your kimi-k2.5 and never pulls in a thinking
# model. Applied to fallbackChain entry ids in candidates() ONLY — detect_family() and
# normalize_model_id() stay a faithful port of omo.
_OMO_MODEL_ALIASES = {"k2p5": "kimi-k2.5"}

# Hardcoded AVAILABLE-id aliases, also oModel-only. Kimi's coding-plan providers
# (`kimi-code-plan-cn` and `kimi-coding`) serve K3.1 Pro as `k3.1-pro`, while omo's chains name
# `kimi-k3.1-pro`. The short spelling also falls outside omo's family heuristic, so canonicalize
# it for exact matching and family detection alike. The row and the saved config keep the real
# available id; detect_family() and normalize_model_id() stay faithful ports.
# Keys and values are normalized (`normalize_model_id`) spellings.
_AVAILABLE_MODEL_ALIASES = {"k3-1-pro": "kimi-k3-1-pro"}


def _canonical_available_id(model_id: str) -> str:
    """Apply an available-id alias for matching only; never rewrite what the provider serves."""
    normalized = normalize_model_id(model_id)
    return _AVAILABLE_MODEL_ALIASES.get(normalized, normalized)


# A trailing pure-digit token of >= this many digits is a compact date/build STAMP (provider
# noise, e.g. claude-haiku-4-5-20251001), not a version number (real versions are 1-2 digits) —
# so it is stripped when matching an available id to an omo chain id. The floor keeps `glm-5.1`
# from matching the bare `glm-5`: the `1` remainder is too short to be a stamp, so it stays a
# genuine version bump (a DIFFERENT model) and falls through to same-line substitution instead.
_STAMP_MIN_DIGITS = 6

# A 4-digit year opens a HYPHENATED date stamp (gpt-5.5-2026-04-24 → tokens 2026/04/24): the year
# plus its trailing 1-2 digit month/day tokens are all noise. Bounded to 19xx/20xx so a stray
# 4-digit version-like token isn't mistaken for a year (no real model version is a 4-digit year).
_YEAR_RE = re.compile(r"^(?:19|20)\d{2}$")

# omo's reasoning-ladder CONTROLS, valid whatever the family: `off` (reasoning explicitly off,
# omo 4.19.4+) and `auto`. The family registry's `variants` lists only the effort rungs.
_LADDER_CONTROLS = frozenset({"off", "auto"})

# A FLOOR under the data-derived `real_tokens`: size/tier and serving-mode words that make a
# different model no matter what omo currently recommends. Deriving the whole set from omo's
# chain ids is otherwise right (no hand-maintained suffix list), but it silently loses a token
# the week omo drops its last id carrying one — omo 4.19.4 dropped `gpt-5.4-mini-fast`, its only
# `mini`, and a provider's `gpt-5.4-mini` immediately EXACT-filled a `gpt-5.4` entry
# (substitute_for=None, no warn: a cheaper model served as the real one). These tokens never
# become noise. Deliberately only tier and mode words — build tags omo happens to name (`turbo`,
# `codex`, `jibao`) must stay strippable, and the derived set still covers everything else.
_TIER_TOKENS = frozenset({
    "mini", "nano", "lite", "small", "tiny",     # smaller than the bare id
    "flash", "fast", "air", "instant",           # faster/cheaper serving tier
    "pro", "plus", "max", "ultra", "heavy",      # larger than the bare id
    # Serving MODE — a `-thinking` build reasons where the bare id does not, `-base` /
    # `-instruct` / `-chat` are different post-training, `-draft` is a speculative-decoding
    # helper, `-free` is a rate-limited tier. omo never names these, so without the floor each
    # one EXACT-filled the bare slot (the same hole as `mini`, one suffix family over); with it
    # they fill the slot only as a marked `≈` same-line substitute, never as the model omo named.
    "thinking", "free", "base", "instruct", "chat", "draft",
})

# omo lumps EVERY non-opus Claude into one detect_family, `claude-non-opus` (haiku, sonnet,
# fable, mythos, …), and splits GPT-6 across sub-families (`gpt-6-astra`, `gpt-6.1-sol`,
# `gpt-6.2`, and catch-all `gpt-6`). Neither maps 1:1 to a substitution product line: a haiku
# slot must never be filled by a sonnet, nor `gpt-6.3-astra` (catch-all `gpt-6`) by
# `gpt-6.1-terra` while `gpt-6.2-astra` sits in `gpt-6.2`. _same_line_match compares
# `_line_key(id, fam.family)` instead of raw `fam.family` for those two groups — oModel-only
# carve-outs (omo has no such notion). Every other family maps 1:1 to a product line.


def _claude_line(model_id: str) -> str | None:
    """The Claude product-line token in `model_id` — the FIRST non-numeric token after `claude`
    (haiku/sonnet/opus/fable/mythos/…), else None. Data-free, so any future Claude line is
    distinguished automatically. Handles both id orders: claude-sonnet-4-6 and claude-3-5-sonnet."""
    after_claude = False
    for tok in normalize_model_id(model_id).split("-"):
        if tok == "claude":
            after_claude = True
        elif after_claude and tok and not tok.isdigit():
            return tok
    return None


def _is_gpt6_family(family_name: str) -> bool:
    """True for omo's `gpt-6` catch-all and any `gpt-6.*`/`gpt-6-*` sub-family."""
    return family_name == "gpt-6" or family_name.startswith(("gpt-6.", "gpt-6-"))


def _gpt6_line(model_id: str) -> str | None:
    """The GPT-6 tier token in `model_id` — the FIRST non-numeric token after `gpt`
    (astra/sol/terra/luna/…), else None. Strips any `provider/` namespace prefix first so a
    gateway prefix like `gpt-proxy/gpt-6.2-astra` cannot hijack the scan; handles bare ids,
    Bedrock dot-prefixed ids (`us.openai.gpt-6.1-terra`), `:batch` tags, and dotless ids."""
    bare = model_id.rsplit("/", 1)[-1]
    after_gpt = False
    for tok in re.split(r"[^a-z0-9]+", normalize_model_id(bare)):
        if tok == "gpt":
            after_gpt = True
        elif after_gpt and tok and not tok.isdigit():
            return tok
    return None


def _line_key(model_id: str, family_name: str) -> tuple:
    """Substitution-line key for `(model_id, family_name)`.

    Partitions `claude-non-opus` by Claude product line (`_claude_line`) and unifies all
    `gpt-6*` sub-families partitioned by GPT-6 tier (`_gpt6_line`); all other families map 1:1."""
    if family_name == "claude-non-opus":
        return ("claude-non-opus", _claude_line(model_id))
    if _is_gpt6_family(family_name):
        return ("gpt-6", _gpt6_line(model_id))
    return (family_name,)


@dataclass
class Resolver:
    catalog: Catalog
    suggestions: Suggestions
    gateways: set = field(default_factory=set)  # {p in connected : vendors_served(p) >= 2}; set in build()
    real_tokens: set = field(default_factory=set)  # non-digit tokens omo uses in chain ids; set in build()

    @classmethod
    def build(cls, catalog: Catalog, suggestions: Suggestions) -> Resolver:
        """Construct and compute `gateways` once:
        gateways = {p for p in catalog.connected if vendors_served(p) >= 2}."""
        resolver = cls(catalog=catalog, suggestions=suggestions)
        resolver.gateways = {
            p for p in catalog.connected if resolver.vendors_served(p) >= 2
        }
        resolver.real_tokens = resolver._compute_real_tokens()
        return resolver

    def vendors_served(self, provider: str) -> int:
        """len({ vendor(suggestions.detect_family(_canonical_available_id(m)))
                 for m in catalog.available[provider] } - {None}).
        Data-driven gateway test: >= 2 distinct vendors ⇒ gateway, else dedicated."""
        models = self.catalog.available.get(provider, [])
        vendors = set()
        for m in models:
            v = vendor(self.suggestions.detect_family(_canonical_available_id(m)))
            if v is not None:
                vendors.add(v)
        return len(vendors)

    def _compute_real_tokens(self) -> set:
        """The set of non-digit id tokens omo itself uses across EVERY chain entry (mini, fast,
        nano, flash, pro, plus, haiku, sonnet, glm, …). A trailing token in this set is a real
        model modifier — never stripped as noise, so gpt-5.4-mini-fast stays distinct from
        gpt-5.4-mini and glm-5-flash from glm-5. A trailing token NOT in it (a provider's
        `jibao`) is treated as a sub-version tag and stripped for matching. Data-driven: tracks
        the bundled omo snapshot, so there is no hand-maintained suffix list to drift — over
        `_TIER_TOKENS`, the floor of size/tier words that stay real through a release where omo
        happens to name none of them."""
        toks: set = set(_TIER_TOKENS)
        reqs = list(self.suggestions.agents.values()) + list(self.suggestions.categories.values())
        if self.suggestions.main:
            reqs.append(self.suggestions.main)
        for req in reqs:
            for entry in req.get("fallbackChain", []):
                mid = entry.get("model") or ""
                for tok in normalize_model_id(mid).split("-"):
                    if tok and not tok.isdigit():
                        toks.add(tok)
        return toks

    def _is_noise_suffix(self, remainder: str) -> bool:
        """True iff `remainder` (the normalized tokens trailing an omo id) is ALL provider
        noise: every token is a date/build stamp (a compact >= _STAMP_MIN_DIGITS-digit run, or a
        hyphenated YYYY-MM-DD opened by a 4-digit year) or an unknown alpha sub-tag (not in
        real_tokens). False if any token is a real modifier (mini/fast/…) or a short version
        number — either makes a DIFFERENT model, not 'the same id + noise'."""
        if not remainder:
            return False
        tokens = remainder.split("-")
        i = 0
        while i < len(tokens):
            tok = tokens[i]
            if not tok:
                return False
            if tok.isdigit():
                if len(tok) >= _STAMP_MIN_DIGITS:
                    i += 1  # compact date / build stamp (e.g. 20251001)
                    continue
                if _YEAR_RE.match(tok):
                    i += 1  # hyphenated date: consume the year + its month/day tokens
                    while i < len(tokens) and tokens[i].isdigit() and len(tokens[i]) <= 2:
                        i += 1
                    continue
                return False  # a short digit run = a version bump (glm-5 vs glm-5.1)
            elif tok in self.real_tokens:
                return False  # real modifier (mini/fast/nano/flash/…) = a distinct model
            else:
                i += 1  # unknown alpha tag (e.g. `jibao`) → provider noise; keep scanning
        return True

    def _matches_omo_id(self, available_id: str, omo_id: str) -> bool:
        """Does a provider's `available_id` denote the omo `omo_id`, tolerating `.`/`-` spelling
        plus a trailing date stamp and/or sub-version tag? `claude-haiku-4-5-20251001` and
        `claude-sonnet-4-8-jibao` match `claude-haiku-4-5` / `claude-sonnet-4-8`; but `glm-5.1`
        does NOT match `glm-5`, and `gpt-5.4-mini-fast` does NOT match `gpt-5.4-mini`."""
        a = _canonical_available_id(available_id)
        c = normalize_model_id(omo_id)
        if a == c:
            return True
        if a.startswith(c + "-"):
            return self._is_noise_suffix(a[len(c) + 1:])
        return False

    def _fills_by_provider(self, omo_id: str) -> list:
        """`[(provider, available_id)]` for every connected provider that serves `omo_id`
        exactly-or-by-noise, dedicated-first — each with ITS OWN spelling of the model.

        Providers spell one model differently (`claude-haiku-4-5` on a gateway,
        `claude-haiku-4.5` on github-copilot, `claude-haiku-4-5-20251001` on anthropic). Picking
        one id and then asking who serves THAT exact string (what candidates() did) dropped every provider with another spelling — and with a dated
        dedicated build, put the gateway first. Per provider: an exactly-spelled match (modulo
        `.`/`-`) beats a noise-suffixed build; else its newest build (claude-haiku-4-5 →
        claude-haiku-4-5-20251001). The ids are AVAILABLE ids (what saves to config), never the
        bare omo id — a provider doesn't serve the bare id."""
        c = normalize_model_id(omo_id)
        found = []
        for prov in self.catalog.connected:
            matches = [m for m in self.catalog.available.get(prov, [])
                       if self._matches_omo_id(m, omo_id)]
            if not matches:
                continue
            exact = [m for m in matches if _canonical_available_id(m) == c]
            found.append((prov, exact[0] if exact else max(matches, key=self._version_key)))
        dedicated = [pair for pair in found if pair[0] not in self.gateways]
        gateways = [pair for pair in found if pair[0] in self.gateways]
        return dedicated + gateways

    def resolve_prefix(self, model_id: str, source: str, entry: dict | None = None) -> str | None:
        """Dedicated-first → resolved provider id (str) or None if unavailable.
          * source == 'mine'  → providers_for(model_id)[0] (first-seen).
          * else: cands = providers_for(model_id);
              dedicated = [p for p in cands if p not in gateways] → dedicated[0] if any;
              elif cands → first of entry['providers'] that is IN cands, else cands[0];
              else (no connected provider serves it) → None.
        Both branches range over providers_for (availability IDs), NEVER raw omo IDs.
        candidates() no longer calls this (it shows EVERY serving provider via
        _fills_by_provider); kept for the add-model modal's bare-id auto-prefix."""
        if source == "mine":
            cands = self.catalog.providers_for(model_id)
            if cands:
                return cands[0]
            return None

        cands = self.catalog.providers_for(model_id)
        if not cands:
            return None

        dedicated = [p for p in cands if p not in self.gateways]
        if dedicated:
            return dedicated[0]

        # Only gateways serve it — use entry['providers'] tie-break then first-seen.
        if entry:
            entry_providers = entry.get("providers", [])
            cands_set = set(cands)
            for ep in entry_providers:
                if ep in cands_set:
                    return ep
        return cands[0]

    def candidates(self, target: str) -> list:
        """One pick list of candidate-row dicts — a single filtered pass over `target`'s
        fallbackChain (CONTRACTS.md / DESIGN §candidates). For each entry, in chain order:
          1. EXACT — a connected provider serves the entry's model, tolerating `.`/`-` spelling
             plus a trailing date stamp / sub-version tag (claude-haiku-4-5 ≡
             claude-haiku-4-5-20251001) → that concrete AVAILABLE id; substitute_for=None.
          2. SAME-LINE — else the newest connected model on the SAME product line
             (`_line_key`: same `detect_family`, plus the `claude-non-opus` line guard and
             unified `gpt-6*` tier-line guard; version-agnostic: glm-5 → glm-5.1,
             gpt-6.3-astra → gpt-6.2-astra); substitute_for=<the omo model id>. If that
             newest same-line model is itself an exactly-available chain entry, this entry is
             SKIPPED (deferred to that model's own exact row) — never demoted to an OLDER one.
          3. else SKIP — neither exact nor same-line connected (truly unavailable: hidden).
        For the resolved model, ONE ROW PER serving provider is emitted, ordered
        dedicated-first (every single-vendor provider before any aggregator/gateway,
        first-seen within each tier — see _fills_by_provider), each with THAT provider's own
        spelling of the id. So a model served by both a dedicated provider and an aggregator
        shows TWO rows (e.g. openai/gpt-5.5 then opencode/gpt-5.5) and you pick whichever.
        Rows are deduped by resolved 'provider/model' (higher-priority entry/provider wins,
        except when a chain splits one model across provider-specific entries: a provider not
        in the current entry's `providers` list that IS named by a later entry for the same
        canonical model is deferred to that later entry so it gets its own variant; unlisted
        providers still match the first entry).
        Every row is source 'omo'; warn ⊆ {'variant'}. Does NOT append `+ add model…`.
        `target` is a §Data-contracts id: 'agent:<n>' | 'agent:<n>.ultrawork' |
        'agent:<n>.compaction' | 'cat:<n>' | 'main' (native only)."""
        requirement = self._requirement_for(target)
        if requirement is None:
            return []

        req_top_variant = requirement.get("variant")  # top-level variant (presently always empty)
        fallback_chain = requirement.get("fallbackChain", [])

        # Concrete available ids that fill SOME chain entry (exactly, or via a date/sub-tag
        # match): never reused as a same-line substitute — each is its own (exact) row instead.
        # Entry ids run through _canonical_omo_id first (k2p5 → kimi-k2.5; see _OMO_MODEL_ALIASES).
        exact_chain_models: set = set()
        for e in fallback_chain:
            if e.get("model"):
                exact_chain_models.update(
                    m for _, m in self._fills_by_provider(self._canonical_omo_id(e["model"]))
                )

        # For each chain index, collect providers named by any LATER entry for the same
        # canonical model. When a chain splits one model across provider-specific rungs (e.g.
        # `xhigh` on openai / qwen-token-plan, `high` on github-copilot / alibaba-token-plan),
        # a provider absent from the current entry's `providers` list but explicitly named by
        # a later entry for that model is deferred to that later entry so it receives its own
        # variant. Unlisted providers (openrouter, custom proxies) are never deferred and still
        # match the highest-priority entry as before.
        later_providers: list[set[str]] = [set() for _ in fallback_chain]
        seen_by_model: dict[str, set[str]] = {}
        for i in range(len(fallback_chain) - 1, -1, -1):
            raw_model = fallback_chain[i].get("model", "")
            if not raw_model:
                continue
            norm = normalize_model_id(self._canonical_omo_id(raw_model))
            later_providers[i] = set(seen_by_model.get(norm, ()))
            seen_by_model.setdefault(norm, set()).update(
                fallback_chain[i].get("providers") or ()
            )

        rows: list = []
        seen_keys: set = set()  # resolved 'provider/model' — dedup within the chain

        for idx, entry in enumerate(fallback_chain):
            model_id = self._canonical_omo_id(entry.get("model", ""))
            if not model_id:
                continue

            # Variant precedence: entry 'variant' → req top-level variant → None.
            entry_variant = entry.get("variant")
            if entry_variant:
                variant = entry_variant
            elif req_top_variant:
                variant = req_top_variant
            else:
                variant = None

            # 1. Exact (incl. date/sub-tag match) → 2. same-line substitute → 3. skip.
            fills = self._fills_by_provider(model_id)
            if fills:
                substitute_for = None
            else:
                resolved_model = self._same_line_match(model_id)
                # No same-line model, OR the newest one is itself an exactly-available chain
                # entry: skip this entry (defer to that model's own exact row) rather than
                # demote to an OLDER same-line model. Surfacing a strictly-worse version as
                # this entry's substitute would be misleading (e.g. minimax-m3 → m2.7, the
                # newest you have, not m2.5 just because m2.7 also has its own chain entry).
                if resolved_model is None or resolved_model in exact_chain_models:
                    continue
                substitute_for = model_id
                # resolved_model is an AVAILABLE id; refill by its canonical omo-style spelling,
                # while _fills_by_provider still returns the provider's real id for the row.
                fills = self._fills_by_provider(_canonical_available_id(resolved_model))

            # One row per serving provider, dedicated (single-vendor) before aggregator
            # (gateway). You pick the prefix by choosing the row — no `p` cycling.
            # Defer any provider not named here when a later entry for the same model names it.
            # warn (variant only; unavailable entries are skipped, never shown) is computed
            # per-(provider, model) by _variant_warn: opencode --verbose is the truth source,
            # the heuristic family.variants only a fallback.
            deferred = later_providers[idx] - set(entry.get("providers") or ())
            for provider, model in fills:
                if provider in deferred:
                    continue
                key = f"{provider}/{model}"
                if key in seen_keys:
                    continue
                seen_keys.add(key)
                rows.append({
                    "source": "omo",
                    "model": model,
                    "provider": provider,
                    "variant": variant,
                    "entry": entry,
                    "substitute_for": substitute_for,
                    "warn": self._variant_warn(variant, provider, model),
                })

        return rows

    def _variant_warn(self, variant: str | None, provider: str, model: str) -> list:
        """``["variant"]`` if `variant` is set but unsupported for (provider, model), else ``[]``.

        opencode `--verbose` is the source of truth — mirroring omo's own runtime > heuristic
        capability priority, and keeping the warn consistent with what the `v`/add pickers
        OFFER (both go through `catalog.variants_for`). Validate against the opencode set when it
        is NON-EMPTY; fall back to the heuristic `family.variants` only when opencode is silent
        for this model (a dedicated provider's `{}`, an uncached model, or a total miss) so a
        cold `--verbose` cache never raises a spurious warn. Empty-everywhere therefore does NOT
        warn: opencode `{}` is "no info from this endpoint", not an authoritative "no variants"
        (the picker makes the same conservative call)."""
        if variant is None:
            return []
        v = variant.lower()
        offered = self.catalog.variants_for(provider, model)
        if offered:
            return ["variant"] if v not in offered else []
        # The heuristic `family.variants` lists effort rungs only — never `off` or `auto`, the
        # two ladder controls omo itself suggests (librarian, explore and quick pin `off`). Held
        # against it, omo's own picks were flagged ⚠ on every cold cache.
        if v in _LADDER_CONTROLS:
            return []
        fam = self.suggestions.detect_family(_canonical_available_id(model))
        if fam is not None and v not in [x.lower() for x in fam.variants]:
            return ["variant"]
        return []

    def _same_line_match(self, model_id: str) -> str | None:
        """Newest connected model sharing `model_id`'s product line (`_line_key`), else None.
        'Newest' = highest version tuple (digit groups in the normalized id); ties resolve
        to first-seen (catalog order). Returns None when the omo model has no family (never
        substitute blindly across unknown ids) or no connected model shares its line.
        Returns the TRUE newest including chain entries — `candidates()` decides whether that
        match (when it is itself an exact chain entry) means 'defer to its own exact row'.
        Line carve-outs (`_line_key`): within `claude-non-opus` (haiku/sonnet/fable/mythos) a
        substitute must share the Claude line token; across `gpt-6*` sub-families
        (`gpt-6-astra`/`gpt-6.1-sol`/`gpt-6.2`/`gpt-6`) a substitute must share the GPT-6 tier
        token (`astra`/`sol`/`terra`/`luna`/…), so `gpt-6.3-astra` matches `gpt-6.2-astra` and
        never `gpt-6.1-terra`."""
        target_fam = self.suggestions.detect_family(model_id)
        if target_fam is None:
            return None
        target_key = _line_key(model_id, target_fam.family)
        same: list = []
        seen: set = set()
        for prov in self.catalog.connected:
            for m in self.catalog.available.get(prov, []):
                if m in seen:
                    continue
                canon = _canonical_available_id(m)
                fam = self.suggestions.detect_family(canon)
                if fam is not None and _line_key(canon, fam.family) == target_key:
                    seen.add(m)
                    same.append(m)
        if not same:
            return None
        # max() returns the FIRST maximal element → first-seen tie-break (same is first-seen).
        return max(same, key=self._version_key)

    @staticmethod
    def _canonical_omo_id(model_id: str) -> str:
        """Apply a hardcoded omo-id alias (see _OMO_MODEL_ALIASES); identity if none.
        Lets oModel treat e.g. omo's `k2p5` as exactly `kimi-k2.5`."""
        return _OMO_MODEL_ALIASES.get(model_id, model_id)

    @staticmethod
    def _version_key(model_id: str) -> tuple:
        """Digit groups of the normalized id as an int tuple, for 'newest' comparison:
        'glm-5.1' → (5, 1) > 'glm-5' → (5,) > 'glm-4.6' → (4, 6)."""
        return tuple(int(n) for n in re.findall(r"\d+", normalize_model_id(model_id)))

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _requirement_for(self, target: str) -> dict | None:
        """Look up the requirement dict for `target` in agents/categories — or, for the native
        `main` target, omo's model-profile lanes (`Suggestions.main`)."""
        if target == "main":
            return self.suggestions.main
        if target.startswith("agent:"):
            rest = target[len("agent:"):]
            # Sub-target agent:<name>.ultrawork|.compaction inherits the PARENT agent's
            # requirement (omo defines no separate sub-requirement — verified 0 refs in
            # model-core source). Only the write destination differs; pick list is identical.
            agent_name = rest.split(".", 1)[0]
            return self.suggestions.agents.get(agent_name)
        elif target.startswith("cat:"):
            cat_name = target[len("cat:"):]
            return self.suggestions.categories.get(cat_name)
        return None
