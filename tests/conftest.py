"""Test setup: real auth is enforced, so tests run as a logged-in user.
Registers one test account in a temp DB and injects its session cookie +
CSRF header into every TestClient. P0 tests clear cookies/headers to test
unauthenticated behaviour explicitly.
"""
import os, tempfile
# Fresh DB per pytest session: a reused/inherited ALR_DB caused sqlite/auth
# pollution flakes (stale users, invite-only state, rate limits).
os.environ["ALR_DB"] = tempfile.mktemp(prefix="alr-test-", suffix=".db")
os.environ.setdefault("ALR_AUTO_BACKUP", "0")
os.environ["ALR_BACKUP_DIR"] = tempfile.mkdtemp(prefix="alr-backups-")

from fastapi.testclient import TestClient as _TC
from backend.main import app

_raw = _TC(app)
_r = _raw.post("/api/auth/register", json={"username": "testuser", "password": "test-password-123"})
if _r.status_code == 409:  # already registered in a reused DB
    _r = _raw.post("/api/auth/login", json={"username": "testuser", "password": "test-password-123"})
assert _r.status_code == 200, _r.text
_COOKIES = dict(_raw.cookies)
_CSRF = _r.json()["csrf_token"]

_orig_init = _TC.__init__
def _init(self, *args, **kwargs):
    _orig_init(self, *args, **kwargs)
    for k, v in _COOKIES.items():
        self.cookies.set(k, v)
    self.headers["X-CSRF-Token"] = _CSRF
_TC.__init__ = _init
