"""What lifetime access means in THIS app (Lifetime.py is the same in every app; this file is the app's own).

    APP_NAME   shown on the offer and on the Stripe receipt
    FREE       what everyone gets (shown on the offer, so people see what they keep)
    PAID       what the one-time price unlocks (shown on the offer); keep each line short
    PRICE      the one-time price in US dollars
    CAPS       fair-use limits for lifetime buyers per month, e.g. {"scans": 20} (check with Lifetime.within_cap)
    FREE_CAPS  the same limits for free users, e.g. {"scans": 3}
Written by tools/lifetime_rollout.py from APP_MAKER/money/lifetime/plan.json; edit freely afterwards.
"""
APP_NAME = "AI Expert"
FREE = [
    "All 9 programs, every exam and certificate",
    "All 11 labs, code reviews, the Daily 5 and the Library",
    "Two interview rooms, as often as you like",
    "One saved system, one project with a public page, three test sets",
    "A team of up to 3 people",
]
PAID = [
    "147 recordings: the course read aloud, 7 hours",
    "Six more interview rooms, with curveballs and debriefs",
    "Up to 30 saved systems, compared side by side",
    "Up to 10 projects and 30 test sets of your own",
]
PRICE = 39
CAPS = {}
FREE_CAPS = {}
