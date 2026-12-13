# Security findings (baseline)

Found by a read-only scan of tracked files at tag `baseline`, excluding `DamageDetectionAnalysis/Damage_Detection_ML/`.
**Values are intentionally not recorded here.**

| File:line | Type | Status | Planned fix |
|---|---|---|---|
| `WebApp/PulseAI/PulseAI/settings.py:28` | Django `SECRET_KEY` hardcoded | **removed from code**; read from `DJANGO_SECRET_KEY`. Old value is in git history | Account owner sets a new key |
| `CitizenCaseAnalysis/Agent_Creation.sql:5` | Probable API key (non-empty, 39 chars) | **replaced with a placeholder**. Old value is in git history | Account owner must rotate the key |
| `TweetsClassification/Flink_Queries.sql:5` | Short `api-key` value | checked: a placeholder, not a real credential | None |
| `WebApp/PulseAI/db.sqlite3` | Database file tracked, with 2 `auth_user` rows | present at baseline (untracked in step 0 by `4cdf0e2`, still in history) | Keep out of git (now in `.gitignore`); change those passwords if the accounts are real |

## Notes

- These items are in the git history inherited with the fork. We are **not** rewriting history, so they stay
  recoverable from old commits; rotating the credentials is the effective remedy.
- `db.sqlite3` was tracked at baseline. It holds 2 `auth_user` rows; their contents are deliberately not shown here.
- Python publishers and agent tools already read credentials from environment variables; no action needed there.
