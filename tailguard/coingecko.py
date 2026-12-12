"""CoinGecko onchain API client (stdlib only).

Endpoints verified against https://docs.coingecko.com on 2026-12-12:
- GET /onchain/networks/{network}/tokens/{address}?include=top_pools
    Token Data: price_usd, fdv_usd, market_cap_usd, total_reserve_in_usd,
    volume_usd.h24; included top pool carries price_change_percentage,
    reserve_in_usd, pool_created_at, transactions.
    https://docs.coingecko.com/demo/reference/token-data-contract-address
- GET /onchain/networks/{network}/tokens/{address}/info
    Token Info: gt_score, gt_verified, holders{count,distribution_percentage
    {top_10,11_20,21_40,rest} on Solana}, mint_authority, freeze_authority,
    is_honeypot, developer_holding_percentage.
    https://docs.coingecko.com/demo/reference/token-info-contract-address
- GET /onchain/networks/{network}/tokens/{address}/top_holders
    Analyst plan and above. Live-verified 2026-12-12 with the hackathon
    Analyst key: data.attributes.holders[] = {rank, address, label, amount,
    percentage, value}, plus data.attributes.last_updated_at.
    https://docs.coingecko.com/reference/top-token-holders-token-address

Auth (docs "Data Delivery Methods"): paid/Analyst keys use
https://pro-api.coingecko.com/api/v3 with header x-cg-pro-api-key;
Demo keys use https://api.coingecko.com/api/v3 with x-cg-demo-api-key.
The key is read from the environment only and never stored in the repo.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

NETWORK = "solana"  # GeckoTerminal network id for Solana


class CoinGeckoError(RuntimeError):
    pass


class CoinGeckoClient:
    def __init__(self, api_key: str | None = None, tier: str | None = None, timeout: float = 30.0):
        self.api_key = api_key if api_key is not None else os.environ.get("COINGECKO_API_KEY", "")
        self.tier = (tier or os.environ.get("COINGECKO_API_TIER", "pro")).lower()
        self.timeout = timeout
        if self.tier == "demo":
            self.base_url = "https://api.coingecko.com/api/v3"
            self.header = "x-cg-demo-api-key"
        else:  # Analyst / Lite / Pro / Enterprise
            self.base_url = "https://pro-api.coingecko.com/api/v3"
            self.header = "x-cg-pro-api-key"

    @property
    def configured(self) -> bool:
        return bool(self.api_key)

    def _get(self, path: str) -> dict:
        if not self.configured:
            raise CoinGeckoError("COINGECKO_API_KEY is not set")
        req = urllib.request.Request(
            self.base_url + path,
            headers={self.header: self.api_key, "accept": "application/json",
                     "user-agent": "TailGuard/0.1 (hackathon)"},
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:300]
            raise CoinGeckoError(f"CoinGecko HTTP {e.code} for {path}: {body}") from e
        except (urllib.error.URLError, TimeoutError) as e:
            raise CoinGeckoError(f"CoinGecko request failed for {path}: {e}") from e

    def token_data(self, mint: str) -> dict:
        return self._get(f"/onchain/networks/{NETWORK}/tokens/{mint}?include=top_pools")

    def token_info(self, mint: str) -> dict:
        return self._get(f"/onchain/networks/{NETWORK}/tokens/{mint}/info")

    def top_holders(self, mint: str) -> dict:
        # Analyst+ endpoint; live-verified shape (see module docstring).
        return self._get(f"/onchain/networks/{NETWORK}/tokens/{mint}/top_holders")
