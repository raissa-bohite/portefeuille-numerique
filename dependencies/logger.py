"""Journal des transactions et des erreurs (socle n°5).

Écrit dans wallet.log (ignoré par git) ET dans la console.
Niveaux : INFO = opération réussie, WARNING = opération refusée / alerte, ERROR = panne.
"""
import logging
import os

logger = logging.getLogger("wallet")

if not logger.handlers:  # évite d'ajouter les handlers deux fois si le module est réimporté
    logger.setLevel(logging.INFO)
    format_ = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")

    fichier = logging.FileHandler(os.getenv("LOG_FILE", "wallet.log"), encoding="utf-8")
    fichier.setFormatter(format_)
    logger.addHandler(fichier)

    console = logging.StreamHandler()
    console.setFormatter(format_)
    logger.addHandler(console)
