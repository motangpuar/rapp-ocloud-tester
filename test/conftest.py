"""app.py creates rapp.db and test_results/ in the working directory on import.

Switch to a scratch directory after pytest has resolved its paths and before it imports
the test modules.
"""

import os
import tempfile


def pytest_collection(session):
    os.chdir(tempfile.mkdtemp(prefix="rapp-tester-test-"))
