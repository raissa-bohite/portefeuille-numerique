"""Extension E2 : plafond de retrait journalier et solde minimum, refus + alerte journalisée."""
from decimal import Decimal

import pytest

import services.operations
from dependencies.exceptions import SoldeInsuffisantError
from models.comptes import CompteEpargne
from tests.conftest import creer_utilisateur, ouvrir_compte


def test_epargne_refuse_de_descendre_sous_le_solde_minimum():
    compte = CompteEpargne(numero=1, taux_interet=Decimal("1.5"), solde=Decimal("100"), solde_minimum=Decimal("20"))
    compte.retirer(Decimal("80"))  # cas limite : il reste exactement 20
    with pytest.raises(SoldeInsuffisantError):
        compte.retirer(Decimal("0.01"))
    assert compte.solde == Decimal("20")


def test_plafond_journalier_cumule_les_retraits_de_la_journee(client, monkeypatch):
    monkeypatch.setattr(services.operations, "PLAFOND_RETRAIT_JOUR", Decimal("100"))
    headers, user_id = creer_utilisateur(client)
    compte = ouvrir_compte(client, headers, user_id)
    client.post(f"/accounts/{compte}/deposit", headers=headers, json={"amount": "1000"})

    premier = client.post(f"/accounts/{compte}/withdraw", headers=headers, json={"amount": "60"})
    deuxieme = client.post(f"/accounts/{compte}/withdraw", headers=headers, json={"amount": "40"})  # pile 100
    troisieme = client.post(f"/accounts/{compte}/withdraw", headers=headers, json={"amount": "0.01"})

    assert premier.status_code == 200 and deuxieme.status_code == 200
    assert troisieme.status_code == 400
    assert "Plafond journalier" in troisieme.json()["detail"]


def test_le_plafond_compte_aussi_les_virements_sortants(client, monkeypatch):
    monkeypatch.setattr(services.operations, "PLAFOND_RETRAIT_JOUR", Decimal("100"))
    headers, user_id = creer_utilisateur(client)
    compte = ouvrir_compte(client, headers, user_id)
    autre = ouvrir_compte(client, headers, user_id)
    client.post(f"/accounts/{compte}/deposit", headers=headers, json={"amount": "1000"})
    client.post(f"/accounts/{compte}/transfer", headers=headers, json={"target_account_id": autre, "amount": "100"})

    assert client.post(f"/accounts/{compte}/withdraw", headers=headers, json={"amount": "1"}).status_code == 400


def test_un_refus_est_journalise_comme_alerte(client, monkeypatch, caplog):
    monkeypatch.setattr(services.operations, "PLAFOND_RETRAIT_JOUR", Decimal("10"))
    headers, user_id = creer_utilisateur(client)
    compte = ouvrir_compte(client, headers, user_id)
    client.post(f"/accounts/{compte}/deposit", headers=headers, json={"amount": "100"})

    with caplog.at_level("WARNING", logger="wallet"):
        client.post(f"/accounts/{compte}/withdraw", headers=headers, json={"amount": "50"})

    assert any("ALERTE" in message for message in caplog.messages)
