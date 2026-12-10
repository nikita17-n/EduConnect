# EduConnect

A premium, responsive website and student portal for a career-focused coaching
institute, built with **Django 4.2**, server-rendered templates, vanilla
JavaScript and a custom design system.

EduConnect presents courses and faculty, captures admission enquiries and
contact messages, and gives students a private dashboard — all backed by a
fully functional Django admin.

---

## Highlights

- **Marketing site** — animated homepage, programme categories, featured
  courses, faculty previews, testimonials and institute statistics.
- **Course catalogue** — searchable, filterable, sorted and paginated course
  list with rich course detail pages (syllabus modules, outcomes, fees, mode,
  intake dates and related courses).
- **Faculty directory** — profiles with specialisation, experience, bio and the
  courses each mentor teaches.
- **Admission enquiry** — validated form with honeypot spam protection, session
  cooldown, unique reference numbers, email notification and a confirmation
  page.
- **Contact** — validated contact form with spam protection, database storage,
  email notification and Django messages feedback.
- **Student accounts** — registration, email-or-username login, logout,
  dashboard, editable profile with avatar, password change and login
  persistence.
- **Django admin** — branded, customised admin with image previews, inlines,
  filters, search, status actions and CSV export for enquiries.
- **Responsive & accessible** — mobile navigation, keyboard-friendly controls,
  visible focus states, reduced-motion support, semantic markup and ARIA
  labels.
- **Offline-friendly assets** — Bootstrap, Lucide icons and Manrope/DM Sans
  fonts are served locally; no build step and no CDN dependency.

---

## Tech stack

| Layer | Choice |
| --- | --- |
| Framework | Django 4.2.7 (server-rendered, no SPA framework) |
| Database | PostgreSQL/Neon in production; SQLite fallback for local development |
| Front end | HTML5, custom CSS design system, vanilla JS, Bootstrap 5 utilities |
| Icons & type | Lucide icons, local Manrope + DM Sans webfonts |
| Static files | WhiteNoise with compressed manifest storage in production |
| Media | Django `ImageField` uploads served from `media/` in development |
| Config | `python-dotenv` + environment variables |

---

## Quick start

> Requires Python 3.10+ (developed on Python 3.12).

```bash
# 1. Enter the project
cd edu

# 2. Create and activate a virtual environment
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
# source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create your environment file
copy .env.example .env        # Windows
# cp .env.example .env        # macOS / Linux

# 5. Apply migrations
python manage.py migrate

# 6. Load realistic demo content (also copies demo images)
python manage.py seed_demo

# 7. Run the development server
python manage.py runserver
```

Open **http://127.0.0.1:8000/** for the website and
**http://127.0.0.1:8000/admin/** for the admin panel.

### Demo accounts

| Role | Email (username) | Password |
| --- | --- | --- |
| Administrator | `admin@educonnect.test` | `Admin@12345` |
| Student | `student@educonnect.test` | `Student@12345` |

> These credentials are created by `seed_demo` for local demonstrations only.
> Change or remove them before deploying.

The seeder is idempotent — it updates records in place and can be run again
safely. It creates 5 categories, 9 courses with modules and outcomes, 6 faculty
members, 6 testimonials, sample enquiries, contact messages and the two demo
users.

---

## Moving SQLite data to Neon/PostgreSQL

The project includes safe, idempotent commands for moving the local SQLite data
into the PostgreSQL database configured by `DATABASE_URL`. They copy rows and
password hashes exactly, preserve primary keys where possible, update matching
rows instead of creating duplicates, and reset PostgreSQL sequences afterwards.

```bash
# 1. Copy db.sqlite3 to backups/db-<timestamp>.sqlite3 (original is untouched)
python manage.py backup_sqlite

# 2. Export every SQLite table to backups/sqlite-export-<timestamp>.json
python manage.py export_sqlite

# 3. Apply the Django schema to PostgreSQL/Neon
python manage.py migrate

# 4. Preview the import; the transaction is rolled back automatically
python manage.py import_sqlite --dry-run

# 5. Import for real (safe to run again; matching rows are updated)
python manage.py import_sqlite

# 6. Compare counts, password hashes and relationships against SQLite
python manage.py verify_database --compare-sqlite
```

