"""PackOps Lenz public-preview learning app. No untrusted code execution."""
import hashlib, http.cookies, json, os, re, secrets, sqlite3, threading, time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).parent
DB = Path(os.environ.get("LAB_DB", "/data/lab.sqlite"))
BANK = json.loads((ROOT / "bank.json").read_text())
CHAPTERS = {c["id"]: c for c in BANK}
LESSONS = {c["id"]:c for c in json.loads((ROOT / "lessons.json").read_text())}
def configured_origins():
    """Trust explicit public origins, not arbitrary forwarded headers."""
    port = os.environ.get("LENZ_PORT", "8088")
    origins = {f"localhost:{port}": f"http://localhost:{port}",
               f"127.0.0.1:{port}": f"http://127.0.0.1:{port}"}
    for raw in os.environ.get("LENZ_PUBLIC_ORIGIN", "").split(","):
        raw = raw.strip().rstrip("/")
        if not raw:
            continue
        u = urlsplit(raw)
        if (u.scheme not in ("http", "https") or not u.hostname or
            u.username is not None or u.password is not None or
            u.path or u.query or u.fragment or not re.fullmatch(r"[a-zA-Z0-9.\-:\[\]]+", u.netloc)):
            raise ValueError("LENZ_PUBLIC_ORIGIN must be an explicit http(s) origin")
        _ = u.port
        authority = u.netloc.lower()
        origins[authority] = f"{u.scheme}://{authority}"
    return origins

ORIGINS = configured_origins()
MAX_ATTEMPTS = 20000
RETENTION_SECONDS = 30 * 86400
ASSETS = {"/static/course-labs.zip": ("course-labs.zip", "application/zip"), "/static/logo.png": ("logo.png", "image/png"), "/": ("learn.html", "text/html; charset=utf-8"), "/learn": ("learn.html", "text/html; charset=utf-8"), "/practice": ("index.html", "text/html; charset=utf-8"), "/static/learn.js": ("learn.js", "text/javascript; charset=utf-8"), "/static/learn.css": ("learn.css", "text/css; charset=utf-8"), "/static/learn-scenes.json": ("learn-scenes.json", "application/json; charset=utf-8"), "/static/style.css": ("style.css", "text/css; charset=utf-8"), "/static/app.js": ("app.js", "text/javascript; charset=utf-8"), "/static/Vazirmatn-Regular.woff2": ("Vazirmatn-Regular.woff2", "font/woff2")}
for name in ("IRANYekanXFaNum-Regular.woff","IRANYekanXFaNum-Medium.woff","IRANYekanXFaNum-Bold.woff","IRANYekanXFaNum-ExtraBold.woff"):
    ASSETS["/static/assets/"+name] = ("assets/"+name, "font/woff")
ASSETS["/static/assets/mentor.webp"] = ("assets/mentor.webp", "image/webp")
# Small, immutable build assets are loaded once, not read from disk on every hit.
ASSET_DATA = {}
for path, (name, ctype) in ASSETS.items():
    body = (ROOT / "static" / name).read_bytes()
    ASSET_DATA[path] = (body, ctype, '"' + hashlib.sha256(body).hexdigest() + '"')
CSP = "default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; connect-src 'self'; img-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"

@contextmanager
def db():
    connection = sqlite3.connect(DB, timeout=5)
    connection.row_factory = sqlite3.Row
    try:
        with connection:
            yield connection
    finally:
        connection.close()

def init():
    DB.parent.mkdir(parents=True, exist_ok=True)
    with db() as c:
        c.execute("PRAGMA journal_mode=WAL")
        c.execute("""CREATE TABLE IF NOT EXISTS attempts (
           id TEXT PRIMARY KEY, owner TEXT NOT NULL, chapter TEXT NOT NULL,
           mode TEXT NOT NULL, started INTEGER NOT NULL, deadline INTEGER,
           finished INTEGER, score INTEGER, answers TEXT, result TEXT)""")
        c.execute("CREATE INDEX IF NOT EXISTS attempts_owner ON attempts(owner, started)")
        c.execute("CREATE INDEX IF NOT EXISTS attempts_started ON attempts(started)")

