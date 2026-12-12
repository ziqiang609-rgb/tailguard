"""Fictional sample holdings for demo mode.

These tokens, mints and numbers are invented for demonstration only and are
labelled as sample data everywhere they appear. They are NOT real market
data and must never be presented as such. Demo mode exists so judges can run
the full pipeline before/without a CoinGecko API key.
"""

SAMPLE_WALLET = "SampleWallet1111111111111111111111111111111"

# Normalized snapshot shape shared with live mode (see report.py).
SAMPLE_TOKENS = [
    {
        "mint": "sample-mint-steady-dex-token",
        "symbol": "STEADY",
        "name": "Steady Sample Token (fictional)",
        "balance_ui": 12_500.0,
        "price_usd": 0.42,
        "liquidity_usd": 1_850_000.0,
        "volume_h24_usd": 240_000.0,
        "fdv_usd": 9_800_000.0,
        "market_cap_usd": 9_100_000.0,
        "price_change_h24_pct": 3.2,
        "pool_created_at": "2025-06-14T00:00:00Z",
        "gt_score": 82.0,
        "gt_verified": True,
        "holders_count": 48_200,
        "top10_holder_pct": 18.4,
        "mint_authority": "no",
        "freeze_authority": "no",
        "is_honeypot": "no",
        "developer_holding_pct": 1.2,
    },
    {
        "mint": "sample-mint-thin-meme-token",
        "symbol": "THINMEME",
        "name": "Thin Meme Sample (fictional)",
        "balance_ui": 2_400_000.0,
        "price_usd": 0.0011,
        "liquidity_usd": 68_500.0,
        "volume_h24_usd": 6_200.0,
        "fdv_usd": 2_100_000.0,
        "market_cap_usd": None,
        "price_change_h24_pct": -19.5,
        "pool_created_at": "2026-11-18T00:00:00Z",
        "gt_score": 55.0,
        "gt_verified": False,
        "holders_count": 2_640,
        "top10_holder_pct": 37.9,
        "mint_authority": "no",
        "freeze_authority": "no",
        "is_honeypot": "unknown",
        "developer_holding_pct": 3.6,
    },
    {
        "mint": "sample-mint-rug-risk-token",
        "symbol": "RUGRISK",
        "name": "Rug Risk Sample (fictional)",
        "balance_ui": 900_000.0,
        "price_usd": 0.00007,
        "liquidity_usd": 640.0,
        "volume_h24_usd": 120.0,
        "fdv_usd": 420_000.0,
        "market_cap_usd": None,
        "price_change_h24_pct": -71.0,
        "pool_created_at": "2026-12-11T06:00:00Z",
        "gt_score": 18.0,
        "gt_verified": False,
        "holders_count": 57,
        "top10_holder_pct": 83.2,
        "mint_authority": "yes",
        "freeze_authority": "yes",
        "is_honeypot": "unknown",
        "developer_holding_pct": 21.5,
    },
]
