from __future__ import annotations
import os, secrets, sqlite3, hashlib, hmac, time
from functools import wraps
from pathlib import Path
from flask import Flask, request, session, redirect, url_for, render_template, flash, jsonify
from dotenv import load_dotenv

BASE = Path(__file__).resolve().parent.parent
load_dotenv(BASE / ".env")
app = Flask(__name__, template_folder="templates", static_folder="static")
app.secret_key = os.getenv("KAEL_SECRET_KEY", "dev-only-change-me")
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")
DB = Path(os.getenv("KAEL_DATABASE", str(BASE / "kael.sqlite3")))
ADMIN_USER = os.getenv("KAEL_ADMIN_USER", "admin")
ADMIN_PASSWORD = os.getenv("KAEL_ADMIN_PASSWORD", "change-this-before-use")

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    DB.parent.mkdir(parents=True, exist_ok=True)
    with db() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS devices(id TEXT PRIMARY KEY,name TEXT NOT NULL,token_hash TEXT NOT NULL,created_at INTEGER NOT NULL,last_seen INTEGER NOT NULL,notifications INTEGER NOT NULL DEFAULT 0,revoked INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS pairing_codes(code_hash TEXT PRIMARY KEY,expires_at INTEGER NOT NULL,used INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY AUTOINCREMENT,at INTEGER NOT NULL,device_id TEXT,kind TEXT NOT NULL,detail TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS notifications(id INTEGER PRIMARY KEY AUTOINCREMENT,device_id TEXT NOT NULL,message TEXT NOT NULL,created_at INTEGER NOT NULL,delivered INTEGER NOT NULL DEFAULT 0);
        """)

def log_event(kind, detail, device_id=None):
    with db() as con:
        con.execute("INSERT INTO events(at,device_id,kind,detail) VALUES(?,?,?,?)",(int(time.time()),device_id,kind,detail[:240]))

def admin_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get("admin"): return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapped

def device_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        token=request.headers.get("Authorization","").removeprefix("Bearer ").strip()
        if not token: return jsonify(error="missing bearer token"),401
        digest=hashlib.sha256(token.encode()).hexdigest()
        with db() as con:
            row=con.execute("SELECT * FROM devices WHERE token_hash=? AND revoked=0",(digest,)).fetchone()
        if row is None: return jsonify(error="invalid or revoked token"),403
        request.device=row
        return fn(*args,**kwargs)
    return wrapped

@app.before_request
def ensure_db(): init_db()

@app.get("/")
def index(): return redirect(url_for("dashboard") if session.get("admin") else url_for("login"))

@app.route("/login",methods=["GET","POST"])
def login():
    if request.method=="POST":
        username=request.form.get("username",""); password=request.form.get("password","")
        if hmac.compare_digest(username,ADMIN_USER) and hmac.compare_digest(password,ADMIN_PASSWORD):
            session.clear(); session["admin"]=True
            return redirect(url_for("dashboard"))
        flash("Invalid credentials.","error")
    return render_template("login.html")

@app.post("/logout")
def logout(): session.clear(); return redirect(url_for("login"))

@app.get("/dashboard")
@admin_required
def dashboard():
    now=int(time.time())
    with db() as con:
        devices=con.execute("SELECT * FROM devices WHERE revoked=0 ORDER BY name").fetchall()
        events=con.execute("SELECT * FROM events ORDER BY id DESC LIMIT 12").fetchall()
    return render_template("dashboard.html",devices=devices,events=events,now=now)

@app.get("/network")
@admin_required
def network():
    return render_template("network.html",host=os.getenv("KAEL_HOST","127.0.0.1"),port=int(os.getenv("KAEL_PORT","8080")))

@app.post("/pairing-codes")
@admin_required
def create_pairing_code():
    code=secrets.token_urlsafe(6); digest=hashlib.sha256(code.encode()).hexdigest()
    with db() as con: con.execute("INSERT INTO pairing_codes(code_hash,expires_at) VALUES(?,?)",(digest,int(time.time())+600))
    log_event("pairing_code_created","A 10-minute pairing code was generated.")
    flash(f"Pairing code (shown once): {code}","success")
    return redirect(url_for("dashboard"))

@app.post("/api/pair")
def api_pair():
    data=request.get_json(silent=True) or {}; code=str(data.get("code","")); name=str(data.get("name","Unnamed device"))[:80]
    if not code: return jsonify(error="pairing code required"),400
    digest=hashlib.sha256(code.encode()).hexdigest(); now=int(time.time())
    with db() as con:
        row=con.execute("SELECT * FROM pairing_codes WHERE code_hash=? AND used=0 AND expires_at>?",(digest,now)).fetchone()
        if row is None: return jsonify(error="invalid or expired pairing code"),403
        con.execute("UPDATE pairing_codes SET used=1 WHERE code_hash=?",(digest,))
        device_id=secrets.token_hex(8); token=secrets.token_urlsafe(32)
        con.execute("INSERT INTO devices(id,name,token_hash,created_at,last_seen) VALUES(?,?,?,?,?)",(device_id,name,hashlib.sha256(token.encode()).hexdigest(),now,now))
    log_event("device_paired",f"{name} paired after local confirmation.",device_id)
    return jsonify(device_id=device_id,token=token,message="Store this token securely; it is shown once.")

@app.post("/api/heartbeat")
@device_required
def heartbeat():
    enabled=bool((request.get_json(silent=True) or {}).get("notifications",False)); now=int(time.time())
    with db() as con: con.execute("UPDATE devices SET last_seen=?,notifications=? WHERE id=?",(now,int(enabled),request.device["id"]))
    return jsonify(ok=True,server_time=now)

@app.get("/api/notifications")
@device_required
def get_notifications():
    if not request.device["notifications"]: return jsonify(items=[])
    with db() as con:
        rows=con.execute("SELECT id,message FROM notifications WHERE device_id=? AND delivered=0 ORDER BY id",(request.device["id"],)).fetchall()
        if rows: con.executemany("UPDATE notifications SET delivered=1 WHERE id=?",[(r["id"],) for r in rows])
    return jsonify(items=[dict(r) for r in rows])

@app.post("/devices/<device_id>/notify")
@admin_required
def send_notification(device_id):
    message=request.form.get("message","").strip()
    if not message or len(message)>160:
        flash("Enter a notification of 1–160 characters.","error"); return redirect(url_for("dashboard"))
    with db() as con:
        row=con.execute("SELECT notifications,revoked FROM devices WHERE id=?",(device_id,)).fetchone()
        if row is None or row["revoked"] or not row["notifications"]: flash("Device unavailable or notifications are not enabled locally.","error")
        else:
            con.execute("INSERT INTO notifications(device_id,message,created_at) VALUES(?,?,?)",(device_id,message,int(time.time())))
            log_event("notification_queued","Opt-in notification queued.",device_id); flash("Notification queued.","success")
    return redirect(url_for("dashboard"))

@app.post("/devices/<device_id>/revoke")
@admin_required
def revoke_device(device_id):
    with db() as con: con.execute("UPDATE devices SET revoked=1 WHERE id=?",(device_id,))
    log_event("device_revoked","Device access revoked.",device_id); flash("Device revoked.","success")
    return redirect(url_for("dashboard"))

@app.get("/health")
def health(): return jsonify(status="ok")

if __name__=="__main__":
    init_db()
    app.run(host=os.getenv("KAEL_HOST","127.0.0.1"),port=int(os.getenv("KAEL_PORT","8080")),debug=False)
