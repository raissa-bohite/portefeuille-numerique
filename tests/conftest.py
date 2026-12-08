"""Fixtures partagées par tous les tests (pytest charge ce fichier automatiquement)."""
import os

# Valeurs par défaut AVANT d'importer l'app : les tests tournent même sans .env
# (par exemple chez le formateur qui clone le dépôt).
os.environ.setdefault("SECRET_KEY", "cle-de-test-uniquement")
os.environ.setdefault("ALGORITHM", "HS256")

import pytest
from fastapi.testclient import TestClient

from dependencies.database import initialize_database


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Un client HTTP de test branché sur une base SQLite neuve et temporaire."""
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "test.db"))
    initialize_database()
    from main import app
    return TestClient(app)


def creer_utilisateur(client, email="awa@test.com", password="secret1"):
    """Inscrit + connecte un utilisateur. Renvoie (headers d'authentification, user_id)."""
    client.post("/custom/register", json={
        "username": email.split("@")[0], "email": email,
        "password": password, "created_at": "2026-12-08T10:00:00",
    })
    token = client.post("/custom/login", data={"username": email, "password": password}).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    user_id = client.get("/custom/me", headers=headers).json()["data"]["user_id"]
    return headers, user_id


def ouvrir_compte(client, headers, user_id, account_type="checking", currency="XOF"):
    reponse = client.post("/accounts/create", headers=headers,
                          json={"user_id": user_id, "account_type": account_type, "currency": currency, "balance": 0})
    return reponse.json()["data"]["account_id"]
