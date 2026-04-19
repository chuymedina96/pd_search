# SearchCPD

A free, open-source civic accountability platform that gives Chicago residents transparent access to Chicago Police Department officer records — including roster data, community ratings, and aggregate review scores.

---

## Table of Contents

- [Tech Stack](#tech-stack)
- [Local Setup](#local-setup)
- [Management Commands](#management-commands)
- [Deploying to Heroku](#deploying-to-heroku)
- [Going Live Checklist](#going-live-checklist)
- [Contributing](#contributing)
- [Pull Request Process](#pull-request-process)

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.12, Django 3 |
| Database | SQLite (local) / PostgreSQL (production) |
| Static files | WhiteNoise |
| Payments | Stripe (one-time + subscriptions) |
| Frontend | Bootstrap 4, vanilla JS |
| Deployment | Heroku (Gunicorn) |

---

## Local Setup

### 1. Clone and enter the repo

```bash
git clone https://github.com/chuymedina96/pd_search
cd pd_search
```

### 2. Create and activate a virtual environment

```bash
python3 -m venv pd_env
source pd_env/bin/activate      # Windows: pd_env\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
cp .env.example .env
```

Open `.env` and fill in:

| Variable | Description |
|---|---|
| `DJANGO_SECRET_KEY` | Any long random string — generate one at [djecrety.ir](https://djecrety.ir) |
| `DEBUG` | `True` locally, `False` in production |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` locally |
| `STRIPE_SECRET_KEY` | From your Stripe dashboard (`sk_live_...` or `sk_test_...`) |
| `STRIPE_PUBLIC_KEY` | From your Stripe dashboard (`pk_live_...` or `pk_test_...`) |
| `DATABASE_URL` | Leave unset locally to use SQLite |

### 5. Run migrations

```bash
python manage.py migrate
```

### 6. Start the dev server

```bash
python manage.py runserver
```

Visit `http://127.0.0.1:8000`.

---

## Management Commands

### Seed reviews (development / staging only)

Creates rating-consistent sample reviews across a random subset of officers.
Review text matches the rating — low scores include accounts of concerning interactions,
high scores reflect professional conduct.

```bash
python manage.py seed_reviews              # 250 reviews (default)
python manage.py seed_reviews --count 500  # custom count
python manage.py seed_reviews --clear      # wipe existing reviews first, then seed
```

### Clear reviews (pre-production)

Deletes all reviews without touching officer records. Run this before going live
to remove any seed data.

```bash
python manage.py clear_reviews --confirm
```

The `--confirm` flag is required to prevent accidental runs.

---

## Deploying to Heroku

### First-time setup

```bash
# Install the Heroku CLI, then:
heroku login
heroku create your-app-name
heroku addons:create heroku-postgresql:mini
```

### Set environment variables

```bash
heroku config:set DJANGO_SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(50))')"
heroku config:set DEBUG=False
heroku config:set ALLOWED_HOSTS="your-app-name.herokuapp.com"
heroku config:set STRIPE_SECRET_KEY="sk_live_..."
heroku config:set STRIPE_PUBLIC_KEY="pk_live_..."
```

Heroku sets `DATABASE_URL` automatically when you add Postgres — no action needed.

### Deploy

```bash
git push heroku main
```

Heroku runs `collectstatic` automatically during the build via the Django buildpack.
Static assets (CSS, JS, images) are served by WhiteNoise — no S3 or CDN required.

### Post-deploy

```bash
heroku run python manage.py migrate        # apply any new migrations
heroku run python manage.py clear_reviews --confirm   # if you seeded locally and want a clean slate
```

### Subsequent deploys

```bash
git push heroku main
heroku run python manage.py migrate        # only if migrations changed
```

---

## Going Live Checklist

Before pushing a production-bound commit:

- [ ] `DEBUG=False` is set in Heroku config
- [ ] `ALLOWED_HOSTS` includes your real domain
- [ ] Stripe keys are live keys (`sk_live_...`, `pk_live_...`), not test keys
- [ ] `python manage.py clear_reviews --confirm` has been run on the production database
- [ ] `python manage.py migrate` has been run after deploy
- [ ] You've tested the search, officer profile, and donate flows end-to-end

---

## Contributing

SearchCPD is a community project. Contributions of all kinds are welcome — code,
design, data pipeline improvements, documentation, and accessibility fixes.

### What to work on

Check the [Issues](https://github.com/chuymedina96/pd_search/issues) tab.
Issues labeled `good first issue` are a good starting point.

Particularly useful contributions:
- Frontend / UI improvements
- Test coverage
- Accessibility (a11y)
- Updated CPD roster data pipeline
- Adapting the platform for other cities

### Code guidelines

- No hardcoded secrets — everything sensitive goes in `.env`
- Keep views thin; logic belongs in helpers or the model layer
- Run `python manage.py check` before opening a PR
- Match the existing style in `views.py` and templates

---

## Pull Request Process

### Branch off `main`

```bash
git checkout main
git pull origin main
git checkout -b your-branch-name
```

Use short, descriptive branch names:

```
feature/search-autocomplete
fix/rated-page-pagination
chore/update-dependencies
docs/contributing-guide
```

### Keep commits focused

Each commit should represent one logical change. Write commit messages in the
imperative mood:

```
Add profanity filter to review submission
Fix avg rating displaying out of 5 instead of 10
Update seed command with rating-consistent review text
```

### Open a pull request

Push your branch and open a PR against `main`:

```bash
git push origin your-branch-name
```

In your PR description include:
- **What** changed
- **Why** — the motivation or issue it addresses
- **How to test** — steps to verify it works locally

### Review and merge

A maintainer will review your PR. Once approved it will be merged into `main`.

**Merges into `main` trigger a production deploy on Heroku** (once CI/CD is configured).
Keep this in mind — PRs should be production-ready before merge.

### After merge

Delete your branch:

```bash
git branch -d your-branch-name
git push origin --delete your-branch-name
```

---

## Renaming `master` to `main`

If your local repo still uses `master`:

```bash
git branch -m master main
git push origin main
git push origin --delete master
heroku git:remote -a your-app-name   # re-point Heroku remote if needed
```

Update the Heroku deploy target in your dashboard under **Deploy → Deployment method**
to track `main` instead of `master`.

---

## License

MIT. See `LICENSE` for details.
