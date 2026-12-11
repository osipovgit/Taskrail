"""The approved plan as the next stage reads it: decisions and tasks, no copied facts."""

from taskrail.core.paths import tool_paths

PLAN_FIELDS = ("decision", "summary", "proposed_change_files", "unverified")
# Parser locations, storage seals and the derived action have no role in the request.
HIDDEN_STEP_FIELDS = frozenset(("line", "action", "plan_reports_sha256"))
EMPTY = (None, "", [], {})


def plan_context(execution, state, roots):
    """Keep the approved decisions, not another role's coverage and copied facts."""
    plan = tool_paths(execution[1], roots)
    if plan is None:
        return None
    context = {key: plan[key] for key in PLAN_FIELDS if key in plan}
    if execution[0] == "plan-reviewer" and plan.get("finding_responses"):
        context["finding_responses"] = plan["finding_responses"]
    if plan.get("blocking_gaps"):
        context["blocking_gaps"] = plan["blocking_gaps"]
    named = labels(state.get("requirements", []))
    if plan.get("check_selections"):
        context["check_selections"] = [
            labelled_criteria(selection, named) for selection in plan["check_selections"]
        ]
    steps = plan.get("steps", [])
    context["steps"] = [step_context(step, named) for step in steps]
    return context


def labelled_criteria(entry, named):
    """Show check bindings with the same labels as the task, without changing stored IDs."""
    criteria = [named.get(name, name) for name in entry["criteria"]]
    return dict(entry, criteria=criteria)


def step_context(step, named):
    """A task as its implementer reads it: requirement labels, no plan line or empty fields."""
    shown = {key: entry for key, entry in step.items() if key not in HIDDEN_STEP_FIELDS}
    if "checks" in shown:
        shown["verify"] = shown.pop("checks")
    criteria = step.get("criteria", [])
    shown["criteria"] = [named.get(name, name) for name in criteria]
    scopes = step.get("scopes", [])
    shown["scopes"] = [labelled_scope(scope, named) for scope in scopes]
    return {key: entry for key, entry in shown.items() if entry not in EMPTY}


def labelled_scope(scope, named):
    """A scoped part of a requirement, named by its label."""
    return dict(scope, id=named.get(scope["id"], scope["id"]))


def labels(requirements):
    """Requirement ID -> the R<n> label the task shows."""
    numbered = enumerate(requirements, 1)
    return {entry["id"]: f"R{number}" for number, entry in numbered}


def diagnostic_changes(state, roots):
    """Changed source from read-only roles must remain visible to independent review."""
    readers = {
        stage["directory"]
        for stage in state.get("stages", [])
        if stage.get("role") in {"planner", "reviewer"}
    }
    effects = state.get("command_effects", [])
    receipts = [entry for entry in effects if entry["stage"] in readers]
    return tool_paths(receipts, roots)
