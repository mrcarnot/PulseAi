# Local demo

Runs the website on your own computer with sample data. No Google account or cloud service is needed.

**Windows:** double-click `WebApp/start-demo.bat`. The first run installs the libraries, so it needs internet.

**Other systems**, from `WebApp/PulseAI/`:

```
pip install -r requirements.txt
python run_demo.py
```

Log in with `demo` / `demo-pass`, then open Activity Feed, Cases and Damage Analysis.
Before a presentation, run `python run_demo.py --check`: it loads every page once and reports.

| Real | Sample |
|---|---|
| The Django site, `triage.py`, PulseRules and `pulse.rules` | The alerts and cases |
| Every triage level and action, computed on each page load | The analysis and damage reports, and the drawings |

- To show that rules are data: in `PulseRules/rules/pulse.rules`, change both `500`s (in `sensor_extreme` and
  `sensor_elevated`) to `600` and restart the demo. The first alert goes from CRITICAL to HIGH. Change them back after.
- The AI chat is switched off, because it needs the cloud agents.
- The pages load styles and scripts from the internet, so without a connection they look plain and the
  "Show Analysis" buttons do not work.

## Public copy: https://pulseai-demo.vercel.app

`python WebApp/build_demo_site.py` (inside `.venv`) collects only the files the demo needs in `WebApp/tmp/demo-site`.
Run `vercel deploy --prod` from there. `settings_hosted.py` makes it safe for the internet: no debug pages, no sign up,
no admin pages, and a secret key that comes from the host (`DJANGO_SECRET_KEY`).
