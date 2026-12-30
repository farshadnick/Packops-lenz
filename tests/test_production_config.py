"""Static config checks; no traffic to actual provider."""
import os, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
env=dict(os.environ)
env.update(PACKTERM_PUBLIC_ORIGIN='https://learn.example.test', PACKTERM_WP_ORIGIN='https://packops.ir',
           PACKTERM_BRIDGE_KEY='a'*64, PACKTERM_ENTITLEMENT_MODE='woocommerce',PACKTERM_RESOURCE_ID='9309',
           PACKTERM_ALLOW_INSECURE_LOOPBACK='0')
def run(code,**changes):
    v=env|changes
    return subprocess.run([sys.executable,'-B','-c',code],cwd=ROOT,env=v,capture_output=True,text=True)
checks=[]
for name,changes in [
  ('HTTP production origin', {'PACKTERM_PUBLIC_ORIGIN':'http://learn.example.test'}),
  ('HTTP provider', {'PACKTERM_WP_ORIGIN':'http://packops.ir'}),
  ('missing secret', {'PACKTERM_BRIDGE_KEY':''}),
  ('unknown mode', {'PACKTERM_ENTITLEMENT_MODE':'any'}),
  ('missing resource ID', {'PACKTERM_RESOURCE_ID':''}),
  ('untrusted local mode', {'PACKTERM_ALLOW_INSECURE_LOOPBACK':'1'}),
  ('resource path origin', {'PACKTERM_PUBLIC_ORIGIN':'https://learn.example.test/other'}),
  ('invalid recheck interval', {'PACKTERM_ENTITLEMENT_SECONDS':'3600'}),
]:
    result=run('import auth_app',**changes)
    assert result.returncode!=0,name
    checks.append(name)
assert run('''import auth_app as a
h=object.__new__(a.Handler)
assert a.SESSION_COOKIE=='__Host-packterm_session'
assert a.FLOW_COOKIE=='__Host-packterm_flow'
cookie=h.cookie_header(a.SESSION_COOKIE,'x',3600)
assert '; Secure' in cookie and '; HttpOnly' in cookie and 'SameSite=Lax' in cookie and 'Path=/' in cookie and 'Domain=' not in cookie
h.headers={'Host':'learn.example.test','X-Forwarded-Proto':'http'}
assert h.request_origin()=='https://learn.example.test'
h.headers={'Host':'evil.example.test','X-Forwarded-Host':'learn.example.test','X-Forwarded-Proto':'https'}
assert h.request_origin()==''
''').returncode==0
checks.extend(['production secure host-only cookie','untrusted forwarded headers ignored'])
# Slow WordPress is allowed adequate time, but no one-use exchange retries.
assert run("""import auth_app as a
from unittest.mock import patch
with patch.object(a.OPENER, 'open', side_effect=TimeoutError) as opener:
    try:
        a.bridge('exchange', {})
        raise AssertionError('Expected fail-closed error')
    except a.BridgeUnavailable:
        pass
    assert opener.call_count == 1
    assert opener.call_args.kwargs['timeout'] == 15
""").returncode==0
checks.append('WordPress timeout 15s; single attempt fail-closed')
r=subprocess.run([sys.executable,'-B','course_app.py'],cwd=ROOT,env=env,capture_output=True,text=True,timeout=3)
assert r.returncode!=0 and 'Protected deployment' in r.stderr
checks.append("raw course server cannot be run as alternate public entrypoint")
for c in checks:print('PASS',c)
print(f'ALL {len(checks)} PRODUCTION CONFIG CHECKS PASSED')
