# SprintGuard AI

A Streamlit MVP for tracking software projects, tasks, bugs, sprint completion, schedule risk, and forecast cost.

## What this MVP does

- Portfolio dashboard with project risk scores.
- Project, task, and bug entry with status updates.
- Sprint completion and recent bug-intake views.
- Delivery pace and cost forecasts with rule-based recommendations.
- Project assistant for questions about schedule, bugs, budget, and overall status.
- MySQL as the default database; SQLite can be selected explicitly for isolated tests.

The current forecast is a transparent trend/rule-based estimate, not a trained machine-learning model. Reliable ML requires historical, labeled project data; the app makes this distinction explicit.

## Step-by-step setup (Windows PowerShell)

1. Open PowerShell in this project folder.
2. Create and activate a virtual environment:

   ```powershell
   py -3.13 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. Install dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

4. Install and start MySQL Server. Create the database and an application user (run in a MySQL client as an administrator):

   ```sql
   CREATE DATABASE sprintguard CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   CREATE USER 'sprintguard_user'@'localhost' IDENTIFIED BY 'choose-a-strong-password';
   GRANT ALL PRIVILEGES ON sprintguard.* TO 'sprintguard_user'@'localhost';
   ```

5. Configure the connection in the same PowerShell window:

   ```powershell
   $env:MYSQL_HOST = "localhost"
   $env:MYSQL_PORT = "3306"
   $env:MYSQL_USER = "sprintguard_user"
   $env:MYSQL_PASSWORD = "your-chosen-password"
   $env:MYSQL_DATABASE = "sprintguard"
   ```

   MySQL is the default (`localhost:3306`, database `sprintguard`). Set `DATABASE_URL` to a SQLAlchemy URL to override the individual `MYSQL_*` settings. Keep passwords out of source control.

6. Start the app:

   ```powershell
   streamlit run app.py
   ```

   At startup the app creates any missing tables in the selected database. If no MySQL or `DATABASE_URL` configuration is provided and MySQL is unavailable, the app automatically uses the local `demo.db` SQLite database.

7. In the sidebar, select **Load demo data** to add sample projects. The sample Payments Platform has 100 tasks (45 completed), 30 bugs, and a deadline 10 days from setup.
8. Explore Dashboard, Projects, Tasks, Bugs, Sprint insights, and AI assistant. Add your own project data through the forms.

## Run focused tests

```powershell
python -m unittest discover -s tests -v
```

## Next steps toward production

1. Collect historical sprint/project outcomes and define a consistent risk label.
2. Train and validate a delay/bug/cost model against time-based holdout data.
3. Add authentication, user roles, audit history, and database migrations.
4. Connect an approved LLM provider only after choosing privacy and deployment requirements.

## Deployment

### Vercel limitation

SprintGuard is a stateful Streamlit server application. Vercel serverless Functions do not
provide the persistent WebSocket connection required for the Streamlit UI. A normal
`vercel.json` deployment would therefore not be a reliable deployment method. Use a
container platform for this application.

### Docker deployment

Create a MySQL database and set `DATABASE_URL` as a secret at runtime:

```text
mysql+pymysql://USER:PASSWORD@MYSQL_HOST:3306/DATABASE?charset=utf8mb4
```

Build and run the container:

```powershell
docker build -t sprintguard-ai .
docker run --rm -p 8501:8501 -e DATABASE_URL="<your database URL>" sprintguard-ai
```

Open `http://localhost:8501`.
