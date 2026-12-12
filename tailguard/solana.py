"""Solana JSON-RPC reads (stdlib only). Read-only: no signing, no custody.

Uses getTokenAccountsByOwner with jsonParsed encoding for both the classic
SPL Token program and Token-2022, plus getBalance for native SOL.
RPC endpoint is configurable via SOLANA_RPC_URL.
"""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request

TOKEN_PROGRAM = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
TOKEN_2022_PROGRAM = "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
DEFAULT_RPC = "https://api.mainnet-beta.solana.com"
_BASE58 = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$")


class SolanaError(RuntimeError):
    pass


def is_valid_address(address: str) -> bool:
    return bool(address and _BASE58.match(address.strip()))


class SolanaClient:
    def __init__(self, rpc_url: str | None = None, timeout: float = 20.0):
        self.rpc_url = rpc_url or os.environ.get("SOLANA_RPC_URL", DEFAULT_RPC)
        self.timeout = timeout

    def _call(self, method: str, params: list) -> dict:
        payload = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
        req = urllib.request.Request(self.rpc_url, data=payload,
                                     headers={"content-type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                body = json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError) as e:
            raise SolanaError(f"Solana RPC {method} failed: {e}") from e
        if "error" in body:
            raise SolanaError(f"Solana RPC {method} error: {body['error']}")
        return body.get("result", {})

    def get_sol_balance(self, owner: str) -> float:
        result = self._call("getBalance", [owner])
        return (result.get("value", 0) or 0) / 1_000_000_000

    def get_token_holdings(self, owner: str) -> list[dict]:
        """Return non-zero SPL / Token-2022 holdings: [{mint, amount_ui, decimals}]."""
        holdings: dict[str, dict] = {}
        for program in (TOKEN_PROGRAM, TOKEN_2022_PROGRAM):
            result = self._call("getTokenAccountsByOwner", [
                owner, {"programId": program}, {"encoding": "jsonParsed"},
            ])
            for item in parse_token_accounts(result):
                if item["amount_ui"] > 0:
                    holdings[item["mint"]] = item
        return sorted(holdings.values(), key=lambda h: -h["amount_ui"])


def parse_token_accounts(result: dict) -> list[dict]:
    """Parse a getTokenAccountsByOwner jsonParsed result (pure, unit-tested)."""
    out = []
    for entry in (result or {}).get("value", []):
        try:
            info = entry["account"]["data"]["parsed"]["info"]
            amount = info["tokenAmount"]
            out.append({
                "mint": info["mint"],
                "amount_ui": float(amount.get("uiAmount") or 0),
                "decimals": amount.get("decimals"),
            })
        except (KeyError, TypeError, ValueError):
            continue
    return out
