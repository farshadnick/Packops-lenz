"""Install exact licensed brand assets for the authorized PackOps deployment.

No credentials, browser requests or configurable remote URL. Local licensed
copies are accepted only when content matches the release SHA-256.
"""
import hashlib
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parent
BASE = 'https://lab.packops.ir/static/assets/'
HASHES = {
    'IRANYekanXFaNum-Bold.woff': 'fae6f7eeb04dcfa618abd21929a5dfb1d79d1ae317c1956a3307040b9a0c2b4a',
    'IRANYekanXFaNum-ExtraBold.woff': 'fd8d2f428a09c0c37692b8af8d10ad488c28880875ec20475248d69d59a2b4c2',
    'IRANYekanXFaNum-Medium.woff': '7c594e247d8cb64db5bea80c027b06cedaf27b57133c244be35575f318923f7f',
    'IRANYekanXFaNum-Regular.woff': '47aa9bcc6f8c06082c829219a44c3314fe9fb52641d6e9ab37bda17c53042600',
    'mentor.webp': '45fc8c8bc316a6883c9e09e543e56854a4b58f8c69d8d8f512d2fad4106269d1'
}
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def main():
    directory = ROOT / 'static' / 'assets'
    directory.mkdir(exist_ok=True, parents=True)
    opener = urllib.request.build_opener(NoRedirect)
    for name, digest in HASHES.items():
        path = directory / name
        if path.is_file():
            assert not path.is_symlink(), 'Refusing symlink'
            data = path.read_bytes()
        else:
            url = BASE + name
            with opener.open(url, timeout=30) as response:
                data = response.read(3_000_001)
                if len(data) > 3_000_000:
                    raise RuntimeError(f'Asset too large: {name}')
        if hashlib.sha256(data).hexdigest() != digest:
            raise RuntimeError(f'Asset digest mismatch: {name}. Supply authorized release copy.')
        if not path.exists():
            path.write_bytes(data)
        print(f'Verified {name}')

if __name__ == '__main__':
    main()
