"""Recommend one next step for a synthetic capacity checkpoint."""
from contract import validate


def recommend(state, resize_minutes, review_minutes, cut=None):
    validate(state, resize_minutes, review_minutes, cut)
    status, storage, burst, storage_rate, burst_rate = state
    # The legacy preview checks only the most visible reserve and treats a
    # nominal resize duration as the entire decision window.
    if storage > storage_rate * resize_minutes:
        return "RESIZE"
    return "NO_FEASIBLE_ACTION"
