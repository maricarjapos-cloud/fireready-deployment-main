"""FireReady: an educational, not emergency-response, student project prototype.

No real evacuation data is bundled. Building-specific information must be authorized
and checked before publication. Built for ITE 18 demonstration and evaluation.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import getpass
import hashlib
import hmac
import json
from io import BytesIO
import os
from pathlib import Path
import secrets
import sqlite3
import time

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

BASE = Path(__file__).resolve().parent
DB_PATH = os.environ.get("FIREREADY_DB", str(BASE / "fireready.sqlite3"))
PRODUCTION = os.environ.get("FIREREADY_PRODUCTION") == "1"
SECRET = os.environ.get("FIREREADY_SESSION_SECRET") or secrets.token_urlsafe(32)
if PRODUCTION and not os.environ.get("FIREREADY_SESSION_SECRET"):
    raise RuntimeError("Set FIREREADY_SESSION_SECRET for production; see README.md")

app = FastAPI(title="FireReady Student Research Prototype", version="0.1.0")
app.add_middleware(SessionMiddleware, secret_key=SECRET, https_only=PRODUCTION,
                   same_site="lax", max_age=3600)
app.mount("/static", StaticFiles(directory=str(BASE / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE / "templates"))

FAILED_LOGINS: dict[str, list[float]] = {}
GENERAL_QUESTIONS = [
    ("Which is the most reliable source for YOUR building's evacuation information?",
     ["A random social-media comment", "Currently posted or authorized building instructions", "Someone's guess"], 1,
     "Confirm building-specific information with authorized instructions."),
    ("If a phone or website is unavailable during an emergency, what should you rely on?",
     ["Wait for the website to load", "On-site safety signs and official instructions", "Choose an unfamiliar shortcut"], 1,
     "The app is a supplement, not an emergency navigation tool."),
    ("Who should confirm assembly-point or route information before it is published as verified?",
     ["Anyone who guesses", "An authorized building representative", "An anonymous online commenter"], 1,
     "Never use unverified building information as an emergency instruction."),
]

@contextmanager
def db():
    conn = sqlite3.connect(DB_PATH, timeout=20)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()

def init_db():
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    with db() as conn:
        conn.executescript((BASE / "schema.sql").read_text())
        if conn.execute("SELECT COUNT(*) n FROM questions").fetchone()["n"] == 0:
            conn.executemany("INSERT INTO questions(prompt, choices_json, correct_idx, explanation) VALUES(?,?,?,?)",
                             [(q, json.dumps(choices), ans, reason) for q, choices, ans, reason in GENERAL_QUESTIONS])

def iso_now():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()

def password_hash(password: str) -> str:
    salt = secrets.token_bytes(16)
    iters = 300_000
    h = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iters)
    return f"pbkdf2_sha256${iters}${salt.hex()}${h.hex()}"

def check_password(password: str, stored: str) -> bool:
    try:
        algo, reps, salt, digest = stored.split("$")
        if algo != "pbkdf2_sha256": return False
        v = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(reps))
        return hmac.compare_digest(v, bytes.fromhex(digest))
    except (ValueError, TypeError):
        return False

def csrf(request: Request):
    if "csrf" not in request.session:
        request.session["csrf"] = secrets.token_urlsafe(24)
    return request.session["csrf"]

def check_csrf(request: Request, supplied: str | None):
    if not supplied or not hmac.compare_digest(request.session.get("csrf", ""), supplied):
        raise HTTPException(403, "Invalid form token. Refresh the page and try again.")

def render(request, template, **ctx):
    return templates.TemplateResponse(request, template, {"csrf": csrf(request),
                                      "logged_in": bool(request.session.get("uid")), **ctx})

def require_admin(request: Request):
    if not request.session.get("uid"):
        raise HTTPException(401, "Administrator sign-in required")

def clean_text(value, limit=1000):
    return str(value or "").strip()[:limit]

@app.middleware("http")
async def common_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    if request.url.path.startswith("/admin"):
        response.headers["Cache-Control"] = "no-store"
    return response

@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    with db() as conn:
        buildings = [dict(x) for x in conn.execute(
            "SELECT id, code, title, verified, version FROM sites WHERE verified=1 ORDER BY id DESC").fetchall()]
    return render(request, "home.html", sites=buildings)

@app.get("/b/{code}", response_class=HTMLResponse)
def view_site(request: Request, code: str):
    with db() as conn:
        site = conn.execute("SELECT * FROM sites WHERE code=?", (code,)).fetchone()
    if not site: raise HTTPException(404, "Boarding-house guide not found")
    return render(request, "site.html", site=dict(site))

@app.get("/qr/{code}.png")
def qr_code(request: Request, code: str):
    """Generate QR to a representative-verified guide, never to an unpublished draft."""
    with db() as conn:
        site = conn.execute("SELECT verified FROM sites WHERE code=?", (code,)).fetchone()
    if not site or not site["verified"]: raise HTTPException(404, "Published guide not found")
    import qrcode
    image = qrcode.make(str(request.base_url).rstrip("/") + "/b/" + code)
    buf = BytesIO()
    image.save(buf, format="PNG")
    return Response(content=buf.getvalue(),media_type="image/png",headers={"Cache-Control":"private, max-age=300"})

@app.get("/api/sites/{code}")
def site_api(code: str):
    with db() as conn:
        site = conn.execute("SELECT * FROM sites WHERE code=?", (code,)).fetchone()
    if not site: raise HTTPException(404, "Not found")
    # Fail closed: unverified emergency instructions must not be served as public API data.
    if not site["verified"]:
        return JSONResponse({"status": "not_verified", "message": "No verified building guide is available."}, status_code=409)
    return {"code": site["code"], "title": site["title"], "status": "verified_by_representative",
            "guide": site["guide"], "contacts": site["contacts"],
            "assembly_description": site["assembly_description"],
            "latitude": site["latitude"], "longitude": site["longitude"],
            "verified_by": site["verified_by"], "verified_at": site["verified_at"],
            "version": site["version"],
            "disclaimer": "Supplement only; not a BFP certification or live emergency routing service."}

@app.get("/knowledge-check", response_class=HTMLResponse)
def quiz(request: Request):
    with db() as conn:
        qs = [dict(x) for x in conn.execute("SELECT id, prompt, choices_json FROM questions ORDER BY id").fetchall()]
    for q in qs: q["choices"] = json.loads(q["choices_json"])
    return render(request, "quiz.html", questions=qs, result=None)

@app.post("/knowledge-check", response_class=HTMLResponse)
async def quiz_submit(request: Request):
    data = await request.form()
    check_csrf(request, str(data.get("csrf") or ""))
    with db() as conn:
        questions = [dict(x) for x in conn.execute("SELECT * FROM questions ORDER BY id").fetchall()]
        if len(questions) > 0 and len(questions) <= 20:
            submitted = [str(data.get(f"q_{q['id']}", "")) for q in questions]
            if not all(v.isdigit() for v in submitted):
                return render(request, "quiz.html", questions=[{**q, "choices": json.loads(q["choices_json"])} for q in questions],
                              result={"error": "Please answer every question before submitting."})
            if any(int(v) not in range(len(json.loads(q["choices_json"]))) for q, v in zip(questions, submitted)):
                raise HTTPException(400, "Invalid quiz option")
            score = sum(int(v) == q["correct_idx"] for q, v in zip(questions, submitted))
            # Only anonymous aggregate scores, no identifying information, are stored.
            conn.execute("INSERT INTO attempts(score, total, completed_at) VALUES(?,?,?)", (score, len(questions), iso_now()))
            explanations = [q["explanation"] for q in questions]
        else:
            raise HTTPException(500, "Quiz is not configured")
    return render(request, "quiz.html", questions=[{**q, "choices": json.loads(q["choices_json"])} for q in questions],
                  result={"score": score, "total": len(questions), "explanations": explanations})

@app.get("/admin/login", response_class=HTMLResponse)
def login_page(request: Request):
    return render(request, "login.html", error=None)

@app.post("/admin/login", response_class=HTMLResponse)
async def login(request: Request):
    data = await request.form()
    check_csrf(request, str(data.get("csrf") or ""))
    ip = request.client.host if request.client else "unknown"
    now = time.monotonic()
    FAILED_LOGINS[ip] = [t for t in FAILED_LOGINS.get(ip, []) if now-t < 900]
    if len(FAILED_LOGINS[ip]) >= 7:
        raise HTTPException(429, "Too many attempts. Try again later.")
    username = clean_text(data.get("username"), 80)
    password = str(data.get("password") or "")
    with db() as conn:
        user = conn.execute("SELECT * FROM users WHERE username=? AND role='admin'", (username,)).fetchone()
    if not user or not check_password(password, user["password_hash"]):
        FAILED_LOGINS[ip].append(now)
        return render(request, "login.html", error="Incorrect username or password")
    request.session.clear()
    request.session["uid"] = user["id"]
    return RedirectResponse("/admin", status_code=303)

@app.post("/admin/logout")
async def logout(request: Request):
    data = await request.form()
    check_csrf(request, str(data.get("csrf") or ""))
    request.session.clear()
    return RedirectResponse("/", status_code=303)

@app.get("/admin", response_class=HTMLResponse)
def admin_home(request: Request):
    require_admin(request)
    with db() as conn:
        sites = [dict(x) for x in conn.execute("SELECT * FROM sites ORDER BY id DESC").fetchall()]
        stats = conn.execute("SELECT COUNT(*) n, ROUND(AVG(1.0*score/total)*100,1) avg_pct FROM attempts WHERE total>0").fetchone()
    return render(request, "admin.html", sites=sites, stats=dict(stats), error=None)

@app.post("/admin/site/new")
async def add_site(request: Request):
    require_admin(request)
    data = await request.form()
    check_csrf(request, str(data.get("csrf") or ""))
    title = clean_text(data.get("title"), 120)
    if len(title) < 3: raise HTTPException(400, "Enter a boarding-house display name")
    code = secrets.token_urlsafe(6).replace("-", "").replace("_", "").lower()
    with db() as conn:
        conn.execute("INSERT INTO sites(code,title,version,updated_at) VALUES(?,?,1,?)", (code,title,iso_now()))
    return RedirectResponse("/admin", status_code=303)

@app.get("/admin/site/{site_id}", response_class=HTMLResponse)
def edit_site(request: Request, site_id: int):
    require_admin(request)
    with db() as conn:
        s = conn.execute("SELECT * FROM sites WHERE id=?", (site_id,)).fetchone()
    if not s: raise HTTPException(404, "Not found")
    return render(request,"edit.html",site=dict(s),error=None)

@app.post("/admin/site/{site_id}")
async def save_site(request: Request, site_id: int):
    require_admin(request)
    data = await request.form()
    check_csrf(request, str(data.get("csrf") or ""))
    title = clean_text(data.get("title"),120)
    guide = clean_text(data.get("guide"),6000)
    contacts = clean_text(data.get("contacts"),1000)
    assembly = clean_text(data.get("assembly_description"),1500)
    verified_by = clean_text(data.get("verified_by"),150)
    owner_consent = data.get("owner_consent") == "yes"
    publish = data.get("publish") == "yes"
    lat_raw, lng_raw = str(data.get("latitude") or "").strip(),str(data.get("longitude") or "").strip()
    try:
        latitude = float(lat_raw) if lat_raw else None
        longitude = float(lng_raw) if lng_raw else None
    except ValueError: raise HTTPException(400,"Coordinates must be numbers")
    if (latitude is None)!=(longitude is None) or (latitude is not None and not(-90<=latitude<=90 and -180<=longitude<=180)):
        raise HTTPException(400,"Provide both valid coordinates, or neither")
    if publish and not (owner_consent and verified_by and guide and title and contacts):
        raise HTTPException(400,"Publishing requires authorized approval confirmation, reviewer, title, guide and contacts")
    with db() as conn:
        old = conn.execute("SELECT * FROM sites WHERE id=?", (site_id,)).fetchone()
        if not old: raise HTTPException(404,"Not found")
        now = iso_now()
        approval_at = now if owner_consent else None
        next_version = old["version"] + 1
        conn.execute("""UPDATE sites SET title=?, guide=?, contacts=?, assembly_description=?,latitude=?,longitude=?,
                        verified=?,verified_by=?,verified_at=?,owner_approval_recorded_at=?,updated_at=?,version=?
                        WHERE id=?""",(title,guide,contacts,assembly,latitude,longitude,int(publish),
                        verified_by if publish else "",now if publish else None,approval_at,now,next_version,site_id))
        conn.execute("""INSERT INTO guide_versions(site_id,version,content_snapshot,approval_status,saved_at)
                        VALUES(?,?,?,?,?)""",(site_id,next_version,
                        json.dumps({"title":title,"guide":guide,"contacts":contacts,"assembly":assembly,
                                    "latitude":latitude,"longitude":longitude,"verified_by":verified_by}),
                        int(publish),now))
    return RedirectResponse(f"/admin/site/{site_id}", status_code=303)

@app.get("/health")
def health(): return {"status": "ok", "version": "0.1.0"}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="FireReady database setup")
    parser.add_argument("command", choices=["init", "create-admin"])
    parser.add_argument("--username", default="admin")
    args = parser.parse_args()
    init_db()
    if args.command == "create-admin":
        p = getpass.getpass("New admin password (at least 12 characters): ")
        if len(p)<12: raise SystemExit("Password is too short")
        with db() as conn:
            conn.execute("INSERT INTO users(username,password_hash,role,created_at) VALUES(?,?,?,?)",
                         (args.username,password_hash(p),"admin",iso_now()))
        print("Admin created; keep the password private.")
    else:
        print("Database initialized.")
else:
    init_db()