def public_chapter(c):
    return {k: v for k,v in c.items() if k != "questions"} | {"count": len(c["questions"])}

def public_questions(chapter):
    return [{k:v for k,v in q.items() if k not in ("answer", "explanation")} for q in CHAPTERS[chapter]["questions"]]

def grade(chapter, answers):
    questions = CHAPTERS[chapter]["questions"]
    if not isinstance(answers, list) or len(answers) != len(questions):
        raise ValueError("Invalid answer count")
    result = []
    for q,a in zip(questions, answers):
        if a is not None and (type(a) is not int or not 0 <= a < len(q["options"])):
            raise ValueError("Invalid option")
        result.append({"selected":a,"correct":q["answer"],"ok":a==q["answer"],"explanation":q["explanation"],"prompt":q["prompt"],"options":q["options"]})
    score = round(100*sum(r["ok"] for r in result)/len(result))
    return {"score":score,"correct":sum(r["ok"] for r in result),"total":len(result),"review":result}

class Handler(BaseHTTPRequestHandler):
    server_version = "PackOpsLenz"
    sys_version = ""
    def setup(self):
        super().setup()
        self.connection.settimeout(10)
    def log_message(self, fmt, *args):
        # Do not log request query strings, cookies or answer bodies.
        print("request", self.command, args[1] if len(args)>1 else "", flush=True)
    def reply(self, status, body, ctype, cookie=None, cache_control="no-store", etag=None):
        self.send_response(status)
        self.send_header("Content-Type",ctype)
        if status != 304: self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control",cache_control)
        if etag: self.send_header("ETag", etag)
        self.send_header("Content-Security-Policy",CSP)
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Permissions-Policy","camera=(), microphone=(), geolocation=()")
        if cookie:
            secure = "; Secure" if self.request_origin().startswith("https://") else ""
            self.send_header("Set-Cookie",f"packops_lab={cookie}; Path=/; HttpOnly; SameSite=Strict; Max-Age=2592000{secure}")
        self.end_headers()
        self.wfile.write(body)
    def json(self,status,data,cookie=None):
        self.reply(status,json.dumps(data,ensure_ascii=False).encode(),"application/json; charset=utf-8",cookie)
    def error(self,status,message):
        self.json(status,{"error":message})
    def owner(self):
        try:
            jar=http.cookies.SimpleCookie(self.headers.get("Cookie",""))
            token=jar["packops_lab"].value
            if re.fullmatch(r"[A-Za-z0-9_-]{43}",token):
                return hashlib.sha256(token.encode()).hexdigest(),None
        except (KeyError,http.cookies.CookieError): pass
        token=secrets.token_urlsafe(32)
        return hashlib.sha256(token.encode()).hexdigest(),token
    def request_origin(self):
        return ORIGINS.get(self.headers.get("Host", "").lower(), "")
    def host_ok(self):
        return bool(self.request_origin())
    def do_GET(self):
        path=urlsplit(self.path).path
        if path=="/healthz":
            with db() as c: c.execute("SELECT 1")
            return self.json(200,{"status":"ok"})
        if not self.host_ok(): return self.error(403,"Host not configured; set LENZ_PUBLIC_ORIGIN")
        if path in ASSETS:
            body,ctype,etag=ASSET_DATA[path]
            cache="public, max-age=3600" if path.startswith("/static/") else "no-cache"
            tags = {v.strip().removeprefix("W/") for v in self.headers.get("If-None-Match", "").split(",")}
            if etag in tags or "*" in tags:
                return self.reply(304,b"",ctype,cache_control=cache,etag=etag)
            return self.reply(200,body,ctype,cache_control=cache,etag=etag)
        if path.startswith("/api/lessons/") and path.removeprefix("/api/lessons/") in LESSONS:
            return self.json(200,LESSONS[path.removeprefix("/api/lessons/")])
        owner,cookie=self.owner()
        if path=="/api/chapters":
            return self.json(200,[public_chapter(c) for c in BANK],cookie)
        if path=="/api/history":
            with db() as c:
                rows=c.execute("SELECT chapter,mode,score,finished FROM attempts WHERE owner=? AND finished IS NOT NULL ORDER BY finished DESC LIMIT 100",(owner,)).fetchall()
            return self.json(200,[dict(r) for r in rows],cookie)
        return self.error(404,"Not found")
    def do_POST(self):
        if not self.host_ok() or self.headers.get("Origin")!=self.request_origin():
            return self.error(403,"Origin not allowed")
        if self.headers.get("Transfer-Encoding") or self.headers.get("Content-Type","").split(";")[0]!="application/json":
            return self.error(415,"Expected JSON")
        try:
            length=int(self.headers.get("Content-Length","0"))
            if not 0<length<=16384: return self.error(413,"Request too large")
            data=json.loads(self.rfile.read(length))
            if not isinstance(data,dict): raise ValueError("Expected object")
        except (ValueError,UnicodeDecodeError): return self.error(400,"Invalid JSON")
        owner,cookie=self.owner()
        path=urlsplit(self.path).path
        now=int(time.time())
        try:
            if path=="/api/start":
                chapter=data.get("chapter");mode=data.get("mode")
                if not isinstance(chapter,str) or chapter not in CHAPTERS or mode not in ("practice","exam"):
                    return self.error(400,"Invalid chapter or mode")
                attempt=secrets.token_hex(16)
                deadline=now+300 if mode=="exam" else None
                with db() as c:
                    c.execute("BEGIN IMMEDIATE")
                    c.execute("DELETE FROM attempts WHERE started < ?",(now-RETENTION_SECONDS,))
                    if c.execute("SELECT count(*) FROM attempts").fetchone()[0] >= MAX_ATTEMPTS:
                        return self.error(429,"Preview capacity reached; try later")
                    count=c.execute("SELECT count(*) FROM attempts WHERE owner=? AND started>?",(owner,now-3600)).fetchone()[0]
                    if count>=60: return self.error(429,"Limit reached; try later")
                    c.execute("INSERT INTO attempts(id,owner,chapter,mode,started,deadline) VALUES(?,?,?,?,?,?)",(attempt,owner,chapter,mode,now,deadline))
                return self.json(201,{"id":attempt,"questions":public_questions(chapter),"deadline":deadline,"serverTime":now},cookie)
            if path=="/api/submit":
                attempt=data.get("id")
                if not isinstance(attempt,str) or not re.fullmatch(r"[0-9a-f]{32}",attempt): return self.error(400,"Invalid attempt")
                with db() as c:
                    c.execute("BEGIN IMMEDIATE")
                    row=c.execute("SELECT * FROM attempts WHERE id=? AND owner=?",(attempt,owner)).fetchone()
                    if not row: return self.error(404,"Attempt not found")
                    if row["finished"]: return self.json(200,json.loads(row["result"]))
                    if row["deadline"] and now>row["deadline"]+2: return self.error(409,"Exam time expired")
                    result=grade(row["chapter"],data.get("answers"))
                    c.execute("UPDATE attempts SET finished=?,score=?,answers=?,result=? WHERE id=?",(now,result["score"],json.dumps(data["answers"]),json.dumps(result,ensure_ascii=False),attempt))
                return self.json(200,result)
            return self.error(404,"Not found")
        except (ValueError,TypeError):
            return self.error(400,"Invalid answer")
        except sqlite3.Error:
            return self.error(503,"Database busy; retry")

class BoundedServer(ThreadingHTTPServer):
    daemon_threads=True
    slots=threading.BoundedSemaphore(32)
    def process_request(self,request,address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request);return
        try: super().process_request(request,address)
        except Exception:
            self.slots.release();raise
    def process_request_thread(self,request,address):
        try: super().process_request_thread(request,address)
        finally: self.slots.release()

if __name__=="__main__":
    raise SystemExit("Protected deployment: run auth_app.py or Docker Compose, not course_app.py.")
