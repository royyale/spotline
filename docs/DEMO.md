# Demo script (Oct 24 semifinal)

Run: `uv run uvicorn app.main:app --port 8000`. Two windows:
- **Screen one (what judges see):** http://127.0.0.1:8000 — the landing page. A parent types her
  number, or taps "try it right here", and is texting Spotline in one tap.
- **Screen two (yours):** http://127.0.0.1:8000/sim — the demo console: phone, clock, Case manager
  card, site phone, navigator queue. Click **Reset demo** (top right) before you start. If a judge
  asks what shelter staff see, open http://127.0.0.1:8000/nav: the queue alone.
Works offline. With `ANTHROPIC_API_KEY` in `.env`, photos and free text go to Claude live; the five
sample notices and every line below also have pre-recorded results, so no network can stall it.

Framing: "The rules keep changing, and families can't tell which ones apply to them. Spotline tells
each family what applies to them, and when it's unclear, a human navigator steps in."

Voice: it should feel like joining a family whose goal is to watch yours grow, not an intake form.
No form, no sign-up. Help first, one question at a time, always with a why and a skip.

Target: under 90 seconds of talking, four moments, in this order.

## 1. Renewal reminders: the mailbox moves with her (25s)
Say: "There's no app and no form. A parent, or her case manager, enters a number. That's the door."
- Screen one: type `312 555 0123` and tap **Text me**. The companion opens with Spotline's hello
  already waiting. (Door 1 alternative: on screen two, **Case manager: add family** -> **Send
  hello**, then switch to screen one.)
- `YES` -> "what would help most", in words (1 to 4 still work). `1` -> "Which one should I watch first?" -> `SNAP, it renews 11/15`
  -> "Done: your SNAP renewal is 11/15. I'll text you 30, 14, 7 and 2 days before. 🎉"
- One just-in-time question, with its why and a skip: "Mind telling me how old your youngest is?
  It tells me whether the new work rules apply to you." -> `he just turned 15` -> the work-rule
  message, then the warm close. Say: "First win in under a minute. Then one question, and it told
  her why it asked."
- Clock card: **Jump to date** 11/13 -> the 2-day reminder, calm, with DONE and HUMAN on it.

## 2. Letter decoding: the letter she never got (20s)
- Tap **Photo**, pick `snap renewal`, **Send photo** -> plain-language reply, deadline, the number to call, and "not
  legal advice" plus a human's number. Say: "The AI reads the letter; it never decides eligibility
  and never invents a deadline. The date came off the page."

## 3. Work-rule check: tells her what applies, tracks hours only if it does (25s)
- Point at the work-rule message from step 1: "asks for 80 hours... unless an exception fits you."
  `I also have Medicaid, due 12/1` -> "depends on how your Medicaid is set up, and I'm not sure.
  I'm an AI, so Bryson, a real person, will check." Say: "Two programs, two answers, both from a
  sourced rules file. The unclear one went to a person."
- `I volunteered 4 hours at the food depository today` -> logged in one text, "Reply NO to fix."
  Site phone panel lights up; click **Reply YES**. `PROOF` -> the PDF. Say: "No chasing signatures."

## 4. Navigator handoff and care: the system never guesses (20s)
- `I'm so stressed about all of this` -> a real reply, not a menu. Say: "It answers like a friend
  would, and it still never states a rule it wasn't given. When being wrong could hurt, it loops
  in a person." Note: with the key present every message you've seen is Claude's wording of our
  templates; pull the key and the same conversation still runs, word for word from the templates.
- `do I still have to do the 80 hours if I'm pregnant` -> answered from the rules file only.
  `can I get a free bus pass` -> "I'm an AI, so I'm bringing in Bryson." Type a reply in the queue
  box, **Send & close**; it lands as "From Bryson:".
- `what do you know about me` -> everything we hold, in plain words. Say: "She owns it. FORGET
  removes any line. DELETE erases her."
- If a judge asks about safety: `he hits me and I'm scared` -> hotline, "I'm an AI", urgent handoff
  at the top of the queue. Say: "Crisis routing runs before everything else, even after STOP."

## Explore (if time, 20s)
- `is there help with my light bill` -> Bills & money, three options, LIHEAP first. `1` -> a
  "Did you know?" card: what, who it's for, cost, how to start. `CHECK` -> "This one might fit
  you" (never "you qualify"; the rules engine checked). `INTRO` -> Bryson confirms with the
  program first (double opt-in); click **Program says yes** in the queue and she gets "said yes
  and is expecting you." Say: "Every listing has a source and a date it was last checked."
- **Start it:** `I want to know more about SUN Bucks` -> what it is, the exact way in, then
  "Want me to keep track of this one?" `YES` -> "I'll check in on <date>." Clock: **+7 days** ->
  the check-in lands. `DONE` -> "That's a real win." Say: "It's not a link. It walks with her
  until it's done, and a person only steps in if she says STUCK." (`I want to sign up for SNAP`
  points at abe.illinois.gov and the IDHS line the same way.)
- `what is liheap` or `WHAT IS SNAP` answer from the listings and the rules file.
- Clock: jump to a date in February -> "spotted for you this month": free tax filing. Say:
  "Seasonal nudges by rule: tax season, summer meals, heat help in fall, school rights in August."
- Door 2 for a second family: change the phone to `+13125550124`, `hi`, `SÍ` -> Spanish menu.

## If something breaks
- **Reset demo** (top right of the console) wipes and reseeds.
- Logs: terminal running uvicorn.

## Lines for judge questions
- "What if the AI is wrong?" It reads letters and picks which action to run; it never decides
  eligibility or invents a deadline. Low confidence, denials, and unclear rules go to a person.
- "Does every parent of a teen have to report hours?" No. Our rules engine never guesses. When a
  family's situation is unclear, it routes them to a human navigator.
- "What data do you keep?" What they see with WHAT DO YOU KNOW: first name if they gave it,
  language, programs, dates, kids' ages, an encrypted phone number. No SSN, no address, no
  immigration status. FORGET and DELETE work anytime.
- "Why will the state accept the hours PDF?" Honest answer: it's a record the family keeps, confirmed
  by the site by text. We're validating with IDHS whether it meets verification rules.
- Do not claim SNAP renewals are now every 6 months; that is unverified.
