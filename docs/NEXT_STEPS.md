# Next steps (handoff from planning chat, Oct 16, 10:20 PM)

Work through these in order. Ask me before anything that isn't listed here.

---

## 1. API key check (do first)

The key is already set in `.env` as `ANTHROPIC_API_KEY=...` (`.env` is gitignored).
- **Never print, echo, log, or commit the key.**

**Steps:**
1. Confirm `.env` was never committed: `git log --all --full-history -- .env` should be empty. If it isn't, stop and tell me.
2. Verify the key loads without revealing it. Print only `key loaded: yes/no`.
3. `PHONE_ENCRYPTION_KEY` in `.env` is empty. If the app needs it, generate one with the command in the `.env` comment and set it (don't print it).
4. Make one tiny live test call to the Claude API. If it fails with an auth error, tell me plainly. I may need a standard API key from platform.claude.com/settings/keys.
5. If it works, run each of the five sample notices through the **live** decoder once. Show me a table with: notice, program, notice_type, deadline, confidence, and whether a handoff was created. Compare against the fixture results and flag any disagreement.
6. Confirm the fixture fallback still works when the key is missing or the API call fails.
7. Commit the code changes. Do not commit `.env`.

---

## 2. Pitch corrections (policy findings)

The core problem stays the same: renewal letters go to addresses families have left, and families lose benefits they still qualify for. Only the work-rule claim narrows:
- Illinois still exempts **chronic** homelessness from SNAP work rules (IDHS MR 26.03).
- Many Illinois parents of a child under 18 on their case are in a Medicaid group that is **not** subject to work reporting.

**New framing:** "The rules keep changing, and families can't tell which ones apply to them. Spotline tells each family what applies to them, and when it's unclear, a human navigator steps in."

**Tasks:**
1. Search the repo for any copy, docs, or demo text claiming that homeless families "lost" their exemption, or that all parents of teens "must" report hours. Rewrite it to match the framing above. Show me each change.
2. In the simulator demo script (`docs/DEMO.md`), order the features as follows:
   1. Renewal reminders (lead)
   2. Letter decoding
   3. Work-rule check: tells the family whether rules apply, and tracks hours only if they do
   4. Navigator handoff
3. Add one demo moment where an exempt or unclear case is routed to the navigator instead of being told to log hours. This shows judges that the system never guesses.
4. Mark the SNAP 6-month redetermination claim as **unverified** everywhere it appears. Keep it off the poster until it's confirmed from an official IDHS source or a caseworker.
5. `docs/pitch.md` is already corrected. Don't rewrite it; just check it for consistency.
6. Add to the decisions log in `docs/PLAN.md`: "Oct 16: Pitch framing changed to 'families can't tell which rules apply'; hours tracking is feature #3, not the headline."
   - **Before editing PLAN.md, re-read it from disk.** It's edited outside this session too. Never restore files in `docs/` from git.

**Judge answer to keep handy:** "Our rules engine never guesses. When a family's situation is unclear, it routes them to a human navigator."

---

## 3. Housekeeping
- Set my git email: `git config user.email "brysonroyale@brandeis.edu"` and `git config user.name "Bryson Royale"`. Then rewrite the existing commits' author to match, since the repo is local-only and nothing has been pushed (confirm that first).

---

## 4. Timeline check
- **Sat Oct 17:** I record the video. Help me capture a clean 5–10 sec screen recording of the simulator (onboarding, then a decoded letter) to drop into it.
- **Sun Oct 18:** video submitted.
- **Oct 19–23:** poster plus demo polish per CLAUDE.md. Feature freeze Thu night. Record a backup demo video Friday.

Start by telling me where we are against this list and the CLAUDE.md timeline.
