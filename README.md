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

## Placeholders to replace

- Logo files in `static/img/` come from the official Skillgy logo: `skillgy-logo.png` (original colours), `skillgy-logo-dark.png` and `skillgy-wordmark-dark.png` (white text for the dark site), `favicon.png` and `apple-touch-icon.png` (the S mark).
- Sample courses list "Sample Instructor" with placeholder bios, prices and schedules. Edit, unpublish or delete them in admin.
- `templates/core/privacy.html` and `terms.html` are plain-English drafts. Have a lawyer review them.

## Deploying to Render

Everything is in `render.yaml` (a Render "Blueprint"): one web service and one Postgres database, both in Singapore.
Paid plans on purpose: Render's free Postgres is deleted 30 days after creation and free web services can't send email.

1. Create an account at render.com and connect GitHub (allow access to this repo).
2. Dashboard → **New → Blueprint** → pick this repo and branch → Render reads `render.yaml`.
3. Fill in the prompted values:
   - `ADMIN_EMAIL`, `ADMIN_PASSWORD` (10+ chars): your admin login, created on first deploy.
   - `CONTACT_EMAIL`: public address shown on the privacy policy and terms.
   - `EMAIL_HOST`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL`: SMTP for password-reset emails. Leave blank to skip for now (reset emails then only appear in Render's logs).
4. Click **Apply**. The first deploy migrates the database, creates the admin and loads the sample courses (only into an empty database).
5. Open the `https://skillgy-learn.onrender.com` (or similar) URL Render shows. Admin is at `/admin`.

Every push to the branch redeploys automatically. `predeploy.sh` runs migrations first; it never overwrites course edits or the admin password.

**Custom domain:** Render service → Settings → Custom Domains → add e.g. `learn.skillgy.com`, create the DNS record Render shows, then add the domain to `DJANGO_ALLOWED_HOSTS` and `https://learn.skillgy.com` to `DJANGO_CSRF_TRUSTED_ORIGINS` in the service's Environment.

## Deploying to a Hostinger VPS (Ubuntu 24.04)

Files are in `deploy/vps/`: nginx in front, gunicorn as a systemd service, PostgreSQL on the same server, HTTPS from Let's Encrypt.

1. In hPanel, make sure the VPS runs plain **Ubuntu 24.04**. Point the domain's **A record** at the VPS IP.
2. SSH in as root and run:
   ```bash
   # the repo is private, so copy install.sh over first (e.g. scp) or paste it into nano
   bash install.sh learn.example.com git@github.com:AdnanUmmer/Project_SkillgyLearn.git
   ```
   The first run prints a deploy key: add it in GitHub → repo → Settings → Deploy keys (read-only), then run the same command again.
3. `certbot --nginx -d learn.example.com --redirect -m you@example.com --agree-tos -n`
4. `skillgy-manage createsuperuser`, then open `https://learn.example.com/admin/`.
5. Settings live in `/etc/skillgy/skillgy.env` (secret key and database password are generated). Add SMTP details there for password-reset emails, then `systemctl restart skillgy`.

Release new code: `bash /srv/skillgy/app/deploy/vps/deploy.sh`. Logs: `journalctl -u skillgy -f`.
Back up the database regularly: `sudo -u postgres pg_dump skillgy > backup.sql`.

## Still to do

- Email notification to students when their enrolment is confirmed.
- Online payments, when you want them.
