"""Pure transformations of API data; never retain raw backup messages."""

from datetime import datetime

ACTIVE_STATES = {"pending", "preparing", "processing", "ending"}
FINAL_STATES = {"finished", "finished_unclean", "canceled"}


def timestamp(value) -> datetime | None:
    """Return only timezone-aware ISO timestamps."""
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else None


def summarize_backups(operations: list[dict]) -> dict[str, dict]:
    """Discover repositories from all operations; summarize backup jobs only."""
    repositories: dict[str, list[dict]] = {}
    for operation in operations:
        repository = operation.get("id_repository")
        if isinstance(repository, bool) or not isinstance(repository, int):
            continue
        jobs = repositories.setdefault(str(repository), [])
        if operation.get("type") == "backup":
            jobs.append(operation)

    def newest(jobs, field):
        dated = [(date, job) for job in jobs if (date := timestamp(job.get(field)))]
        return max(dated, key=lambda pair: pair[0])[1] if dated else None

    result = {}
    for repository, jobs in repositories.items():
        latest = newest(jobs, "started_at")
        completed = [
            j for j in jobs if j.get("state") in FINAL_STATES or timestamp(j.get("ended_at"))
        ]
        last_completed = newest(completed, "ended_at")
        successful = newest([j for j in jobs if j.get("state") == "finished"], "ended_at")
        result[repository] = {
            "running": sum(j.get("state") in ACTIVE_STATES for j in jobs),
            "state": latest.get("state") if latest else None,
            "started_at": timestamp(latest.get("started_at")) if latest else None,
            "last_success": timestamp(successful.get("ended_at")) if successful else None,
            "problem": (
                last_completed.get("state") != "finished"
                if last_completed and last_completed.get("state") in FINAL_STATES
                else None
            ),
        }
    return result


def uptime_seconds(data: dict) -> int | None:
    """Combine the duration components exposed by KeyHelp."""
    meta = data.get("meta")
    uptime = meta.get("uptime") if isinstance(meta, dict) else None
    if not isinstance(uptime, dict) or not uptime:
        return None
    values = [uptime.get(key, 0) for key in ("days", "hours", "minutes", "seconds")]
    if not all(isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0 for v in values):
        return None
    return int(sum(v * factor for v, factor in zip(values, (86400, 3600, 60, 1), strict=True)))
