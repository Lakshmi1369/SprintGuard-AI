from datetime import date, timedelta
from math import ceil
from typing import Any, Sequence


def analyze_project(
    project: Any, tasks: Sequence[Any], bugs: Sequence[Any], today: date | None = None
) -> dict[str, Any]:
    today = today or date.today()
    total_tasks = len(tasks)
    completed_tasks = sum(task.status == "Done" for task in tasks)
    remaining_tasks = total_tasks - completed_tasks
    completion_rate = completed_tasks / total_tasks if total_tasks else 0.0
    days_remaining = (project.deadline - today).days
    elapsed_days = max(1, (today - project.start_date).days)
    velocity = completed_tasks / elapsed_days
    projected_days = ceil(remaining_tasks / velocity) if velocity > 0 else None
    predicted_finish = (
        today + timedelta(days=projected_days) if projected_days is not None else None
    )
    predicted_delay = (
        0
        if remaining_tasks == 0
        else max(0, (predicted_finish - project.deadline).days)
        if predicted_finish is not None
        else None
    )

    open_bugs = [bug for bug in bugs if bug.status not in {"Resolved", "Closed"}]
    open_bug_count = len(open_bugs)
    high_severity_bugs = sum(bug.severity == "High" for bug in open_bugs)
    forecast_cost = sum(task.actual_cost + (task.estimated_cost if task.status != "Done" else 0) for task in tasks)
    cost_overrun = max(0.0, forecast_cost - project.budget)
    cost_overrun_pct = cost_overrun / project.budget if project.budget > 0 else 0.0

    project_days = max(1, (project.deadline - project.start_date).days)
    expected_completion = min(1.0, max(0.0, (today - project.start_date).days / project_days))
    progress_gap = max(0.0, expected_completion - completion_rate)

    schedule_points = (
        30 if predicted_delay is None or predicted_delay > 7
        else 20 if predicted_delay > 0
        else 10 if days_remaining < 0 and remaining_tasks > 0
        else 0
    )
    progress_points = min(25, round(progress_gap * 50))
    bug_points = min(20, open_bug_count // 2 + high_severity_bugs * 2)
    cost_points = min(25, round(cost_overrun_pct * 100))
    risk_score = min(100, schedule_points + progress_points + bug_points + cost_points)
    if completed_tasks == 0:
        risk_score = max(60, risk_score)
    risk_level = "High" if risk_score >= 60 else "Medium" if risk_score >= 30 else "Low"

    risk_factors: list[str] = []
    if completed_tasks == 0:
        risk_factors.append("No tasks have been completed, so delivery cannot be shown as on track.")
    elif predicted_delay is None:
        risk_factors.append("Delivery pace is not available because task progress is too limited.")
    elif predicted_delay > 7:
        risk_factors.append(f"The current pace is projected to miss the deadline by {predicted_delay} days.")
    elif predicted_delay > 0:
        risk_factors.append(f"The current pace is projected to miss the deadline by {predicted_delay} day.")

    if progress_gap >= 0.15:
        risk_factors.append(f"Task completion is {progress_gap:.0%} behind the expected pace.")
    if open_bug_count > 0:
        risk_factors.append(
            f"{open_bug_count} bug(s) remain open"
            + (f", including {high_severity_bugs} high-severity bug(s)." if high_severity_bugs else ".")
        )
    if cost_overrun > 0:
        risk_factors.append(
            f"The forecast is {cost_overrun:,.0f} over budget "
            f"({cost_overrun_pct:.0%} above the budget)."
        )
    if not risk_factors:
        risk_factors.append("No major schedule, progress, quality, or budget risk is currently detected.")

    current_week = today - timedelta(days=6)
    previous_week = today - timedelta(days=13)
    recent_bugs = sum(current_week <= bug.created_at.date() <= today for bug in bugs)
    previous_bugs = sum(previous_week <= bug.created_at.date() < current_week for bug in bugs)

    return {
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "remaining_tasks": remaining_tasks,
        "completion_rate": completion_rate,
        "days_remaining": days_remaining,
        "velocity_per_day": velocity,
        "projected_days": projected_days,
        "predicted_days": projected_days,
        "predicted_finish": predicted_finish,
        "predicted_delay": predicted_delay,
        "open_bugs": open_bug_count,
        "high_severity_bugs": high_severity_bugs,
        "recent_bugs": recent_bugs,
        "previous_bugs": previous_bugs,
        "bug_trend_change": recent_bugs - previous_bugs,
        "forecast_cost": forecast_cost,
        "cost_overrun": cost_overrun,
        "cost_overrun_pct": cost_overrun_pct,
        "risk_score": risk_score,
        "risk_level": risk_level,
        "risk_breakdown": {
            "Schedule": schedule_points,
            "Task progress": progress_points,
            "Open bugs": bug_points,
            "Budget": cost_points,
        },
        "risk_factors": risk_factors,
    }


def recommendations(project: Any, metrics: dict[str, Any]) -> list[str]:
    suggestions: list[str] = []
    if metrics["predicted_delay"] is None:
        suggestions.append("Add or complete tasks so delivery pace can be estimated.")
    elif metrics["predicted_delay"] > 0:
        suggestions.append(
            f"Review scope and blockers: current pace projects about "
            f"{metrics['predicted_delay']} day(s) beyond the deadline."
        )
    if metrics["open_bugs"] >= 5 or metrics["high_severity_bugs"] > 0:
        suggestions.append(
            f"Reserve bug-fix capacity; {metrics['open_bugs']} bugs remain open, "
            f"including {metrics['high_severity_bugs']} high-severity."
        )
    if metrics["cost_overrun"] > 0:
        suggestions.append(
            f"Review estimates and spending; forecast exceeds budget by "
            f"{metrics['cost_overrun']:,.0f}."
        )
    if metrics["bug_trend_change"] > 0:
        suggestions.append("Bug intake increased this week; add a focused regression-testing pass.")
    if not suggestions:
        suggestions.append("Keep the current delivery cadence and review progress at the next sprint check-in.")
    return suggestions


def assistant_reply(question: str, project_name: str, metrics: dict[str, Any]) -> str:
    query = question.lower()
    if any(word in query for word in ("delay", "deadline", "late", "delivery")):
        if metrics["predicted_delay"] is None:
            return f"{project_name}: there is not enough completed-task history to estimate delivery yet."
        if metrics["predicted_delay"] == 0:
            return (
                f"{project_name}: current pace projects delivery by "
                f"{metrics['predicted_finish']:%b %d, %Y}, within the deadline."
            )
        return (
            f"{project_name}: current pace projects about {metrics['predicted_delay']} "
            f"day(s) late (estimated finish {metrics['predicted_finish']:%b %d, %Y}). "
            "This is a simple trend estimate, not a trained ML prediction."
        )
    if any(word in query for word in ("bug", "defect", "quality")):
        direction = "up" if metrics["bug_trend_change"] > 0 else "down" if metrics["bug_trend_change"] < 0 else "unchanged"
        return (
            f"{project_name} has {metrics['open_bugs']} open bug(s), including "
            f"{metrics['high_severity_bugs']} high-severity. New bug intake is {direction} "
            "compared with the previous 7-day period."
        )
    if any(word in query for word in ("cost", "budget", "spend")):
        return (
            f"{project_name}: forecast cost is {metrics['forecast_cost']:,.0f} against "
            f"a budget of {project.budget:,.0f}; forecast overrun is "
            f"{metrics['cost_overrun']:,.0f}."
        )
    return (
        f"{project_name} is at {metrics['completion_rate']:.0%} task completion with "
        f"{metrics['risk_level'].lower()} risk ({metrics['risk_score']}/100). "
        f"There are {metrics['remaining_tasks']} task(s) remaining and "
        f"{metrics['open_bugs']} open bug(s)."
    )
