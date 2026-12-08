from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from routers.custom import router as custom_router
from routers.account import router as account_router
from dependencies.database import initialize_database
from services.exchange import call_exchange_api
from dependencies.logger import logger

initialize_database()

app = FastAPI()


@app.exception_handler(Exception)
async def journaliser_erreur_inattendue(request: Request, exc: Exception):
    """Toute erreur non prévue est journalisée avec sa trace, et le client reçoit un 500 sans détail interne."""
    logger.exception(f"Erreur inattendue sur {request.method} {request.url.path}")
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})

app.include_router(custom_router)
app.include_router(account_router)

@app.get("/")
def read_root():
    return {"Hello": "World"}


@app.get("/exchange/{currency}")
def get_exchange(currency: str):
    data = call_exchange_api(currency)

    return {"message": "success", "data": data}