> Backups and exports contain user password hashes. Keep `backups/` private; it
> is already excluded by `.gitignore`. Never commit `.env`, backups or exports.

If the Neon pooler rejects a schema operation, temporarily point
`DATABASE_URL` at `DATABASE_URL_UNPOOLED` for the migration command, then switch
back to the pooled URL for the application.

---

## Pages and routes

| Area | URL | Description |
| --- | --- | --- |
| Home | `/` | Hero, categories, featured courses, faculty, testimonials, stats |
| About | `/about/` | Story, values, timeline, faculty preview |
| Contact | `/contact/` | Contact form, institute details, maps link |
| Courses | `/courses/` | Search, category/level/mode filters, sorting, pagination |
| Course detail | `/courses/<slug>/` | Overview, syllabus, outcomes, fees, enquiry CTA |
| Faculty | `/faculty/` | Mentor directory with expertise and courses taught |
| Faculty detail | `/faculty/<slug>/` | Profile, expertise, courses taught |
| Admission enquiry | `/admissions/enquire/` | Validated enquiry form |
| Enquiry received | `/admissions/enquiry/received/` | Confirmation with reference number |
| Register | `/accounts/register/` | Student account creation |
| Login | `/accounts/login/` | Sign in with email or username |
| Logout | `/accounts/logout/` | POST-only secure sign out |
| Dashboard | `/accounts/dashboard/` | Profile summary, recommended courses, enquiries |
| Edit profile | `/accounts/profile/` | Update personal details and avatar |
| Change password | `/accounts/password/change/` | Password update |
| Admin | `/admin/` | Full content and enquiry management |

---

## Project structure

```
edu/
├── config/                 # Settings, root URLs, WSGI
├── core/                   # Home, about, contact, settings, testimonials,
│                           # context processor, demo seeder, error pages
├── courses/                # Categories, courses, modules, outcomes, filters
├── faculty/                # Faculty directory and detail pages
├── admissions/             # Admission enquiry form, model and admin
├── accounts/               # Student auth, dashboard, profile, email backend
├── templates/              # Shared layout, partials, app templates, errors
├── static/
│   ├── css/                # Main design system and admin theme
│   ├── js/                 # Navigation, reveal, counters, validation, carousel
│   ├── fonts/              # Self-hosted Manrope and DM Sans
│   ├── images/seed/        # Demo course and faculty photography
│   └── vendor/             # Local Bootstrap and Lucide assets
├── media/                  # Runtime uploads (generated by seed_demo)
├── manage.py
├── requirements.txt
├── .env.example
└── README.md
```

---

## Data model

| Model | Purpose |
| --- | --- |
| `SiteSettings` | Singleton site configuration: contact details, statistics, social links |
| `Testimonial` | Student quotes with rating, photo, course link and ordering |
| `ContactMessage` | Contact form submissions with status workflow |
| `CourseCategory` | Programme grouping with icon, description and ordering |
| `Course` | Full programme record: fees, level, mode, intake, seats, instructor |
| `CourseModule` | Ordered syllabus modules with topic checklists |
| `LearningOutcome` | Ordered outcomes shown on course detail pages |
| `Faculty` | Mentor profile, expertise, experience, photo and social link |
| `AdmissionEnquiry` | Enquiry with unique reference, status and internal notes |
| `StudentProfile` | One-to-one extension of Django's `User` for student details |

Authentication uses Django's standard `User` model plus `StudentProfile`. A
custom `EmailOrUsernameBackend` lets students sign in with either their email
address or username.

---

## Environment variables

Copy `.env.example` to `.env` and adjust as needed.

