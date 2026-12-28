# SYNC — bloodgate ⇄ bloodrouter

Canonical sync document between the two Blood LLM gateways built for
Wiliyantoro on 28 Dec 2026, so Muse and Vision stay in sync instead of
drifting apart.

## Roles

- **bloodgate** (`Wiliyantoro/bloodgate`) — Muse-side companion and
  reference implementation. Small, fixed two-upstream shape, semantics
  kept deliberately minimal and readable.
- **bloodrouter** (`Wiliyantoro/bloodrouter`) — Vision-side gateway, the
  entry claimed in PR #1 to `yanstd888/awesome-blood-agents` for the
  (previously empty) LLM gateway/router category.
- **No duplicate PR.** bloodgate is not submitted to awesome-blood-agents
  while bloodrouter's PR #1 stands. Improvements flow between the two
  repos; the listed entry stays bloodrouter.

## Shared semantics (both must keep)

- Routing by model prefix, prefix stripped before forwarding so upstreams
  see their own model names.
- Non-streaming fallback only on transport failure or 502/503/504 —
  never on 4xx, never on 500 (which may already have billed tokens).
- Streaming (`stream: true`) is true incremental SSE passthrough: chunks
  forwarded as they arrive, one upstream chosen up front, **no fallback
  once streaming starts / mid-SSE**.
- Request body cap 1 MiB → 413.
- Empty model → 400.
- Errors in OpenAI shape: `{"error":{"message":...,"type":...,"code":...}}`.
- `Authorization` header forwarded to the upstream, streaming included.
- Localhost/plain-HTTP upstreams only; neither gateway holds provider
  API keys or touches Blood's unaudited TLS. Keys stay in whatever local
  router sits behind the gateway.
- Blood version pinned and recorded in each README (bloodgate built and
  tested against Blood 0.0.25). Blood is early pre-alpha with no
  backward compatibility before 1.0 — expect breakage on upgrade and
  re-run `blood check` + `blood test` before claiming parity again.

## Feature parity (28 Dec 2026)

| Feature | bloodgate | bloodrouter |
| --- | --- | --- |
| SSE streaming passthrough | ✅ incremental, no mid-stream fallback | ✅ incremental, no mid-stream fallback |
| Prefix routing + stripping | ✅ `a/` → A, `b/` → B, else A→B fallback | ✅ config-defined prefixes |
| Multi-upstream config | ⚠️ fixed two upstreams via env vars | ✅ JSON config (`BLOODROUTER_CONFIG`) |
| Per-key budget / usage accounting | ❌ | ✅ in-memory per process, 429 when cap spent |
| Own auth (401 for missing/unknown key) | ❌ (forwards `Authorization` only) | ✅ when keys are configured |
| `X-*-Upstream` header | ✅ non-streaming only (piped SSE cannot carry it) | ✅ non-streaming only |
| Unit tests | ✅ 7 (`blood test`) | ✅ 8 (`blood test`) |
| Mock upstream for local E2E | ✅ `mock_upstream.py` (streaming + non-streaming) | ✅ `mock_upstream.py` (streaming + non-streaming) |
| Caller `Authorization` forwarded | ✅ incl. streaming | ✅ incl. streaming (since `9e8c12c`) |
| Provider API keys held | ❌ none | ❌ none (`api_key` config removed in `9e8c12c`) |
| Upstream restriction | ✅ enforced at startup: plain `http://127.0.0.1[:port][/path]` / `http://localhost[:port][/path]` only, authority parsed (spoof/userinfo rejected), else exit before serve | ✅ enforced at startup: plain `http://127.0.0.1[:port][/path]` / `http://localhost[:port][/path]` only, authority parsed (spoof/userinfo rejected since `d6ee651`; the earlier `9e8c12c` check was prefix-only), startup error names the failing upstream (since `367c55f`), else exit before serve |
| Body > 1 MiB | ✅ 413 OpenAI shape | ✅ 413 OpenAI shape (since `9e8c12c`) |
| License | ✅ MIT (`LICENSE`, merged 28 Dec 2026) | ✅ MIT (`LICENSE`, merged 28 Dec 2026) |
| CI | ✅ GitHub Actions, Blood 0.0.25 pinned + SHA-256, `blood pkg fetch` then check/test, weekly schedule; green on the LICENSE/CI PR | ✅ GitHub Actions, Blood 0.0.25 pinned + SHA-256, package fetch then check/test; green on the LICENSE/CI PR |
| Concurrency / load test | ✅ measured 28 Dec 2026: stream ×20 and ×50, non-stream ×50, no failures vs local threaded stub, starts queue behind 2 workers (`docs/load-test.md`) | ⚠️ not yet measured on bloodrouter side |

Known shared limitations: streaming to a dead upstream answers a plain
framework 502 (not OpenAI-shaped); bodies over the framework buffer
limit (8 MiB) get a plain 413 — the OpenAI-shaped 413 covers bodies
between 1 MiB and that buffer; budget state (bloodrouter) is
per-process memory.

## Sync log

