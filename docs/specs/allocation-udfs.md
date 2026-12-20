# Allocation UDFs

`CitizenCaseAnalysis/UDF_Utility/pulseaiudf/`. Shared implementation: `Allocator`. Tested by the JUnit tests in `tests/`.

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

**throws** `IllegalArgumentException` if a stock count cannot be read as a whole number, if a supported
resource has a `null` or negative need, or if `distance_m` of an allocated entry is not a number >= 0.

## Abstract data types

| Type | Represents | Rep invariant |
|---|---|---|
| `Allocation` | some units of one stock entry sent for one resource | resource not null; `0 < amount <= available`; `distanceM >= 0` |
| `AllocationPlan` | what to send, and what is still missing | every allocation is for a requested resource; `unmet` values `> 0`; per resource, allocated + unmet = requested |

Both are immutable and check the invariant in their constructor, so an invalid value cannot exist.

## Known gaps

- A missing `distance_m` counts as distance 0, so the entry is treated as the nearest.
- An unsupported resource (for example a misspelled one) is dropped with no warning.
- A SQL `NULL` argument is not handled.
