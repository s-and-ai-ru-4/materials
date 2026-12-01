import sys
import unittest
from pathlib import Path

item_dir = Path(__file__).resolve().parents[2] / "python-sql-libraries"
sys.path.insert(0, str(item_dir))

suite = unittest.defaultTestLoader.discover(
    str(item_dir), pattern="test_mysql_app_connection.py"
)
result = unittest.TextTestRunner(verbosity=2).run(suite)
sys.exit(not result.wasSuccessful())
