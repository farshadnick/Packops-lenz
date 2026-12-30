"""PackTerm learning app with fail-closed WordPress entitlement gate."""
import base64
import hashlib
import hmac
import http.cookies
import json
import os
import re
import secrets
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request
from urllib.parse import urlsplit, urlencode, parse_qs

TOKEN = re.compile(r"^[A-Za-z0-9_-]{43}$")
KEY = re.compile(r"^[a-fA-F0-9]{64}$")
LOCAL = os.environ.get("PACKTERM_ALLOW_INSECURE_LOOPBACK") == "1"
PAGES = {"/", "/learn", "/practice"}
PUBLIC = os.environ.get("PACKTERM_PUBLIC_ORIGIN", "").rstrip("/")
WP = os.environ.get("PACKTERM_WP_ORIGIN", "https://packops.ir").rstrip("/")
BRIDGE_KEY = os.environ.get("PACKTERM_BRIDGE_KEY", "")
MODE = os.environ.get("PACKTERM_ENTITLEMENT_MODE", "woocommerce")
RESOURCE = os.environ.get("PACKTERM_RESOURCE_ID", "")
RECHECK = int(os.environ.get("PACKTERM_ENTITLEMENT_SECONDS", "90"))
SESSION_TTL = int(os.environ.get("PACKTERM_SESSION_SECONDS", "14400"))
FLOW_TTL = 300
CAPACITY = 5000

def check_origin(value):
    p = urlsplit(value)
    if (p.username or p.password or not p.hostname or p.path or p.query or p.fragment
            or not re.fullmatch(r"[a-zA-Z0-9.\-:\[\]]+", p.netloc)):
        raise ValueError("Invalid origin: use an exact scheme+host+optional port")
    _ = p.port
    if p.scheme != "https" and not (LOCAL and p.scheme == "http" and p.hostname in {"localhost", "127.0.0.1", "::1"}):
        raise ValueError("HTTPS origins required (HTTP only in explicit local loopback mode)")
    return p

PUBLIC_URL = check_origin(PUBLIC)
WP_URL = check_origin(WP)
if not KEY.fullmatch(BRIDGE_KEY) or MODE not in {"woocommerce", "tutor"} or not re.fullmatch(r"[1-9][0-9]{0,14}", RESOURCE):
    raise ValueError("Configure a random 64-hex bridge key, entitlement mode and exact resource ID")
if not 1 <= RECHECK <= 300 or (RECHECK < 30 and not LOCAL) or not 1 <= SESSION_TTL <= 28800:
    raise ValueError("Entitlement interval: 30–300s production; session lifetime: max 8h")
if LOCAL and (PUBLIC_URL.hostname not in {"localhost", "127.0.0.1", "::1"} or WP_URL.hostname not in {"localhost", "127.0.0.1", "::1"}):
    raise ValueError("Local mode must use loopback origins only")
RESOURCE = int(RESOURCE)
POLICY = hmac.new(bytes.fromhex(BRIDGE_KEY), f"{MODE}:{RESOURCE}:{PUBLIC}:{WP}".encode(), hashlib.sha256).hexdigest()
CALLBACK = PUBLIC + "/auth/callback"
SECURE = PUBLIC_URL.scheme == "https"
SESSION_COOKIE = "__Host-packterm_session" if SECURE else "packterm_local_session"
FLOW_COOKIE = "__Host-packterm_flow" if SECURE else "packterm_local_flow"
# Existing course handlers keep full curriculum/quiz behavior; this wrapper is the sole entry point.
os.environ["LENZ_PUBLIC_ORIGIN"] = PUBLIC
import course_app as app

def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()

def challenge(verifier):
    return base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")

def token():
    return secrets.token_urlsafe(32)

def valid_token(value):
    return isinstance(value, str) and TOKEN.fullmatch(value) is not None

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

OPENER = urllib.request.build_opener(NoRedirect(), urllib.request.ProxyHandler({}))

class BridgeUnavailable(Exception):
    pass

