from app.risk_engine.engine import SEVERITY_ORDER


def compare(current, previous, observed=(), first_seen=None, current_at=None):
    earlier = {item["fingerprint"]: item for item in previous}
    now = {item["fingerprint"]: item for item in current}
    older = set(observed)
    first_seen = first_seen or {}
    changes = []
    for key in sorted(now.keys() | earlier.keys()):
        before, after = earlier.get(key), now.get(key)
        if before is None:
            transition = "REGRESSED" if key in older else "NEW"
        elif after is None:
            transition = "NOT_OBSERVED"
        else:
            transition = "PERSISTING"
        old_level = before["severity"] if before else None
        new_level = after["severity"] if after else None
        movement = None
        if old_level and new_level:
            if "UNKNOWN" in {old_level, new_level}:
                movement = "UNKNOWN"
            elif SEVERITY_ORDER[new_level] > SEVERITY_ORDER[old_level]:
                movement = "INCREASED"
            elif SEVERITY_ORDER[new_level] < SEVERITY_ORDER[old_level]:
                movement = "DECREASED"
            else:
                movement = "UNCHANGED"
        observed_since = first_seen.get(key)
        changes.append(
            {
                "fingerprint": key,
                "title": (after or before)["title"],
                "transition": transition,
                "previous_severity": old_level,
                "current_severity": new_level,
                "severity_change": movement,
                "resolution": "UNKNOWN",
                "first_seen_at": observed_since.isoformat() + "Z"
                if observed_since
                else None,
                "observed_days": (current_at - observed_since).days
                if current_at and observed_since
                else None,
                "current_finding_id": after["finding_id"] if after else None,
                "previous_finding_id": before["finding_id"] if before else None,
            }
        )
    return changes
