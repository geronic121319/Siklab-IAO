# SIKLAB.AIO Development Progress Documentations

This folder records the chronological engineering progress of the SIKLAB.AIO web application—documenting **what changed**, **why each change was necessary**, **how it was built**, and **how to verify it locally**.

## Progress Log Index

| Entry | Milestone | Status | Summary |
| :--- | :--- | :--- | :--- |
| **[01 — Simple SQLite Authentication](01-sqlite-authentication.md)** | Local Login & Dashboard Redirect | Completed | Wired Django's built-in `User` model on SQLite (`db.sqlite3`), created the repeatable `seed_admin` (`admin`/`admin`) command, connected the Operator Sign In form, added a protected `/dashboard/` placeholder ready for the dashboard wireframe, and verified with 13 automated tests. |

## Quick Local Setup (For Teammates)

Because `siklab_aio/db.sqlite3` is gitignored, run these commands once after pulling the latest `main` branch:

```bash
# 1. Activate your virtual environment
# bash/zsh:
source .venv/bin/activate
# fish:
source .venv/bin/activate.fish

# 2. Install Django (if not already installed)
pip install django

# 3. Apply migrations and create the placeholder admin/admin account
python siklab_aio/manage.py migrate
python siklab_aio/manage.py seed_admin

# 4. Run the test suite
python siklab_aio/manage.py test dashboard -v 2

# 5. Start the local development server
python siklab_aio/manage.py runserver
```

### Placeholder Local Credentials
- **Username:** `admin`
- **Email:** `admin@siklab.aio`
- **Passcode:** `admin`
- **Login URL:** `http://127.0.0.1:8000/login/`
- **Dashboard URL:** `http://127.0.0.1:8000/dashboard/`
- **Django Admin URL:** `http://127.0.0.1:8000/admin/`

> **Security Note:** The `admin` / `admin` credentials are strictly for local development and dashboard wireframe testing. Never reuse them in staging or production deployments.
