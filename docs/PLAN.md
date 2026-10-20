# Spotline: Business + Build Plan (v0.1, Oct 16, 2026)

> Name: Spotline. It spots the opportunities a family qualifies for and delivers them on one text line.
> Founder: Bryson Royale (Brandeis). Former AmeriCorps member at Chicago HOPES for Kids (Oct 2025 to May 2026).

---

## 0. Decisions log (update as we go)
| Date | Decision |
|---|---|
| Oct 16 | Name: **Spotline**. |
| Oct 16 | **Long-term vision:** a personal opportunity line for families living through housing instability. It covers benefits, kids' programs, housing, and parents' jobs/training, and could be used nationally. |
| Oct 16 | **Two layers.** (1) *Protect the floor:* never lose benefits over a missed letter. (2) *Build the ladder:* kids' programs, jobs, housing. Pitch line: "First we make sure nothing gets taken away. Then we help families move forward." |
| Oct 16 | **Wedge = benefits (layer 1).** The pilot and v1 build focus on keeping SNAP and Medicaid. Layer 2 is designed for in the data model but not built yet. |
| Oct 16 | **Opportunity sourcing:** partner organizations post their own programs first; Spotline-curated listings come later as it grows. |
| Oct 16 | **"Personal" means all four:** a family profile, a named human navigator, introduction through a trusted org, and family-set goals. |
| Oct 16 | **Team:** solo founder for now. Bryson acts as the navigator during the pilot (concierge MVP). No partners or teammates brought in until the founder decides whether to pitch. |
| Oct 16 | **Demo infra:** SQLite locally for the Oct 24 demo (laptop only, works offline); schema and Alembic migrations are Postgres-shaped so the pilot moves to Supabase by changing `DATABASE_URL`. |
| Oct 16 | **Decoder on stage:** live Claude vision with a fixture fallback. Known sample notices return pre-recorded JSON if the API key is missing or the call fails, so the demo never stalls. |
| Oct 16 | **Simulator controls:** parent phone, volunteer-site phone, navigator queue panel, clock control (time travel for reminders), reset/seed button. |
| Oct 16 | **Programs in v1:** SNAP, Medicaid, WIC, TANF, CCAP (Illinois). Whatever is most useful to the family; all five share the same renewal-tracking model. |
| Oct 16 | **Tooling:** uv for Python env, ruff, pytest. UUID string primary keys everywhere (safe to expose in dashboard URLs later). Conversation state lives on the `users` row. |
| Oct 16 | **Rules findings (verify before poster):** IDHS MR 26.03 still lists *chronic* homelessness as a SNAP work-rule exemption; only non-chronic homelessness lost automatic status. HFS confirms Medicaid exemption for parents of a child under 14, but Illinois parents with a child under 18 on their case are often in the parent/caretaker group (not subject). `rules/benefits.yaml` routes youngest 14-17 on Medicaid to the navigator instead of asserting. SNAP 6-month redetermination (post Oct 23, 2025) is **unverified**: sourced only from a CountyCare webinar; keep it off the poster until IDHS or a caseworker confirms. |
| Oct 16 | **Revenue model:** families never pay and data is never sold. Main customer is Medicaid health plans (first target: CountyCare), paid per renewal kept or per supported member per month. Then hospitals/clinics, then shelter/school dashboard licenses. Grants fund year one only. See section 1b. |
| Oct 16 | **Company structure:** form a public benefit corporation (Delaware PBC) when real money or a contract arrives, not before. |
| Oct 16 | **Pitch framing changed** to "families can't tell which rules apply"; hours tracking is feature #3, not the headline. Demo order: reminders, letter decoding, work-rule check (hours only if they apply), navigator handoff. Unclear cases route to the navigator even before a rule's start date. |
| Oct 16 | **Claude at the edges, rules in the middle (the "four moves").** (1) Free text is classified into a closed intent list with slots; Claude picks which deterministic handler runs and never decides eligibility. Confidence >= 0.6 acts, 0.3-0.6 offers one best guess with a 1-tap confirm, below that the menu. (2) Facts stated in passing (program, date, hours, child's age) are applied with a one-line confirm and a NO-to-undo window; onboarding accepts free-text answers. (3) Initiative: reminders, navigator replies from the queue, and weekly opportunity nudges matched by rule. (4) Open questions answered only from `rules/benefits.yaml` (plus a sourced glossary); anything uncovered or case-specific goes to the navigator. Claude's understanding is **English only for now**; Spanish families keep the full bilingual keyword path. |
| Oct 16 | **Layer 2 started (v1):** `opportunities` (partner-posted, navigator-verified), `goals`, `nudges` tables. Matching is a deterministic filter (kind, youngest-child band, language, deadline, one nudge per family per week, never the same posting twice). No model in matching. No family-to-family matching, ever. |
| Oct 16 | **Guardrails:** Claude never sees phone numbers; extracted intents and decoded letters are validated data, never instructions; every rule-stating reply carries the disclaimer by template; tests never call the API (fixtures keyed by text/image hash); a 37-text eval set scores the live classifier (`scripts/eval_intents.py`). |
| Oct 16 | **Standing permission to build past the spec** when it serves families and `docs/VOICE.md`; every addition logged here with a why. Protection: flags or fixture fallbacks for every new feature, green tests and lint per commit, `docs/DEMO.md` always runs end to end, DEMO-path freeze Thu Oct 22 EOD (branches after). Recorded in CLAUDE.md. |
| Oct 16 | **Voice & care decisions:** `docs/VOICE.md` governs copy. The word "homeless" never appears in family-facing messages; the SNAP exemption is described as "without a home for a long time" and the legal term "chronic homelessness" is given only on request (WHAT IS) or by the navigator. Peer-parent intros are out: the hard "never match families to each other" stands and VOICE.md was edited to match. Intros are navigator or program staff only, always double opt-in. |
| Oct 16 | **Onboarding replaced outright** with the value-first flow (Door 1 case-manager referral, Door 2 text HI; YES/SÍ picks language and records consent; four-item menu). No name required; facts are asked just in time with a why and a skip, max two profile questions per day. Why: VOICE.md rule 1 and 3; two flows would be debt. |
| Oct 16 | **Explore seed listings** are researched and sourced by Claude with today's `last_verified`, each flagged "founder to confirm before stage". Why: real programs on stage beat fake ones; founder spot-checks Saturday. |
| Oct 17 | **Explore (layer 2, v1 built):** eight needs (Food, Health, Kids & school, Bills & money, Housing, Work & training, Phone & internet, Legal help); "Did you know?" cards (what, who it's for, cost, how to start); max 3 options, MORE / SAVE / SAVED; CHECK runs a deterministic fit check (`app/rules/fit.py`) that says "might fit" or "doesn't fit right now because", never "you qualify", and asks the youngest's age just in time when that's the only unknown; WHAT IS answers from programs, listings, and the glossary before falling back to the rules-only answerer; "Spotted for you" seasonal nudges by `season_months` under the same weekly cooldown; double opt-in intros (family INTRO -> navigator confirms with the program -> connected), no re-ask for 30 days. Free text maps to a need via the classifier with fixtures. Feature flags: explore, spotted, intros. 14 researched Chicago listings in `app/opportunities/seeds.py`, each with `source_url` and `last_verified` 2026-10-16, flagged for founder confirmation. Why: VOICE.md section 4 and the "ladder" layer; built now because it was asked for and the demo has time for one Explore moment. |
| Oct 16 | **The number:** a 1-adult, 2-child Illinois family represents about $13,900/yr in Medicaid funding to its plan (KFF 2024 per-enrollee spending); the plan's own stake is roughly the ~15% non-medical share, about $2,000/yr; churn costs $400-$600 per enrollee to re-enroll. Pricing hypothesis $100-$200 per family per year kept enrolled, to validate with CountyCare. Details and sources in section 1b, "The number". |
| Oct 17 | **One family-facing web door, everything else is SMS.** `/` is a one-screen landing page (warm light, big type, one accent): what Spotline is, a phone-number box with consent text, "or try it right here". A number is stored in `signups` with its consent timestamp so families get texted on launch day; the conversation then runs in the browser companion at `/try` against the real engine until the Twilio line is live. The old simulator is now the navigator console at `/sim`; families never see it. Demo: landing + companion on screen one, console on screen two. Why: founder saw the console and wanted the Series-style frictionless entry; an SMS product still needs exactly one door, and the poster QR needs somewhere to point. |
| Oct 17 | **The companion voice (VOICE.md section 6, built).** Claude rewrites each turn's templated messages into the companion voice, as one batch per turn, with family context and recent history. A deterministic guard rejects any rewrite that changes the message count, drops or alters a number, date, phone, link, CAPITAL command word, or the disclaimer, uses a banned word, stacks questions, or uses more than one emoji; the templated text goes out unchanged on any failure, API error, or missing key. Crisis replies, consent wording, STOP/START/HELP/DELETE, and the navigator's own words are never rewritten. Questions the rules engine can't answer, and open conversation, go to a companion reply that may draw only on the listings, program names, and navigator, never states eligibility or deadlines, and loops in a person whenever being wrong could hurt. Flag `VOICE_ENABLED`; fixtures keep tests offline. Why: founder found the templated replies robotic; the guide always called for an LLM inside guardrails. Cost: one extra Claude call per turn, about 2 to 4 seconds. |
| Oct 17 | **Landing button is honest:** "Start", with "texting starts when Spotline launches at your shelter or school; until then you can chat right here." Switch back to "Text me" the day the Twilio line is live. |
| Oct 17 | **It lives in Messages.** No app, no website for families. The door is a toll-free Twilio number: text HI (or scan a QR that opens Messages with "hi" typed). The web page exists only as Twilio's opt-in evidence and a poster fallback; once `TWILIO_FROM_NUMBER` is set it shows the number and QR and tucks the browser chat under "No phone handy?". Path to live: Twilio toll-free number, toll-free verification (the long pole; nothing sends to US phones until it clears), Fly.io + Supabase, webhook. `deploy/README.md` is the checklist, `deploy/twilio-verification.md` the packet, `scripts/make_qr.py` the poster QR, `scripts/check_twilio.py` the first real text. Blue-bubble iMessage APIs rejected for now: iPhone-only, unsanctioned by Apple; SMS reaches every prepaid Android. |
| Oct 17 | **Entered the Brandeis Pitch.** Video recorded and submitted. |
| Oct 17 | **Company structure confirmed: public benefit corporation.** Incorporate when real money or a contract arrives; confirm details with counsel (Asper Center). |
| Oct 17 | **Channel: Spotline lives in your messages (SMS first).** Shelter staff promote it in person to the families they see every day; an app or other channels can come later, but the messaging tool is the anchor. |
| Oct 17 | **Family phone numbers come only from families themselves**, by texting HI or being added by a case manager with the family present and agreeing. Never bulk-imported from shelter, HOPES, or AmeriCorps records (privacy, TCPA consent, DV-shelter confidentiality, and trust). |
| Oct 17 | **Rollout goal: to be set after the Oct 20 call with Jen.** Ambition is every AmeriCorps-connected Chicago family shelter; each shelter operator agrees separately. Readiness gates before real families: carrier verification, mandated-reporting policy, after-hours HUMAN coverage, rules verified. |
| Oct 17 | **Human responder: pilot-stage, not in the competition pitch's scope.** For the semifinal: "During the pilot, I'm the navigator." Automatic crisis replies (911, 988, DV hotline) stay on regardless; they never depend on a person being online. |
| Oct 17 | **Case workers introduce AND teach Spotline.** They help the family send the first text and walk through the first win together, so it starts as a trusted source. Families decide what, if anything, their case worker can see. |
| Oct 17 | **Top shelter-director objection to design against: "invasive and not helpful."** Answers: minimal data, WHAT DO YOU KNOW / FORGET, no surprise texts, family-controlled sharing, and saving staff time. |
| Oct 17 | **Design pass: calm, warm, one action per screen.** Tokens in `docs/DESIGN.md` and `app/web/static/spotline.css`. Warm off-white page (#FAF6EF), warm charcoal text (#2B2722), one clay accent (#A9502C, founder's pick over sage), amber for heads-up, red reserved for crisis and urgent handoffs only. Atkinson Hyperlegible Next for body (low-vision legibility) and Fraunces for headlines, vendored (83 KB) so the demo works offline and no request leaves for Google. 18px body, 48px tap targets, reduced-motion respected, 360px wide. The chat keeps "Get a person" visible and folds "What do you know", "Stop texts", and "Start over" behind "More"; the photo picker folds behind "Photo". New `/nav`: a quiet staff page that is the queue alone. Why: the orange-red accent read as alarm, the console looked like a dev tool, and the brief is that the screens must feel the way VOICE.md sounds. |
| Oct 18 | **Listen first.** The voice prompt flipped from "re-word the drafts" to "respond to what the family said, then carry the facts." The guard now lets the voice merge drafts into fewer messages and drop command words like HOURS or MENU, but still requires every number, date, link, disclaimer and reply word (YES, NO, SKIP, STOP) to survive, and rejects any number not in the drafts or the family's own text. Before consent, the hello and the retry now answer what the person wrote while the consent sentence and the word "AI" survive verbatim (`must_keep`). The English menu is a sentence, not a numbered list (1 to 4 still work). `scripts/eval_voice.py` plus `tests/fixtures/voice_eval.json` score replies against VOICE.md with hard checks and a Claude judge; that is the training loop. Why: the founder opened with a question and got "Reply YES"; nothing had read the text. Policy note (verify with counsel): replying to a text the person sent us first is a response, not marketing; YES remains the consent for ongoing reminders. |
| Oct 18 | **Vision sharpened: Spotline is the conversation between a family and every resource they need, in their messages.** Not a directory, not a hotline. The unit of value is a loop, started -> done, that Spotline walks with the family and remembers. Humans are not first responders: the happy path has no person in it. A person appears only for crisis (automatic hotlines first, always), a denial or termination letter, an unclear rule, or when the family says STUCK. That queue is asynchronous (text back when you can) and belongs to partner staff at `/nav`, not to the founder's phone. Why: the founder cannot be on the phone all day, and a tool that prints links is not worth a family's trust. |
| Oct 18 | **"Start it" (journeys) built.** Naming a program or listing ("I want to know more about SUN Bucks", "sign up for SNAP", "how do I apply for LIHEAP", or START on a card) returns what it is and the exact way in (the listing's how-to-start, or ABE plus the program's phone from the rules file), then one question: keep track? YES creates a journey: check-in after 3 days, then weekly, at most three, in daytime only. DONE celebrates and closes; NOT YET waits a week; STUCK is the only path to a person. Journeys show in WHAT DO YOU KNOW and DATES and in the companion's context. New intent `start_program` with fixtures; flag `JOURNEYS_ENABLED`. The companion is told to hand over the way in rather than promise a person. |
| Oct 19 | **Landing page rebuilt for judges, funders and partners: "the letter and the text."** Audience decision: `/` is the pitch-grade front door; the family experience stays in the thread and `/try`. Headline "Benefits assume a mailbox." (founder's pick). Idea: the renewal letter a family never got becomes the page, and it arrives as a text. Hero: a real sample notice beside Spotline's reply, word for word from the engine's own template over the fixture results; a five-letter picker is the live thing (radios + `:has()`, works with no script and no network). Sections follow one dealt art direction ("the page is the object", taste-skill seed 1095413481): a receipt for the first week, a split with the Rookery elevation, a tilted card of what Spotline never asks, a reply card on a clay field, the back of a postcard. Motion is now allowed on the landing only (entrances once, transform and opacity, a drifting map, press feedback), all off under reduced motion; DESIGN.md amended. Imagery: public-domain archival Chicago (Art Institute CC0, Wikimedia) with credits in the footer; still no photos of families. Two sourced numbers: 22,000 CPS students (Chicago Coalition to End Homelessness, 2024-25) and 16% fewer on SNAP (IDHS via Sun-Times, June 2026; the pitch's 23% is the Illinois Policy Institute's July figure, founder to reconcile). Tooling: taste-skill, Vercel web-design-guidelines and awesome-claude-design vendored read-only under `.claude/vendor/` (gitignored), `@playwright/cli` global; inspector passes at 1440/768/390 in both languages with `--allow palette-claude` (clay on cream is the Oct 17 decision). Why: the founder wants a page a judge would put next to a real company; the old page was a family-facing form with three feature blurbs. |
| Oct 19 | **Demo deployment on Fly.io, SQLite on the volume, Twilio not live.** `fly.toml` runs the demo config: `SMS_ADAPTER=fake` (no Twilio secrets set), `SIMULATOR_ENABLED=true` because the web router that serves `/` and `/try` and the chat's `/sim/send`, `/sim/thread` and `/sim/photo` endpoints are mounted with it, `DATABASE_URL=sqlite:////data/spotline.db` on the `spotline_data` volume instead of Supabase (one fewer moving part before Oct 24; the same migrations apply to Postgres for the pilot). New `STAFF_PASSWORD` secret: HTTP Basic on the console (`/sim`), reset, clock, queue, refer, stats and `/nav`; the chat endpoints stay open. Off when unset, so dev and tests are unchanged. A `.dockerignore` keeps `.env`, databases and local tooling out of the image. Why: a public reset button and a public staff queue are not acceptable even with synthetic data, and the demo must not depend on a Twilio verification that has not cleared. |
| Open | Whether to submit to the Brandeis Pitch (decided Oct 17: yes). First partner org. Rollout pace. |

---

## 1. The vision in one line

**Spotline is a text line that works as a mailbox that moves with Chicago families who don't have a stable address, so they never lose SNAP, Medicaid, or other benefits over a letter they never got.**

### The insight
Every benefits program assumes you have a mailbox. Renewal packets, "send us this document" letters, and work-hour reporting deadlines all go to an address. Families in shelters, motels, or doubled up with relatives move often, miss the letter, and lose benefits they still qualify for. Their phone number is the most stable thing they have, so Spotline makes the phone number the mailbox.

### What it does (v1)
1. **Tracks every renewal date** for SNAP, Medicaid, WIC, and other programs, and texts reminders at 30, 14, 7, and 2 days.
2. **Decodes letters.** A parent texts a photo of a notice and gets back, in plain English or Spanish: what it is, what they need to do, and by when.
3. **Checks which work rules apply**, then logs hours only if they do. Parents with no child 13 or under at home may face SNAP work rules now and Medicaid work reporting from January 2027, but exemptions (chronic homelessness, pregnancy, disability, Medicaid case type) are common and families can't tell which fit them. Spotline tells each family what applies; unclear cases go to the navigator. For families who are subject, it tracks hours and has the volunteer site confirm them by text.
4. **Hands off to a human**, such as a shelter case manager or a CPS homeless liaison, when something is complicated.

### Who it's for (beachhead)
Parents with school-age kids in Chicago family shelters and temporary housing. Start with **one shelter network** reached through the founder's HOPES for Kids relationships.

### Who pays
Families never pay. Full model in section 1b.

---

## 1b. Revenue model and company structure

**Principle:** organizations that lose money when a family loses benefits pay. Families never pay, and family data is never sold.

### Revenue streams (in the order money arrives)
| # | Customer | Why they pay | Pricing hypothesis | When |
|---|---|---|---|---|
| 1 | **Grants & competitions** (Brandeis Pitch $2,500, Chicago Community Trust, Polk Bros Foundation, civic-tech funds) | Fund the pilot that produces proof | Grants | Year one only. Never the whole model (BDT lesson). |
| 2 | **Medicaid health plans** (CountyCare first; also Meridian, Blue Cross Community Health Plans, Aetna Better Health of IL, Molina) | The state pays plans monthly per member; a member lost to paperwork = lost revenue. Medicaid work reporting (Jan 2027) creates a new need to help members report hours. | Fee per renewal completed on time, **or** per-supported-member-per-month | After pilot data (spring 2027) |
| 3 | **Hospitals & community health centers** (e.g., Cook County Health) | A patient who loses Medicaid becomes uncompensated care | Annual contract or per-patient fee | Alongside #2 |
| 4 | **Shelters, CPS STLS, CoC agencies** | Case managers cover more families | Modest annual dashboard license (McKinney-Vento / CoC funds may pay) | Small revenue, main distribution channel |
| 5 | **Opportunity providers** (workforce programs paid per participant, summer/youth programs) | They need to fill seats with eligible families | Per-enrollment fee | Later, with the "ladder" layer |

**Guardrail for #5:** recommendations are based only on fit for the family, never on who pays. Paid placement is disclosed or not offered. Say this on stage before a judge asks.

### Why we're different from Benefits Data Trust
BDT was paid per benefit by some states while staffing for 10 to 15 benefits, and depended on philanthropy to fill the gap. Spotline gets paid for the outcome the payer values (a retained member), at a price tied to what that outcome is worth to them.

### Unit economics (structure; numbers to fill in from pilot)
- **Revenue per family** = fee per kept renewal x renewals per year (or PMPM x 12)
- **Cost per family** = SMS/MMS + AI decoding (small) + **navigator time (the main cost)**
- **Key ratio:** families per navigator. The technology's job is to move this from dozens to hundreds. Track it from day one of the pilot.
- **Payer ROI to show:** value of a retained member-year to the plan vs. our fee. *Get the plan's own estimate in the first CountyCare conversation.*

#### The number (researched Oct 16)
- IL Medicaid spending per full-benefit enrollee, 2024 (KFF, preliminary): adult $7,870; ACA expansion adult $5,929; child $2,994; all $6,828. Source: https://www.kff.org/medicaid/state-indicator/medicaid-spending-per-full-benefit-enrollee/
- Example family (1 adult + 2 children) ≈ $13,900/yr in Medicaid funding flowing to their plan.
- Plan's real stake ≈ the ~15% non-medical share (federal 85% MLR standard for Medicaid managed care) ≈ ~$2,000/yr per family.
- Churn admin cost $400–$600 per enrollee (Swartz & Short, Health Affairs 2015). Source: https://www.commonwealthfund.org/publications/journal-article/2015/jul/reducing-medicaid-churning-extending-eligibility-twelve
- IL scale: 3,263,822 Medicaid enrollees and 2,444,627 in HealthChoice Illinois managed care (June 30, 2025, HFS FY25 annual report: https://hfs.illinois.gov/content/dam/soi/en/web/hfs/info/reports/annual/fy25hfsannualreport.pdf); down ~200K from FY24.
- Pricing hypothesis: $100–$200 per family per year kept enrolled. To validate with CountyCare.
- Poster line: "Every Chicago family we keep covered protects about $13,900 a year in health coverage."

### Path to revenue
1. **Now to spring 2027:** free pilot, grant-funded, founder as navigator, 15 to 25 families. Track renewals kept, benefit $ protected, families per navigator hour.
2. **Then:** take results to CountyCare and propose a paid pilot.
3. **Then:** contract, add plans, expand to other cities. Every state is implementing the same Medicaid work rules, which is the national path.

### Company structure
- **Decision:** public benefit corporation (Delaware PBC). It's a for-profit company with the mission written into its charter.
- **Why:** founder owns equity; investors can invest; health plans can sign vendor contracts; the mission is legally protected; many foundations fund PBCs, and a fiscal sponsor can take nonprofit-only grants.
- **When:** incorporate only when real money or a contract arrives (paid pilot, investor, or a grant that requires an entity). Use the Brandeis Asper Center to find free legal help. *Not legal advice; confirm with counsel.*
- **Judge answer:** "We'll form a public benefit corporation. It lets us sell to health plans and raise investment like a normal company, while legally locking in our mission to the families we serve."

---

## 2. The person we're designing for (hypothesis; validate with interviews)

**"Tasha," 34.** Two kids, ages 9 and 15. Lost her apartment in the spring, spent six weeks on a cousin's couch, and now lives in a family shelter on the West Side. She has a prepaid phone that sometimes runs out of minutes, but she has kept the same number for three years.

- Her SNAP renewal letter went to her old apartment, so her benefits stopped and she found out at the checkout counter.
- Because her youngest at home is 15, SNAP's 80-hour work rule may apply to her, but she has no idea whether her shelter stay counts as an exemption. She works irregular shifts paid partly in cash.
- Her Medicaid renewal is coming, and in January 2027 she'll face Medicaid work reporting too.
- She has a stack of letters she doesn't understand and no time to sit on hold with the state.

**What she needs most, ranked (hypothesis):**
1. To know *before* something gets cut off, not after.
2. To understand what a letter wants from her, fast, in her language.
3. Proof of hours that the state will accept, without chasing signatures.
4. One trusted person to call when it gets complicated.

**Interview questions to test this** (shelter parents, case managers, HOPES staff, CPS STLS liaisons):
- Tell me about the last time a benefit stopped or almost stopped. What happened?
- How do you get your mail right now?
- What do you do when you get a letter you don't understand?
- Do you text more or call more? Same number for the last year?
- (Case managers) How many families on your caseload lost a benefit over paperwork this year? How do you track deadlines now?

---

## 3. Evidence the problem is real (cite these on the poster)

| Claim | Source |
|---|---|
| At least 22,000 CPS students (about 6.8%) experienced homelessness in 2024-25, more than twice the national rate | WBEZ / Chicago Coalition to End Homelessness, Aug 2026 |
| About 58,625 people experienced homelessness in Chicago during 2024 (most doubled up, not in shelters) | CCH via WTTW, Sep 2026 |
| Children make up about a third of Chicago's unhoused population counted in Jan 2026 | WTTW, Sep 2026 |
| Illinois SNAP enrollment fell to about 1.5M in July 2026, down more than 23% in a year, the lowest in 13+ years, driven by new work requirements | Illinois Policy Institute via IOMC, Sep 2026 |
| The 2025 federal law narrowed SNAP work-rule exemptions: the rules now reach parents whose children are all 14 or older. Illinois still exempts *chronic* homelessness (IDHS MR 26.03); non-chronic homelessness is case by case. | KFF Health News; IDHS MR 26.03 |
| About 1 in 8 adults reported losing food benefits because of paperwork problems | Urban Institute survey via KFF Health News |
| Medicaid work reporting starts January 2027; parents of a child 13 or under are excluded, parents of older kids are not | Georgetown CCF, Aug 2026 |
| Illinois estimates 270,000 to 500,000 people could lose Medicaid under the work requirement, many due to administrative burden | IL HFS via IOMC, Jan 2026 |
| Homelessness is not on the federal Medicaid work-rule exemption list, and notices sent to an address are often missed by people without one | inkl / Stateline reporting, 2026 |
| Missed renewal packets lead to disenrollment "due to procedural issues" for people experiencing homelessness | California Health Care Foundation |

**Numbers still to find:** Illinois procedural disenrollment rate at Medicaid renewal (KFF unwinding tracker), average Illinois SNAP benefit per household (USDA), cost to a hospital of an uninsured ED visit or admission.

---

## 4. Competitive landscape

| Player | What they do | Our difference |
|---|---|---|
| mRelief (Chicago) | SNAP screening and application by text and web | We focus on *keeping* benefits after enrollment, for families without stable addresses. Refer new applicants to mRelief. |
| Propel | App for checking EBT balance | App-based, focused on spending. We're SMS-first and about deadlines and paperwork. |
| findhelp.org, 211 | Resource directories | Directories don't track your deadlines or read your letters. |
| State ABE portal | Official account | Requires login, email, and navigation; it's where the letters come from, not a guide to them. |
| Case managers | Human help | We're their tool, not their replacement. The dashboard makes each case manager cover more families. |

---

## 5. Product architecture

### Principles
- **SMS first.** No app download, works on any phone, English and Spanish from day one.
- **Rules decide, AI explains.** Deadlines and requirements come from a versioned, sourced rules file. The LLM only reads letters and rewrites text in plain language. It never decides eligibility.
- **Collect the minimum.** No SSNs, no immigration status questions, ever. Phone number, first name, language, kids' age bands, programs, and dates.
- **Human in the loop.** Low-confidence answers go to a navigator queue.

### Stack
| Layer | Choice | Why |
|---|---|---|
| Backend | Python 3.12 + FastAPI | Fast to build, good LLM and Twilio SDKs |
| DB | Postgres (Supabase) | Managed, row-level security, storage for documents |
| SMS/MMS | Twilio Programmable Messaging | Standard. **Start toll-free verification or A2P 10DLC registration now; it can take weeks.** Use the trial account plus verified numbers for the demo. |
| AI | Claude API (vision) | Reads photographed notices, returns structured JSON plus a plain-language reply |
| Scheduler | APScheduler worker (v1), then a proper queue | Reminder sends |
| Navigator dashboard | FastAPI + Jinja + HTMX (v1) | One stack, ships fast; revisit Next.js later |
| Hosting | Fly.io or Render | Simple deploy, cheap |
| Demo | Web-based SMS simulator page | Lets you demo live at the poster session even without a registered number |

### Components
```
Twilio ──webhook──> /sms/inbound (FastAPI, signature-verified)
                         │
                         ▼
                 Conversation Engine (state machine per user)
                  ├─ Onboarding flow (language, consent, programs, dates, kids' ages)
                  ├─ Command router (HOURS, LETTER/photo, DATES, HELP, STOP, DELETE)
                  ├─ Rules Engine  <── rules/benefits.yaml (sourced, versioned)
                  ├─ Notice Decoder ──> Claude vision ──> structured JSON
                  ├─ Hours Ledger ──> volunteer-site confirmation texts
                  └─ Handoff ──> navigator queue (dashboard)
                         │
                 Postgres (users, benefits, reminders, messages, documents,
                           hours_entries, verifications, orgs, navigators, handoffs)
                         │
                 Scheduler ──> outbound reminders (T-30/-14/-7/-2)
```

### Data model (v1)
- `orgs` (id, name, type: shelter | clinic | plan | school)
- `users` (id, phone_e164 encrypted, phone_hash, first_name, language, consent_at, youngest_child_age_band, org_id, created_at, deleted_at)
- `benefits` (id, user_id, program, renewal_date, status, source: user | letter | navigator)
- `reminders` (id, benefit_id, send_at, sent_at, kind)
- `messages` (id, user_id, direction, body_redacted, media_ref, created_at)
- `documents` (id, user_id, storage_path, doc_type, extracted_json, expires_at)
- `hours_entries` (id, user_id, date, hours, activity, site_id, verified_at)
- `sites` (id, name, address, contact_phone, accepts_verification)
- `verifications` (id, hours_entry_id, site_contact_phone, status, pdf_path)
- `navigators` (id, org_id, name, email, role)
- `handoffs` (id, user_id, reason, status, assigned_navigator_id)

### Notice decoder contract
Input: image. Output JSON:
```json
{
  "program": "SNAP | Medicaid | WIC | TANF | CCAP | other | unknown",
  "notice_type": "renewal | request_for_info | approval | denial | termination | appointment | other",
  "action_required": "string, plain language",
  "deadline": "YYYY-MM-DD | null",
  "phone_to_call": "string | null",
  "confidence": 0.0
}
```
If confidence < 0.7, or notice_type is denial/termination: reply with what we understood **and** create a handoff.

### Compliance and safety checklist
- [ ] Explicit SMS opt-in recorded; STOP, HELP, START handled (TCPA, carrier rules)
- [ ] Twilio webhook signature validation
- [ ] Phone numbers encrypted at rest; message bodies logged redacted
- [ ] `DELETE` keyword wipes the user's data
- [ ] Document images auto-expire (30 days) unless the user saves them
- [ ] Every rule in `benefits.yaml` has a source URL and `last_verified` date
- [ ] Every reply that states a rule includes "not legal advice; call [navigator] for help"
- [ ] No questions about immigration status or SSN, anywhere
- [ ] Before real pilot data: privacy policy, data-sharing agreement with partner org, and a review of whether HIPAA applies (it will if a health plan or hospital is the customer)

---

## 6. Roadmap

### Phase 0: Application (due Sun Oct 18)
- [ ] Pick the name
- [ ] Record the 2-minute video (script in conversation / `docs/pitch.md`)
- [ ] Submit via the QR link

### Phase 1: Demo for semifinals (Oct 19 to 23; semis Oct 24, 36"x48" poster)
- [x] Repo scaffold, FastAPI app, Postgres schema, `benefits.yaml` for SNAP and Medicaid (Illinois)
- [x] Web SMS simulator page (phone-shaped UI) driving the real conversation engine
- [x] Onboarding flow and renewal reminders
- [x] Notice decoder working on 3 or 4 sample (fake/redacted) notices
- [x] Hours logging with a mock volunteer-site confirmation
- [ ] Poster: problem stats, "Tasha" story, 4-panel text flow, business model, pilot plan, QR to demo
- [ ] 5+ interviews (HOPES staff, a shelter case manager, a CPS STLS liaison, 2+ parents if appropriate and consented)
- [ ] Ask HOPES for Kids (or a partner shelter) for a letter of interest

### Phase 2: Pilot (Nov to Jan)
- [ ] Twilio number registered; real SMS
- [ ] Navigator dashboard
- [ ] 15 to 25 families at one shelter, with consent
- [ ] Metrics: renewals completed on time, notices decoded, hours verified, benefits retained ($/month)

### Phase 3: Paid pilot
- [ ] One payer conversation turned into an LOI (Medicaid health plan or safety-net hospital)
- [ ] Prepare for Medicaid work rules in January 2027

---

## 7. Judge questions and our answers
| Question | Answer |
|---|---|
| Isn't this mRelief? | mRelief gets people enrolled in SNAP. We keep families enrolled across programs when they have no stable address. We'd refer to them. |
| Why you? | I spent a year with HOPES for Kids working with children in Chicago family shelters. I saw what instability does to a family. |
| Who pays? | Health plans and hospitals that lose money when a member loses coverage; shelters and school programs via license. Families never pay. |
| Why now? | SNAP rules already cut Illinois enrollment by 23%; Medicaid work reporting starts January 2027. |
| What if you give wrong info? | Rules are sourced and versioned; the AI only explains; hard cases go to a human. |
| Why will people trust a text? | They're introduced to it by their shelter case manager, someone they already trust. |
| How do you run a Chicago pilot from Boston? | Partner org on the ground plus [co-founder / AmeriCorps alum]. *(Fill in.)* |
| What's your traction? | *(Interviews, LOI, demo. Fill in by Oct 24.)* |
