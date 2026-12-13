# Skillgy Learn

Django site for Skillgy's live upskilling courses (AI, digital marketing, data, automation) for working professionals in India. Live classes run on Google Meet.

**Status: local development only. Nothing is deployed.**

## Run locally

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_courses        # sample categories, 7 courses, sessions (safe to re-run)
python manage.py createsuperuser     # your admin login (email + password)
python manage.py runserver
```

- Site: http://127.0.0.1:8000
- Admin: http://127.0.0.1:8000/admin
- Tests: `python manage.py test`

## How it works

| Who | What |
|---|---|
| Visitor | Browses the landing page, catalogue (filter by category) and course pages. |
| Student | Signs up with email + Indian mobile, clicks **Request my seat** → enrolment is **Pending**. |
| Admin | In **Admin → Enrolments**, select rows → action **Confirm selected enrolments** (after the phone call/payment). |
| Admin | In **Admin → Courses → (course) → Sessions**, pastes a `https://meet.google.com/...` link on each session. |
| Confirmed student | Sees **Join** buttons on the course page and dashboard. |

Meet links are never rendered for anyone else. The Join button points to `/sessions/<id>/join/`, which checks for a confirmed enrolment (or staff) on every click and returns 404 otherwise. Once a student has the Meet link they can share it, so also use Meet's own host controls (admit only invited guests).

No online payments. Prices are whole rupees (GST inclusive) and shown with Indian digit grouping (₹1,24,999).

## Structure

```
skillgy/     settings, urls
accounts/    custom User (email login, phone, job title, company), sign-up/login
courses/     Category, Course, Session, Enrolment; catalogue, detail, enrol, join, dashboard; admin; seed command
core/        landing page
templates/   all HTML
static/      css/main.css, js/main.js (Lenis + GSAP), js/hero3d.js (Three.js), self-hosted Poppins, vendored libs
```

Front-end libraries are vendored in `static/vendor` (three 0.187, gsap 3.15, lenis 1.3), so there are no CDN calls. Reduced-motion users get no smooth scroll, no scroll animation and a static 3D frame; browsers without WebGL simply don't show the orb.

## Placeholders to replace before launch

- `static/img/logo.svg` and `static/img/favicon.svg` are **placeholder** marks. Drop the official Skillgy logo in with the same filenames.
- All sample courses list "Sample Instructor" and placeholder bios, prices and schedules. Edit or delete them in admin.

## Before going live (not done yet, on purpose)

- Set the variables in `.env.example`; `DEBUG=false` turns on HTTPS-only cookies, HSTS and SSL redirect.
- Swap SQLite for Postgres, serve static files (e.g. WhiteNoise or a CDN), run `collectstatic`.
- Add password reset (needs an email provider) and email notifications on confirmation.
- Rate-limit login/sign-up.
- Privacy policy and terms (you're collecting phone numbers: DPDP Act 2023 applies).
