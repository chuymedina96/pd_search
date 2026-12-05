# SearchCPD

A civic transparency tool for Chicago. SearchCPD makes the Chicago Police Department's public roster searchable
by name or badge number, and gives residents a structured place to share feedback about their interactions with
officers. It's available in English and Spanish.

**Live:** https://searchcpd.onrender.com (free Render instance; the first load can take ~30 s to wake up)

![SearchCPD home page](docs/screenshot.png)

## Why it exists

Officer roster information is public record, but it's published as spreadsheets released through Freedom of
Information Act (FOIA) requests, which most people never see. SearchCPD puts that same public data behind a
simple search box, so a resident can look up an officer the way they'd look up a business. Its goal is
transparency and constructive community feedback; it isn't a replacement for official complaint channels such as
the Civilian Office of Police Accountability (COPA).

## Features

- **Search** by badge number (exact match goes straight to the officer's page) or by name (first, last, or both in
  either order).
- **Officer pages** show the roster record (name, badge, unit, rank) and any community reviews.
- **Community reviews** with a rating, a short write-up, and an optional photo or video. Submissions are anonymous
  and run through a profanity filter.
- **Community-rated list** sorted by number of reviews, with average ratings computed in the database.
- **English / Spanish** throughout, using Django's built-in translation framework.
- **Donations** through Stripe (one-time or monthly) to cover hosting.

## How it's built

| Layer | Technology |
|---|---|
| Backend | Python 3.12, Django 4.2 |
| Database | SQLite locally, PostgreSQL in production (configured by `DATABASE_URL`) |
| Frontend | Django templates, Bootstrap, vanilla JavaScript |
| Translations | Django i18n (`locale/es`) |
| Payments | Stripe |
| Static files | WhiteNoise |
| Hosting | Render (Gunicorn) |

```
apps/search/
  models.py                 Officer, Review, Comment
  views.py                  search, officer pages, reviews, rated list, donations
  templates/search/         page templates
  management/commands/      seed_reviews (development only), clear_reviews
  cpd.csv                   the public CPD roster (FOIA) used to load officers
pd_searchv3/settings.py     environment-based settings (secrets come from .env)
locale/es/                  Spanish translations
```

A few details worth noting:

- **Search order.** A badge number is tried first as an exact lookup; if it doesn't match exactly one officer, the
  query falls back to a case-insensitive name search across first and last names.
- **Ratings are computed by the database** with `annotate(Avg, Count)`, so the rated list is one query rather than
  one per officer.
- **Reviews can't orphan records.** Reviews and comments use `on_delete=PROTECT`, so an officer with feedback can't
  be deleted by accident.
- **Secrets stay out of the code.** Django's secret key, debug mode, allowed hosts, Stripe keys and the database
  URL all come from environment variables.

## Run it locally

```bash
git clone https://github.com/chuymedina96/pd_search
cd pd_search
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env              # set DJANGO_SECRET_KEY and DEBUG=True; leave DATABASE_URL unset for SQLite
python manage.py migrate
python manage.py runserver        # http://127.0.0.1:8000
```

`python manage.py seed_reviews` creates sample reviews for local development. Sample data must never be loaded
into production; `python manage.py clear_reviews --confirm` removes it.

## Deployment

Render runs `gunicorn pd_searchv3.wsgi` (see `Procfile`) with these environment variables: `DJANGO_SECRET_KEY`,
`DEBUG=False`, `ALLOWED_HOSTS`, `DATABASE_URL`, `STRIPE_SECRET_KEY`, `STRIPE_PUBLIC_KEY`. After a deploy that adds
migrations, run `python manage.py migrate`.

## Data and responsible use

- Officer data comes only from the City's public roster released through FOIA. No private or personal
  information beyond that public record is collected or shown.
- Reviews are opinions from members of the public. They aren't verified and shouldn't be read as findings of
  fact.
- Content that is abusive, threatening, or shares private information isn't allowed and can be removed.

## Contributing

Issues and pull requests are welcome, especially for accessibility, test coverage, and keeping the roster data up
to date. Please branch off the default branch, keep changes focused, and describe how to test them in the pull
request.
