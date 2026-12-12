# Allocation UDFs

`CitizenCaseAnalysis/UDF_Utility/pulseaiudf/`. Read from the code; not yet run.

The two functions share one algorithm with different names:

| | `AllocateFromAssetsFunction` | `AllocateFromInventoryFunction` |
|---|---|---|
| Type key | `asset_type` | `item_type` |
| Id key | `asset_id` | `item_id` |
| Stock key | `available_count` | `available_qty` |
| Supported resources (resource: type) | `ambulances: ambulance`, `fire_trucks: fire_truck`, `doctors: doctor`, `nurses: nurse`, `beds: hospital_bed` | `water_bottles: water_bottle`, `blankets: blanket` |

## `String eval(String stockJson, String forecastJson)`

**requires**

- `stockJson` is a JSON array of objects. Each has a string type key, an id key, a stock key holding a
  whole number >= 0, and `distance_m`, a number >= 0.
- `forecastJson` is a JSON object mapping resource names to whole numbers >= 0.

**effects**

- Returns a JSON object `{"allocations": [...], "unmet": {...}}`. Changes nothing else.
- Each allocation has `resource`, the id key, the type key, `allocated` and `distance_m`.
- For every supported resource `r` with need `n`:
  - only stock of the type for `r` is used;
  - nearer stock is used up before farther stock is touched;
  - `0 < allocated <= stock of that entry`;
  - sum of `allocated` for `r` + `unmet[r]` (0 if absent) = `n`;
  - `unmet` holds `r` only if `unmet[r] > 0`.
- Resources that are not supported appear in neither `allocations` nor `unmet`.

**underdetermined**: which of two equally near entries is used first, and the order of keys in the
JSON objects.

## Known gaps

- Stock that cannot be read as a whole number counts as 0, silently (empty `catch`).
- `distance_m` given as a string is accepted while sorting but throws `ClassCastException` if that
  entry is allocated.
- A missing `distance_m` counts as distance 0, so the entry is treated as the nearest.
- An unsupported resource (for example a misspelled one) is dropped with no warning.
- A SQL `NULL` argument is not handled.
