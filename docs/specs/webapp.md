# Web app

`WebApp/PulseAI/pulseaiapp/`.

## triage.py

Policy: triage is advice shown beside the data and must never break a page.

### `find_rules_dir(explicit=None) -> Path | None`

**effects**: looks in `explicit`, else in `PULSERULES_DIR`, else in the `PulseRules` folder beside any
parent folder. Returns the first folder holding `pulserules/` and `rules/pulse.rules`, or `None`.
A path given by `explicit` or the variable is the only one tried.

### `get_engine(rules_dir=None) -> RuleEngine | None`

**effects**: returns an engine, or `None` (and logs why) if it cannot be built. The result, including
`None`, is remembered for the last `rules_dir` used.

### `triage_event`, `triage_trigger_row`, `triage_case_row` `(data, engine=None) -> Triage | None`

**requires**: `data` is a mapping.

**effects**: returns the decision as an immutable `Triage`, or `None` (and logs why) if there is no
engine or the data cannot be processed. Does not change `data`. `triage_trigger_row` expects a row of
`emergency_triggers`; `triage_case_row` a row of `citizen_raised_cases`.

### `Triage.summary() -> str`

**effects**: `"IGNORED | no response needed"` if ignored. Otherwise the level (or `NO LEVEL`),
followed by ` | ` and the actions joined with `; ` if there are any.

### `format_alert_text(row) -> str`

**requires**: `row["alert_info_json"]`, if present, is text holding a JSON **object**, or is not JSON.

**effects**: for `TWEET_INC_ALERT`, text with the AI analysis and the tweet (`original_tweet`, else
`tweet_content`); for other origins, text with location and reading. If the value is not JSON, returns
it as text (`""` if absent). Does not change `row`.

### `annotate_alert(row) -> dict` and `annotate_case(row) -> dict`

**effects**: a copy of `row` with `triage` added (may be `None`). `annotate_alert` also replaces
`alert_info_json` with the display text. `row` is not changed.

## views.py

Each function takes a Django request and returns a response. BigQuery tables named below must exist.

| View | requires | effects |
|---|---|---|
| `handleLogin` | - | On POST with correct credentials, logs in and redirects to the main page. Otherwise shows the login page, with an error message after a failed POST. |
| `handleSignup` | On POST: `email` present with a part before `@` that no user has as username; `fullname` not blank; `password` present | Creates a user (username = part before `@`, first two words of `fullname` as names). Always redirects to the login page. |
| `handleLogout` | - | Logs out if logged in. Redirects to the main page. |
| `mainpage` | - | Shows the main page, noting whether the user is an agent. |
| `chat` | - | Shows the chat page to a logged-in user, otherwise redirects to login. |
| `activityFeed` | - | Shows every alert, newest first, each passed through `annotate_alert`. |
| `cases` | `case_id` values contain no `"` or `\` | Shows every case with its analysis (or none) and triage. |
| `damageAnalysis` | - | Shows every damage analysis row. |

## demo.py

### `DemoClient.query(sql, job_config=None)`

**requires**: `sql` is one of the queries in `views.py`; for the analysis query, the case id is the first query parameter.

**effects**: returns an object whose `result()` gives new sample rows, so changing them does not change the sample.
Throws `ValueError` for any other table. `views.py` uses it only when the setting `DEMO_MODE` is true, which
`settings.py` never sets.

## Known gaps

- `format_alert_text` throws `AttributeError` for valid JSON that is not an object, such as `[1]` or
  `5`. `annotate_alert` then fails too, so one bad row breaks the whole activity feed, which goes
  against the policy above. Confirmed by running it.
- `handleSignup` with a blank `fullname` fails after the user has already been created. A missing
  email or a repeated username also fails with a server error.
- `cases` puts `case_id` straight into the SQL text, and runs one query per case.
- `activityFeed`, `cases` and `damageAnalysis` do not require login.
