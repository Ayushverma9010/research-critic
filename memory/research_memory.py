"""Research memory — track user beliefs across sessions."""

import json
from datetime import datetime, timezone

from config import MEMORY_FILE


def _load() -> dict:
    if not MEMORY_FILE.exists():
        return {"beliefs": []}
    try:
        return json.loads(MEMORY_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {"beliefs": []}


def _save(data: dict) -> None:
    MEMORY_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def get_memory_context(limit: int = 5) -> str:
    data = _load()
    beliefs = data.get("beliefs", [])[-limit:]
    if not beliefs:
        return ""
    lines = ["## Prior beliefs from this user"]
    for entry in beliefs:
        lines.append(
            f"- ({entry.get('date', '?')[:10]}) Claim: \"{entry.get('claim', '')}\" "
            f"→ Belief: {entry.get('belief_summary', '')} "
            f"[{entry.get('confidence', 'unknown')}]"
        )
    lines.append(
        "\nIf new evidence weakens or strengthens a prior belief, explicitly note the update."
    )
    return "\n".join(lines)


def record_belief(
    claim: str,
    belief_summary: str,
    confidence: str,
    *,
    update_note: str = "",
) -> None:
    data = _load()
    data.setdefault("beliefs", []).append(
        {
            "date": datetime.now(timezone.utc).isoformat(),
            "claim": claim[:500],
            "belief_summary": belief_summary[:800],
            "confidence": confidence,
            "update_note": update_note[:500],
        }
    )
    data["beliefs"] = data["beliefs"][-50:]
    _save(data)


def clear_memory() -> None:
    _save({"beliefs": []})
