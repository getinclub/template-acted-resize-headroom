"""Input validation for synthetic capacity decisions."""

MAX_COUNTER = 1_000_000_000
MAX_MINUTES = 1_440


def bounded(value, low, high):
    return type(value) is int and low <= value <= high


def validate(state, resize_minutes, review_minutes, cut):
    if type(state) is not tuple or len(state) != 5:
        raise ValueError("invalid state tuple")
    status, storage, burst, storage_rate, burst_rate = state
    if type(status) is not str or status not in ("AVAILABLE", "MODIFYING"):
        raise ValueError("invalid provider status")
    if not all(bounded(x, 0, MAX_COUNTER) for x in state[1:]):
        raise ValueError("invalid resource counter or burn rate")
    if not all(bounded(m, 1, MAX_MINUTES) for m in (resize_minutes, review_minutes)):
        raise ValueError("invalid resize or review duration")
    if cut is not None:
        if type(cut) is not tuple or len(cut) != 3:
            raise ValueError("invalid cut tuple")
        delay, reduced_storage, reduced_burst = cut
        if (not bounded(delay, 0, MAX_MINUTES)
                or not bounded(reduced_storage, 0, storage_rate)
                or not bounded(reduced_burst, 0, burst_rate)):
            raise ValueError("invalid cut delay or reduced rate")
