"""Virements (même devise et devises différentes) et relevé HTML (socle n°2, 3 et 4)."""
from decimal import Decimal

import services.exchange
from tests.conftest import creer_utilisateur, ouvrir_compte


def solde(client, headers, account_id):
    return Decimal(client.get(f"/accounts/{account_id}", headers=headers).json()["data"]["balance"])


def api_de_change_en_panne(currency):
    raise ConnectionError("API injoignable")


def test_virement_entre_deux_comptes_de_meme_devise(client):
    headers, user_id = creer_utilisateur(client)
    courant = ouvrir_compte(client, headers, user_id, "checking")
    epargne = ouvrir_compte(client, headers, user_id, "savings")
    client.post(f"/accounts/{courant}/deposit", headers=headers, json={"amount": "1000"})

    reponse = client.post(f"/accounts/{courant}/transfer", headers=headers,
                          json={"target_account_id": epargne, "amount": "300"})

    assert reponse.status_code == 200
    assert solde(client, headers, courant) == Decimal("700")
    assert solde(client, headers, epargne) == Decimal("300")


def test_virement_entre_devises_utilise_le_fichier_de_secours_si_l_api_est_en_panne(client, monkeypatch):
    monkeypatch.setattr(services.exchange, "call_exchange_api", api_de_change_en_panne)
    headers, user_id = creer_utilisateur(client)
    compte_eur = ouvrir_compte(client, headers, user_id, "checking", "EUR")
    compte_xof = ouvrir_compte(client, headers, user_id, "checking", "XOF")
    client.post(f"/accounts/{compte_eur}/deposit", headers=headers, json={"amount": "10"})

    reponse = client.post(f"/accounts/{compte_eur}/transfer", headers=headers,
                          json={"target_account_id": compte_xof, "amount": "10"})

    assert reponse.status_code == 200
    assert solde(client, headers, compte_xof) == Decimal("6559.57")  # 10 EUR × 655,957 (taux fixe EUR/XOF)


def test_virement_refuse_si_solde_insuffisant_et_aucun_compte_ne_bouge(client):
    headers, user_id = creer_utilisateur(client)
    epargne = ouvrir_compte(client, headers, user_id, "savings")
    courant = ouvrir_compte(client, headers, user_id, "checking")

    reponse = client.post(f"/accounts/{epargne}/transfer", headers=headers,
                          json={"target_account_id": courant, "amount": "1"})

    assert reponse.status_code == 400
    assert solde(client, headers, epargne) == Decimal("0")
    assert solde(client, headers, courant) == Decimal("0")


def test_on_peut_virer_vers_un_autre_client_mais_pas_depuis_son_compte(client):
    headers_awa, awa_id = creer_utilisateur(client, "awa@test.com")
    compte_awa = ouvrir_compte(client, headers_awa, awa_id)
    headers_kofi, kofi_id = creer_utilisateur(client, "kofi@test.com")
    compte_kofi = ouvrir_compte(client, headers_kofi, kofi_id)
    client.post(f"/accounts/{compte_awa}/deposit", headers=headers_awa, json={"amount": "50"})

    vers_kofi = client.post(f"/accounts/{compte_awa}/transfer", headers=headers_awa,
                            json={"target_account_id": compte_kofi, "amount": "20"})
    depuis_awa = client.post(f"/accounts/{compte_awa}/transfer", headers=headers_kofi,
                             json={"target_account_id": compte_kofi, "amount": "20"})

    assert vers_kofi.status_code == 200
    assert depuis_awa.status_code == 403


def test_releve_html_affiche_les_operations(client):
    headers, user_id = creer_utilisateur(client)
    compte = ouvrir_compte(client, headers, user_id)
    client.post(f"/accounts/{compte}/deposit", headers=headers, json={"amount": "150"})

    reponse = client.get(f"/accounts/{compte}/statement", headers=headers)

    assert reponse.status_code == 200
    assert reponse.headers["content-type"].startswith("text/html")
    assert "Relevé de compte" in reponse.text
    assert "Dépôt" in reponse.text and "150" in reponse.text
