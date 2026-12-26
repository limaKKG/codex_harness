"""Opt-in rendering of an already authorized native claim."""

from .guide import guide_metadata


def briefing(packet):
    """Keep the original ledger and full claim intact. Include each guide's text once."""
    task = {key: value for key, value in packet["task"].items()
            if key not in {"cwd", "base", "agent", "skill_guidance"}}
    workflow = (
        "Use this cwd and the pinned instructions below. Read assigned skills and dependency handoffs. "
        "Group related reads into one call focused on the affected code and tests. "
    )
    if task["mode"] == "write":
        workflow += (
            "For a small change, make a minimal edit and run the required checks plus focused edge cases "
            "together when practical. Keep output concise, inspect failures and verify the diff. "
        )
    else:
        workflow += "Remain read-only. Group independent probes when practical. "
    return {
        "cwd": packet["cwd"], "base": packet["base"], "native_agent_id": packet["native_agent_id"],
        "task": task, "workflow": workflow + "Report observed evidence against each criterion and any gaps.",
        "dependency_handoffs": packet["dependency_handoffs"], "skill_guidance": packet["skill_guidance"],
        "project_guide": guide_metadata(packet["project_guide"]),
        "scoped_guides": [guide_metadata(guide) for guide in packet["scoped_guides"]],
        "instructions": packet["instructions"],
    }
