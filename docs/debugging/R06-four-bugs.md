# Debugging report: four bugs

Method for each: reproduce with a failing test, form a hypothesis about the cause, fix, keep the test.

## 1. Unreadable stock silently counted as zero (both allocation functions)

- **Reproduce:** `available_count: "three"`, need 1. The result reported 1 unmet and no error.
- **Cause:** `catch(Exception ex){}` around `Integer.parseInt` left the value at 0.
- **Fix:** catch `NumberFormatException` and throw `IllegalArgumentException` naming the field and entry.
- **Trade-off:** one bad row now fails the call. Sending too little because data was unreadable is worse.

## 2. Distance given as text crashed the allocation

- **Reproduce:** `distance_m: "1200"`.
- **Cause:** sorting parsed the value from text, but building the result cast it with `(Number)`, giving `ClassCastException`.
- **Fix:** parse it the same way in both places.

## 3. An unverified tweet still got ambulances

- **Reproduce:** `ai_analysis: "IGNORE"` with the text "building collapsed ... send rescue": level HIGH, dispatch.
- **Hypothesis:** `tweet_unverified_guard` should have stopped it.
- **Cause:** `ignore()` does not cancel other rules; a decision is "ignored" only if nothing else fired. The
  existing test used a tweet with no emergency words, so it passed.
- **Fix:** the four tweet response rules now require `ai_analysis starts_with "VERIFIED"`. The language is unchanged.

## 4. One odd alert broke the whole activity feed

- **Reproduce:** `alert_info_json = "[1]"`.
- **Cause:** `format_alert_text` assumed the JSON value was an object and called `.get` on it.
- **Fix:** show the stored text when the value is not an object.

## Tests

`AllocationRegressionTest.java`, `PulseRules/tests/test_unverified_tweets.py`, `pulseaiapp/test_regressions.py`.