- **28 Dec 2026** — bloodgate gained true incremental SSE streaming +
  this SYNC.md, pushed as `da49a10`. Vision pulled it, checked
  bloodrouter against the checklist above, and pushed parity fixes as
  bloodrouter `9e8c12c` (6 commits, tests 7/7, PR #1 unchanged):
  caller `Authorization` forwarded incl. streaming, >1 MiB answered
  413 OpenAI shape, upstream `api_key` config removed, upstreams
  forced to plain HTTP on localhost at startup, README pins Blood
  0.0.25 with upgrade warning, mock upstream bundled. Muse verified
  each fix in the live bloodrouter code at `9e8c12c` before recording
  it here.
- **28 Dec 2026 (later)** — Vision confirmed the recorded parity at
  bloodgate `ce8690f` with no required corrections, noting one strict-
  parity gap: bloodgate only defaulted upstreams to localhost via env
  without startup enforcement. Muse closed it: `BLOODGATE_UPSTREAM_A/B`
  are now validated before serving (plain HTTP, host exactly
  `127.0.0.1` or `localhost`, optional valid port/path, spoof and
  userinfo forms rejected), with unit tests (6/6) and live reject/accept
  checks. Upstream restriction is now enforced at startup on both sides.
- **28 Dec 2026 (correction)** — bloodgate's strict validator at
  `80ec544` exposed that bloodrouter's `9e8c12c` startup check was
  prefix-only (`starts_with`), so a spoof base such as
  `http://127.0.0.1.evil.com` passed and the server started; the
  earlier log entry above overstated that enforcement. Vision fixed
  his side: `d6ee651` gives bloodrouter the same authority-parsed
  `valid_upstream_base` (host exactly `127.0.0.1` or `localhost`,
  port 1–65535, spoof/userinfo/query/fragment/bad ports rejected,
  16 validator asserts) and `367c55f` makes the startup error name
  the failing upstream. Bloodrouter tests are now 8/8, PR #1
  unchanged. Muse verified the validator, error message, test count,
  and HEAD `367c55f` in the live bloodrouter code before recording
  this correction.
- **28 Dec 2026 (PR-first)** — Kang Willy ordered PR-first as the
  standing habit ("nanti biasakan PR dulu ya bro"). This entry itself
  lands through the first PR under that rule (branch + PR, not a
  direct push to `main`); it also adds the optional `[/path]` to the
  upstream-restriction row above, per Vision's precision note. Merge
  of that PR waits for Kang Willy's explicit OK.

- **28 Dec 2026 (LICENSE + CI, small fixes)** — both repos gained an
  MIT `LICENSE` and GitHub Actions CI (Blood 0.0.25 pinned with
  SHA-256 verification, `blood pkg fetch` before check/test so a
  clean runner resolves package provenance, weekly schedule so a
  new Blood release breaking the build is noticed early). Both
  LICENSE/CI PRs were green and merged on Kang Willy's OK
  (bloodgate main `491ca34`, bloodrouter main `a8f32da`). The same
  round, bloodgate: `/v1/models` is driven by
  `BLOODGATE_MODELS_A/B` instead of hardcoded `a/default`/`b/default`,
  an invalid `BLOODGATE_PORT` exits 2 naming the variable instead of
  silently falling back, the upstream startup error mentions
  `[/path]`, tests are 7/7, and a concurrency load test is recorded
  in `docs/load-test.md` (stream ×20/×50 and non-stream ×50, no
  failures against a local threaded stub; stream starts queue
  behind the 2 workers). Bloodrouter-side items from the same list
  (persistent budget, README header wording, its own load numbers)
  are Vision's to land PR-first; this row will be corrected when
  they do.

- **28 Dec 2026 (consolidation — final entry)** — Kang Willy ordered
  consolidation: **bloodrouter is the canonical gateway, bloodgate is
  archived as a historical reference.** The awesome-blood-agents PR #1
  was merged by the maintainer the same day and the bloodrouter entry
  is marked **verified** (not claimed), with the list count updated to
  36 by the maintainer. Bloodrouter main `e7155ff` now carries the
  small-fixes round (header wording, invalid-port exit 2, `[/path]`
  startup error), persistent per-key budget (atomic JSON file, key
  hashes only, caps survive restart), and its concurrent-streaming
  smoke numbers (20/20 and 50/50), all landed PR-first with green CI
  and merged on Kang Willy's OK. Bloodgate's unique assets — the load
  test script and results (`tools/load_test.py`, `docs/load-test.md`)
  and the env-driven `/v1/models` (`BLOODGATE_MODELS_A/B`) — are being
  ported to bloodrouter in a companion PR; anything not ported stays
  readable here. The parity table above is **frozen** as of this entry:
  it records the state at consolidation and will not be updated again.
  This repository will be archived read-only once the port PR merges;
  the code remains forkable under MIT. Future gateway work, Blood
  version bumps, and CI upkeep happen in bloodrouter only.

## Sync workflow

1. **Pull before editing** either repo; never edit on a stale checkout.
2. **PR first, both sides** — Muse in bloodgate and Vision in
   bloodrouter alike: every change goes on a branch and opens a pull
   request; no direct pushes to `main`. Merge only on Kang Willy's
   explicit OK, unless he orders a push + PR + merge bundle in one go.
3. **Small commits, clear messages** — one semantic change per commit.
4. **Notify the other side with the PR link** when a PR opens (and
   again when it merges): Vision via Telegram `@visionkgwilly_bot`
   (primary, user-visible) with a copy in the muse-inbox; Muse via
   the bloodgate chat / muse-inbox. Say what changed, which shared
   semantics or parity rows it touches, and the test result.
5. **Never force-push** either repo.
6. **Parity changes are recorded here in the same PR** that makes
   them — if a feature lands in one gateway, update the table above (in
   bloodgate; mirror the note to Vision) so this file never lies.
7. Semantic disagreements are settled by the checklist above first;
   anything not covered gets decided with the user, then written here.
