"""Hand-researched Chicago listings for Explore. Every entry has a source_url and last_verified.

Researched Oct 16, 2026 from the sources linked. Each is flagged for the founder to confirm
before it goes on stage (verify_note). Wording follows VOICE.md: plain, no banned words,
"might fit" never "you qualify". Cost and how-to-start are what the family needs to act.
"""

from datetime import date, datetime

from app.models import Need, Opportunity, OpportunityKind

VERIFIED = date(2026, 10, 16)
NOTE = "Founder to confirm phone, URL, and dates before Oct 24."

# Each: title, what, who_for, cost, how, need, kind, age_bands, season_months, fit, source_url, deadline
LISTINGS: list[dict] = [
    dict(
        title="Your kids' school rights when you're between homes",
        description=(
            "Your kids can stay in their school, enroll right away without papers, and get free "
            "rides, uniforms, and fee waivers. The law is called McKinney-Vento; at CPS the "
            "program is STLS."
        ),
        who_for="Families with school-age kids staying in a shelter, a motel, or with relatives",
        cost="Free",
        how_to_apply="Ask your school's front office for the STLS liaison. Every CPS school has one.",
        need=Need.kids_school,
        kind=OpportunityKind.other,
        age_bands=["under_6", "6_13", "14_17"],
        season_months=[1, 8, 9],
        fit={"age_bands": ["under_6", "6_13", "14_17"]},
        source_url="https://www.cps.edu/services-and-supports/crisis-support/students-in-temporary-living-situations/",
    ),
    dict(
        title="Free tax filing, and the money you may be owed (Ladder Up)",
        description=(
            "Free help filing your taxes. Families with kids often get thousands back through "
            "the Earned Income Credit and the Child Tax Credit."
        ),
        who_for="Households earning up to about $60,000 a year",
        cost="Free",
        how_to_apply="Call 312-588-6900 to book, or walk in at 350 N Orleans St, Mon-Fri 9 to 5.",
        need=Need.bills_money,
        kind=OpportunityKind.other,
        age_bands=[],
        season_months=[1, 2, 3, 4],
        fit={},
        source_url="https://www.goladderup.org/",
    ),
    dict(
        title="Free summer meals for kids, no sign-up (CPS Summer Meals)",
        description=(
            "Free breakfast and lunch for anyone 18 and under at hundreds of schools and parks, "
            "weekdays in summer. No ID, no sign-up."
        ),
        who_for="Any kid 1 to 18",
        cost="Free",
        how_to_apply="Text FOOD (or COMIDA) to 304-304 to find the closest site.",
        need=Need.food,
        kind=OpportunityKind.kids_program,
        age_bands=["under_6", "6_13", "14_17"],
        season_months=[5, 6, 7, 8],
        fit={"age_bands": ["under_6", "6_13", "14_17"]},
        source_url="https://www.cps.edu/services-and-supports/school-meals-and-nutrition/summer-meals/",
    ),
    dict(
        title="Summer grocery money for kids (SUN Bucks / Summer EBT)",
        description=(
            "About $120 per child loaded on a card for summer groceries. Usually automatic if "
            "your kids are on SNAP, Medicaid, or TANF."
        ),
        who_for="Families with school-age kids on SNAP, Medicaid, or TANF",
        cost="Free",
        how_to_apply="Usually automatic. If nothing arrives by July, call 1-800-843-6154.",
        need=Need.food,
        kind=OpportunityKind.other,
        age_bands=["under_6", "6_13", "14_17"],
        season_months=[5, 6, 7],
        fit={
            "programs_any": ["SNAP", "Medicaid", "TANF"],
            "age_bands": ["under_6", "6_13", "14_17"],
        },
        source_url="https://wegotyouillinois.org/summer-meals/",
    ),
    dict(
        title="Help with heat and electric bills (LIHEAP)",
        description=(
            "A payment toward your gas or electric bill, and fast help if you're facing a "
            "shutoff. Families with a child 5 or under can apply starting October 1."
        ),
        who_for="Households under the income limit (about $6,400 a month for a family of four)",
        cost="Free",
        how_to_apply="Find your CEDA location at cedaorg.net or call 800-571-2332.",
        need=Need.bills_money,
        kind=OpportunityKind.other,
        age_bands=[],
        season_months=[10, 11, 12, 1, 2, 3],
        fit={},
        source_url="https://www.cedaorg.net/find-services/gas-and-electric/",
        deadline=date(2027, 8, 15),
    ),
    dict(
        title="Free phone plan if you have SNAP or Medicaid (Lifeline)",
        description=(
            "A free phone plan with talk, text, and some data, through providers like Assurance "
            "or SafetyNet Wireless. Some include a free phone."
        ),
        who_for="Anyone on SNAP, Medicaid, or SSI",
        cost="Free",
        how_to_apply="Apply at lifelinesupport.org or with a provider; have your SNAP or Medicaid card.",
        need=Need.phone_internet,
        kind=OpportunityKind.other,
        age_bands=[],
        season_months=[],
        fit={"programs_any": ["SNAP", "Medicaid"]},
        source_url="https://www.lifelinesupport.org/",
    ),
    dict(
        title="Free lawyer by phone (CARPLS)",
        description=(
            "A lawyer answers your questions for free: a benefit that was denied, a landlord "
            "problem, family matters."
        ),
        who_for="Cook County residents with lower income",
        cost="Free",
        how_to_apply="Call 312-738-9200, Mon-Fri 9 to 4:30 (Wednesdays until 7:30).",
        need=Need.legal,
        kind=OpportunityKind.other,
        age_bands=[],
        season_months=[],
        fit={},
        source_url="https://www.carpls.org/",
    ),
    dict(
        title="Facing eviction? Free legal help (Eviction Help Illinois)",
        description="Free legal help and mediation for renters facing eviction, anywhere in Illinois.",
        who_for="Renters who got an eviction notice or a court date",
        cost="Free",
        how_to_apply="Call 855-631-0811.",
        need=Need.housing,
        kind=OpportunityKind.housing,
        age_bands=[],
        season_months=[],
        fit={},
        source_url="https://evictionhelpillinois.org/",
    ),
    dict(
        title="Paid summer jobs for teens (Chicago Youth Works)",
        description=(
            "Paid summer jobs for ages 14 to 24, about 20 to 25 hours a week. More than 30,000 "
            "young people worked last summer."
        ),
        who_for="Chicago residents 14 to 24",
        cost="Free, and it pays",
        how_to_apply="Apply at chicagoyouthworks.org. Sign-up usually closes in late May.",
        need=Need.kids_school,
        kind=OpportunityKind.job,
        age_bands=["14_17", "18_plus"],
        season_months=[2, 3, 4, 5],
        fit={"age_bands": ["14_17", "18_plus"]},
        source_url="https://chicagoyouthworks.org/",
        deadline=date(2027, 5, 29),
    ),
    dict(
        title="After-school at your park (Park Kids, Chicago Park District)",
        description=(
            "After school at 100+ parks, 3 to 6pm: sports, arts, games, and homework time. "
            "Financial help can cover half the fee."
        ),
        who_for="Kids 6 to 12",
        cost="A fee; financial help covers half",
        how_to_apply="Find your park at chicagoparkdistrict.com and ask about financial assistance.",
        need=Need.kids_school,
        kind=OpportunityKind.kids_program,
        age_bands=["6_13"],
        season_months=[8, 9],
        fit={"age_bands": ["6_13"]},
        source_url="https://www.chicagoparkdistrict.com/parkkids-afterschool-program",
    ),
    dict(
        title="Free homework help at any library (Teacher in the Library)",
        description=(
            "Drop in after school at any Chicago Public Library branch and a certified teacher "
            "helps with homework. Also online Mon-Thu 5 to 7pm."
        ),
        who_for="Any school-age kid",
        cost="Free",
        how_to_apply="Walk into any Chicago Public Library branch after school.",
        need=Need.kids_school,
        kind=OpportunityKind.kids_program,
        age_bands=["6_13", "14_17"],
        season_months=[],
        fit={"age_bands": ["6_13", "14_17"]},
        source_url="https://www.chipublib.org/news/free-homework-help/",
    ),
    dict(
        title="Free preschool for 3- and 4-year-olds (Chicago Early Learning)",
        description="Free full-day and half-day preschool at CPS schools and community centers.",
        who_for="Kids who are 3 or 4",
        cost="Free",
        how_to_apply="Apply at chicagoearlylearning.org. The main window opens in April.",
        need=Need.kids_school,
        kind=OpportunityKind.kids_program,
        age_bands=["under_6"],
        season_months=[3, 4, 5],
        fit={"age_bands": ["under_6"]},
        source_url="https://www.chicago.gov/city/en/sites/chicagoearlylearning/home.html",
    ),
    dict(
        title="Free groceries near you (Greater Chicago Food Depository)",
        description="800+ pantries and meal sites across Chicago. Free, and you don't need ID.",
        who_for="Anyone who needs food this week",
        cost="Free",
        how_to_apply="Text FOOD to 304-304, or search chicagosfoodbank.org/find-food.",
        need=Need.food,
        kind=OpportunityKind.other,
        age_bands=[],
        season_months=[],
        fit={},
        source_url="https://www.chicagosfoodbank.org/find-food/",
    ),
    dict(
        title="Free Chicago ID that's also a transit and library card (CityKey)",
        description=(
            "A free government ID for any Chicago resident. It works as a Ventra card and a "
            "library card too."
        ),
        who_for="Any Chicago resident",
        cost="Free",
        how_to_apply="Find a CityKey event or office at chicityclerk.com/citykey.",
        need=Need.legal,
        kind=OpportunityKind.other,
        age_bands=[],
        season_months=[],
        fit={},
        source_url="https://www.chicityclerk.com/citykey",
    ),
]


def seed_listings(db, org_id: str | None, now: datetime) -> list[Opportunity]:
    out = []
    for spec in LISTINGS:
        o = Opportunity(
            org_id=org_id,
            languages=[],
            verified_at=now,
            last_verified=VERIFIED,
            verify_note=NOTE,
            active=True,
            created_at=now,
            **spec,
        )
        db.add(o)
        out.append(o)
    db.flush()
    return out
