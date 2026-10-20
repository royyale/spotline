# Going live: Spotline in Messages, no app, no website

The product is SMS. This is the checklist from "works on my laptop" to "a parent in a shelter
texts HI and it answers." Order matters; step 2 is the long pole, start it first.

## 1. Twilio account and a toll-free number (10 minutes, ~$2/month)
1. twilio.com → sign up. Upgrade with $20 of credit so messages don't carry the trial prefix.
2. Phone Numbers → Buy a number → Toll-free (8XX). Toll-free avoids 10DLC brand/campaign paperwork.
3. Put in `.env`: `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_FROM_NUMBER=+18XX...`,
   `SMS_ADAPTER=twilio`.

## 2. Toll-free verification (free; 1 day to 2 weeks; nothing sends to US phones until it clears)
Messaging → Regulatory compliance → Toll-free verification. Paste from `deploy/twilio-verification.md`.
You will need a public page that shows how people opt in: that is the landing page (`/`), deployed
in step 3. Submit as soon as step 3 is up.

## 3. Host it (20 minutes, ~$0-7/month)
- Postgres: supabase.com → new project → copy the connection string (use the "psycopg" form:
  `postgresql+psycopg://...`).
- `brew install flyctl && fly auth login`
- `fly launch --copy-config --no-deploy` (accept the app name or change it in fly.toml)
- `fly volumes create spotline_data --region ord --size 1`
- `fly secrets set DATABASE_URL=... PHONE_ENCRYPTION_KEY=... PHONE_HASH_PEPPER=... ANTHROPIC_API_KEY=... TWILIO_ACCOUNT_SID=... TWILIO_AUTH_TOKEN=... TWILIO_FROM_NUMBER=... NAVIGATOR_PHONE=...`
- `fly deploy`. Migrations run on startup.
- In Twilio, set the number's "A message comes in" webhook to `https://<app>.fly.dev/sms/inbound`.

### 3a. What is live for the Oct 24 demo (deployed Oct 19)
- App `spotline`, region ord, volume `spotline_data`: https://spotline.fly.dev
- Demo config in `fly.toml`: `SMS_ADAPTER=fake`, `SIMULATOR_ENABLED=true` (the web router that serves
  `/` and `/try` is mounted with it), `DATABASE_URL=sqlite:////data/spotline.db` (SQLite on the
  volume; Supabase waits for the pilot).
- Secrets set: `PHONE_ENCRYPTION_KEY`, `PHONE_HASH_PEPPER` (generated, not the local placeholder),
  `ANTHROPIC_API_KEY`, `NAVIGATOR_NAME`, `NAVIGATOR_PHONE`, `STAFF_PASSWORD`. Local copy in the
  untracked `.env.prod`. No Twilio secrets yet.
- `STAFF_PASSWORD` protects `/sim`, reset, clock, queue, refer, stats and `/nav` (HTTP Basic, any
  username). The chat endpoints stay open for `/try`.
- Redeploy: `fly deploy -a spotline --remote-only --ha=false`. Migrations run on startup; a fresh
  database must reach head (`tests/test_migrations.py` guards this).
- Poster QR for the site: `uv run python scripts/make_qr.py --url https://spotline.fly.dev`
  -> `deploy/qr-site.png`.
- Look at the database: `fly ssh console -a spotline -C "python -c \"import sqlite3; ...\""`.

## 4. Test from your own phone (while verification is pending, use ngrok + a verified number)
- `uv run uvicorn app.main:app --port 8000` and `ngrok http 8000`
- Webhook → `https://<ngrok-host>/sms/inbound`
- `uv run python scripts/check_twilio.py +1YOURCELL`
- Text HI to your number.

## 5. Poster and flyers
`uv run python scripts/make_qr.py +18XX...` → `deploy/qr-text-hi-en.png` and the Spanish one.
Scanning opens Messages with "hi" typed. Print the number in big type next to it.

## 6. The day verification clears
- Change the landing button copy back to "Text me" (decision Oct 17).
- Text every row in `signups` its hello (one-off script; not written yet).
