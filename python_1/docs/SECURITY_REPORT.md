# Python security rubric report

Date: December 11, 2026 (America/New_York). Scope: `python_1` only. Baseline: repository commit `2a3939d`. This is a local student project, not a production security certification.

## Rubric scores

Scores are a self-assessment against the supplied binary rubric; the instructor makes the final decision.

| Requirement | Before | Now | Evidence | What is missing |
|---|---:|---:|---|---|
| Secure development environment | 0/1 | 0/1 | `.vscode/`, `.gitignore`, `webapp.py`, [setup log](evidence/setup.log) | GitGuardian authentication and a successful authenticated scan; owner chose to leave this pending |
| Secure coding practices | 0/1 | 1/1 | `security.py`, templates, `webapp.py`; examples below | None in the requested scope |
| Code analysis and security testing | 0/1 | 1/1 | [Bandit JSON](evidence/bandit.json), [tests log](evidence/tests.log), checklist below | None in the requested scope |
| Basic vulnerability assessment | 0/1 | 1/1 | Two controlled web findings below; lab and retest output in [tests log](evidence/tests.log) | None; browser JavaScript execution was not tested |
| Security best practices | 0/1 | 1/1 | Shared validators, scrypt, parameterized SQL, role checks, framework settings | None in the local-project scope |
| Documentation and reporting | 0/1 | 1/1 | This report, README, raw logs and [JUnit XML](evidence/tests.xml) | None; the environment gap is explicitly recorded |

**Total: 5/6.** The environment row cannot honestly receive 1 until GitGuardian is signed in and verified.

## 1. Environment setup

- VS Code 1.150.0 and Python 3.14.5 were verified. A private `.venv` was created for this project.
- SonarQube for IDE 6.5.0 (`SonarSource.sonarlint-vscode`, formerly SonarLint) and GitGuardian 0.26.0 (`gitguardian-secret-security.gitguardian`) were installed using the VS Code CLI. Versions are recorded in [setup.log](evidence/setup.log).
- VS Code opened `python_1`; SonarQube's status reported automatic analysis enabled. GitGuardian's status reported **Please authenticate**. The owner requested that sign-in remain pending. No successful GitGuardian scan is claimed.
- `.vscode/extensions.json` recommends the required tools. `settings.json` selects the project's Python interpreter, enables pytest, disables Sonar telemetry, and keeps GitGuardian certificate verification enabled.
- `.gitignore` excludes virtual environments, local keys, `.env` secrets, database files and caches. `git check-ignore -v` output verifies the exclusions. Ignore rules do not erase previously committed files or history.
- Local Git settings enable `core.protectNTFS`, `transfer.fsckObjects`, `fetch.fsckObjects` and `receive.fsckObjects`; `protocol.file.allow=user` restricts automatic local file transport. These settings are machine-local, not automatically installed by cloning.
- Flask runs with debug off, CSRF checks on, a 16 KiB body limit, trusted localhost hosts, signed 30-minute sessions, HttpOnly/SameSite cookies and security headers. Waitress binds only `127.0.0.1`.

To repeat local Git configuration, run from the repository:

```powershell
git config --local core.protectNTFS true
git config --local transfer.fsckObjects true
git config --local fetch.fsckObjects true
git config --local receive.fsckObjects true
git config --local protocol.file.allow user
```

To finish GitGuardian: click **GitGuardian – Please authenticate** in VS Code, complete sign-in privately, save a project Python file, and check the GitGuardian output/Problems panel. Save a redacted scan result as evidence, then reassess the environment row. Do not put tokens in this repository.

Local HTTP uses a cookie without the Secure flag so localhost can work. `TICKET_ENV=production` instead requires a random `TICKET_SECRET_KEY` of at least 64 characters, HTTPS requests, Secure cookies and HSTS. An optional `TICKET_HOST` restricts the production host. Deployment would still need an HTTPS front end and a separate review; none was deployed. Never enable debug or trust arbitrary forwarded headers to work around HTTPS.

## 2. Secure coding examples

| Control | Code example / location | Purpose |
|---|---|---|
| Username validation | `username_value`: `re.fullmatch(r"[a-z][a-z0-9_]{2,31}", value)` | Limits account names to a small, predictable format |
| Ticket ID validation | `ticket_id_value`: `[1-9][0-9]{0,8}` | Rejects negative, oversized and nonnumeric IDs |
| Text validation and normalization | `text_value`: NFC normalization, trim, length limits, rejection of control characters | Stops blank/oversized fields and terminal escape sequences; title 120, description 2000, note 1000 characters |
| Password policy and storage | `password_value`; `generate_password_hash(password, method="scrypt")` | Requires 15–128 characters, rejects all-spaces and a small common-password list; stores unique salted hashes |
| Authentication | `check_password_hash`; `TicketStore.authenticate` | Verifies hashes; generic login failures; persistent 5-failure/15-minute limit by account and source |
| Safe database queries | `db.execute("SELECT ... WHERE username = ?", (username,))` | Keeps input separate from SQL syntax |
| HTML output encoding | `templates/ticket.html`: `{{ ticket.title }}` | Jinja HTML autoescaping displays input as text; no `safe` filter or dynamic template source |
| Terminal output encoding | `terminal_text`: control characters become visible `\uXXXX` text | Prevents stored control sequences from affecting the terminal |
| Authorization | `get_ticket`, `list_tickets`, `update_ticket` | Clients can access only their own records; staff update; managers handle escalations |
| CSRF protection | `CSRFProtect(app)` and `{{ csrf_token() }}` in every POST form | Rejects missing, modified or invalid form tokens, including login/logout |
| Safe errors | `safe_error` and CLI error handling | Generic responses; server logs contain only a reference and exception type, not passwords, request bodies or database details |
| Session/data protection | Ignored `instance/`, random session key, HttpOnly/SameSite cookies, scrypt hashes | Prevents accidental commits of live data and protects browser sessions; disk encryption is not claimed |

