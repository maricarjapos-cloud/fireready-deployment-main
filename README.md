# FireReady — ITE 18 Student Research Prototype

- **Github link:** [https://github.com/maricarjapos-cloud/fireready-deployment-main](https://github.com/maricarjapos-cloud/fireready-deployment-main)
- **Online System Link:** [https://fireready-deployment-main.onrender.com](https://fireready-deployment-main.onrender.com)

FireReady is a *working web application prototype* for sharing *building-specific fire-emergency information only after it has been reviewed by an authorized building representative* and for offering an anonymous general knowledge check. It was prepared for ITE 18 — Applications Development and Emerging Technologies.

*Safety note:* FireReady is *not* a fire alarm, live emergency-response service, certified evacuation or routing tool, or substitute for on-site instructions or Bureau of Fire Protection (BFP) requirements. It does not ship with real or approved boarding-house records. Do not publish invented evacuation directions, assembly points, emergency contacts, or building maps.

## Requirements

- Windows with Python and its `py` launcher (or an equivalent Python installation); PowerShell or Command Prompt
- Internet connection for the initial package installation; optional map tiles require internet access
- Modern browser (Chrome was used during local testing)
- This project was freshly installed and tested with *Python 3.15.2* on *November 26, 2026*. Python 3.10+ is listed as the intended baseline, but not every Python version has been independently tested.

## First-time setup on Windows

Open a terminal *inside the project folder* (the folder that contains `app.py`, `schema.sql`, and `requirements.txt`).

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py init
.\.venv\Scripts\python.exe app.py create-admin --username admin
.\.venv\Scripts\python.exe -m uvicorn app:app --reload
```

When prompted to create the administrator, enter a *new private password of at least 12 characters*. Password entry is invisible in the terminal; no password is bundled with the source. Do not post credentials in the project drive or screenshots.

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) on the same computer. This `127.0.0.1` address is *local only*; it is not a public link for groupmates or the instructor on different devices.

To stop the server, press **Ctrl+C** in the terminal where Uvicorn is running.

## If `py` is unavailable

Check that Python is installed. If `python --version` works, use `python -m venv .venv` instead, then run the remaining commands through `.\.venv\Scripts\python.exe` as above. If the Python installation or virtual environment fails, do not change your original project; test from a separate copy.

## Demonstration guide (fictional data only)

1. Open the homepage and the `/knowledge-check` page. Complete the three general questions and view your score.
2. Log in at `/admin/login` with the private account you created. Confirm that the dashboard displays the stored anonymous attempt count and average.
3. Create *FireReady Demo Boarding House* as a *private draft*. Do not check publication or owner-approval boxes.
4. Edit its text with a clearly labeled non-emergency test string, save, and confirm the version number increases and status remains *Draft / unverified*.
5. Open the record's public preview: it should display *NOT VERIFIED* and no unpublished guide content.
6. Open `/api/sites/{code}` for the draft: the expected response is HTTP 409 with `status: not_verified`.
7. Open `/qr/{code}.png` for the draft: the expected response is HTTP 404 with `Published guide not found`.
8. Open `/health`: it should return an `ok` status.
9. Open `/admin` in an incognito/private window, without logging in: it should deny access (HTTP 401).

*Do not assert that an imaginary caretaker gave permission simply to demo the publishing workflow.* The verified public guide, its positive QR-generation path, integrated map, and audio playback on an approved guide require authorized information and additional testing. A successful independent map/audio component demo is not equivalent to a complete approved-guide test.

## Automated tests

From the project folder:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

*Latest recorded fresh-installation check (November 26, 2026):* 5 tests passed, 0 failed, 1 warning (library deprecation), in 1.75 seconds. This validates only the included automated cases; the separate manual tests and their screenshots are recorded in the research evidence folder. Results from test/developer quiz attempts *must not* be described as survey or user-evaluation results.

## Online deployment (Render)

- **Live URL:** [https://fireready-deployment-main.onrender.com](https://fireready-deployment-main.onrender.com)
- **Repository:** [https://github.com/maricarjapos-cloud/fireready-deployment-main](https://github.com/maricarjapos-cloud/fireready-deployment-main)

The live Render instance runs on a free web service (`python bootstrap_admin.py && uvicorn app:app --host 0.0.0.0 --port $PORT`). Because Render's free tier spins down after inactivity and uses an ephemeral filesystem, initial cold-start requests may take ~50 seconds, and SQLite records may reset across restarts or redeploys. Set environment variables separately on the Render dashboard; local admin accounts do not automatically synchronize with it.

On startup, `bootstrap_admin.py` initializes the database and creates the initial administrator from `FIREREADY_ADMIN_USERNAME` and `FIREREADY_ADMIN_PASSWORD`. The password is entered privately in the Render dashboard and is never stored in this repository; Render generates `FIREREADY_SESSION_SECRET`.

The five bundled automated tests include a *synthetic database fixture* marked verified for testing the successful JSON and QR PNG responses. That synthetic test is not real owner permission or an authorized boarding-house safety guide. The actual owner-approved publication workflow has not been tested end to end.

## Administrator account limitations

There is no public sign-up page. The system operator can create additional administrator accounts with `python app.py create-admin --username newadmin` on the intended server (and must set a private password). All accounts currently have the same administrator role and access to all managed sites; the code does not enforce boarding-house ownership isolation. Do not treat the demo as a multi-owner production service.

## Public and administrator endpoints

| Endpoint | Access | Purpose / common responses |
| :--- | :--- | :--- |
| `GET /` | Public | Homepage; 200 |
| `GET /health` | Public | Health status; 200 |
| `GET /knowledge-check` | Public | Quiz page; 200 |
| `POST /knowledge-check` | Public + CSRF | Score attempt and store anonymous aggregate; 200/400/403 |
| `GET /b/{code}` | Public | Guide view or unverified warning; 200/404 |
| `GET /api/sites/{code}` | Public | Approved guide or safe unverified response; 200/409/404 |
| `GET /qr/{code}.png` | Public | QR for verified guide; 200/404 |
| `GET /admin/login` | Public | Login page; 200 |
| `POST /admin/login` | Login + CSRF | Sign in; 303/200/403/429 |
| `GET /admin` | Authenticated admin | Dashboard; 200/401 |
| `POST /admin/site/new` | Authenticated admin + CSRF | Create private draft; 303/400/401/403 |
| `GET /admin/site/{id}` | Authenticated admin | Edit form; 200/401/404 |
| `POST /admin/site/{id}` | Authenticated admin + CSRF | Save/version draft or authorized guide; 303/400/401/403 |
| `POST /admin/logout` | CSRF | Logout; 303/403 |

The bundled `FireReady_API_Postman_Collection.json` provides sample API calls.

## Database and environment settings

- Default SQLite file: `fireready.sqlite3` in the project folder; override with `FIREREADY_DB`.
- Production session secret: set `FIREREADY_SESSION_SECRET` to a random, high-entropy value.
- `FIREREADY_PRODUCTION=1` enables secure-cookie mode and requires the session secret. It is not, by itself, a complete production deployment configuration.
- For real external hosting, use HTTPS, a trusted reverse proxy, appropriate secret management, backup and access controls. *Do not simply expose the development server or the demo SQLite database to the public internet.*

The database stores site drafts/versions, administrator credentials as password hashes, general knowledge-check questions, and anonymous score records. Do not include your working `.sqlite3` file in a publicly shared source ZIP.

## Optional integrations

*Leaflet + OpenStreetMap:* The guide template optionally displays a representative-verified point when approved coordinates exist. It is *not* evacuation navigation. If map resources fail, written information remains visible; observe OpenStreetMap attribution and tile-usage requirements.

*Web Speech API:* When a verified guide is displayed, browsers supporting speech synthesis can read the guide aloud. The text remains visible if playback is unavailable.

References:
- [https://leafletjs.com/examples/quick-start](https://leafletjs.com/examples/quick-start)
- [https://operations.osmfoundation.org/policies/tiles/](https://operations.osmfoundation.org/policies/tiles/)
- [https://developer.mozilla.org/en-US/docs/Web/API/SpeechSynthesis](https://developer.mozilla.org/en-US/docs/Web/API/SpeechSynthesis)

## Privacy, authorization and research ethics

- Obtain required informed consent for surveys and user evaluation, following the instructor-approved process.
- Store signed consent forms and identifiable raw data separately in access-restricted storage, not in public source code or shared demonstration media.
- Only publish real building-specific information after checking it with authorized sources and recording permission. A checked box is not BFP certification.
- General quiz statistics and developer test data are *not* evidence that actual student preparedness improved.

## Project structure

```text
fireready-deployment-main/
├── app.py
├── schema.sql
├── requirements.txt
├── bootstrap_admin.py
├── render.yaml
├── .python-version
├── README.md
├── USER_MANUAL.md
├── FireReady_API_Postman_Collection.json
├── .gitignore
├── static/
│   ├── style.css
│   └── speech.js
├── templates/
│   ├── admin.html
│   ├── base.html
│   ├── edit.html
│   ├── home.html
│   ├── login.html
│   ├── quiz.html
│   └── site.html
└── tests/
    └── test_app.py
```

When sharing source code, exclude `.venv/`, `__pycache__/`, `.pytest_cache/`, `fireready.sqlite3`, `.env` files, passwords, session secrets, and personally identifiable research information.

## Known limitations

FireReady is a *functional research prototype, not a finished production service*. At the time of this README update, the latest fresh installation successfully ran core local workflows and passed five automated tests. The *full authorized publication flow*, QR for an actual approved guide, and map/audio inside such a guide have not been confirmed end to end. The online demonstration has been deployed, but production hosting, formal security review, full accessibility testing, and final real-user evaluation remain outside the tested scope. The project also lacks several production features, including persistent shared rate limiting, multi-factor authentication, backup/migration automation, and a full approval-audit workflow.

For step-by-step use of the system, see [USER_MANUAL.md](USER_MANUAL.md).
