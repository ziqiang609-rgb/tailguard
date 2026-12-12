"""Report orchestration: wallet holdings -> CoinGecko data -> risk report."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from .coingecko import CoinGeckoClient, CoinGeckoError
from .risk import build_memo, score_token
from .sample_data import SAMPLE_TOKENS, SAMPLE_WALLET
from .solana import SolanaClient, SolanaError, is_valid_address

MAX_TOKENS = 30  # cap CoinGecko calls per report (up to 3 calls per token)


def _f(value):
    try:
        return None if value is None else float(value)
    except (TypeError, ValueError):
        return None


def normalize(mint: str, balance_ui: float, token_data: dict, token_info: dict,
              top_holders: dict | None = None) -> dict:
    """Merge CoinGecko Token Data + Token Info (+ Top Holders) into one snapshot.

    Field names follow the documented response shapes (see coingecko.py),
    live-verified against the Analyst key on 2026-12-12.
    """
    data_attrs = ((token_data or {}).get("data") or {}).get("attributes") or {}
    info_attrs = ((token_info or {}).get("data") or {}).get("attributes") or {}
    pools = [p.get("attributes") or {} for p in (token_data or {}).get("included") or []]
    top_pool = max(pools, key=lambda p: _f(p.get("reserve_in_usd")) or 0, default={})
    holders = info_attrs.get("holders") or {}
    distribution = holders.get("distribution_percentage") or {}
    # Top Holders (Analyst+): data.attributes.holders[] {rank,address,label,
    # amount,percentage,value}. Largest holder + top-10 fallback when Token
    # Info distribution is missing.
    th_attrs = ((top_holders or {}).get("data") or {}).get("attributes") or {}
    th_list = [h for h in th_attrs.get("holders") or [] if isinstance(h, dict)]
    th_list.sort(key=lambda h: h.get("rank") or 999)
    largest = th_list[0] if th_list else {}
    top10 = _f(distribution.get("top_10"))
    if top10 is None and th_list:
        pcts = [_f(h.get("percentage")) for h in th_list[:10]]
        if all(p is not None for p in pcts):
            top10 = round(sum(pcts), 4)
    price = _f(data_attrs.get("price_usd"))
    return {
        "mint": mint,
        "symbol": data_attrs.get("symbol") or info_attrs.get("symbol"),
        "name": data_attrs.get("name") or info_attrs.get("name"),
        "balance_ui": balance_ui,
        "price_usd": price,
        "value_usd": (balance_ui * price) if price is not None else None,
        "liquidity_usd": _f(data_attrs.get("total_reserve_in_usd")),
        "volume_h24_usd": _f((data_attrs.get("volume_usd") or {}).get("h24")),
        "fdv_usd": _f(data_attrs.get("fdv_usd")),
        "market_cap_usd": _f(data_attrs.get("market_cap_usd")),
        "price_change_h24_pct": _f((top_pool.get("price_change_percentage") or {}).get("h24")),
        "top_pool_reserve_usd": _f(top_pool.get("reserve_in_usd")),
        "pool_created_at": top_pool.get("pool_created_at"),
        "gt_score": _f(info_attrs.get("gt_score")),
        "gt_verified": info_attrs.get("gt_verified"),
        "holders_count": holders.get("count"),
        "top10_holder_pct": top10,
        "largest_holder_pct": _f(largest.get("percentage")),
        "largest_holder_address": largest.get("address"),
        "largest_holder_label": largest.get("label"),
        "mint_authority": info_attrs.get("mint_authority"),
        "freeze_authority": info_attrs.get("freeze_authority"),
        "is_honeypot": info_attrs.get("is_honeypot"),
        "developer_holding_pct": _f(info_attrs.get("developer_holding_percentage")),
    }


def _finish(wallet: str, mode: str, tokens: list[dict], errors: list[str]) -> dict:
    rows = []
    for token in tokens:
        if token.get("value_usd") is None and token.get("price_usd") is not None:
            token["value_usd"] = token["balance_ui"] * token["price_usd"]
        scored = score_token(token)
        rows.append({**token, **scored, "memo": build_memo(token, scored)})
    rows.sort(key=lambda r: (r["score"], -(r.get("value_usd") or 0)))
    total_value = sum(r.get("value_usd") or 0 for r in rows)
    at_risk = sum(r.get("value_usd") or 0 for r in rows if r["grade"] == "red")
    return {
        "wallet": wallet,
        "mode": mode,  # "sample" (fictional data) or "live" (CoinGecko + Solana RPC)
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "token_count": len(rows),
        "total_value_usd": round(total_value, 2),
        "value_in_red_usd": round(at_risk, 2),
        "grade_counts": {g: sum(1 for r in rows if r["grade"] == g)
                         for g in ("green", "yellow", "red")},
        "tokens": rows,
        "errors": errors,
        "attribution": "Market and security data provided by CoinGecko (https://www.coingecko.com).",
        "disclaimer": "Risk screening only — not financial advice. TailGuard never trades or custodies funds.",
    }


def sample_report() -> dict:
    tokens = [dict(t) for t in SAMPLE_TOKENS]
    return _finish(SAMPLE_WALLET, "sample", tokens, [])


def live_report(wallet: str, solana: SolanaClient | None = None,
                coingecko: CoinGeckoClient | None = None) -> dict:
    wallet = (wallet or "").strip()
    if not is_valid_address(wallet):
        raise ValueError("Enter a valid Solana wallet address (base58, 32-44 chars).")
    solana = solana or SolanaClient()
    coingecko = coingecko or CoinGeckoClient()
    if not coingecko.configured:
        raise ValueError("COINGECKO_API_KEY is not set; use demo mode or add your Analyst key to .env.")
    try:
        holdings = solana.get_token_holdings(wallet)
    except SolanaError as e:
        raise ValueError(str(e)) from e
    errors: list[str] = []
    if len(holdings) > MAX_TOKENS:
        errors.append(f"Wallet holds {len(holdings)} tokens; showing the first {MAX_TOKENS} by balance.")
        holdings = holdings[:MAX_TOKENS]
    def fetch(holding):
        mint = holding["mint"]
        try:
            td, ti = coingecko.token_data(mint), coingecko.token_info(mint)
            try:
                th = coingecko.top_holders(mint)  # Analyst+; best-effort enrichment
            except CoinGeckoError:
                th = None
            return normalize(mint, holding["amount_ui"], td, ti, th), None
        except CoinGeckoError as e:
            # Never surface raw API errors in the UI; a token CoinGecko
            # doesn't index is scored as unverified (missing data is
            # penalised, not treated as safe).
            note = ("not-indexed" if "HTTP 404" in str(e) else "lookup-failed")
            return ({"mint": mint, "symbol": None, "name": None,
                     "balance_ui": holding["amount_ui"], "price_usd": None,
                     "value_usd": None, "liquidity_usd": None}, note)

    # Parallel fetch: sequential was ~2s/token live (56s for 27 tokens);
    # Analyst limit is 500 RPM, so 8 workers stays well within budget.
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(fetch, holdings))
    tokens = [snap for snap, _ in results]
    notes = [err for _, err in results if err]
    not_indexed = notes.count("not-indexed")
    if not_indexed:
        errors.append(f"{not_indexed} token(s) not indexed by CoinGecko yet — "
                      "scored as unverified, not assumed safe.")
    failed = notes.count("lookup-failed")
    if failed:
        errors.append(f"CoinGecko lookup failed for {failed} token(s) — "
                      "scored as unverified.")
    return _finish(wallet, "live", tokens, errors)
