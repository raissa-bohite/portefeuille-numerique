import httpx2
from dependencies.helpers import EXCHANGE_RATE


def call_exchange_api(currency: str):

    exchange_url = f"{EXCHANGE_RATE}/{currency}"
    print(f"CALL EXCHANGE RATE: {exchange_url}")

    response = httpx2.get(url=exchange_url, timeout=5)

    return response.json()