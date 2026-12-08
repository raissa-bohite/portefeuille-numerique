# 💳 Wallet — portefeuille électronique (API FastAPI)

Projet final de la formation Python (QAVAA INNOVATE). API REST qui simule un portefeuille électronique (sans argent réel) : clients, comptes courant / épargne, dépôts, retraits, virements multi-devises, relevé HTML et journal des opérations.

Base de code fournie par le formateur, complétée et corrigée.

## Fonctionnalités

| Socle | Où dans le code |
|---|---|
| Classes `Client`, `Compte`, `CompteCourant` (découvert), `CompteEpargne` (intérêts), solde protégé | `models/comptes.py` |
| Virement entre devises différentes : taux par API, fichier de secours si l'API est indisponible | `services/exchange.py`, `services/taux_secours.json` |
| API : créer un client, ouvrir un compte, déposer, retirer, virer, consulter un solde | `routers/` |
| Relevé de compte en HTML (Jinja2) | `routers/releve.html` |
| Journal des transactions et des erreurs (`logging`) | `dependencies/logger.py` → `wallet.log` |
| Base SQLite : clients, comptes, transactions | `dependencies/database.py` (`initialize_database`) |
| Inscription / connexion, mot de passe haché (bcrypt), JWT ; un client ne manipule que ses comptes | `auth/user.py`, `routers/account.py` |
| Tests pytest | `tests/` |

### Extension choisie : E2 — Plafonds et alertes

- **Plafond de retrait journalier** : par compte, la somme des retraits **et des virements sortants** de la journée ne peut pas dépasser `DAILY_WITHDRAWAL_LIMIT`.
- **Solde minimum** : un compte épargne ne peut pas descendre sous `SAVINGS_MIN_BALANCE`. Un compte courant, lui, peut aller jusqu'à `-OVERDRAFT_LIMIT` (découvert).
- Toute opération refusée renvoie une erreur **400** avec la raison, et une ligne `ALERTE` est écrite dans le journal :
  ```
  2026-12-08 23:40:12 | WARNING | ALERTE withdrawal refusé | compte 1 | montant 50 | Plafond journalier de 10 dépassé (...)
  ```

## Architecture

```
routers/        routes HTTP : droits d'accès (401/403/404), traduction des erreurs métier en 400
services/       orchestration d'une opération (charger → appliquer la règle → enregistrer) ; change de devises
models/         account.py, transaction.py, custom.py : forme des données de l'API (Pydantic)
                comptes.py : règles métier (POO)
repositories/   requêtes SQL
dependencies/   base de données, hachage, JWT, exceptions, journal
auth/           inscription, connexion, utilisateur courant
tests/          tests pytest
```

Choix techniques :
- **`Decimal` pour l'argent**, et montants stockés en `TEXT` dans SQLite : un `float` / `REAL` fait des erreurs d'arrondi (`0.1 + 0.2 != 0.3`).
- **Une transaction SQL par opération** (`commit` / `rollback`) : le solde et l'historique sont toujours cohérents. `BEGIN IMMEDIATE` empêche deux retraits simultanés de lire le même solde.
- **Le solde est protégé** (`@property` sans setter) et ne change que par `deposer` / `retirer`, qui valident l'opération.

## Installation

Prérequis : Python 3.13 ou plus.

```bash
git clone https://github.com/raissa-bohite/portefeuille-numerique.git
cd portefeuille-numerique

python3 -m venv env
source env/bin/activate          # Windows : env\Scripts\activate

pip install -r requirements-dev.txt

cp .env.example .env
# puis remplir SECRET_KEY dans .env :
python -c "import secrets; print(secrets.token_hex(32))"
```

## Lancement

```bash
fastapi dev main.py
```
La base `wallet.db` est créée automatiquement au démarrage. Documentation interactive : http://127.0.0.1:8000/docs

> Après une mise à jour du schéma, supprimer l'ancienne `wallet.db` : `CREATE TABLE IF NOT EXISTS` ne modifie pas une table existante.

## Tests

```bash
python -m pytest -v
```
Chaque test utilise une base SQLite temporaire : `wallet.db` n'est jamais modifiée. Les tests tournent sans `.env`.

## Exemples d'utilisation

Dans Swagger (`/docs`) : `POST /custom/register`, puis bouton **Authorize** (champ `username` = **email**).

Avec `curl` :
```bash
# Inscription
curl -X POST localhost:8000/custom/register -H "Content-Type: application/json" \
  -d '{"username":"awa","email":"awa@test.com","password":"secret1","created_at":"2026-12-08T10:00:00"}'

# Connexion -> access_token
TOKEN=$(curl -s -X POST localhost:8000/custom/login -d "username=awa@test.com&password=secret1" | python -c "import sys,json;print(json.load(sys.stdin)['access_token'])")

# Ouvrir un compte courant en XOF et un compte épargne en EUR (user_id renvoyé par /custom/me)
curl -X POST localhost:8000/accounts/create -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"user_id":1,"account_type":"checking","currency":"XOF","balance":0}'
curl -X POST localhost:8000/accounts/create -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"user_id":1,"account_type":"savings","currency":"EUR","balance":0}'

# Dépôt, retrait, virement (conversion XOF -> EUR)
curl -X POST localhost:8000/accounts/1/deposit  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" -d '{"amount":"100000"}'
curl -X POST localhost:8000/accounts/1/withdraw -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" -d '{"amount":"5000"}'
curl -X POST localhost:8000/accounts/1/transfer -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" -d '{"target_account_id":2,"amount":"65595.70"}'

# Solde, historique, relevé HTML
curl localhost:8000/accounts/1 -H "Authorization: Bearer $TOKEN"
curl localhost:8000/accounts/1/transactions -H "Authorization: Bearer $TOKEN"
curl localhost:8000/accounts/1/statement -H "Authorization: Bearer $TOKEN" > releve.html && open releve.html
```

## Routes principales

| Méthode | Route | Rôle |
|---|---|---|
| POST | `/custom/register` | Inscription |
| POST | `/custom/login` | Connexion (renvoie un JWT) |
| POST | `/accounts/create` | Ouvrir un compte (`checking` / `savings`, devise) |
| GET | `/accounts/all` | Mes comptes |
| GET | `/accounts/{id}` | Détail et solde d'un compte |
| POST | `/accounts/{id}/deposit` | Dépôt |
| POST | `/accounts/{id}/withdraw` | Retrait |
| POST | `/accounts/{id}/transfer` | Virement vers un autre compte (conversion de devise si besoin) |
| GET | `/accounts/{id}/transactions` | Historique |
| GET | `/accounts/{id}/statement` | Relevé HTML |

## Variables d'environnement

Voir `.env.example`. **Ne jamais publier le fichier `.env`.**
