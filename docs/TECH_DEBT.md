# Tech debt log

Shortcuts taken to hit the Oct 24 demo. Each entry: what, why, and when to fix.

| Date | Shortcut | Why | Fix by |
|---|---|---|---|
| Oct 16 | SQLite instead of Postgres for the demo | Offline reliability at the poster session; no Supabase project yet | Phase 2, before any real family data |
| Oct 16 | Dev-only phone encryption key derived from the hash pepper when `PHONE_ENCRYPTION_KEY` is unset | Zero-setup local dev; prod raises instead | Phase 2: set a real Fernet key in deploy secrets |
