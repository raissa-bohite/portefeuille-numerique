"""Tests des classes métier (socle n°1).

Lancer : env/bin/python -m pytest -v
"""
from decimal import Decimal

import pytest

from models.comptes import Client, CompteCourant, CompteEpargne
from dependencies.exceptions import MontantInvalideError, SoldeInsuffisantError


#Encapsulation

def test_le_solde_ne_peut_pas_etre_modifie_directement():
    compte = CompteEpargne(numero=1, taux_interet=Decimal("1.5"))
    with pytest.raises(AttributeError):
        compte.solde = Decimal("1000000")


def test_un_nouveau_compte_demarre_a_zero():
    compte = CompteCourant(numero=1, decouvert=Decimal("100"))
    assert compte.solde == Decimal("0")


#Dépôt

def test_deposer_augmente_le_solde():
    compte = CompteEpargne(numero=1, taux_interet=Decimal("1.5"))
    compte.deposer(Decimal("50.25"))
    assert compte.solde == Decimal("50.25")


@pytest.mark.parametrize("montant", [Decimal("0"), Decimal("-10")])
def test_deposer_un_montant_nul_ou_negatif_est_refuse(montant):
    compte = CompteEpargne(numero=1, taux_interet=Decimal("1.5"))
    with pytest.raises(MontantInvalideError):
        compte.deposer(montant)


#Retrait : la différence entre les deux types de compte

def test_compte_courant_peut_aller_jusqu_au_decouvert():
    compte = CompteCourant(numero=1, decouvert=Decimal("100"))
    compte.retirer(Decimal("100"))  # cas limite : exactement le découvert
    assert compte.solde == Decimal("-100")


def test_compte_courant_refuse_de_depasser_le_decouvert():
    compte = CompteCourant(numero=1, decouvert=Decimal("100"))
    with pytest.raises(SoldeInsuffisantError):
        compte.retirer(Decimal("100.01"))
    assert compte.solde == Decimal("0")  # le solde n'a pas bougé


def test_compte_epargne_refuse_un_solde_negatif():
    compte = CompteEpargne(numero=1, taux_interet=Decimal("1.5"))
    compte.deposer(Decimal("30"))
    with pytest.raises(SoldeInsuffisantError):
        compte.retirer(Decimal("30.01"))
    assert compte.solde == Decimal("30")



@pytest.mark.parametrize("montant", [Decimal("0"), Decimal("-10")])
def test_retirer_un_montant_nul_ou_negatif_est_refuse(montant):
    compte = CompteCourant(numero=1, decouvert=Decimal("100"))
    with pytest.raises(MontantInvalideError):
        compte.retirer(montant)
    assert compte.solde == Decimal("0")

#calculer_interets() d'un épargne de 200 à 1.5 % renvoie Decimal("3")
def test_calculer_interets_renvoie_les_interets_sans_modifier_le_solde():
    compte = CompteEpargne(numero=1, taux_interet=Decimal("1.5"))
    compte.deposer(Decimal("200"))
    assert compte.calculer_interets() == Decimal("3")
    assert compte.solde == Decimal("200")


#un Client qui ouvre 2 comptes (ouvrir_compte) en a bien 2 dans client.comptes
def test_un_client_peut_ouvrir_plusieurs_comptes():
    client = Client(nom="Awa", email="awa@test.com")
    courant = CompteCourant(numero=1, decouvert=Decimal("100"))
    epargne = CompteEpargne(numero=2, taux_interet=Decimal("1.5"))

    client.ouvrir_compte(courant)
    client.ouvrir_compte(epargne)

    assert len(client.comptes) == 2
    assert courant in client.comptes
    assert epargne in client.comptes


def test_un_compte_recharge_depuis_la_base_garde_son_solde():
    compte = CompteCourant(numero=1, decouvert=Decimal("100"), solde=Decimal("-50"))
    assert compte.solde == Decimal("-50")
    with pytest.raises(SoldeInsuffisantError):
        compte.retirer(Decimal("60"))  # -50 - 60 = -110 < -100
