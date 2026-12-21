from datetime import date, timedelta

import streamlit as st
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from analytics import analyze_project, assistant_reply, recommendations
from database import SessionLocal, init_db
from models import Bug, Project, Task
from seed import seed_demo_data


st.set_page_config(
    page_title="SprintGuard AI",
    page_icon=":material/shield:",
    layout="wide",
)

try:
    init_db()
except SQLAlchemyError as exc:
    st.error(f"Could not connect to the configured database: {exc}")
    st.info("For local evaluation, unset MySQL settings to use SQLite, or check your MySQL service and credentials.")
    st.stop()


def load_projects() -> list[Project]:
    with SessionLocal() as session:
        return list(session.scalars(select(Project).order_by(Project.name)).all())


def project_data(project_id: int) -> tuple[Project, list[Task], list[Bug]]:
    with SessionLocal() as session:
        project = session.get(Project, project_id)
        if project is None:
            raise ValueError(f"Project {project_id} was not found.")
        tasks = list(session.scalars(select(Task).where(Task.project_id == project_id).order_by(Task.id)).all())
        bugs = list(session.scalars(select(Bug).where(Bug.project_id == project_id).order_by(Bug.created_at.desc())).all())
        return project, tasks, bugs


def render_risk_badge(level: str) -> str:
    return {
        "High": ":red-badge[High risk]",
        "Medium": ":orange-badge[Medium risk]",
        "Low": ":green-badge[Low risk]",
    }[level]


def risk_status_summary(level: str) -> str:
    return {
        "High": "Needs attention now",
        "Medium": "Watch closely",
        "Low": "On track",
    }[level]


st.title("SprintGuard AI", icon=":material/shield:")
st.caption("Project delivery intelligence — spot schedule, quality, and budget risks early.")
projects = load_projects()

with st.sidebar:
    st.header("Workspace")
    page = st.radio("Navigate", ("Dashboard", "Projects", "Tasks", "Bugs", "Sprint insights", "AI assistant"))
    st.divider()
    if st.button("Load demo data", width="stretch"):
        with SessionLocal() as session:
            inserted = seed_demo_data(session)
        st.success("Demo projects loaded." if inserted else "Existing projects found; demo data was not added.")
        st.rerun()
    st.caption("Forecasts are explainable MVP trend estimates, not trained ML.")

if not projects:
    st.info("No projects yet. Choose **Load demo data** or create a project to get started.")

if page == "Dashboard":
    if projects:
        analyses = []
        for project in projects:
            project, tasks, bugs = project_data(project.id)
            analyses.append((project, analyze_project(project, tasks, bugs)))
        high_risk_count = sum(metrics["risk_level"] == "High" for _, metrics in analyses)
        all_tasks = sum(metrics["total_tasks"] for _, metrics in analyses)
        all_done = sum(metrics["completed_tasks"] for _, metrics in analyses)
        all_open_bugs = sum(metrics["open_bugs"] for _, metrics in analyses)

        st.subheader("At a glance")
        with st.container(horizontal=True):
            st.metric("Active projects", len(projects), border=True)
            st.metric("Need attention", high_risk_count, border=True)
            st.metric("Tasks completed", f"{all_done}/{all_tasks}", border=True)
            st.metric("Open bugs", all_open_bugs, border=True)

        st.subheader("Project health")
        for project, metrics in sorted(analyses, key=lambda item: item[1]["risk_score"], reverse=True):
            with st.container(border=True):
                left, middle, right = st.columns((3, 2, 2))
                left.markdown(f"**{project.name}** · {project.client or 'No client'}")
                left.caption(project.description or "No description")
                middle.markdown(f"{render_risk_badge(metrics['risk_level'])}")
                middle.markdown(f"**{risk_status_summary(metrics['risk_level'])}** · Score {metrics['risk_score']}/100")
                middle.progress(
                    metrics["completion_rate"],
                    text=f"{metrics['completed_tasks']} of {metrics['total_tasks']} tasks completed",
                )
                right.write(f"Deadline: {project.deadline:%b %d, %Y}")
                right.write(f"Open bugs: {metrics['open_bugs']} · Forecast: {metrics['forecast_cost']:,.0f}")
                with st.expander("Why is this project at this level?", icon=":material/info:"):
                    for factor in metrics["risk_factors"]:
                        st.write(f"- {factor}")
                    st.markdown("**Risk score breakdown**")
                    for factor, points in metrics["risk_breakdown"].items():
                        st.write(f"- {factor}: {points} points")
        with st.expander("How is the risk score calculated?", icon=":material/help:"):
            st.write(
                "SprintGuard combines four areas: delivery pace (up to 30 points), "
                "task progress (up to 25), open bugs (up to 20), and forecast budget "
                "overrun (up to 25). A score of 60–100 is High, 30–59 is Medium, "
                "and 0–29 is Low."
            )

