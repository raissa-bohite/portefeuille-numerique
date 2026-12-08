import json
from decimal import Decimal
from pathlib import Path

import httpx2

from dependencies.exceptions import DeviseInconnueError
from dependencies.helpers import EXCHANGE_RATE
from dependencies.logger import logger

FICHIER_SECOURS = Path(__file__).parent / "taux_secours.json"


def call_exchange_api(currency: str):
    exchange_url = f"{EXCHANGE_RATE}/{currency}"
    logger.info(f"Appel API de change : {exchange_url}")
    response = httpx2.get(url=exchange_url, timeout=5)
    response.raise_for_status()  # une réponse 4xx/5xx devient une exception (sinon on lirait une page d'erreur)
    return response.json()


def obtenir_taux(devise_source: str, devise_cible: str) -> Decimal:
    """Combien vaut 1 devise_source en devise_cible. API d'abord, fichier de secours sinon."""
    if devise_source == devise_cible:
        return Decimal("1")
    try:
        taux = call_exchange_api(devise_source)["rates"][devise_cible]
        return Decimal(str(taux))
    except Exception as erreur:  # réseau coupé, timeout, API en panne, devise absente de la réponse...
        logger.warning(f"API de change indisponible ({erreur!r}) : utilisation du fichier de secours")
        return _taux_de_secours(devise_source, devise_cible)


def _taux_de_secours(devise_source: str, devise_cible: str) -> Decimal:
    taux = json.loads(FICHIER_SECOURS.read_text(encoding="utf-8"))["rates"]  # tous exprimés pour 1 EUR
    if devise_source not in taux or devise_cible not in taux:
        raise DeviseInconnueError(f"Aucun taux disponible pour {devise_source} -> {devise_cible}")
    # Taux croisé via l'euro : 1 source = (1 / taux_source) EUR = (taux_cible / taux_source) cible
    return Decimal(str(taux[devise_cible])) / Decimal(str(taux[devise_source]))
