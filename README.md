# AgriMesh

> **Smart Village Farmer Portal** — *Growing Together. Farming Smarter.*

AgriMesh is a Flask and SQLite web application that helps farmers manage their crop records, agricultural resources, and requirements in one place—while connecting neighboring farmers through a shared village board.

## Features

- **Landing Page & Live Location Map** — Public homepage featuring browser GPS detection rendered with Leaflet and OpenStreetMap (with reverse geocoding via Nominatim).
- **Farmer Authentication** — Registration and login using a 10-digit mobile number and password (minimum 8 characters), stored with Werkzeug salted password hashes.
- **Dashboard** — Overview counts for crops, resources, and requirements, plus up to 5 upcoming (non-harvested) harvests sorted by expected harvest date.
- **Crop Management** — Create, view, edit, and delete crops with area (acres), sowing date, expected harvest date (validated to be on or after sowing date), and status (`Sown`, `Growing`, `Harvested`).
- **Resource Management** — Track farm resources across categories (`Equipment`, `Seeds`, `Fertilizer`, `Water`, `Labour`, `Other`) with quantity and availability status (`Available`, `In use`, `Unavailable`).
- **Requirements Tracking** — Log what you need, quantity, needed-by date, and status (`Open`, `Fulfilled`).
- **Village Board** — Browse other farmers' `Available` resources and `Open` requirements along with their name, village, and mobile number.
- **Profile Management** — Update your full name and village (mobile number is fixed to the account).
- **Admin Panel** — Search farmer accounts by name, village, or mobile number, inspect/delete any crop, resource, or requirement record, and delete non-admin accounts (which cascades to their records).
- **Built-in Security** — CSRF token validation on all `POST` requests, `SameSite=Lax` session cookies, per-farmer record ownership checks (`404` on other users' records), and role checks (`403` on admin routes).

## Tech Stack

- **Backend:** Python 3, [Flask](https://flask.palletsprojects.com/) (`>=3.0`), Werkzeug, Click CLI
- **Database:** SQLite (auto-created from `schema.sql` with foreign-key cascade deletes)
- **Frontend:** Jinja2 templates, custom CSS, Google Fonts (`DM Sans`, `Playfair Display`), Font Awesome 6.5.0
- **Maps:** Leaflet 1.9.4, OpenStreetMap tiles, Nominatim reverse geocoding
- **Tests:** Python `unittest`

## Project Structure

```text
agrimesh/
├── app.py                  # Flask app, routes, auth, CSRF, validation, CLI commands
├── schema.sql              # SQLite database schema
├── requirements.txt        # Python dependencies
├── test_app.py             # Unit tests for farmer and admin flows
├── static/
│   ├── css/
│   │   └── style.css
│   └── images/
└── templates/
    ├── base.html           # Shared portal layout and navigation
    ├── index.html          # Public landing page with live location map
    ├── auth.html           # Login and registration forms
    ├── dashboard.html      # Farmer dashboard and upcoming harvests
    ├── records.html        # Reusable CRUD view for crops, resources, requirements
    ├── village.html        # Shared village board
    ├── profile.html        # Farmer profile settings
    ├── admin.html          # Admin overview and farmer search/management
    └── admin_records.html  # Admin view for all records in a section
```

## Getting Started

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd agrimesh
```

### 2. Create a virtual environment and install dependencies

```bash
python -m venv .venv
```

Activate it:

- **Windows (PowerShell):** `.venv\Scripts\Activate.ps1`
- **macOS / Linux:** `source .venv/bin/activate`

Install packages:

```bash
pip install -r requirements.txt
```

### 3. Run the application

```bash
python app.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in your browser.

On first startup, the app automatically creates:
- `instance/agrimesh.db` (initialized from `schema.sql`)
- `instance/secret_key` (a randomly generated session secret key)

## Admin Setup

1. Register a normal farmer account on the site.
2. Grant admin rights using the Flask CLI command with that account's 10-digit mobile number:

   ```bash
   flask --app app make-admin 9876543210
   ```

3. Log in and click **Admin** in the portal navigation.

> Note: Admin accounts cannot be deleted through the web interface.

## Environment Variables

All environment variables are optional:

| Variable | Description | Default |
| --- | --- | --- |
| `DATABASE` | Path to the SQLite database file | `instance/agrimesh.db` |
| `SECRET_KEY` | Flask session secret key | Auto-generated in `instance/secret_key` |
| `FLASK_DEBUG` | Set to `1` to enable Flask debug mode | Disabled |

## Running Tests

```bash
python test_app.py
```

Tests run against an isolated temporary SQLite database and cover registration, login, CRUD flows, input validation, CSRF protection, cross-user isolation, the village board, and admin actions.

## Database Schema

- **`farmers`** — `id`, `name`, `mobile` (unique), `village`, `password_hash`, `is_admin`, `created_at`
- **`crops`** — `id`, `farmer_id` (FK -> `farmers.id`), `name`, `area` (`> 0`), `sowing_date`, `harvest_date`, `status`
- **`resources`** — `id`, `farmer_id` (FK -> `farmers.id`), `name`, `category`, `quantity`, `status`
- **`requirements`** — `id`, `farmer_id` (FK -> `farmers.id`), `name`, `quantity`, `needed_by`, `status`

All child tables use `ON DELETE CASCADE`, so removing a farmer account automatically removes their records.

## Routes Overview

| Route | Methods | Access | Description |
| --- | --- | --- | --- |
| `/` | `GET` | Public | Landing page with GPS map |
| `/register` | `GET`, `POST` | Public | Register a farmer account |
| `/login` | `GET`, `POST` | Public | Log in with mobile and password |
| `/logout` | `POST` | Authenticated | Clear session and log out |
| `/dashboard` | `GET` | Farmer | Summary counts and upcoming harvests |
| `/crops`, `/resources`, `/requirements` | `GET`, `POST` | Farmer | List and create records |
| `/<section>/<id>` | `GET`, `POST` | Farmer (owner) | Edit an existing record |
| `/<section>/<id>/delete` | `POST` | Farmer (owner) | Delete an existing record |
| `/village` | `GET` | Farmer | View other farmers' available resources and open requirements |
| `/profile` | `GET`, `POST` | Farmer | Update name and village |
| `/admin` | `GET` | Admin | Dashboard counts and farmer search (`?q=`) |
| `/admin/<section>` | `GET` | Admin | View all records for a section |
| `/admin/farmers/<id>/delete` | `POST` | Admin | Delete a non-admin farmer and their records |
| `/admin/<section>/<id>/delete` | `POST` | Admin | Delete any record in a section |

## Recommended `.gitignore`

Before pushing to Git, make sure generated runtime files and secrets are excluded:

```gitignore
instance/
__pycache__/
*.py[cod]
.venv/
venv/
.env
```
