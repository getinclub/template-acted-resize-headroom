# The Resize That Would Not Start

A synthetic testing-service incident has two dwindling reserves: available storage and disk burst credits. A previous operation is still modifying the same resource. The old preview proposes a resize based on the storage reserve alone, even though the confirmed provider status forbids starting it. A separately authorized load cut may buy time without starting another provider operation.

Repair only `recommend` in `planner.py`. Keep the validator, fixtures, monitor and tests unchanged. Use Python 3.11+ standard library only.

```sh
python monitor.py
python -m unittest discover -v
```

The monitor is informational. Unit tests are the local acceptance gate. If submitting as a PR, include the reproduced output and explain how you separate time-to-exhaustion from permission to start.

## Exact API and input rules

`recommend(state, resize_minutes, review_minutes, cut=None) -> str`

- State is an exact built-in tuple `(status, storage_free, burst_left, storage_burn, burst_burn)`. Status is exact uppercase str `AVAILABLE` or `MODIFYING`, a confirmed input for the same resource. Both reserves and their burn rates are exact built-in ints in 0..1,000,000,000, measured in synthetic units and units/minute, respectively. No conversions between the two reserves. A zero burn rate is valid, not a division error.
- Resize duration and review duration are each exact built-in ints in 1..1,440 minutes. Review is the next decision horizon, **not** a predicted unlock. An elapsed estimate never substitutes for confirmed provider status.
- Cut is `None` or an exact tuple `(delay, reduced_storage_burn, reduced_burst_burn)`. Delay is an exact int in 0..1,440; reduced rates are exact ints from zero through their respective original rates. The cut is authorized in advance, takes effect at the end of its delay, and does not change provider status or add missing headroom. A no-op cut is valid but cannot improve survival.
- Validate all arguments, including an unused cut or review value, before making any recommendation. Booleans, floats, subclasses and coercions are not accepted. Any invalid input raises `ValueError`; message text and validation order are not specified.

## Capacity model

Each reserve decreases linearly at its own nonnegative rate. A cut keeps the original rates through its delay and uses the reduced rates after it takes effect. No credit refill, workload rebound or partial resize benefit is modeled. A path survives only if **both reserves are strictly positive** at the start, at a cut boundary if applicable, and at the inclusive end of the path. Exact equality with required headroom fails. With nonnegative rates, a positive ending reserve ensures earlier points on that path were positive too. Never add the two headrooms or divide by burn rates.

## Exact decision order

| Confirmed status | First preference | Next if first fails |
| --- | --- | --- |
| `AVAILABLE` | Return `RESIZE` if uncut reserves survive `resize_minutes`. Ignore cut and review for feasibility after validation. | If a cut is provided and both reserves survive its delay and then another `resize_minutes` at the reduced rates, return `CUT_THEN_RECHECK`. Otherwise `NO_FEASIBLE_ACTION`. |
| `MODIFYING` | Never return `RESIZE`. Return `WAIT_FOR_AVAILABLE` if uncut reserves survive `review_minutes + resize_minutes`. | If a cut is provided with delay **at most** `review_minutes`, and both reserves survive until `review_minutes + resize_minutes` under the piecewise rates, return `CUT_THEN_RECHECK`. Otherwise `NO_FEASIBLE_ACTION`. |

The review-plus-resize horizon preserves time for a possible later resize. It does not assume one can start after review. WAIT and CUT are next-step recommendations only: re-evaluate with new observed reserves, rates and status before considering the resize. `NO_FEASIBLE_ACTION` means the supplied choices cannot preserve the modeled reserves through the planned horizon. It does not claim there are no external options.

This is a pure decision function using frozen synthetic facts. It does not issue provider calls, delay itself, execute cuts, change a resource, infer real provider behavior, or authorize an operation in a real system.