def bridge(action, payload):
    """No browser credentials; fixed TLS destination and dedicated service secret."""
    req = urllib.request.Request(
        WP + "/wp-json/packterm-bridge/v1/" + action,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "Accept": "application/json",
                 "X-PackTerm-Bridge-Key": BRIDGE_KEY, "Cache-Control": "no-store"},
        method="POST",
    )
    try:
        with OPENER.open(req, timeout=15) as res:
            data = res.read(8193)
            if res.status != 200 or len(data) > 8192:
                raise BridgeUnavailable()
            result = json.loads(data)
            if not isinstance(result, dict):
                raise BridgeUnavailable()
            return result
    except urllib.error.HTTPError as e:
        if e.code in (400, 403, 410):
            # A denial is an authorization failure, never an authenticated identity.
            return {"eligible": False}
        raise BridgeUnavailable() from None
    except (OSError, ValueError, UnicodeError):
        raise BridgeUnavailable() from None

def eligible_identity(result):
    uid = result.get("user_id")
    return (result.get("eligible") is True and type(uid) is int and uid > 0
            and result.get("mode") == MODE and type(result.get("resource_id")) is int and result["resource_id"] == RESOURCE)

def init():
    app.init()
    with app.db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS auth_flow (
             state TEXT PRIMARY KEY, browser TEXT NOT NULL, verifier TEXT NOT NULL,
             target TEXT NOT NULL, expires INTEGER NOT NULL, policy TEXT NOT NULL)""")
        c.execute("""CREATE TABLE IF NOT EXISTS auth_session (
             token TEXT PRIMARY KEY, user_id INTEGER NOT NULL, expires INTEGER NOT NULL,
             checked INTEGER NOT NULL, policy TEXT NOT NULL)""")
        # Older candidate databases are migrated conservatively: revoke any flow/session
        # not bound to the current resource, mode, origins and bridge key.
        for table in ("auth_flow","auth_session"):
            columns={r["name"] for r in c.execute(f"PRAGMA table_info({table})")}
            if "policy" not in columns:
                c.execute(f"ALTER TABLE {table} ADD COLUMN policy TEXT NOT NULL DEFAULT ''")
            c.execute(f"DELETE FROM {table} WHERE policy<>?", (POLICY,))
        c.execute("CREATE INDEX IF NOT EXISTS auth_session_uid ON auth_session(user_id)")
        c.execute("CREATE INDEX IF NOT EXISTS auth_flow_expiry ON auth_flow(expires)")
        c.execute("CREATE INDEX IF NOT EXISTS auth_session_expiry ON auth_session(expires)")

class Handler(app.Handler):
    server_version = "PackTerm"
    def request_origin(self):
        # No trust in any client-supplied Forwarded or X-Forwarded-Proto header.
        return PUBLIC if self.headers.get("Host", "").lower() == PUBLIC_URL.netloc.lower() else ""
    def cookie(self, name):
        try:
            jar = http.cookies.SimpleCookie(self.headers.get("Cookie", ""))
            val = jar[name].value
            return val if valid_token(val) else None
        except (KeyError, http.cookies.CookieError):
            return None
    def cookie_header(self, name, value, age):
        # Host-only cookie; Lax permits the top-level return from WordPress.
        return f"{name}={value}; Path=/; HttpOnly; SameSite=Lax; Max-Age={age}" + ("; Secure" if SECURE else "")
    def reply(self, status, body, ctype, cookie=None, cache_control="no-store", etag=None, *,
              location=None, cookies=()):
        # Never allow shared/browser caches to bypass the current entitlement gate.
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "private, no-store, max-age=0")
        self.send_header("Pragma", "no-cache")
        self.send_header("Vary", "Cookie")
        self.send_header("Content-Security-Policy", app.CSP)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Robots-Tag", "noindex, nofollow")
        self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        if SECURE:
            self.send_header("Strict-Transport-Security", "max-age=31536000")
        if location:
            self.send_header("Location", location)
        for value in cookies:
            self.send_header("Set-Cookie", value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)
    def redirect(self, url, cookies=()):
        self.reply(303, b"", "text/plain; charset=utf-8", location=url, cookies=cookies)
    def deny(self, status, message, cookies=()):
        self.reply(status, json.dumps({"error": message}, ensure_ascii=False).encode(),
                   "application/json; charset=utf-8", cookies=cookies)
    def clean_cookies(self):
        return (self.cookie_header(SESSION_COOKIE, "", 0), self.cookie_header(FLOW_COOKIE, "", 0))
    def owner(self):
        # Stable per WordPress user, unaffected by new sessions. Never trust a browser owner ID.
        return digest(f"packterm:wp:{self.auth_user}"), None
    def start_flow(self, target):
        now = int(time.time())
        if target not in PAGES:
            return self.deny(400, "Invalid destination")
        state, browser, verifier = token(), token(), token()
        with app.db() as c:
            c.execute("BEGIN IMMEDIATE")
            c.execute("DELETE FROM auth_flow WHERE expires<=?", (now,))
            if c.execute("SELECT COUNT(*) FROM auth_flow").fetchone()[0] >= CAPACITY:
                return self.deny(429, "Try again later")
            c.execute("INSERT INTO auth_flow(state,browser,verifier,target,expires,policy) VALUES(?,?,?,?,?,?)",
                      (digest(state), digest(browser), verifier, target, now+FLOW_TTL, POLICY))
        url = WP + "/wp-admin/admin-post.php?" + urlencode({
            "action":"packterm_authorize", "state":state,
            "code_challenge":challenge(verifier), "code_challenge_method":"S256"
        })
        return self.redirect(url, (self.cookie_header(FLOW_COOKIE, browser, FLOW_TTL),))
    def callback(self, query):
        now = int(time.time())
        q = parse_qs(query, keep_blank_values=True, max_num_fields=5)
        if any(len(values) != 1 for values in q.values()):
            return self.deny(400, "Invalid callback")
        state = q.get("state", [None])[0]
        browser = self.cookie(FLOW_COOKIE)
        if not valid_token(state) or not browser:
            return self.deny(400, "Missing or invalid login state")
        # Atomically consume the locally stored state, binding callback to this browser.
        with app.db() as c:
            c.execute("BEGIN IMMEDIATE")
            row = c.execute("SELECT * FROM auth_flow WHERE state=? AND browser=? AND expires>? AND policy=?",
                            (digest(state), digest(browser), now, POLICY)).fetchone()
            if row:
                c.execute("DELETE FROM auth_flow WHERE state=?", (digest(state),))
        if not row:
            return self.deny(400, "Login expired or already used")
        if q.get("error", [""])[0] == "access_denied":
            return self.deny(403, "دسترسی فقط برای دانشجویان فعال PackTerm 1 است.", self.clean_cookies())
        code = q.get("code", [None])[0]
        if not valid_token(code) or "error" in q:
            return self.deny(400, "Invalid authorization code", self.clean_cookies())
        try:
            result = bridge("exchange", {"code":code, "code_verifier":row["verifier"], "mode":MODE, "resource_id":RESOURCE})
        except BridgeUnavailable:
            return self.deny(503, "Verification unavailable; restart sign in", self.clean_cookies())
        if not eligible_identity(result):
            return self.deny(403, "Enrollment or authorization code is not valid", self.clean_cookies())
        new = token()
        old = self.cookie(SESSION_COOKIE)
        uid = result["user_id"]
        with app.db() as c:
            c.execute("BEGIN IMMEDIATE")
            c.execute("DELETE FROM auth_session WHERE expires<=?", (now,))
            if old:
                c.execute("DELETE FROM auth_session WHERE token=?", (digest(old),))
            if c.execute("SELECT COUNT(*) FROM auth_session").fetchone()[0] >= CAPACITY:
                return self.deny(429, "Try again later")
            c.execute("INSERT INTO auth_session(token,user_id,expires,checked,policy) VALUES(?,?,?,?,?)", (digest(new), uid, now+SESSION_TTL, now, POLICY))
        return self.redirect(row["target"], (self.cookie_header(SESSION_COOKIE, new, SESSION_TTL),
                                             self.cookie_header(FLOW_COOKIE, "", 0)))
    def authenticate(self):
        """Return (status, uid), with no grace period when a recheck fails."""
        now = int(time.time())
        raw = self.cookie(SESSION_COOKIE)
        if not raw:
            return 401, None
        hashed = digest(raw)
        with app.db() as c:
            row = c.execute("SELECT * FROM auth_session WHERE token=? AND expires>? AND policy=?",
                            (hashed, now, POLICY)).fetchone()
        if not row:
            return 401, None
        uid = row["user_id"]
        if now-row["checked"] >= RECHECK:
            try:
                result = bridge("entitlement", {"user_id":uid, "mode":MODE, "resource_id":RESOURCE})
            except BridgeUnavailable:
                return 503, None
            if not eligible_identity(result) or result["user_id"] != uid:
                with app.db() as c:
                    c.execute("DELETE FROM auth_session WHERE user_id=?", (uid,))
                return 403, None
            with app.db() as c:
                changed=c.execute("UPDATE auth_session SET checked=? WHERE token=? AND expires>?",
                                  (now, hashed, now)).rowcount
                if changed != 1:
                    return 401, None
        self.auth_user = uid
        return 200, uid
    def gate(self, navigation=False):
        status, _ = self.authenticate()
        if status == 200:
            return True
        if status == 401 and navigation:
            self.start_flow(urlsplit(self.path).path)
        elif status == 403:
            self.deny(403, "عضویت فعال این دوره تأیید نشد.", self.clean_cookies())
        elif status == 503:
            self.deny(503, "Enrollment verification temporarily unavailable")
        else:
            self.deny(401, "Please sign in first", self.clean_cookies())
        return False
    def do_GET(self):
        try:
            parts = urlsplit(self.path)
            path = parts.path
            if path == "/healthz":
                # Liveness only, no course, user, or upstream details.
                with app.db() as c:
                    c.execute("SELECT 1")
                return self.json(200, {"status":"ok"})
            if not self.host_ok():
                return self.deny(403, "Host not configured")
            if path == "/auth/callback":
                return self.callback(parts.query)
            if path == "/auth/login":
                q=parse_qs(parts.query, max_num_fields=2)
                if any(len(v)!=1 for v in q.values()):
                    return self.deny(400, "Invalid destination")
                return self.start_flow(q.get("return", ["/"])[0])
            if path == "/auth/logout":
                # GET only presents a confirmation; state changes use same-origin POST.
                body = ('<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8">'
                        '<meta name="viewport" content="width=device-width,initial-scale=1">'
                        '<title>PackTerm logout</title><p>برای خروج از محیط PackTerm تأیید کنید.</p>'
                        '<form action="/auth/logout" method="post"><button>خروج</button></form>'
                        '<p><a href="/">بازگشت</a></p></html>').encode()
                # Explicit same-origin form CSP override only on this generic page.
                self.send_response(200)
                self.send_header("Content-Type","text/html; charset=utf-8")
                self.send_header("Content-Length",str(len(body)))
                self.send_header("Cache-Control","private, no-store")
                self.send_header("Referrer-Policy","no-referrer")
                self.send_header("X-Content-Type-Options","nosniff")
                self.send_header("X-Frame-Options","DENY")
                self.send_header("Content-Security-Policy","default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
                if SECURE: self.send_header("Strict-Transport-Security","max-age=31536000")
                self.end_headers()
                self.wfile.write(body)
                return
            if not self.gate(path in PAGES):
                return
            # Explicit route allowlist in original application. Serve all assets only after gate.
            if path in app.ASSETS:
                body, ctype, _ = app.ASSET_DATA[path]
                return self.reply(200, body, ctype)
            return super().do_GET()
        except ValueError:
            return self.deny(400, "Invalid request")
        except sqlite3.Error:
            return self.deny(503, "Database temporarily unavailable")
    def do_POST(self):
        try:
            if not self.host_ok() or self.headers.get("Origin") != PUBLIC:
                return self.deny(403, "Origin not allowed")
            if urlsplit(self.path).path == "/auth/logout":
                raw = self.cookie(SESSION_COOKIE)
                if raw:
                    with app.db() as c:
                        c.execute("DELETE FROM auth_session WHERE token=?", (digest(raw),))
                return self.reply(200, "از PackTerm خارج شدید.".encode(), "text/plain; charset=utf-8",
                                  cookies=self.clean_cookies())
            if not self.gate():
                return
            return super().do_POST()
        except sqlite3.Error:
            return self.deny(503, "Database temporarily unavailable")
    def do_HEAD(self):
        # No content metadata bypass; redirect/auth logic is GET-only by design.
        return self.deny(405, "Use GET")

if __name__ == "__main__":
    init()
    bind = "127.0.0.1" if LOCAL else "0.0.0.0"
    port = int(os.environ.get("PACKTERM_LISTEN_PORT", "8000"))
    app.BoundedServer((bind, port), Handler).serve_forever()
