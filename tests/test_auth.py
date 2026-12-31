"""Loopback integration tests; no traffic to actual packops.ir."""
import base64, hashlib, http.client, http.cookies, http.server, json, os, re, secrets, socket, sqlite3, sys, tempfile, threading, time, unittest
from pathlib import Path
from urllib.parse import urlsplit, parse_qs, urlencode
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

def freeport():
    with socket.socket() as s:
        s.bind(("127.0.0.1",0)); return s.getsockname()[1]
APPPORT=freeport(); WPPORT=freeport()
ORIGIN=f"http://127.0.0.1:{APPPORT}"
WP_ORIGIN=f"http://127.0.0.1:{WPPORT}"
KEY=secrets.token_hex(32)
TMP=tempfile.TemporaryDirectory()
os.environ.update(PACKTERM_PUBLIC_ORIGIN=ORIGIN, PACKTERM_WP_ORIGIN=WP_ORIGIN,
    PACKTERM_BRIDGE_KEY=KEY, PACKTERM_ENTITLEMENT_MODE="woocommerce",PACKTERM_RESOURCE_ID="9309",
    PACKTERM_ALLOW_INSECURE_LOOPBACK="1", PACKTERM_ENTITLEMENT_SECONDS="1",
    PACKTERM_SESSION_SECONDS="120", LAB_DB=str(Path(TMP.name)/"test.sqlite"))
import auth_app as auth

class WP(http.server.BaseHTTPRequestHandler):
    members={1:True,2:False,3:True}; codes={}; outage=False; lock=threading.Lock()
    def log_message(self,*a): pass
    def answer(self,status,data=None,location=None):
        body=json.dumps(data or {}).encode()
        self.send_response(status);self.send_header("Content-Length",str(len(body)));self.send_header("Content-Type","application/json")
        if location: self.send_header("Location",location)
        self.end_headers();self.wfile.write(body)
    def do_GET(self):
        q=parse_qs(urlsplit(self.path).query)
        if urlsplit(self.path).path!="/wp-admin/admin-post.php" or q.get("action")!=["packterm_authorize"]:
            return self.answer(404)
        uid=int(self.headers.get("X-Test-User","0"))
        if not uid: return self.answer(302,location=WP_ORIGIN+"/wp-login.php")
        state=q["state"][0]
        if not self.members.get(uid):return self.answer(303,location=ORIGIN+"/auth/callback?"+urlencode({"state":state,"error":"access_denied"}))
        code=secrets.token_urlsafe(32)
        with self.lock:
            self.codes[code]=(uid,q["code_challenge"][0],time.time()+60)
        return self.answer(303,location=ORIGIN+"/auth/callback?"+urlencode({"state":state,"code":code}))
    def do_POST(self):
        if self.headers.get("X-PackTerm-Bridge-Key")!=KEY:return self.answer(403)
        if self.outage:return self.answer(503)
        try:
            data=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if data["mode"]!="woocommerce" or data["resource_id"]!=9309:return self.answer(400)
            if self.path.endswith("/exchange"):
                with self.lock:
                    row=self.codes.get(data["code"])
                    if not row or row[2]<time.time() or row[1]!=auth.challenge(data["code_verifier"]):
                        return self.answer(410)
                    uid=row[0];del self.codes[data["code"]]
            elif self.path.endswith("/entitlement"):
                uid=data["user_id"]
            else:return self.answer(404)
        except Exception:return self.answer(400)
        return self.answer(200,{"eligible":True,"user_id":uid,"mode":"woocommerce","resource_id":9309}
                   if self.members.get(uid) else {"eligible":False})

def serve(server):
    threading.Thread(target=server.serve_forever,daemon=True).start();return server

