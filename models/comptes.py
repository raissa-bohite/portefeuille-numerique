"""
models/account.py décrit les données qui entrent/sortent de l'API (Pydantic).
Ici on décide si une opération est AUTORISÉE.
"""
from decimal import Decimal

from dependencies.exceptions import MontantInvalideError, SoldeInsuffisantError


class Compte:
    """Ce que tous les comptes ont en commun."""

    def __init__(self, numero, solde=Decimal("0")):
        self.numero = numero
        # Un nouveau compte démarre à 0. Le paramètre solde sert seulement à
        # RECHARGER un compte existant depuis la base (jamais exposé dans l'API).
        self._solde = solde

    @property
    def solde(self):
        #renvoie self._solde (lecture seule : pas de setter = on ne peut pas faire compte.solde = ...)
        return self._solde

    def deposer(self, montant):
        # si montant <= 0 → raise MontantInvalideError("Le montant doit être positif")
        if montant <= 0:
            raise MontantInvalideError("Le montant doit etre positif")
        #sinon, ajoute montant à self._solde
        self._solde += montant
        return self._solde

    def retirer(self, montant):
        if montant <= 0:
            raise MontantInvalideError("Le montant doit etre positif")
        if not self._peut_retirer(montant):
            raise SoldeInsuffisantError("Ce montant ne peut pas etre retirer")
        self._solde -= montant
        return self._solde

    def _peut_retirer(self, montant):
        """Chaque type de compte redéfinit cette règle."""
        return True


class CompteCourant(Compte):
    """Un Compte + un découvert autorisé."""

    def __init__(self, numero, decouvert, solde=Decimal("0")):
        super().__init__(numero, solde)  # réutilise le __init__ de Compte (numero + _solde)
        #garde decouvert dans self.decouvert
        self.decouvert = decouvert

    def _peut_retirer(self, montant):
        #renvoie True si (solde - montant) >= -decouvert, sinon False
        return self._solde - montant >= -self.decouvert


class CompteEpargne(Compte):
    """Un Compte + un taux d'intérêt, jamais en négatif."""

    def __init__(self, numero, taux_interet, solde=Decimal("0"), solde_minimum=Decimal("0")):
        #appelle super().__init__ comme dans CompteCourant, puis garde taux_interet
        super().__init__(numero, solde)
        self.taux_interet = taux_interet
        self.solde_minimum = solde_minimum  # extension E2 : 0 par défaut

    def _peut_retirer(self, montant):
        #renvoie True si le solde après retrait reste >= au solde minimum (0 par défaut)
        return self._solde - montant >= self.solde_minimum

    def calculer_interets(self):
        #renvoie solde * taux_interet / 100
        return self._solde * self.taux_interet /100


class Client:
    """Une personne qui POSSÈDE des comptes (composition, pas héritage)."""

    def __init__(self, nom, email):
        self.nom = nom
        self.email = email
        # crée une liste vide self.comptes
        self.comptes = []

    def ouvrir_compte(self, compte):
        # ajoute compte à la liste self.comptes
        self.comptes.append(compte)