| Variable | Default | Notes |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | insecure dev key | **Required in production** |
| `DJANGO_DEBUG` | `True` | Set to `False` in production |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1,[::1]` | Comma-separated |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | empty | Comma-separated full origins |
| `DATABASE_URL` | empty | Recommended PostgreSQL/Neon pooled connection URL |
| `DATABASE_URL_UNPOOLED` | empty | Fallback Neon direct URL (schema operations) |
| `DB_CONN_MAX_AGE` | `0` on Vercel, `60` locally | PostgreSQL connection reuse |
| `DB_CONNECT_TIMEOUT` | `10` | PostgreSQL connection timeout in seconds |
| `DB_ENGINE` | `django.db.backends.sqlite3` | Local SQLite fallback when `DATABASE_URL` is unset |
| `DB_NAME` | `db.sqlite3` | SQLite path or PostgreSQL database name |
| `DB_USER` / `DB_PASSWORD` | empty | PostgreSQL credentials |
| `DB_HOST` / `DB_PORT` | `localhost` / `5432` | PostgreSQL connection |
| `SITE_NAME` | `EduConnect` | Fallback site name |
| `ENQUIRY_COOLDOWN_SECONDS` | `45` | Anti-spam cooldown between enquiries |
| `EMAIL_BACKEND` | console backend | Set to SMTP backend in production |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS` | — | SMTP settings |
| `DEFAULT_FROM_EMAIL` | `EduConnect <hello@educonnect.test>` | Sender address |
| `DJANGO_SECURE_SSL_REDIRECT` | `True` when `DEBUG=False` | Force HTTPS |
| `DJANGO_SESSION_COOKIE_SECURE` / `DJANGO_CSRF_COOKIE_SECURE` | `True` when `DEBUG=False` | Secure cookies |
| `DJANGO_SECURE_HSTS_SECONDS` | `31536000` | HSTS duration in production |

The development email backend prints messages to the console, so enquiry and
contact notifications work without an SMTP server.

---

## Admin workflow

- **Courses** — manage categories, courses, syllabus modules and learning
  outcomes in one page with inlines. Images show inline previews.
- **Faculty** — maintain profiles and expertise.
- **Admission enquiries** — search and filter by status, course and date; use
  bulk actions to mark contacted/enrolled/closed or **export as CSV**.
- **Contact messages** — triage with read/replied/closed bulk actions.
- **Testimonials** — publish, feature and order student quotes.
- **Website settings** — update contact details, social links and the
  marketing statistics shown on the homepage.

---

## Design system

The brand palette is enforced through CSS custom properties:

| Token | Value |
| --- | --- |
| Dark Azure | `#00638E` |
| White | `#FFFFFF` |
| Onyx | `#000000` |
| Onyx Secondary | `#141414` |
| Charcoal | `#2B2B2B` |
| Light Azure | `#BFD8E3` |
| Brand gradient | `#000000 → #004A6B → #00638E → #8CB9CC` |

Fonts are self-hosted (Manrope for display, DM Sans for body). Motion respects
`prefers-reduced-motion`, and all interactive controls have visible focus
states.

---

## Production checklist

1. Set `DJANGO_DEBUG=False` and a strong, unique `DJANGO_SECRET_KEY`.
2. Configure `DJANGO_ALLOWED_HOSTS` and `DJANGO_CSRF_TRUSTED_ORIGINS`.
3. Connect Neon on Vercel and confirm both `DATABASE_URL` and
   `DATABASE_URL_UNPOOLED` are available. The app refuses to fall back to
   SQLite when `VERCEL=1`.
4. Configure SMTP so enquiry/contact notifications reach the team.
5. Run `python manage.py collectstatic --noinput` — WhiteNoise serves the
   hashed, compressed assets.
6. Serve `media/` from your web server or object storage; Django does not serve
   uploads when `DEBUG=False`.
7. Run `python manage.py check --deploy` and address any warnings.
8. Change the demo passwords or remove the seeded demo accounts.
9. Put the app behind HTTPS (the settings enable HSTS, secure cookies and SSL
   redirect by default in production).

---

## Useful commands

```bash
python manage.py check            # system checks
python manage.py test             # test suite
python manage.py seed_demo        # reload demo content
python manage.py createsuperuser  # create a real administrator
python manage.py collectstatic    # build production static files
python manage.py backup_sqlite    # timestamped SQLite backup
python manage.py export_sqlite    # full SQLite JSON export
python manage.py import_sqlite    # copy SQLite data into PostgreSQL
python manage.py verify_database --compare-sqlite  # integrity report
```

---

## Notes

- Demo photography lives in `static/images/seed/`. The seeder copies it into
  `media/courses/` and `media/faculty/`; delete `media/` and rerun the seeder to
  restore it.
- `db.sqlite3`, `media/`, `staticfiles/`, `.env` and `screenshots/` are
  git-ignored. Commit `.env.example`, not `.env`.
- The interface uses no external CDNs, so it renders correctly offline once
  dependencies are installed.
