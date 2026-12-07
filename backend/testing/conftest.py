
import os

os.environ["TESTING"] = "true"

import pytest
from fastapi.testclient import TestClient
from main import main as app_module

app_module.limiter.enabled = False

app = app_module.app


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client
