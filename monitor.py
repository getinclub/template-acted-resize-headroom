"""Compare the same incident checkpoints without applying any action."""
from planner import recommend

INITIAL = ("MODIFYING", 40, 26, 4, 3)
STILL_MODIFYING = ("MODIFYING", 28, 16, 1, 1)
AFTER_AVAILABLE = ("AVAILABLE", 28, 16, 1, 1)
RESIZE_MINUTES = 5
REVIEW_MINUTES = 6
AUTHORIZED_CUT = (2, 1, 1)

if __name__ == "__main__":
    checks = (
        ("Initial snapshot; estimate elapsed", INITIAL, AUTHORIZED_CUT, "CUT_THEN_RECHECK"),
        ("Review A (hypothetical); provider still MODIFYING", STILL_MODIFYING, None, "WAIT_FOR_AVAILABLE"),
        ("Review B (narrative follow-up); provider confirmed AVAILABLE", AFTER_AVAILABLE, None, "RESIZE"),
    )
    for stage, state, cut, expected in checks:
        action = recommend(state, RESIZE_MINUTES, REVIEW_MINUTES, cut)
        print(f"{stage}: {action} | expected {expected} | {'MATCH' if action == expected else 'MISMATCH'}")
