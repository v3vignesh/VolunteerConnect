# VolunteerConnect – Live Shift Planner

Django implementation for CYBERNAUT SRS 10. The assigned project title and scenario are retained.

## Included
- Multi-role users: Volunteer, Organizer, Zone Lead, Administrator
- Events, zones, shifts, signups, attendance, announcements and audit history
- Signup approval/rejection/withdrawal
- Capacity reservation, duplicate prevention and overlapping-shift checks
- Live vacancy polling every 5 seconds with connection status
- Server-side search and date filtering
- Glass-style responsive UI with spring-like press/hover feedback
- Automated tests and synthetic demo data

## Requirements
Python 3.10+ recommended.

## Windows setup (PowerShell)
```powershell
cd VolunteerConnect
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python manage.py makemigrations roster
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```
Open http://127.0.0.1:8000/

Demo logins:
- Organizer: `organizer` / `DemoPass123!`
- Volunteer: `volunteer` / `DemoPass123!`

Change demo passwords before sharing or deploying. The seed command creates only synthetic data.

## Admin account
```powershell
python manage.py createsuperuser
```
For role assignment, open `/admin/` and edit the user's `role` field. Create zones/events/shifts from admin or use coordinator pages.

## Tests
```powershell
python manage.py test
```

## Important engineering notes
- The booking service uses database transactions, row locks where supported, uniqueness constraints and server-side validation.
- PostgreSQL is recommended for a real multi-worker deployment because SQLite does not provide effective `SELECT FOR UPDATE` row locking. SQLite is convenient for local development and demonstrations. For production, configure PostgreSQL and test concurrent transactions against it.
- Capacity is counted across both PENDING and APPROVED registrations, so a pending request reserves a seat.
- The current role model uses a role field on the custom user. A zone lead and organizer can access coordinator actions; add zone-scoped checks before using this with real organisations.
- Live updates use authenticated polling, not WebSockets. The client visibly reports reconnecting/disconnected status.
- Notifications are shown in the announcements area; email/SMS delivery is not configured.
- Use HTTPS, a strong environment-provided `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=0`, correct `DJANGO_ALLOWED_HOSTS`, secure cookie settings and a production database before deployment.
- Never use real sensitive personal information in the demo database.

## Acceptance demo checklist
1. Sign in as volunteer in one browser and organizer in another.
2. Register for a shift; show pending status and audit record.
3. Approve from organizer browser; refresh volunteer view and show approved state.
4. Try a second overlapping shift as the same volunteer; server rejects it.
5. Fill a shift's final seat from one browser, then attempt another signup; server rejects excess capacity.
6. Try coordinator endpoint as volunteer; server returns 403.
7. Disconnect network briefly; dashboard reports reconnecting/stale state, then recovers.
8. Change shift capacity through admin while registrations exist and discuss safe remediation. Do not lower capacity below active reservations without first resolving registrations.
