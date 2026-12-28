"""Settings for the local demo: the normal site, with sample data instead of BigQuery.

Used only by run_demo.py. The deployed site uses settings.py, which never turns the demo on.
"""

import os

# settings.py refuses to start without a key. This one protects nothing: the demo is local only.
os.environ.setdefault("DJANGO_SECRET_KEY", "local-demo-only-not-a-secret")

from .settings import *  # noqa: E402, F403
from .settings import BASE_DIR, MIDDLEWARE  # noqa: E402

DEMO_MODE = True
ALLOWED_HOSTS = ["127.0.0.1", "localhost"]
CSRF_TRUSTED_ORIGINS = []
MIDDLEWARE = [*MIDDLEWARE, "pulseaiapp.demo.DemoMiddleware"]

# A separate database file, so the demo never touches db.sqlite3. tmp/ is ignored by git.
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "tmp" / "demo.sqlite3"}}
