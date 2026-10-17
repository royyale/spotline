# Demo script (Oct 24 semifinal)

Run: `uv run uvicorn app.main:app --port 8000`, open http://127.0.0.1:8000/sim, click **Reset demo**.
Works offline. If `ANTHROPIC_API_KEY` is in `.env`, photos go to Claude vision; the five sample
notices always work even with no key or no wifi (pre-recorded results keyed by image hash).

Target: under 90 seconds of talking, four moments.

## 1. The mailbox moves with her (20s)
Say: "Tasha's shelter case manager gives her this number. She texts hi."
- `hi` -> `1` (English) -> `YES` -> `Tasha` -> `1 2` (SNAP + Medicaid) -> `11/15` -> `12/1` -> `3` (youngest 14-17)
- Point at the two work-rule messages. Say: "Spotline just told her something the state never did:
  because her youngest is 15, SNAP wants 80 hours a month. Medicaid will too, in January. The rule
  came from a sourced rules file. The AI didn't decide that. Every line ends with 'not legal advice'
  and a human's number."

## 2. The letter she never got (20s)
- Clock card: **Jump to date** 11/13 -> the 2-day warning lands on her phone. Say: "Thirty, fourteen,
  seven, and two days out. She finds out before the checkout counter, not after."
- Send photo -> `snap termination` -> reply explains it in one screen. Point at the navigator queue:
  the handoff appeared because the rule says every termination goes to a human.

## 3. Proof of hours without chasing signatures (25s)
- `HOURS` -> `4` -> `2` (volunteer) -> `1` (Food Depository). Site phone panel lights up.
- Click **Reply YES** on the site phone. Her phone: "confirmed your 4 hours. 4 of 80."
- `PROOF` -> open the PDF. Say: "This is what she hands her caseworker."

## 4. Spanish, same engine (10s)
- `SPANISH` then `DATES`, or reset and onboard with `2`. Everything is translated at the copy
  layer; the rules and the engine are the same.

## If something breaks
- Reset demo button wipes and reseeds.
- `DELETE` -> `YES` erases one family (good line for the privacy question).
- Logs: terminal running uvicorn.

## Lines for judge questions
- "What if the AI is wrong?" It reads letters; it never decides eligibility or invents a deadline.
  Deadlines come from the notice or the family. Low confidence or a denial always goes to a person.
- "What data do you keep?" First name, language, programs, dates, youngest child's age band, an
  encrypted phone number. No SSN, no address, no immigration status. DELETE wipes it.
- "Why will the state accept the hours PDF?" Honest answer: it's a record the family keeps, confirmed
  by the site by text. We're validating with IDHS whether it meets verification rules.
