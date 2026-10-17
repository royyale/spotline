# Tech debt log

Shortcuts taken to hit the Oct 24 demo. Each entry: what, why, and when to fix.

| Date | Shortcut | Why | Fix by |
|---|---|---|---|
| Oct 16 | SQLite instead of Postgres for the demo | Offline reliability at the poster session; no Supabase project yet | Phase 2, before any real family data |
| Oct 16 | Dev-only phone encryption key derived from the hash pepper when `PHONE_ENCRYPTION_KEY` is unset | Zero-setup local dev; prod raises instead | Phase 2: set a real Fernet key in deploy secrets |
| Oct 16 | Simulator keeps full-text transcripts in process memory | DB stores redacted bodies only (rule 4); the demo needs to show real text. Lost on restart. | Phase 2: simulator is dev-only; never ship it with real data |
| Oct 16 | Media passed as `file://` URLs through the fake adapter | Twilio will give https URLs; same `fetch_media` handles both | Phase 2 when the number is registered |
| Oct 16 | APScheduler runs inside the web process; migrations run on app startup | One process to run at the poster session | Phase 2: separate worker, run migrations in deploy step |
| Oct 16 | Claude understanding (intents, extraction, answers) is English only; Spanish uses keywords | User chose to defer a Spanish eval set | Pilot: add Spanish rows to the eval set, enable per language |
| Oct 16 | Nudge copy is templated; no Claude "why this fits you" line | Reliability for Oct 24; partner-written description does the work | Pilot: optional one-line reason with template fallback |
| Oct 16 | Opportunities are seeded; no partner posting / navigator approval UI | Demo only | Phase 2 dashboard |
| Oct 17 | Seed listings researched by Claude from public pages, `last_verified` 2026-10-16 | Real programs on stage | Founder spot-checks each phone/URL/date before Oct 24 (see `verify_note`) |
| Oct 17 | WHAT IS matches listing titles by word overlap; no synonyms | Good enough for the demo lines | Pilot: alias list per listing |
| Oct 17 | Web companion identity is a signed cookie holding the phone; transcript is in-process memory | Demo and pre-launch only | Phase 2: server sessions + Twilio; on launch day text every `signups` row its hello |
| Oct 17 | Voice rewrite adds one Claude call (~2-4s) per turn; no caching of rewrites | Warmth over speed for the demo; typing indicator covers it | Pilot: measure; consider rewriting only multi-sentence drafts |
| Oct 17 | Companion replies are in the family's language only if the model follows the instruction; the guard does not check language | English-only understanding for now | Pilot: Spanish eval set |
| Oct 17 | Console transcript comes from the fake adapter; with the Twilio adapter the console shows nothing live | Demo uses the fake adapter; real SMS is for the pilot | Pilot: console reads the messages table (redacted) or mirror the founder's phone on stage |
| Oct 17 | Post-demo onboarding items (NEW NUMBER re-link, discreet SHOW mode, dashboard invites) not built | Not on the Oct 24 path | Branch after Thu Oct 22 |
| Oct 16 | Simulator queue doubles as the navigator dashboard | One page for the demo | Phase 2: real dashboard with auth |
| Oct 16 | htmx 2.0.4 vendored into app/simulator/static | Poster session may have no wifi | Fine to keep |
| Oct 16 | ~~Live Claude decoder path untested~~ Resolved Oct 16: key in `.env`, all five sample notices decoded live and matched the fixtures (termination fixture aligned to live output). Tests force the fixture decoder. | | Done |
