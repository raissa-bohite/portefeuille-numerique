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
from dependencies.exceptions import PlafondDepasseError, SoldeInsuffisantError
from dependencies.helpers import DAILY_WITHDRAWAL_LIMIT, INTEREST_RATE, OVERDRAFT_LIMIT, SAVINGS_MIN_BALANCE
from dependencies.logger import logger
from models.account import AccountType
from models.comptes import Compte, CompteCourant, CompteEpargne
from models.transaction import TransactionType
from repositories.account import get_account_row, update_balance
from repositories.transaction import insert_transaction, total_debits_du_jour
from services.exchange import obtenir_taux

# str() : ces valeurs sont des float lus dans le .env ; Decimal(float) garderait l'imprécision
PLAFOND_RETRAIT_JOUR = Decimal(str(DAILY_WITHDRAWAL_LIMIT))
SOLDE_MINIMUM_EPARGNE = Decimal(str(SAVINGS_MIN_BALANCE))


def construire_compte(row: dict) -> Compte:
    """Transforme une ligne de la table accounts en objet métier."""
    solde = Decimal(row["balance"])
    if row["account_type"] == AccountType.CHECKING:
        return CompteCourant(numero=row["account_id"], decouvert=Decimal(str(OVERDRAFT_LIMIT)), solde=solde)
    return CompteEpargne(numero=row["account_id"], taux_interet=Decimal(str(INTEREST_RATE)),
                         solde=solde, solde_minimum=SOLDE_MINIMUM_EPARGNE)


def verifier_plafond_journalier(conn, account_id: int, montant: Decimal) -> None:
    """Extension E2 : refuse si les débits du jour + ce montant dépassent le plafond."""
    deja_debite = total_debits_du_jour(conn, account_id)
    if deja_debite + montant > PLAFOND_RETRAIT_JOUR:
        raise PlafondDepasseError(
            f"Plafond journalier de {PLAFOND_RETRAIT_JOUR} dépassé "
            f"(déjà débité aujourd'hui : {deja_debite}, demandé : {montant})"
        )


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
            if montant > 0:
                verifier_plafond_journalier(conn, account_id, montant)
            compte.retirer(montant)  # lève SoldeInsuffisantError si la règle refuse

        update_balance(conn, account_id, compte.solde)
        insert_transaction(conn, account_id, type_operation, montant, compte.solde)
        conn.commit()
        logger.info(f"{type_operation.value} | compte {account_id} | montant {montant} | solde {compte.solde}")
        return compte
    except (SoldeInsuffisantError, PlafondDepasseError) as erreur:
        conn.rollback()
        logger.warning(f"ALERTE {type_operation.value} refusé | compte {account_id} | montant {montant} | {erreur}")
        raise
    except Exception as erreur:
        conn.rollback()  # on annule tout : ni solde modifié, ni transaction enregistrée
        logger.warning(f"{type_operation.value} refusé | compte {account_id} | montant {montant} | {erreur!r}")
        raise            # et on laisse l'erreur remonter jusqu'à la route
    finally:
        conn.close()


def virer(compte_source_id: int, compte_cible_id: int, montant: Decimal) -> tuple[Compte, Compte, Decimal]:
    """Virement entre deux comptes, éventuellement de devises différentes.

    Renvoie (compte source, compte cible, montant crédité dans la devise de la cible).
    """
    # 1. Le taux AVANT de verrouiller la base : un appel réseau (jusqu'à 5 s) ne doit
    #    pas bloquer toutes les autres opérations.
    conn = get_db_connection()
    devise_source = get_account_row(conn, compte_source_id)["currency"]
    devise_cible = get_account_row(conn, compte_cible_id)["currency"]
    conn.close()
    taux = obtenir_taux(devise_source, devise_cible)

    conn = get_db_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        source = construire_compte(get_account_row(conn, compte_source_id))
        cible = construire_compte(get_account_row(conn, compte_cible_id))

        if montant > 0:
            verifier_plafond_journalier(conn, compte_source_id, montant)
        source.retirer(montant)  # mêmes règles qu'un retrait (montant > 0, découvert, solde minimum)
        montant_converti = (montant * taux).quantize(Decimal("0.01"))  # arrondi au centime
        cible.deposer(montant_converti)

        update_balance(conn, compte_source_id, source.solde)
        update_balance(conn, compte_cible_id, cible.solde)
        insert_transaction(conn, compte_source_id, TransactionType.TRANSFER_OUT, montant, source.solde)
        insert_transaction(conn, compte_cible_id, TransactionType.TRANSFER_IN, montant_converti, cible.solde)
        conn.commit()
        logger.info(
            f"virement | {compte_source_id} -> {compte_cible_id} | {montant} {devise_source} "
            f"= {montant_converti} {devise_cible} (taux {taux})"
        )
        return source, cible, montant_converti
    except (SoldeInsuffisantError, PlafondDepasseError) as erreur:
        conn.rollback()
        logger.warning(f"ALERTE virement refusé | {compte_source_id} -> {compte_cible_id} | montant {montant} | {erreur}")
        raise
    except Exception as erreur:
        conn.rollback()
        logger.warning(f"virement refusé | {compte_source_id} -> {compte_cible_id} | montant {montant} | {erreur!r}")
        raise
    finally:
        conn.close()
