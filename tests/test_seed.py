import unittest
from datetime import date, timedelta

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from models import Base, Bug, Project, Task
from seed import seed_demo_data


class DemoSeedTests(unittest.TestCase):
    def test_seed_loads_expected_demo_data_only_once(self) -> None:
        engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(engine)

        with Session(engine) as session:
            self.assertTrue(seed_demo_data(session))
            self.assertFalse(seed_demo_data(session))
            project = session.scalar(select(Project).where(Project.name == "Payments Platform"))
            self.assertIsNotNone(project)
            self.assertEqual(project.deadline, date.today() + timedelta(days=10))
            self.assertEqual(session.scalar(select(func.count(Task.id)).where(Task.project_id == project.id)), 100)
            self.assertEqual(session.scalar(select(func.count(Bug.id)).where(Bug.project_id == project.id)), 30)

        engine.dispose()


if __name__ == "__main__":
    unittest.main()
