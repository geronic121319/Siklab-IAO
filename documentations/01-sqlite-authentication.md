# 01 — Simple SQLite Authentication & Protected Dashboard Entry

**Date:** December 9, 2026  
**Scope:** Local SQLite user authentication, repeatable `admin` / `admin` seed command, real login/logout flow, and protected `/dashboard/` mount point for the upcoming dashboard wireframe.

---

## 1. Progress Summary & Context

Before this change, `siklab_aio/` had two static-rendered Django templates (`/` and `/login/`). Although `project_siklab/settings.py` already pointed to SQLite (`siklab_aio/db.sqlite3`), the Operator Sign In form in `login.html` only intercepted submission with client-side JavaScript (`e.preventDefault()`) and displayed a simulated message without authenticating against the database or creating a user session.

Because the team already has the dashboard wireframe ready to implement next, this milestone establishes a simple, working SQLite-backed login flow so operators can sign in, be redirected to a protected `/dashboard/` route, and sign out cleanly.

---

## 2. What Changed

| File | Action | Description |
| :--- | :--- | :--- |
| `siklab_aio/project_siklab/settings.py` | Modified | Configured `LOGIN_URL`, `LOGIN_REDIRECT_URL`, and `LOGOUT_REDIRECT_URL` to route auth flows through `dashboard:login` and `dashboard:home`. |
| `siklab_aio/dashboard/management/commands/seed_admin.py` | Added | Created an idempotent `python manage.py seed_admin` management command that creates or updates the placeholder `admin` / `admin` (`admin@siklab.aio`) superuser in SQLite. |
| `siklab_aio/dashboard/views.py` | Modified | Added `_authenticate_operator()` (username + case-insensitive email fallback), upgraded `login_view()` to handle `POST` auth + session expiry + safe `next` redirects, and added `logout_view()` (`@require_POST`) and `dashboard_home()` (`@login_required`). |
| `siklab_aio/dashboard/urls.py` | Modified | Registered `/logout/` (`dashboard:logout`) and `/dashboard/` (`dashboard:home`) alongside `/` and `/login/`. |
| `siklab_aio/dashboard/templates/dashboard/login.html` | Modified | Converted the form to a real CSRF-protected `POST` form (`type="text"` so both `admin` and email addresses work), rendered server-side error feedback, preserved form values on errors, and removed the mock `e.preventDefault()` on valid submissions. |
| `siklab_aio/dashboard/templates/dashboard/dashboard.html` | Added | Built a minimal dark-themed SIKLAB.AIO protected dashboard placeholder using `tokens.css`, displaying the authenticated user, Django Admin shortcut, Sign Out button, and a clear mount point for the upcoming dashboard wireframe. |
| `siklab_aio/dashboard/tests.py` | Modified | Added `DashboardAuthTests` (10 new tests) alongside the existing `DashboardViewTests` (3 tests) for a total of 13 automated tests. |
| `documentations/README.md` & `documentations/01-sqlite-authentication.md` | Added | Created this progress documentation folder to track engineering changes, rationale, implementation details, and local setup instructions. |

---

## 3. Why Each Change Was Necessary

1. **Django's built-in `User` model + SQLite (zero custom models):**
   - Avoids premature schema/migration overhead while we are rapidly prototyping and wiring the dashboard wireframe.
   - Reuses Django's battle-tested password hashing (PBKDF2), session middleware (`django_session`), and admin interface (`auth_user`) out of the box.
   - Leaves the door clean for the future migration to PostgreSQL, DRF, and a custom `accounts.User` model outlined in `docs/siklab_aio_architecture_parent_grilled_spec.md`.

2. **Repeatable `seed_admin` command instead of committing `db.sqlite3`:**
   - `siklab_aio/db.sqlite3` is intentionally ignored in `.gitignore` so local developer databases never cause binary merge conflicts in Git.
   - Providing `python manage.py seed_admin` lets every teammate recreate the exact same `admin` / `admin` placeholder account in one command—and safely re-run it without errors.

3. **Supporting both Operator ID (username) and Email:**
   - The existing Figma login screen labels the field **"Operator ID or Email"**.
   - Changing the input from `type="email"` to `type="text"` prevents browser validation from rejecting plain usernames like `admin`, while `_authenticate_operator()` checks `username` first and falls back to case-insensitive `email__iexact` lookup so both `admin` and `admin@siklab.aio` succeed.

4. **Honoring `"Keep this dispatch terminal signed in"`:**
   - Unchecked sets `request.session.set_expiry(0)` (the session cookie expires when the browser closes).
   - Checked keeps Django's default persistent session lifetime (`SESSION_COOKIE_AGE`).

5. **Security fundamentals even in a simple prototype:**
   - **CSRF protection:** Both `/login/` and `/logout/` require `{% csrf_token %}`.
   - **POST-only logout (`@require_POST`):** Follows Django 5+/6 security best practices to prevent accidental or cross-site GET logouts.
   - **Safe `next` redirect check:** Uses `django.utils.http.url_has_allowed_host_and_scheme()` so `?next=` only redirects within the local host and ignores external phishing URLs.

---

## 4. How It Was Built

### Request & Authentication Flow

```mermaid
flowchart LR
    A["Browser visits /dashboard/"] -->|"Anonymous"| B["@login_required -> /login/?next=/dashboard/"]
    B -->|"POST credentials + CSRF"| C["login_view()"]
    C -->|"1. authenticate(username)"| D[("SQLite auth_user")]
    C -->|"2. fallback email__iexact"| D
    D -->|"Invalid"| E["Re-render login.html with error banner"]
    D -->|"Valid"| F["login(request, user) + session expiry"]
    F -->|"Write session"| G[("SQLite django_session")]
    F -->|"Safe redirect"| H["/dashboard/ (dashboard.html)"]
    H -->|"POST /logout/ + CSRF"| I["logout(request) -> /login/"]
```

### Database Tables Used in `siklab_aio/db.sqlite3`
No custom migrations were needed. Standard Django migrations created:
- `auth_user`: Stores the `admin` account (`username="admin"`, `email="admin@siklab.aio"`, PBKDF2-hashed password, `is_staff=1`, `is_superuser=1`, `is_active=1`).
- `django_session`: Stores active authenticated operator sessions and expiry timestamps.

### How the Upcoming Dashboard Wireframe Plugs In
When you are ready to implement the full dashboard wireframe:
1. Keep the route `/dashboard/` (`dashboard:home`) protected with `@login_required` in `siklab_aio/dashboard/views.py`.
2. Replace the placeholder markup inside `siklab_aio/dashboard/templates/dashboard/dashboard.html` with your wireframe layout (retaining the `POST` Sign Out form targeting `{% url 'dashboard:logout' %}`).
3. Pass any additional dashboard context (incidents, station metrics, GIS map data) from `dashboard_home()` into the template.

---

## 5. Verification & Test Results

Executed locally against `.venv` (Django 6.1.4):

```bash
.venv/bin/python siklab_aio/manage.py migrate
.venv/bin/python siklab_aio/manage.py seed_admin
.venv/bin/python siklab_aio/manage.py test dashboard -v 2
```

### Observed Output
- `seed_admin`: `Created placeholder user 'admin' (email: admin@siklab.aio).`
- `test dashboard -v 2`: **13 / 13 tests passed** (`OK`, 0 failures, 0 warnings):
  - Existing static & route tests (`DashboardViewTests`): 3 passed.
  - New auth, seeding, session expiry, redirect safety, and logout tests (`DashboardAuthTests`): 10 passed.
