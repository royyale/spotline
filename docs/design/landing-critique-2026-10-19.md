# Landing page critique, Oct 19 2026

Round 3 of the look-and-fix loop for the landing redesign ("the letter and the text"). Judged on the
inspector's screenshots at 1440, 768 and 390, English and Spanish, not on the code. Method and
rubric: taste-skill `references/critique.md` (Awwwards weighting: design 40, usability 30,
creativity 20, content 10).

## The idea
On this page, the renewal letter a family never got becomes the page, and it arrives as a text.
Direction dealt: "the page is the object" (seed 1095413481, sector nonprofit, tone warm,
`--keep palette,type`). The hero blueprint ("tabbed folder stack") was redrawn to the letter and
phone because the brief's one real asset is the product's own thread, and the founder chose a
product-demo-led page. Every other section keeps the dealt blueprint: itinerary slip, square plate
split, guest-list card, reply card, back of the postcard.

Live thing: the five-letter picker. Pointing at a name previews that letter; choosing it shows,
word for word, what the engine texts back, from the pre-recorded fixtures. Works with no script
(radios + `:has()`), no network, no key.

## Fourteen passes
1. One second: a dark field with one line of serif and a white letter. Five seconds: what it is
   (benefits assume a mailbox; Spotline turns a phone number into one), who for (Chicago families),
   what to do (enter a number, Start). Pass.
2. Squint: three masses on the first screen: the headline, the letter+phone object, the form. Pass.
3. Cover the logo: the letter from IDHS with a real deadline and the reply naming Bryson could not be
   another company's page. The idea reaches the slip, the never-asks card, the reply card and the
   postcard. Pass.
4. Edges: text hangs from two lines, the left margin and column 7. Pass.
5. Space and frame: equal margins (the 16px difference the meter reports is the headless scrollbar).
   One deliberate rest: the clay field left of the reply card, which the blueprint places on purpose.
   Pass, with that one defended.
6. Type: five steps on desktop (16/18/22/36/63/101 plus the 26px wordmark); 4.3:1 body-to-section
   headline, 5.6:1 to the hero line. No orphans at any width in either language. Pass.
7. Colour: ink holds the first and fifth screens, cream the middle, clay the sixth; the accent sits
   on the one Start button and the active picker underline. Pass.
8. Images: six real pictures (five sample letters as rasters, the 1909 Plan of Chicago, the Rookery
   elevation, the mailbox door, the 1941 street as the stamp) plus five interface fragments. One
   moving picture: the map drifts. No footage: there is no honest clip of this subject that is not a
   family, and the dignity rule forbids that. Defended.
9. Sameness: split / split / statement+slip / split / card / card / postcard. The two cards differ in
   ground, tilt and job. Pass.
10. Phone: the letter becomes the thumbnail in the bubble, exactly as the product does it; the
    figures become number-beside-sentence rows; cards keep a one-degree tilt. Own composition. Pass.
11. Fullness: no screen is mostly empty ground. Pass.
12. Substance: what it is, who pays, what it never asks, the first week in full, two sourced numbers.
    The sections the brief asked for all carry their content. Pass.
13. Collisions: none at any width. The stamp no longer overlaps the sign-off on phones. Pass.
14. Competitor test: put Benefits Data Trust on the page and the letter-arrives-as-a-text idea fails
    for them; they do not read letters for families. Live thing named first by a stranger: the
    picker. Pass.

## Score
| | Score | Note |
|---|---|---|
| Design | 8 | Holds as posters; the who-section's right column is the soft spot (list of tabs over a short panel). |
| Usability | 8 | Orientation in three seconds; one small friction: the picker's fifth name wraps alone at 1440. |
| Creativity | 8 | A concept from the subject (the letter), carried through as stationery; one memorable move. |
| Content | 8 | Every line is Spotline's; the numbers carry their sources; sample letters are labelled as not real. |
| **Overall** | **8.0** | 0.4·8 + 0.3·8 + 0.2·8 + 0.1·8 |

## What still falls short
- The who section's right column reads as the one "template" moment (title, tabs, paragraph, two
  cells). A real fragment of the case-manager "Send hello" card from `/sim` would make it product.
- No footage. Defended above; revisit if a partner org supplies B-roll of a shelter's front desk
  with consent.
- The 16% figure is the conservative, official one (IDHS via Sun-Times, June 2026). The pitch
  script says 23% (Illinois Policy Institute, July 2026, year over year). Founder to pick one and
  make the video and the page agree.

## Meter
`inspect.mjs`: 0 FAIL at 1440, 768 and 390, English and Spanish, with `palette-claude` allowed
(clay on cream is the Oct 17 brand decision). Remaining WARNs: no-footage, off-centre (scrollbar),
empty-middle (the reply-card blueprint). `lint.mjs`: 0 FAIL, 0 WARN.
