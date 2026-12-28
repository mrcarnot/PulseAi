"""Run the website on this computer with sample data. No Google account is needed.

    python run_demo.py            start the site and open it in the browser
    python run_demo.py --check    load every page once, report, and exit
"""

import argparse
import os
import threading
import webbrowser

USERNAME = "demo"
PASSWORD = "demo-pass"  # public on purpose: this account can only read sample data
PAGES = {  # path: text that must be on the page
    "/": "Activity Feed",
    "/activityfeed/": "PulseRules triage: CRITICAL",
    "/cases/": "case-demo-001",
    "/damageanalysis/": "overlay.svg",
}


def prepare() -> None:
    """Create the demo database and its responder account if they do not exist yet."""
    import django
    from django.conf import settings

    settings.DATABASES["default"]["NAME"].parent.mkdir(exist_ok=True)
    django.setup()

    from django.contrib.auth.hashers import make_password
    from django.contrib.auth.models import User
    from django.core.management import call_command
    from pulseaiapp.models import PulseAIAgent

    call_command("migrate", verbosity=0)
    user, _ = User.objects.get_or_create(username=USERNAME, defaults={"first_name": "Demo"})
    # A fixed salt gives every copy of a hosted demo the same hash, so a login works on all of them.
    # Django replaces hashes with a salt under 22 characters at login, which would break that.
    user.password = make_password(PASSWORD, salt="pulseaidemopulseaidemo")
    user.save()
    PulseAIAgent.objects.get_or_create(agent_id=user.id, defaults={"first_name": "Demo"})


def check() -> int:
    """Log in and load every page. Returns the number of pages that failed."""
    from django.test import Client

    client = Client(headers={"host": "127.0.0.1"})
    login = client.post("/login/", {"username": USERNAME, "password": PASSWORD})
    failed = int(login.status_code != 302)
    print("login", "FAILED" if failed else "ok")
    for path, expected in PAGES.items():
        response = client.get(path)
        html = response.content.decode()
        ok = response.status_code == 200 and expected in html and "DEMO: sample data" in html
        failed += not ok
        print(path, "ok" if ok else "FAILED")
    return failed


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the PulseAI website with sample data.")
    parser.add_argument("--check", action="store_true", help="load every page once and exit")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()

    os.environ["DJANGO_SETTINGS_MODULE"] = "PulseAI.settings_demo"
    prepare()
    if args.check:
        return 1 if check() else 0

    from django.core.management import call_command

    url = f"http://127.0.0.1:{args.port}/login/"
    print(f"\n  Open  {url}\n  Login {USERNAME} / {PASSWORD}\n  Stop  Ctrl+C\n", flush=True)
    if not args.no_browser:
        threading.Timer(2, webbrowser.open, [url]).start()
    call_command("runserver", f"127.0.0.1:{args.port}", use_reloader=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
