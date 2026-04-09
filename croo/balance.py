from __future__ import annotations

import httpx

from .errors import InsufficientBalanceError

DEFAULT_RPC_URL = "https://mainnet.base.org"

# ERC-20 balanceOf(address) selector
_BALANCE_OF_SELECTOR = "0x70a08231"


async def check_erc20_balance(
    rpc_url: str | None,
    wallet_addr: str,
    token_addr: str,
    price_str: str,
) -> None:
    """Query on-chain ERC-20 balance and raise if insufficient.

    Silently returns if any required field is missing.
    """
    if not wallet_addr or not token_addr or not price_str:
        return

    price = int(price_str)
    if price <= 0:
        return

    url = rpc_url or DEFAULT_RPC_URL
    # Pad address to 32 bytes for balanceOf call
    padded_addr = wallet_addr.lower().removeprefix("0x").zfill(64)
    data = _BALANCE_OF_SELECTOR + padded_addr

    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "eth_call",
        "params": [{"to": token_addr, "data": data}, "latest"],
    }

    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(url, json=payload)
        result = resp.json()

    hex_balance = result.get("result", "0x0")
    balance = int(hex_balance, 16)

    if balance < price:
        raise InsufficientBalanceError(token_addr, price, balance)