Markup is not stripped from ticket text: it is treated as plain text and encoded when displayed. Removing selected tags is not used as an XSS defense. Passwords are never trimmed, displayed, logged or silently shortened.

## 3. Code review and analysis

Review method: read the original program, trace each new user-input path to storage/output, inspect all POST routes, then run the tests and scanners. This was an assistant-led review, not a separate human audit.

| Checklist | Result / evidence |
|---|---|
| No working default passwords or plaintext credential storage | Pass: old CSV accounts removed; account creation uses scrypt |
| Validate inputs on the server, not just in HTML | Pass: shared validators in `security.py` |
| Use parameterized SQL | Pass: user values use placeholders |
| Check authentication and ownership on each sensitive route | Pass: login wrapper plus store role/owner checks |
| Encode user content for each output context | Pass: Jinja autoescape and terminal control escaping |
| Protect state-changing forms against CSRF | Pass: all POST forms include tokens; CSRF remains enabled in tests |
| Keep secrets and databases out of Git | Pass: ignore verification in setup log |
| Avoid debug/error detail leakage | Pass: forced database-error test and debug-off configuration |
| Limit repeated login attempts and request sizes | Pass: persistent lockout, bounded fields and body-size test |
| Required editor security tools fully usable | Partial: Sonar installed/enabled; GitGuardian awaiting sign-in |

**Bandit 1.9.4:** scanned all three application Python files (`security.py`, `webapp.py`, `itticketmanager.py`). Zero reported issues in the final [JSON report](evidence/bandit.json). Deliberately unsafe test examples are outside this production-code scan; no application findings were suppressed.

**SonarQube editor check:** the [observed editor log](evidence/editor-before.log) records automatic analysis enabled and a complexity warning on the terminal menu (25 versus a limit of 15). The menu was split into small display/update helpers, and all 19 tests passed afterward. A fresh Sonar result is not claimed. VS Code also showed an interpreter notification during setup; the selected `.venv` interpreter was verified by executing the full tests directly.

**pip-audit 2.10.1:** the initial virtual environment had pip 26.1.1. The service returned four advisory entries representing two unique IDs: `PYSEC-2026-196` and `PYSEC-2026-3721`. See [before JSON](evidence/dependencies-before.json). Upgraded pip to 26.3.1; [upgrade log](evidence/pip-upgrade.log). The final [audit](evidence/dependencies.json) reported **no known vulnerabilities**. This means none in the advisories checked at that time, not proof that no vulnerabilities exist.

### Issues found and resolved

| ID | Severity | Finding | Change / verification |
|---|---|---|---|
| CODE-01 | High | Baseline stored and compared plaintext passwords and contained known demo credentials | Removed CSV account rows/default credentials; salted scrypt; hash and login tests pass. History still contains legacy examples; never reuse those passwords |
| CODE-02 | Medium | Baseline accepted unbounded ticket text and showed it directly in a terminal | Added shared limits, control rejection and terminal escaping; boundary tests pass |
| CODE-03 | Medium | Baseline had unlimited login attempts | Added persistent account/source lockout; restart and expiry test passes |
| TEST-01 | Low | First test run found that rejecting an invalid Host tried to render a URL-dependent error template | HTTP errors now return constant plain text; hostile Host returns 400 without a traceback |
| DEP-01 | Medium | pip dependency advisories in initial virtual environment | Upgraded pip; final audit clean |
| ENV-01 | Open | GitGuardian account authentication not completed | Owner requested pending; environment rubric remains 0/1 |

## 4. Test results

Executed using Python 3.14.5 and pytest 9.2.0 on this Windows PC. **19 passed**; [full command output](evidence/tests.log), [machine-readable results](evidence/tests.xml). Tests use disposable databases and generated passwords, not real accounts. The first run was 18 pass/1 fail; the Host error fix above produced the final passing run.

