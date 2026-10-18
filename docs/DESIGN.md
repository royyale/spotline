# Spotline design system

The visual design has to feel the way `docs/VOICE.md` sounds: warm, plain, calm, and steady. Every
screen uses the tokens below, which live in `app/web/static/spotline.css`. Link that file first on
any new page, then the surface's own sheet (`public.css` for families, `sim.css` for staff).

Before/after screenshots of the Oct 17 pass are in `docs/design/before` and `docs/design/after`.
Re-take them with `scripts/screenshots.py` (see its docstring) whenever a surface changes.

## Who sees what
| Surface | Audience | Sheet |
|---|---|---|
| `/` landing and `/try` companion chat | Parents, often on a cheap Android, often in a hard week | `public.css` |
| `/sim` demo console | Judges on Oct 24; the founder driving the demo | `sim.css` |
| `/nav` navigator page | Shelter staff. One column: handoffs and families | `sim.css` |

## Principles (trauma-informed, evidence-based)
- **Calm and predictable.** Same layout on every screen. Nothing animates or moves on its own.
  `prefers-reduced-motion` turns off every transition. No autoplay, no flashing.
- **One clear action per screen.** One filled accent button visible at a time. Never more than
  three choices in view; extra controls fold behind "More" or "Photo".
- **Readable first.** Body text 18px with line-height 1.6 on family surfaces (16px on staff
  pages). Every tap target is at least 48px tall. All text pairs meet WCAG AA; body text on the
  page is AAA (13.8:1).
- **Steady about deadlines.** Heads-up amber for "7 days left". Red appears only for genuine
  crisis messages and urgent handoffs. Nothing else on any screen is red.
- **Control stays visible.** From the chat a family can always reach a person, see what Spotline
  knows, and stop texts, without typing a command.
- **Dignity.** No photos of families, no pity imagery, no "homeless" labels, no emoji used as
  icons. The type and color do the work.
- **Light.** No framework. Vendored htmx and three font files (83 KB). Works at 360px wide.

## Color tokens
| Token | Value | Use | Contrast |
|---|---|---|---|
| `--page` | `#FAF6EF` | every background, warm off-white | |
| `--surface` | `#FFFDF9` | panels, the conversation | |
| `--soft` | `#F1EAE0` | Spotline's bubbles, quiet fills | |
| `--line` | `#E4DCCF` | hairlines and borders | |
| `--ink` | `#2B2722` | text, warm charcoal, never pure black | 13.8:1 on page |
| `--muted` | `#665E54` | secondary text, timestamps | 5.9:1 on page |
| `--accent` | `#A9502C` | clay: the one filled button per screen | 5.4:1 white on it |
| `--accent-deep` | `#8E4222` | hover, text links | 6.6:1 on page |
| `--headsup` / `--headsup-bg` | `#8A5A12` / `#FBF0DA` | deadlines, claimed handoffs, form errors | 5.2:1 |
| `--crisis` / `--crisis-bg` | `#9B2C2C` / `#FBEAE7` | crisis and urgent handoffs only | 6.5:1 |

Family's own messages sit in `--ink` bubbles with white text (14.8:1); Spotline's in `--soft`.
Why clay over sage: the founder chose the warmer, more Chicago-brick accent (Oct 17). Because it
sits near amber, heads-up copy leans on its background tint and plain words, not on color alone.

## Type
- **Body: Atkinson Hyperlegible Next** (Braille Institute, OFL). Designed for low vision: I, l
  and 1, and O and 0, can't be confused; open counters hold up on cheap screens. Weights 400 and
  700 from one variable file plus a 400 italic.
- **Display: Fraunces 600** (OFL), headlines and the wordmark only. A soft warm serif that reads
  like a kind note rather than a startup. Never below 20px.
- Files are vendored in `app/web/static/fonts/` (latin subset, `font-display: swap`) so the
  poster session works offline and no request goes to Google from a family's phone. System fonts
  are the fallback.
- Sizes: landing h1 `clamp(38px, 7vw, 64px)`; body 18px; consent and footer 15 to 16px; staff
  pages 16px body with 13px uppercase section labels.

## Shape and space
- Radius 12px on buttons and fields, 18px on bubbles, 24px on pill inputs. No drop shadows except
  the folded "More" menu.
- Buttons: `.btn` (filled accent), `.btn-quiet` (surface with a hairline), `.btn-link`
  (underlined text). All are at least 48px tall; staff pages may use 40px.
- Panels on staff pages: `.panel` with an h2, then `.sub-panel` sections with uppercase h3 labels.
- Handoffs: neutral by default, `--headsup` tint when claimed, `--crisis` tint when urgent.

## Copy rules that touch the UI
- Every label exists in English and Spanish in `app/i18n/copy.py` (`web_*` keys).
- Fifth-grade words. No banned words from VOICE.md (intake, screening, case, client, eligible,
  comply, homeless).
- One emoji at most, only for warmth, never as an icon.

## Adding a screen
1. Link `/static/spotline.css`, then the surface sheet.
2. Start from `.bar` or `.top`, one `h1`/`h2`, one `.btn`, everything else quiet.
3. Check at 360px wide and with reduced motion on.
4. Re-run `scripts/screenshots.py` and look at the result before committing.
