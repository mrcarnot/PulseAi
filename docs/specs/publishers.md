# Kafka publishers

`TweetsClassification/publish_tweets.py` and `SensorsAnomalyDetection/publish_sensor_data.py`.
Read from the code; not yet run.

## `to_dict(obj, ctx) -> dict` (the same in both files)

**requires**: `obj` is a `dict` that matches the file's JSON schema:

- tweets: only `tweet_content` (string) is allowed;
- sensors: `summed_ts` (number) is required; `event_location` (string or null), `reading_value`
  (number or null) and `sensor_id` (string or null) are optional; nothing else is allowed.

**effects**: returns `obj` itself, unchanged. Does not use `ctx`.

The schema is enforced by `JSONSerializer`, not by `to_dict`.

## Known gaps

- Both files connect to the schema registry and publish a message as soon as they are imported, so
  `to_dict` cannot be tested by itself.
- Missing environment variables are not checked; the failure appears later and is less clear.