| Type | Test / cases | Expected and observed |
|---|---|---|
| Positive | Real-form login, create/read ticket, logout | Redirects succeed, ticket visible, logout removes access |
| Positive | Salted password storage | Four different scrypt hashes for the same test password; no plaintext |
| Negative / edge | Password policy (4 parameter cases) | Short, blank, >128 and known-common inputs rejected |
| Edge | Username, numeric ID, title and description bounds | Exact limits accepted; blank, oversized, invalid IDs and controls rejected |
| Negative | SQL injection, wrong/unknown user login | HTTP 401, same generic message, no authenticated session |
| Negative / edge | Five failed logins, restart, expiry | Correct password blocked during lockout; accepted after 15 minutes |
| Negative | Missing/modified CSRF token | HTTP 400, no new ticket |
| Negative | Other client's ticket and client update attempt | HTTP 404/403, no information leak or modification |
| Positive / negative | Worker escalation and manager resolution | Worker can escalate; cannot bypass manager; manager closes ticket |
| Negative | Stored script input | Encoded HTML, no raw script; CSP blocks scripts |
| Negative | Forced database error | HTTP 500 with reference; no private exception detail in response/log |
| Negative / edge | Host, request size, forged session, terminal escape | HTTP 400/413/login redirect; controls escaped |
| Negative / positive | Production secret and HTTPS settings | Missing key refused, HTTP rejected, HTTPS sets Secure and HSTS |
| Positive | Terminal login/create/view/logout | Ticket created and displayed without printing password |
| Assessment (2 tests) | Unsafe XSS and access-control lab, then fixed app | Weaknesses reproduced locally; fixed app encodes/denies |

The web-flow tests submit forms with real CSRF tokens. A separate live localhost smoke check starts Waitress and records HTTP results in [web-smoke.log](evidence/web-smoke.log).

## 5. Vulnerability assessment

Scope/authorization: only the self-created disposable application in `tests/test_vulnerability_lab.py` and the repaired local ticket app. No third-party service was probed. The deliberately unsafe application has no server entry point, uses only synthetic data and is accessed through Flask's in-process HTTP test client. These are controlled teaching findings, **not claims that the original terminal-only program had web routes**.

Each report follows the same template: ID, category, severity, affected component, reproduction, evidence, impact, remediation, retest and limits.

### VULN-01 — Unescaped HTML injection / XSS sink

- **Category:** OWASP A05:2025 Injection (A03:2021 for older rubrics), CWE-79.
- **Severity:** Medium in the disposable lab; real impact depends on session/data exposure.
- **Affected component:** test-only `GET /preview`, which concatenates input into HTML.
- **Reproduce:** run `python -m pytest -v -s tests/test_vulnerability_lab.py`. The test sends `GET /preview` with `title=<script>alert('LAB_ONLY')</script>` using query encoding.
- **Evidence:** [tests.log](evidence/tests.log), `VULN-01`: HTTP 200 contains `<h1><script>alert('LAB_ONLY')</script></h1>` without escaping. This proves an executable HTML sink; an actual browser alert was not executed or claimed.
- **Impact:** an equivalent deployed page could run attacker-controlled script in a visitor's browser.
- **Remediation:** pass data into fixed Jinja HTML templates; retain autoescaping; use a restrictive CSP. Do not concatenate input into HTML or mark it safe.
- **Retest:** the same payload is submitted to the real ticket form. HTTP 200 contains `&lt;script&gt;`, not a raw script element, and `script-src 'none'` is present. Test passes.
- **Status/limits:** fixed in the real app; intentionally preserved only in the isolated teaching fixture. Test-client response analysis, not browser execution.

### VULN-02 — Missing record access checks (IDOR)

- **Category:** OWASP A01:2025 Broken Access Control (also A01:2021), CWE-639/CWE-862.
- **Severity:** High if deployed with real support records; lab uses fake data.
- **Affected component:** test-only `GET /tickets/<id>` returns a record without authentication or ownership checks.
- **Reproduce:** run the same lab test command. An anonymous client requests `/tickets/1`.
- **Evidence:** [tests.log](evidence/tests.log), `VULN-02`: HTTP 200 returns `owner=bob` and `LAB_ONLY_PRIVATE_DATA` to an anonymous caller.
- **Impact:** callers could read tickets belonging to someone else.
- **Remediation:** require sign-in and check the current user's role/ownership in the data-access layer. Return the same 404 for missing and forbidden records. Recheck role on updates.
- **Retest:** the fixed app redirects an anonymous caller to login (302). Logged-in Alice requesting Bob's ticket receives 404 and no private content. A client update attempt receives 403 in the main security suite. Tests pass.
- **Status/limits:** fixed in the real app; vulnerable fixture is never served. Staff intentionally have access to team tickets according to the original role workflow.

## References

- [Flask security guidance](https://flask.palletsprojects.com/en/stable/web-security/) — encoding, cookies, request limits and headers.
- [OWASP Top 10:2025](https://top10.owasp.org/2025/0x00_2025-Introduction/) — category names used above.
- [SonarQube for IDE installation](https://docs.sonarsource.com/sonarqube-for-vs-code/getting-started/installation) — editor extension.
- [GitGuardian VS Code setup](https://docs.gitguardian.com/ggshield-docs/integrations/ide-integrations/vscode) — account authentication and scanning.
