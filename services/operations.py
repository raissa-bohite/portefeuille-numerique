"""Opérations bancaires : relie la base de données et les règles de models/comptes.py.

Recette de chaque opération :
    1. charger le compte depuis la base
    2. fabriquer l'objet métier (CompteCourant ou CompteEpargne)
    3. appliquer la règle (deposer / retirer) -> lève une exception si refusé
    4. enregistrer le nouveau solde + la transaction
Le tout dans UNE transaction SQL : si une étape échoue, rien n'est enregistré.
"""
from decimal import Decimal

from dependencies.database import get_db_connection
from dependencies.helpers import INTEREST_RATE, OVERDRAFT_LIMIT
from models.account import AccountType
from models.comptes import Compte, CompteCourant, CompteEpargne
from models.transaction import TransactionType
from repositories.account import get_account_row, update_balance
from repositories.transaction import insert_transaction


def construire_compte(row: dict) -> Compte:
    """Transforme une ligne de la table accounts en objet métier."""
    solde = Decimal(row["balance"])
    if row["account_type"] == AccountType.CHECKING:
        # str() : OVERDRAFT_LIMIT est un float lu dans le .env ; Decimal(float) garderait l'imprécision
        return CompteCourant(numero=row["account_id"], decouvert=Decimal(str(OVERDRAFT_LIMIT)), solde=solde)
    return CompteEpargne(numero=row["account_id"], taux_interet=Decimal(str(INTEREST_RATE)), solde=solde)


def deposer(account_id: int, montant: Decimal) -> Compte:
    return _executer_operation(account_id, montant, TransactionType.DEPOSIT)


def retirer(account_id: int, montant: Decimal) -> Compte:
    return _executer_operation(account_id, montant, TransactionType.WITHDRAWAL)


def _executer_operation(account_id: int, montant: Decimal, type_operation: TransactionType) -> Compte:
    conn = get_db_connection()
    try:
        # BEGIN IMMEDIATE verrouille la base en écriture DÈS la lecture : deux retraits
        # simultanés ne peuvent pas lire le même ancien solde (sinon double retrait).
        conn.execute("BEGIN IMMEDIATE")

        compte = construire_compte(get_account_row(conn, account_id))

        if type_operation == TransactionType.DEPOSIT:
            compte.deposer(montant)
        else:
            compte.retirer(montant)  # lève SoldeInsuffisantError si la règle refuse

        update_balance(conn, account_id, compte.solde)
        insert_transaction(conn, account_id, type_operation, montant, compte.solde)
        conn.commit()
        return compte
    except Exception:
        conn.rollback()  # on annule tout : ni solde modifié, ni transaction enregistrée
        raise            # et on laisse l'erreur remonter jusqu'à la route
    finally:
        conn.close()
