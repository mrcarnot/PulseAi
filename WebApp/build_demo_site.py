"""Collect the files of the public demo in WebApp/tmp/demo-site, ready for `vercel deploy`.

Only the listed files are copied, so .env files, databases and the rest of the repository stay here.
"""

import json
import os
import secrets
import shutil
import subprocess
import sys
from pathlib import Path

WEB = Path(__file__).resolve().parent
APP = WEB / "PulseAI"
RULES = WEB.parent / "PulseRules"
SITE = WEB / "tmp" / "demo-site"
SKIP = shutil.ignore_patterns("__pycache__", "*.pyc", "test*.py", "static")

INDEX = '''"""Entry point on the host."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["DJANGO_SETTINGS_MODULE"] = "PulseAI.settings_hosted"

from run_demo import prepare  # noqa: E402

prepare()

from django.core.wsgi import get_wsgi_application  # noqa: E402

app = get_wsgi_application()
'''


def main() -> None:
    SITE.mkdir(parents=True, exist_ok=True)
    for name in ["PulseAI", "pulseaiapp", "PulseRules", "api", "public"]:
        shutil.rmtree(SITE / name, ignore_errors=True)  # .vercel, which links to the project, is kept
    shutil.copytree(APP / "PulseAI", SITE / "PulseAI", ignore=SKIP)
    shutil.copytree(APP / "pulseaiapp", SITE / "pulseaiapp", ignore=SKIP)
    shutil.copytree(RULES / "pulserules", SITE / "PulseRules" / "pulserules", ignore=SKIP)
    shutil.copytree(RULES / "rules", SITE / "PulseRules" / "rules")
    shutil.copy(APP / "run_demo.py", SITE)
    needed = [line for line in (APP / "requirements.txt").read_text().splitlines() if line.strip() != "gunicorn"]
    (SITE / "requirements.txt").write_text("\n".join(needed) + "\n")
    (SITE / "api").mkdir()
    (SITE / "api" / "index.py").write_text(INDEX)
    (SITE / "vercel.json").write_text(json.dumps({
        "framework": None,
        "buildCommand": "",
        "outputDirectory": "public",
        "rewrites": [{"source": "/(.*)", "destination": "/api/index"}],
    }, indent=2))
    # styles and pictures are served by the host itself from public/
    code = ("import django; from django.conf import settings; "
            f"settings.STATIC_ROOT = {str(SITE / 'public' / 'static')!r}; django.setup(); "
            "from django.core.management import call_command; "
            "call_command('collectstatic', interactive=False, verbosity=0, ignore_patterns=['admin'])")
    subprocess.run([sys.executable, "-c", code], cwd=APP, check=True, env={
        **os.environ, "DJANGO_SETTINGS_MODULE": "PulseAI.settings_hosted", "DJANGO_SECRET_KEY": secrets.token_hex(32)})
    print(SITE)


if __name__ == "__main__":
    main()
