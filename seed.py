import random
from datetime import date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from models import Bug, Project, Task


def seed_demo_data(session: Session) -> bool:
    if session.scalar(select(Project.id).limit(1)) is not None:
        return False

    today = date.today()
    rng = random.Random(42)
    samples = [
        ("Payments Platform", "Northwind", 100, 45, 30, 10, 80000),
        ("Customer Portal", "Contoso", 36, 22, 8, 24, 45000),
        ("Mobile App Refresh", "Fabrikam", 24, 18, 5, 7, 32000),
    ]

    for project_index, (name, client, task_count, completed_count, bug_count, due_days, budget) in enumerate(samples):
        project = Project(
            name=name,
            client=client,
            description="Sample project data for exploring SprintGuard risk and delivery insights.",
            start_date=today - timedelta(days=30 + project_index * 5),
            deadline=today + timedelta(days=due_days),
            budget=budget,
        )
        session.add(project)
        session.flush()

        for task_index in range(task_count):
            is_done = task_index < completed_count
            estimated_cost = float(rng.randint(300, 1200))
            session.add(
                Task(
                    project_id=project.id,
                    title=f"Work item {task_index + 1:03d}",
                    sprint=f"Sprint {task_index // 10 + 1}",
                    status="Done" if is_done else ("In Progress" if task_index % 4 == 0 else "To Do"),
                    priority=("High", "Medium", "Low")[task_index % 3],
                    estimate_hours=float(rng.choice((4, 8, 12, 16))),
                    estimated_cost=estimated_cost,
                    actual_cost=estimated_cost * rng.uniform(0.8, 1.2) if is_done else 0,
                    due_date=today + timedelta(days=rng.randint(1, max(due_days, 2))),
                )
            )

        for bug_index in range(bug_count):
            age_days = rng.randint(0, 20)
            resolved = bug_index % 5 == 0
            session.add(
                Bug(
                    project_id=project.id,
                    title=f"Sample defect {bug_index + 1:02d}",
                    severity=("High", "Medium", "Low")[bug_index % 3],
                    status="Resolved" if resolved else "Open",
                    created_at=datetime.combine(today - timedelta(days=age_days), datetime.min.time()),
                )
            )

    session.commit()
    return True