elif page == "Projects":
    st.subheader("Create a project")
    with st.form("create_project", clear_on_submit=True):
        name = st.text_input("Project name")
        client = st.text_input("Client")
        description = st.text_area("Description")
        first, second, third = st.columns(3)
        start_date = first.date_input("Start date", value=date.today())
        deadline = second.date_input("Deadline", value=date.today() + timedelta(days=30))
        budget = third.number_input("Budget", min_value=0.0, step=1000.0)
        submitted = st.form_submit_button("Create project")
        if submitted:
            if not name.strip():
                st.error("Project name is required.")
            elif deadline < start_date:
                st.error("Deadline must be on or after the start date.")
            else:
                with SessionLocal() as session:
                    session.add(Project(name=name.strip(), client=client.strip(), description=description.strip(), start_date=start_date, deadline=deadline, budget=budget))
                    session.commit()
                st.success("Project created.")
                st.rerun()

    st.subheader("Project portfolio")
    for project in projects:
        with st.expander(f"{project.name} · deadline {project.deadline:%b %d, %Y}"):
            st.write(project.description or "No description")
            st.write(f"Client: {project.client or '—'} · Budget: {project.budget:,.0f}")
            with st.form(f"delete_project_{project.id}"):
                confirmed = st.checkbox("I understand this permanently deletes the project's tasks and bugs")
                if st.form_submit_button("Delete project"):
                    if not confirmed:
                        st.error("Confirm deletion before continuing.")
                    else:
                        with SessionLocal() as session:
                            stored_project = session.get(Project, project.id)
                            if stored_project is not None:
                                session.delete(stored_project)
                                session.commit()
                        st.success("Project deleted.")
                        st.rerun()

elif page == "Tasks":
    if projects:
        project = st.selectbox("Project", projects, format_func=lambda item: item.name, key="task_project")
        st.subheader("Add task")
        with st.form("create_task", clear_on_submit=True):
            title = st.text_input("Task title")
            first, second, third = st.columns(3)
            sprint = first.text_input("Sprint", value="Sprint 1")
            priority = second.selectbox("Priority", ("High", "Medium", "Low"))
            status = third.selectbox("Status", ("To Do", "In Progress", "Done"))
            fourth, fifth, sixth = st.columns(3)
            estimate_hours = fourth.number_input("Estimated hours", min_value=0.0, step=1.0)
            estimated_cost = fifth.number_input("Estimated cost", min_value=0.0, step=100.0)
            actual_cost = sixth.number_input("Actual cost", min_value=0.0, step=100.0)
            due_date = st.date_input("Due date", value=project.deadline)
            if st.form_submit_button("Add task"):
                if not title.strip():
                    st.error("Task title is required.")
                else:
                    with SessionLocal() as session:
                        session.add(Task(project_id=project.id, title=title.strip(), sprint=sprint.strip() or "Sprint 1", priority=priority, status=status, estimate_hours=estimate_hours, estimated_cost=estimated_cost, actual_cost=actual_cost, due_date=due_date))
                        session.commit()
                    st.success("Task added.")
                    st.rerun()
        _, tasks, _ = project_data(project.id)
        st.subheader(f"Tasks · {len(tasks)}")
        st.dataframe(
            [{"Title": task.title, "Sprint": task.sprint, "Status": task.status, "Priority": task.priority, "Hours": task.estimate_hours, "Estimate": task.estimated_cost, "Actual": task.actual_cost, "Due": task.due_date} for task in tasks],
            width="stretch",
            hide_index=True,
        )
        if tasks:
            task_to_update = st.selectbox("Update task status", tasks, format_func=lambda item: f"#{item.id} {item.title}", key="update_task")
            new_status = st.selectbox("New status", ("To Do", "In Progress", "Done"), key="new_task_status")
            if st.button("Save task status"):
                with SessionLocal() as session:
                    stored_task = session.get(Task, task_to_update.id)
                    if stored_task is not None:
                        stored_task.status = new_status
                        session.commit()
                st.success("Task status updated.")
                st.rerun()

