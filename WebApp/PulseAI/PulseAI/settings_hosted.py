"""Settings for the public copy of the demo: settings_demo.py, made safe for the internet.

The host may start several copies of the site, each with its own temporary disk. So logins are kept in
signed cookies, and the database holds nothing but the demo account.
"""

import os
import tempfile
from pathlib import Path

if not os.environ.get("DJANGO_SECRET_KEY"):
    raise RuntimeError("Set DJANGO_SECRET_KEY: the public demo must not use the key written in settings_demo.py")

from .settings_demo import *  # noqa: E402, F403

DEBUG = False
DEMO_HOSTED = True  # no sign up and no admin pages, see demo.py
ALLOWED_HOSTS = [".vercel.app"]
# A new folder for each process: two copies that start together must not create the same database file.
_FOLDER = Path(tempfile.mkdtemp(prefix="pulseai-demo-"))
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": _FOLDER / "demo.sqlite3"}}
SESSION_ENGINE = "django.contrib.sessions.backends.signed_cookies"
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
