"""Tests de bout en bout des routes de dépôt et de retrait (socle n°3)."""
from decimal import Decimal

from tests.conftest import creer_utilisateur, ouvrir_compte


def solde(client, headers, account_id):
    return Decimal(client.get(f"/accounts/{account_id}", headers=headers).json()["data"]["balance"])


def test_depot_puis_retrait_met_a_jour_le_solde(client):
    headers, user_id = creer_utilisateur(client)
    compte = ouvrir_compte(client, headers, user_id)

    assert client.post(f"/accounts/{compte}/deposit", headers=headers, json={"amount": "100.50"}).status_code == 200
    assert client.post(f"/accounts/{compte}/withdraw", headers=headers, json={"amount": "30.25"}).status_code == 200
    assert solde(client, headers, compte) == Decimal("70.25")


def test_chaque_operation_est_enregistree_dans_les_transactions(client):
    headers, user_id = creer_utilisateur(client)
    compte = ouvrir_compte(client, headers, user_id)
    client.post(f"/accounts/{compte}/deposit", headers=headers, json={"amount": "100"})
    client.post(f"/accounts/{compte}/withdraw", headers=headers, json={"amount": "40"})

    transactions = client.get(f"/accounts/{compte}/transactions", headers=headers).json()["data"]
    assert [t["transaction_type"] for t in transactions] == ["deposit", "withdrawal"]
    assert Decimal(transactions[-1]["balance_after"]) == Decimal("60")


def test_retrait_au_dela_du_decouvert_est_refuse_et_rien_n_est_enregistre(client):
    headers, user_id = creer_utilisateur(client)
    compte = ouvrir_compte(client, headers, user_id, "checking")  # découvert par défaut : 100

    reponse = client.post(f"/accounts/{compte}/withdraw", headers=headers, json={"amount": "100.01"})

    assert reponse.status_code == 400
    assert solde(client, headers, compte) == Decimal("0")
    assert client.get(f"/accounts/{compte}/transactions", headers=headers).json()["data"] == []


def test_compte_epargne_ne_peut_pas_passer_en_negatif(client):
    headers, user_id = creer_utilisateur(client)
    compte = ouvrir_compte(client, headers, user_id, "savings")
    client.post(f"/accounts/{compte}/deposit", headers=headers, json={"amount": "50"})

    assert client.post(f"/accounts/{compte}/withdraw", headers=headers, json={"amount": "50.01"}).status_code == 400
    assert solde(client, headers, compte) == Decimal("50")


def test_depot_d_un_montant_negatif_est_refuse(client):
    headers, user_id = creer_utilisateur(client)
    compte = ouvrir_compte(client, headers, user_id)
    assert client.post(f"/accounts/{compte}/deposit", headers=headers, json={"amount": "-10"}).status_code == 400


def test_on_ne_peut_pas_toucher_au_compte_d_un_autre_client(client):
    headers_awa, awa_id = creer_utilisateur(client, "awa@test.com")
    compte_awa = ouvrir_compte(client, headers_awa, awa_id)
    headers_kofi, _ = creer_utilisateur(client, "kofi@test.com")

    assert client.post(f"/accounts/{compte_awa}/withdraw", headers=headers_kofi, json={"amount": "10"}).status_code == 403
    assert client.post(f"/accounts/{compte_awa}/deposit", headers=headers_kofi, json={"amount": "10"}).status_code == 403


def test_sans_connexion_on_ne_peut_rien_faire(client):
    assert client.post("/accounts/1/deposit", json={"amount": "10"}).status_code == 401
