# Support Ticket Manager — Python security project

A small IT help desk app. Clients create and view their own tickets. Workers add notes, resolve tickets, or send them to a manager. Managers handle escalated tickets. Use either the terminal or the small Flask web page; both use the same security code and database.

## Run on Windows

Open **this `python_1` folder** in VS Code. In its PowerShell terminal:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe itticketmanager.py --create-user alice --role client
.\.venv\Scripts\python.exe itticketmanager.py --create-user worker --role worker
.\.venv\Scripts\python.exe itticketmanager.py --create-user manager --role manager
```

Choose your own passwords when asked (15–128 characters). Nothing you type is displayed. There are no default accounts. Account creation is a local administration command for the trusted owner of this PC, not a public registration page.

Start the terminal app:

```powershell
.\.venv\Scripts\python.exe itticketmanager.py
```

Or start the web app and open **http://127.0.0.1:5000**:

```powershell
.\.venv\Scripts\python.exe webapp.py
```

Press **Ctrl+C** to stop. It listens only on this computer. Do not enter real passwords, payment details, or other private data in tickets.

## What changed

- Kept the client, worker and manager ticket workflow; fixed logout.
- Replaced plain-text CSV password storage with salted scrypt hashes in SQLite.
- Added shared input checks, role checks, login limits and safe errors.
- Added a small web page with escaped output, CSRF protection and security headers for the web-security rubric.
- Added tests and a short report with actual scan and test logs.

The original `tickets.csv` remains as legacy example data; it is not loaded by the new app. `users.csv` is now only an empty legacy header. Old CSV passwords are not imported or accepted. Create fresh accounts above. Existing Git history still contains the old demo passwords; do not reuse them anywhere.

Runtime data and the randomly generated session key are stored under ignored `instance/`. Only password hashes are stored, but ticket text is **not encrypted at rest**. Keep the Windows account and backups private. The local database is not intended for sensitive production records.

## Check the rubric

See [the security report](docs/SECURITY_REPORT.md) for the before/after scores, code examples, checklist, two vulnerability reports, and test evidence.

**Current result: 5/6 complete.** SonarQube for IDE (formerly SonarLint) and GitGuardian are installed. GitGuardian sign-in was left pending at the owner's request, so the full environment requirement remains open.

To repeat checks:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -v -s tests --junitxml=docs/evidence/tests.xml *> docs/evidence/tests.log
.\.venv\Scripts\python.exe -m bandit security.py webapp.py itticketmanager.py -f json -o docs/evidence/bandit.json
.\.venv\Scripts\python.exe -m pip_audit --format=json --output docs/evidence/dependencies.json
```

The two deliberately vulnerable examples exist **only inside the test suite**. They use synthetic data and Flask's in-process test client; they are never exposed by the real web app.