elif page == "Bugs":
    if projects:
        project = st.selectbox("Project", projects, format_func=lambda item: item.name, key="bug_project")
        with st.form("create_bug", clear_on_submit=True):
            title = st.text_input("Bug title")
            severity = st.selectbox("Severity", ("High", "Medium", "Low"))
            if st.form_submit_button("Report bug"):
                if not title.strip():
                    st.error("Bug title is required.")
                else:
                    with SessionLocal() as session:
                        session.add(Bug(project_id=project.id, title=title.strip(), severity=severity))
                        session.commit()
                    st.success("Bug reported.")
                    st.rerun()
        _, _, bugs = project_data(project.id)
        st.subheader(f"Bug log · {len(bugs)}")
        st.dataframe(
            [{"Title": bug.title, "Severity": bug.severity, "Status": bug.status, "Created": bug.created_at.strftime("%Y-%m-%d")} for bug in bugs],
            width="stretch",
            hide_index=True,
        )
        open_bugs = [bug for bug in bugs if bug.status not in {"Resolved", "Closed"}]
        if open_bugs:
            bug_to_update = st.selectbox("Update bug status", open_bugs, format_func=lambda item: f"#{item.id} {item.title}", key="update_bug")
            new_bug_status = st.selectbox("New status", ("Open", "In Progress", "Resolved"), key="new_bug_status")
            if st.button("Save bug status"):
                with SessionLocal() as session:
                    stored_bug = session.get(Bug, bug_to_update.id)
                    if stored_bug is not None:
                        stored_bug.status = new_bug_status
                        session.commit()
                st.success("Bug status updated.")
                st.rerun()

elif page == "Sprint insights":
    if projects:
        project = st.selectbox("Project", projects, format_func=lambda item: item.name, key="sprint_project")
        _, tasks, bugs = project_data(project.id)
        metrics = analyze_project(project, tasks, bugs)
        left, middle, right = st.columns(3)
        left.metric("Completion", f"{metrics['completion_rate']:.0%}")
        middle.metric("Delivery risk", render_risk_badge(metrics["risk_level"]))
        right.metric("Bug intake (7 days)", metrics["recent_bugs"], delta=metrics["bug_trend_change"])
        st.subheader("Sprint performance")
        sprint_names = list(dict.fromkeys(task.sprint for task in tasks))
        sprint_rows = []
        for sprint_name in sprint_names:
            sprint_tasks = [task for task in tasks if task.sprint == sprint_name]
            done = sum(task.status == "Done" for task in sprint_tasks)
            sprint_rows.append({"Sprint": sprint_name, "Tasks": len(sprint_tasks), "Completed": done, "Completion %": round(done / len(sprint_tasks) * 100) if sprint_tasks else 0})
        if sprint_rows:
            st.dataframe(sprint_rows, width="stretch", hide_index=True)
            st.bar_chart(sprint_rows, x="Sprint", y="Completion %")
        st.subheader("Current forecast")
        st.write(f"Estimated finish: {metrics['predicted_finish'] or 'Not enough task history'}")
        st.write(f"Projected delay: {metrics['predicted_delay'] if metrics['predicted_delay'] is not None else 'Not available'} day(s)")
        st.write(f"Forecast cost: {metrics['forecast_cost']:,.0f} / budget {project.budget:,.0f}")
        st.subheader("Recommended actions")
        for suggestion in recommendations(project, metrics):
            st.write(f"- {suggestion}")

elif page == "AI assistant":
    if projects:
        project = st.selectbox("Project context", projects, format_func=lambda item: item.name, key="assistant_project")
        project, tasks, bugs = project_data(project.id)
        metrics = analyze_project(project, tasks, bugs)
        st.caption("Ask about delivery, bugs, budget, or project status. Answers use current project data and transparent rules.")
        for suggestion in recommendations(project, metrics):
            st.info(suggestion)
        question = st.text_input("Your question", placeholder="Will this project be delayed?")
        if st.button("Ask SprintGuard", type="primary") and question.strip():
            st.markdown(assistant_reply(question, project.name, metrics))
