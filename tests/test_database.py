import os
import unittest
from unittest.mock import patch

from sqlalchemy.engine import URL

from database import build_database_url


class DatabaseConfigTests(unittest.TestCase):
    def test_mysql_is_the_default_database(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            url = build_database_url()

        self.assertIsInstance(url, URL)
        self.assertEqual(url.drivername, "mysql+pymysql")
        self.assertEqual(url.host, "localhost")
        self.assertEqual(url.database, "sprintguard")

    def test_mysql_settings_build_a_safe_sqlalchemy_url(self) -> None:
        settings = {
            "MYSQL_DATABASE": "sprintguard",
            "MYSQL_USER": "demo",
            "MYSQL_PASSWORD": "p@ss:/word",
            "MYSQL_HOST": "db.internal",
            "MYSQL_PORT": "3307",
        }
        with patch.dict(os.environ, settings, clear=True):
            url = build_database_url()

        self.assertIsInstance(url, URL)
        self.assertEqual(url.drivername, "mysql+pymysql")
        self.assertEqual(url.password, "p@ss:/word")
        self.assertEqual(url.port, 3307)

    def test_database_url_override_takes_precedence(self) -> None:
        with patch.dict(
            os.environ,
            {"DATABASE_URL": "sqlite:///custom.db", "MYSQL_DATABASE": "ignored"},
            clear=True,
        ):
            self.assertEqual(build_database_url(), "sqlite:///custom.db")


if __name__ == "__main__":
    unittest.main()
