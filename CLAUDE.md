# CLAUDE.md: Spotline

## What this project is
Spotline is an SMS-first service that acts as a "mailbox that moves with you" for Chicago families experiencing homelessness or housing instability. It tracks benefit renewal dates (SNAP, Medicaid, and more), decodes photographed government notices into plain language, logs work and volunteer hours for new work requirements, and hands complex cases to a human navigator.

The long-term vision is broader: a personal "opportunity line" covering benefits, kids' programs, housing, and parents' jobs. **v1 builds only the benefits layer.** Design the data model so an `opportunities` table (posted by partner orgs) and family `goals` can be added later without rewrites, but don't build them until asked.

Read `docs/PLAN.md` before doing anything substantial. Start with section 0, the decisions log, and add new decisions to it as we make them. It has the vision, user persona, data model, architecture, compliance checklist, and roadmap. `docs/pitch.md` has the pitch narrative.

## How I want to work with you
- **Standing permission to build past the spec** when it serves families and the vision in `docs/VOICE.md`. Log every addition in the decisions table in `docs/PLAN.md` with a one-line why.
- **Ask only the questions that truly need my judgment** (product, policy, what we tell families). Pick sensible defaults for the rest and tell me what you picked. Lead with a recommended option.
- I'm a comfortable developer. Don't over-explain basics, but do explain tradeoffs.
- Work in small, reviewable steps. Commit after each working step with a clear message.
- When something is a benefit rule or a policy fact, flag it rather than guessing.

## The one protection: the Oct 24 demo must never break on stage
- Every new feature ships behind a flag or with a fixture fallback, so no network and no API key can stall the demo.
- Tests and lint are green on every commit.
- `docs/DEMO.md` always runs end to end; a simulator test exercises its path.
- **Feature freeze for the DEMO path: end of day Thu Oct 22.** Keep building on branches after that.
- `docs/VOICE.md` governs every message a family sees. When speed and the voice guide conflict, the guide wins.

## Stack
- Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2 + Alembic, Postgres (Supabase)
- Twilio Programmable Messaging (SMS/MMS)
- Anthropic Claude API for notice decoding (vision) and plain-language rewriting
- APScheduler worker for reminders
- Jinja + HTMX for the navigator dashboard and the web SMS simulator
- pytest; ruff for lint and format
- Deploy: Fly.io or Render

## Non-negotiable rules
1. **Rules decide, AI explains.** Eligibility, deadlines, and work-requirement logic live in `rules/benefits.yaml` and deterministic Python. Never let the LLM decide eligibility or invent a deadline.
2. Every entry in `rules/benefits.yaml` must have `source_url` and `last_verified`.
3. **Never collect** SSNs, immigration status, or full addresses. Minimum data only.
4. Encrypt phone numbers at rest; store a hash for lookup. Log message bodies redacted.
5. Validate Twilio webhook signatures. Handle STOP, HELP, START, and DELETE keywords.
6. Notice decoder: if confidence < 0.7, or the notice is a denial or termination, create a handoff to a navigator.
7. All user-facing copy must exist in English and Spanish. Keep it at about a 5th-grade reading level and under 320 characters per SMS where possible.
8. Never use real family data in development or tests. Use synthetic fixtures.

## Suggested layout
```
app/
  main.py            # FastAPI app, routes
  sms/               # inbound webhook, outbound sender, Twilio adapter (+ fake adapter for tests/simulator)
  engine/            # conversation state machine, command router
  rules/             # loader + evaluator for benefits.yaml
  decoder/           # Claude vision client, prompt, JSON schema, confidence handling
  hours/             # hours ledger, site verification flow, PDF letter
  reminders/         # scheduler jobs
  dashboard/         # navigator UI (Jinja/HTMX)
  simulator/         # phone-shaped web UI that talks to the engine (for demos)
  models.py, db.py, security.py, i18n/
rules/benefits.yaml
tests/
docs/PLAN.md, docs/pitch.md
```

## First milestone (demo for Oct 24 semifinal)
A web SMS simulator where I can: onboard as a parent, get a renewal reminder, send a photo of a sample notice and get a plain-language reply, and log volunteer hours with a mock site confirmation. Twilio integration can stay behind an adapter interface with a fake implementation until the number is registered.