class Client:
    def __init__(self):self.cookies={};self.last_headers=[]
    def request(self,path,method="GET",data=None,headers=None,port=APPPORT,update=True):
        url=urlsplit(path if path.startswith("http") else f"http://127.0.0.1:{port}"+path)
        req_path=url.path+("?" + url.query if url.query else "")
        h={} if headers is None else dict(headers)
        if url.port==APPPORT and self.cookies and "Cookie" not in h:
            h["Cookie"]="; ".join(k+"="+v for k,v in self.cookies.items())
        if data is not None:
            data=json.dumps(data).encode();h.setdefault("Content-Type","application/json")
        c=http.client.HTTPConnection(url.hostname,url.port,timeout=8)
        c.request(method,req_path,body=data,headers=h)
        r=c.getresponse();body=r.read();allheaders=r.getheaders();c.close()
        self.last_headers=allheaders
        if update and url.port==APPPORT:
            for k,v in allheaders:
                if k.lower()=="set-cookie":
                    cookie=http.cookies.SimpleCookie(v)
                    for name,m in cookie.items():
                        if m["max-age"]=="0":self.cookies.pop(name,None)
                        else:self.cookies[name]=m.value
        return r.status,dict(allheaders),body
    def flow(self,target="/",uid=1):
        a=self.request("/auth/login?"+urlencode({"return":target}) if auth.SESSION_COOKIE in self.cookies else target)
        assert a[0]==303,a[0]
        b=self.request(a[1]["Location"],headers={"X-Test-User":str(uid)})
        assert b[0]==303,b
        return b[1]["Location"]
    def login(self,uid=1,target="/"):
        return self.request(self.flow(target,uid))

class AuthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        auth.init()
        cls.wp=serve(http.server.ThreadingHTTPServer(("127.0.0.1",WPPORT),WP))
        cls.app=serve(auth.app.BoundedServer(("127.0.0.1",APPPORT),auth.Handler))
    @classmethod
    def tearDownClass(cls):
        cls.app.shutdown();cls.wp.shutdown();cls.app.server_close();cls.wp.server_close()
        TMP.cleanup()
    def setUp(self):
        WP.members={1:True,2:False,3:True};WP.outage=False
        with auth.app.db() as c:
            c.execute("DELETE FROM auth_session");c.execute("DELETE FROM auth_flow");c.execute("DELETE FROM attempts")
    def test_01_health_is_public_but_generic(self):
        s,h,b=Client().request("/healthz")
        self.assertEqual((s,json.loads(b)),(200,{"status":"ok"}))
    def test_02_anonymous_navigation_redirects_only(self):
        c=Client()
        for p in ("/","/learn","/practice"):
            s,h,b=c.request(p);self.assertEqual(s,303)
            self.assertTrue(h["Location"].startswith(WP_ORIGIN+"/wp-admin/admin-post.php?"))
            self.assertEqual(b,b"");self.assertIn("no-store",h["Cache-Control"])
    def test_03_direct_course_assets_and_apis_are_private(self):
        c=Client()
        for p in ("/static/learn.js","/static/learn.css","/static/learn-scenes.json",
                  "/static/course-labs.zip","/static/assets/mentor.webp","/static/assets/IRANYekanXFaNum-Regular.woff",
                  "/api/chapters","/api/history","/api/lessons/software"):
            s,h,b=c.request(p);self.assertEqual(s,401,p);self.assertIn("no-store",h["Cache-Control"])
            self.assertLess(len(b),100)
        self.assertEqual(c.request("/api/start","POST",{"chapter":"x"},headers={"Origin":ORIGIN})[0],401)
    def test_04_bad_host_and_cross_origin(self):
        c=Client()
        self.assertEqual(c.request("/learn",headers={"Host":"evil.example"})[0],403)
        self.assertEqual(c.request("/api/start","POST",{},headers={"Origin":"http://evil.example"})[0],403)
        self.assertEqual(c.request("/auth/login?return=https://evil.example")[0],400)
    def test_05_nonmember_forbidden(self):
        c=Client();s,_,b=c.login(2)
        self.assertEqual(s,403);self.assertNotIn(auth.SESSION_COOKIE,c.cookies)
        self.assertEqual(c.request("/static/learn.js")[0],401)
    def test_06_member_receives_exact_frontend(self):
        c=Client();s,h,b=c.login(1,"/learn")
        self.assertEqual(s,303);self.assertEqual(h["Location"],"/learn")
        self.assertIn(auth.SESSION_COOKIE,c.cookies)
        s,h,b=c.request("/learn");self.assertEqual(s,200)
        self.assertEqual(b,(ROOT/"static/learn.html").read_bytes())
        self.assertEqual(c.request("/static/learn-scenes.json")[0],200)
        self.assertEqual(c.request("/static/learn.js")[2],(ROOT/"static/learn.js").read_bytes())
        self.assertEqual(c.request("/static/course-labs.zip")[0],200)
        self.assertEqual(c.request("/api/chapters")[0],200)
    def test_07_mismatched_browser_and_invalid_state(self):
        c=Client();cb=c.flow(uid=1)
        self.assertEqual(Client().request(cb)[0],400)
        u=urlsplit(cb);q=parse_qs(u.query);q["state"]=[secrets.token_urlsafe(32)]
        self.assertEqual(c.request(u.path+"?"+urlencode(q,doseq=True))[0],400)
        self.assertEqual(c.request(cb)[0],303)
    def test_08_state_replay_and_cookie_rotation(self):
        c=Client();cb=c.flow()
        oldflow=c.cookies[auth.FLOW_COOKIE]
        self.assertEqual(c.request(cb)[0],303)
        oldsession=c.cookies[auth.SESSION_COOKIE]
        self.assertEqual(c.request(cb,headers={"Cookie":auth.FLOW_COOKIE+"="+oldflow})[0],400)
        self.assertEqual(c.login()[0],303)
        self.assertNotEqual(c.cookies[auth.SESSION_COOKIE],oldsession)
        self.assertEqual(Client().request("/static/learn.js",headers={"Cookie":auth.SESSION_COOKIE+"="+oldsession})[0],401)
    def test_09_expired_remote_code(self):
        c=Client();cb=c.flow()
        code=parse_qs(urlsplit(cb).query)["code"][0]
        uid,challenge,_=WP.codes[code];WP.codes[code]=(uid,challenge,time.time()-1)
        self.assertEqual(c.request(cb)[0],403)
    def test_10_expired_local_state(self):
        c=Client();cb=c.flow()
        with auth.app.db() as db:db.execute("UPDATE auth_flow SET expires=0")
        self.assertEqual(c.request(cb)[0],400)
    def test_11_remote_code_replay_and_wrong_verifier(self):
        c=Client();cb=c.flow();code=parse_qs(urlsplit(cb).query)["code"][0]
        with auth.app.db() as db:row=db.execute("SELECT verifier FROM auth_flow").fetchone()
        payload={"code":code,"code_verifier":secrets.token_urlsafe(32),"mode":"woocommerce","resource_id":9309}
        self.assertEqual(c.request("/wp-json/packterm-bridge/v1/exchange","POST",payload,{"X-PackTerm-Bridge-Key":KEY},port=WPPORT)[0],410)
        self.assertEqual(c.request(cb)[0],303)
        payload["code_verifier"]=row["verifier"]
        self.assertEqual(c.request("/wp-json/packterm-bridge/v1/exchange","POST",payload,{"X-PackTerm-Bridge-Key":KEY},port=WPPORT)[0],410)
    def test_12_revoked_membership_denies_all_routes(self):
        c=Client();self.assertEqual(c.login()[0],303);WP.members[1]=False
        with auth.app.db() as db:db.execute("UPDATE auth_session SET checked=0")
        self.assertEqual(c.request("/api/chapters")[0],403)
        self.assertEqual(c.request("/static/learn.js")[0],401)
    def test_13_provider_outage_fails_closed_after_interval(self):
        c=Client();c.login();WP.outage=True
        with auth.app.db() as db:db.execute("UPDATE auth_session SET checked=0")
        self.assertEqual(c.request("/static/learn.js")[0],503)
        self.assertEqual(c.request("/learn")[0],503)
    def test_14_expired_session(self):
        c=Client();c.login()
        with auth.app.db() as db:db.execute("UPDATE auth_session SET expires=0")
        self.assertEqual(c.request("/api/chapters")[0],401)
    def test_15_no_cache_or_path_traversal(self):
        c=Client();c.login()
        s,h,b=c.request("/static/learn.js",headers={"If-None-Match":"*"})
        self.assertEqual(s,200);self.assertEqual(h["Cache-Control"],"private, no-store, max-age=0")
        self.assertEqual(c.request("/static/../bank.json")[0],404)
        self.assertEqual(c.request("/PackOps-PackTerm-1-v4-Offline-Preview.html")[0],404)
        self.assertEqual(Client().request("/static/learn.js","HEAD")[0],405)
    def test_16_owner_is_server_side_and_identity_isolated(self):
        a,b=Client(),Client();a.login(1);b.login(3)
        chapters=json.loads(a.request("/api/chapters")[2]);cid=chapters[0]["id"]
        s,h,result=a.request("/api/start","POST",{"chapter":cid,"mode":"practice"},headers={"Origin":ORIGIN})
        self.assertEqual(s,201);attempt=json.loads(result)["id"]
        self.assertEqual(b.request("/api/submit","POST",{"id":attempt,"answers":[]},headers={"Origin":ORIGIN})[0],404)
        answers=[None]*len(json.loads(result)["questions"])
        self.assertEqual(a.request("/api/submit","POST",{"id":attempt,"answers":answers},headers={"Origin":ORIGIN})[0],200)
        a.login(1);self.assertEqual(len(json.loads(a.request("/api/history")[2])),1)
    def test_17_logout_requires_same_origin_post(self):
        c=Client();c.login()
        self.assertEqual(c.request("/auth/logout")[0],200)
        self.assertEqual(c.request("/static/learn.js")[0],200)
        self.assertEqual(c.request("/auth/logout","POST",headers={"Origin":"https://evil.example"})[0],403)
        self.assertEqual(c.request("/auth/logout","POST",headers={"Origin":ORIGIN})[0],200)
        self.assertEqual(c.request("/static/learn.js")[0],401)
    def test_18_backchannel_key_and_stored_cookie_hash(self):
        c=Client();c.login()
        v=c.cookies[auth.SESSION_COOKIE]
        with auth.app.db() as db:row=db.execute("SELECT token,user_id FROM auth_session").fetchone()
        self.assertEqual(row["token"],hashlib.sha256(v.encode()).hexdigest());self.assertNotEqual(row["token"],v)
        self.assertEqual(c.request("/wp-json/packterm-bridge/v1/entitlement","POST",{"user_id":1,"mode":"woocommerce","resource_id":9309},port=WPPORT)[0],403)
    def test_19_provider_rechecks_before_code_exchange(self):
        c=Client();cb=c.flow();WP.members[1]=False
        self.assertEqual(c.request(cb)[0],403)
    def test_20_cookie_attributes_in_local_mode(self):
        c=Client();c.login()
        value=next(v for k,v in c.last_headers if k=="Set-Cookie" and auth.SESSION_COOKIE in v)
        self.assertIn("HttpOnly",value);self.assertIn("SameSite=Lax",value);self.assertIn("Path=/",value)
    def test_21_duplicate_callback_query_denied(self):
        c=Client();cb=c.flow()
        self.assertEqual(c.request(cb+"&state="+secrets.token_urlsafe(32))[0],400)

    def test_22_policy_rotation_invalidates_existing_sessions(self):
        c=Client();c.login()
        with auth.app.db() as db:db.execute("UPDATE auth_session SET policy='obsolete'")
        self.assertEqual(c.request("/static/learn.js")[0],401)
    def test_23_cms_lesson_is_protected_and_present(self):
        anon=Client()
        self.assertEqual(anon.request("/static/learn-scenes.json")[0],401)
        member=Client();self.assertEqual(member.login()[0],303)
        status,headers,body=member.request("/static/learn-scenes.json")
        self.assertEqual(status,200)
        self.assertIn("no-store",headers["Cache-Control"])
        course=json.loads(body)
        cms=next(x for x in course if x["id"]=="cms-web")
        self.assertGreaterEqual(len(cms["steps"]),4)
        self.assertIn("WordPress",str(cms))
        self.assertIn("Headless CMS",str(cms))
    def test_24_problem_and_infrastructure_are_protected(self):
        self.assertEqual(Client().request("/static/learn-scenes.json")[0],401)
        member=Client();self.assertEqual(member.login()[0],303)
        status,headers,body=member.request("/static/learn-scenes.json")
        self.assertEqual(status,200)
        course=json.loads(body)
        self.assertEqual(course[0]["id"],"course-problem")
        self.assertEqual(len(course[0]["steps"]),3)
        self.assertIn("100 Slots",course[0]["steps"][0]["title"])
        self.assertIn("Four Pillars",course[0]["steps"][1]["title"])
        infra=next(x for x in course if x["id"]=="infra-essentials")
        self.assertEqual(len(infra["steps"]),11)
        self.assertIn("Server, Host",infra["steps"][0]["title"])
        self.assertEqual(len(course),43)
        self.assertEqual(sum(len(x["steps"]) for x in course),196)
        self.assertEqual(course[-1]["id"],"course-glossary")
        glossary=course[-1]["steps"][0]["glossary"]
        self.assertEqual(len(glossary),358)
        self.assertEqual(len({x["term"].casefold() for x in glossary}),358)
        by_id={x["id"]:x for x in course}
        self.assertEqual({x["lesson"] for x in glossary},set(by_id)-{"course-glossary"})
        for row in glossary:
            self.assertTrue(row["definition"] and row["aliases"] and row["category"])
            self.assertTrue(1<=row["step"]<=len(by_id[row["lesson"]]["steps"]))
        self.assertEqual(course[course.index(by_id["memory"])+1]["id"],"memory-management")
        self.assertTrue(by_id["memory-management"]["steps"][2]["memoryLab"])
if __name__=="__main__":unittest.main(verbosity=2)
