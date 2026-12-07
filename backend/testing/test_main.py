import pytest
from fastapi.testclient import TestClient
from main.main import app

from testing.conftest import client


def test_home(client):
    response = client.get("/")

    assert response.status_code == 200

    assert response.json() == {
        "message": "Welcome to my AI chatbot"
    }