# Demo script (Oct 24 semifinal)

Run: `uv run uvicorn app.main:app --port 8000`, open http://127.0.0.1:8000/sim, click **Reset demo**.
Works offline. With `ANTHROPIC_API_KEY` in `.env`, photos go to Claude vision live; the five sample
notices also have pre-recorded results keyed by image hash, so they work with no key or no wifi.

Framing: "The rules keep changing, and families can't tell which ones apply to them. Spotline tells
each family what applies to them, and when it's unclear, a human navigator steps in."

Target: under 90 seconds of talking, four moments, in this order.

Everything below can be typed in plain English; the keyword chips still work. Claude only picks
which action runs and fills in what she said. The rules file still decides everything.

## 1. Renewal reminders: the mailbox moves with her (25s)
Say: "Tasha's shelter case manager gives her this number. She texts hi."
- `hi` -> `1` (English) -> `YES` -> `Tasha` -> `SNAP and Medicaid, my SNAP renewal is 11/15`
  -> `12/1` -> `he just turned 15`. Say: "No menus. She answered two questions in one text and
  it skipped ahead."
- Clock card: **Jump to date** 11/13 -> the 2-day SNAP warning lands on her phone. Say: "Thirty,
  fourteen, seven, and two days out. She finds out before the checkout counter, not after. The
  letter went to an apartment she left in March. Her phone number didn't."

## 2. Letter decoding: the letter she never got (20s)
- Send photo -> `snap renewal` -> plain-language reply, deadline, the number to call, and
  "not legal advice" plus a human's number on every message. Say: "English or Spanish. The AI reads
  the letter; it never decides eligibility and never invents a deadline. The date came off the page."

## 3. Work-rule check: tells her what applies, tracks hours only if it does (25s)
- Scroll up to the two messages after onboarding. SNAP: "With no child 13 or under at home, SNAP
  asks for 80 hours a month... unless an exemption fits you." Medicaid: "depends on your case type.
  Bryson will check." Say: "Two programs, two different answers, both from a sourced rules file. The
  Medicaid one is genuinely unclear in Illinois, so the system refused to guess and sent it to me."
- `I volunteered 4 hours at the food depository today` -> logged in one text, "Reply NO to fix."
  Site phone panel lights up; click **Reply YES**. Her phone: "confirmed your 4 hours. 4 of 80." `PROOF` -> open the PDF. Say: "No
  chasing signatures. This is what she hands her caseworker."

## 4. Navigator handoff: the system never guesses (15s)
- `do I still have to do the 80 hours if I'm pregnant` -> answered from the rules file, with the
  disclaimer. Then `can I get a free bus pass` -> "Good question, I've sent it to Bryson." Say:
  "It answers only from the sourced rules. Anything else goes to a person."
- Point at the navigator queue: Tasha's Medicaid work-rule check is already there from step 3.
  Type a reply in the box and click **Send & close**; it lands on her phone as "From Bryson:".
- Send photo -> `snap termination`. Reply explains it; a second handoff appears. Say: "Every denial,
  every termination, every blurry photo, every unclear rule lands on a human's desk. That's me
  during the pilot, and a shelter case manager after."
- Optional exempt case (10s): change the phone number to `+13125550124`, onboard as `Maria` with
  `2` (Spanish), program `1`, date `12/1`, youngest `2` (age 6-13). She is told the work rule does
  not apply to her and is never asked to log hours.

## Opportunities (if time, 15s)
- `I'm looking for work` -> "Noted" and, right away, the warehouse shifts posting a partner
  org put up. `YES` -> how to apply, and an "Interested in" handoff for Bryson. Say: "Layer two.
  Partners post, a navigator verifies, a rule matches by what she asked for and her kids' ages.
  One text a week, never more. No AI deciding who gets what."

## Spanish, same engine (if time)
- `SPANISH` then `DATES`. Everything is translated at the copy layer; rules and engine are the same.

## If something breaks
- Reset demo button wipes and reseeds.
- `DELETE` -> `YES` erases one family (good line for the privacy question).
- Logs: terminal running uvicorn.

## Lines for judge questions
- "What if the AI is wrong?" It reads letters; it never decides eligibility or invents a deadline.
  Deadlines come from the notice or the family. Low confidence or a denial always goes to a person.
- "Does every parent of a teen have to report hours?" No. Our rules engine never guesses. When a
  family's situation is unclear, it routes them to a human navigator.
- "What data do you keep?" First name, language, programs, dates, youngest child's age band, an
  encrypted phone number. No SSN, no address, no immigration status. DELETE wipes it.
- "Why will the state accept the hours PDF?" Honest answer: it's a record the family keeps, confirmed
  by the site by text. We're validating with IDHS whether it meets verification rules.
- Do not claim SNAP renewals are now every 6 months; that is unverified.
