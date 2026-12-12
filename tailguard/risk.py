"""Transparent, rule-based risk scoring for long-tail Solana tokens.

Every deduction carries the rule that fired, a human-readable reason, the
observed value, and the data source (CoinGecko endpoint + field) so a judge
can trace every number back to the API response it came from.

Score starts at 100. Grades: green >= 75, yellow 50-74, red < 50.
This is a risk-screening heuristic, not financial advice and not a price
prediction. TailGuard never trades or custodies funds.
"""
from __future__ import annotations

from datetime import datetime, timezone


def _num(value):
    try:
        if value is None:
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _finding(rule, deduction, reason, value, source):
    return {
        "rule": rule,
        "deduction": deduction,
        "reason": reason,
        "value": value,
        "source": source,
    }


def score_token(token: dict, now: datetime | None = None) -> dict:
    """Score one normalized token snapshot. See report.normalize_* for shape."""
    now = now or datetime.now(timezone.utc)
    findings = []
    # Established context (live-verified 2026-12-12): for a GT-verified token
    # with deep liquidity and a huge holder base (e.g. USDC), a brand-new top
    # pool or an issuer-held mint/freeze authority is noise, not a rug signal.
    # Those rules are softened/skipped; concentration etc. still apply.
    established = (
        token.get("gt_verified") is True
        and (_num(token.get("liquidity_usd")) or 0) >= 1_000_000
        and (_num(token.get("holders_count")) or 0) >= 100_000
    )

    liquidity = _num(token.get("liquidity_usd"))
    if liquidity is None:
        findings.append(_finding("liquidity_unknown", 10,
            "No DEX liquidity figure returned; exit depth cannot be verified.",
            None, "token_data.total_reserve_in_usd"))
    elif liquidity < 1_000:
        findings.append(_finding("liquidity_critical", 35,
            f"Total DEX liquidity is only ${liquidity:,.0f}; selling any size would move the price heavily.",
            liquidity, "token_data.total_reserve_in_usd"))
    elif liquidity < 10_000:
        findings.append(_finding("liquidity_thin", 25,
            f"Total DEX liquidity is ${liquidity:,.0f}, thin for a held position.",
            liquidity, "token_data.total_reserve_in_usd"))
    elif liquidity < 50_000:
        findings.append(_finding("liquidity_low", 15,
            f"Total DEX liquidity is ${liquidity:,.0f}.",
            liquidity, "token_data.total_reserve_in_usd"))
    elif liquidity < 250_000:
        findings.append(_finding("liquidity_modest", 7,
            f"Total DEX liquidity is ${liquidity:,.0f}, modest but workable.",
            liquidity, "token_data.total_reserve_in_usd"))

    top10 = _num(token.get("top10_holder_pct"))
    if top10 is None:
        findings.append(_finding("holder_concentration_unknown", 6,
            "Holder distribution not returned (beta data); concentration is unverified.",
            None, "token_info.holders.distribution_percentage.top_10"))
    elif top10 > 60:
        findings.append(_finding("holder_concentration_high", 25,
            f"Top 10 holders control {top10:.1f}% of supply; a single exit can crater the price.",
            top10, "token_info.holders.distribution_percentage.top_10"))
    elif top10 > 40:
        findings.append(_finding("holder_concentration_elevated", 15,
            f"Top 10 holders control {top10:.1f}% of supply.",
            top10, "token_info.holders.distribution_percentage.top_10"))
    elif top10 > 25:
        findings.append(_finding("holder_concentration_moderate", 7,
            f"Top 10 holders control {top10:.1f}% of supply.",
            top10, "token_info.holders.distribution_percentage.top_10"))

    if str(token.get("mint_authority", "")).lower() == "yes":
        findings.append(_finding("mint_authority_enabled", 5 if established else 20,
            "Mint authority is still enabled; supply can be inflated by the authority holder."
            + (" (GT-verified established token: authority is issuer-held, softened.)" if established else ""),
            token.get("mint_authority"), "token_info.mint_authority"))
    if str(token.get("freeze_authority", "")).lower() == "yes":
        findings.append(_finding("freeze_authority_enabled", 5 if established else 15,
            "Freeze authority is still enabled; token accounts can be frozen."
            + (" (GT-verified established token: authority is issuer-held, softened.)" if established else ""),
            token.get("freeze_authority"), "token_info.freeze_authority"))

    honeypot = str(token.get("is_honeypot", "")).lower()
    if honeypot == "yes":
        findings.append(_finding("honeypot_flagged", 40,
            "Flagged as a honeypot: buying may be possible while selling is blocked.",
            token.get("is_honeypot"), "token_info.is_honeypot"))
    elif honeypot in ("unknown", "") and not established:
        findings.append(_finding("honeypot_unknown", 5,
            "Honeypot status is unknown, not confirmed safe.",
            token.get("is_honeypot"), "token_info.is_honeypot"))

    gt = _num(token.get("gt_score"))
    if gt is None:
        findings.append(_finding("gt_score_missing", 8,
            "No GT Score returned for this token.",
            None, "token_info.gt_score"))
    elif gt < 30:
        findings.append(_finding("gt_score_low", 20,
            f"GT Score is {gt:.0f}/100, in the lowest trust band.",
            gt, "token_info.gt_score"))
    elif gt < 50:
        findings.append(_finding("gt_score_weak", 10,
            f"GT Score is {gt:.0f}/100.",
            gt, "token_info.gt_score"))
    elif gt < 70:
        findings.append(_finding("gt_score_middling", 4,
            f"GT Score is {gt:.0f}/100.",
            gt, "token_info.gt_score"))

    change = _num(token.get("price_change_h24_pct"))
    if change is not None and abs(change) > 50:
        findings.append(_finding("price_move_extreme_24h", 12,
            f"Price moved {change:+.1f}% in 24h in the top pool; volatility is extreme.",
            change, "token_data.included[top_pool].price_change_percentage.h24"))
    elif change is not None and abs(change) > 25:
        findings.append(_finding("price_move_large_24h", 6,
            f"Price moved {change:+.1f}% in 24h in the top pool.",
            change, "token_data.included[top_pool].price_change_percentage.h24"))

    holders = _num(token.get("holders_count"))
    if holders is not None and holders < 100:
        findings.append(_finding("holders_few", 10,
            f"Only {holders:,.0f} holders; the market is a handful of wallets.",
            holders, "token_info.holders.count"))
    elif holders is not None and holders < 1_000:
        findings.append(_finding("holders_small", 5,
            f"{holders:,.0f} holders, a small holder base.",
            holders, "token_info.holders.count"))

    dev = _num(token.get("developer_holding_pct"))
    if dev is not None and dev > 10:
        findings.append(_finding("developer_holding_high", 10,
            f"Developer wallet holds {dev:.1f}% of supply.",
            dev, "token_info.developer_holding_percentage"))
    elif dev is not None and dev > 5:
        findings.append(_finding("developer_holding_elevated", 5,
            f"Developer wallet holds {dev:.1f}% of supply.",
            dev, "token_info.developer_holding_percentage"))

    fdv = _num(token.get("fdv_usd"))
    if fdv and liquidity and liquidity > 0 and not established:
        ratio = fdv / liquidity
        if ratio > 50:
            findings.append(_finding("fdv_liquidity_gap", 10,
                f"FDV is {ratio:.0f}x total DEX liquidity; paper value far exceeds exit depth.",
                round(ratio, 2), "token_data.fdv_usd / token_data.total_reserve_in_usd"))
        elif ratio > 20:
            findings.append(_finding("fdv_liquidity_gap_moderate", 5,
                f"FDV is {ratio:.0f}x total DEX liquidity.",
                round(ratio, 2), "token_data.fdv_usd / token_data.total_reserve_in_usd"))

    volume = _num(token.get("volume_h24_usd"))
    if volume is not None and volume < 500:
        findings.append(_finding("volume_dead_24h", 8,
            f"24h DEX volume is only ${volume:,.0f}; the token barely trades.",
            volume, "token_data.volume_usd.h24"))

    created = token.get("pool_created_at")
    if created and not established:
        try:
            created_dt = datetime.fromisoformat(str(created).replace("Z", "+00:00"))
            age_days = (now - created_dt).total_seconds() / 86400
            if age_days < 1:
                findings.append(_finding("pool_brand_new", 10,
                    "Top pool is less than a day old; no track record yet.",
                    created, "token_data.included[top_pool].pool_created_at"))
            elif age_days < 7:
                findings.append(_finding("pool_young", 5,
                    f"Top pool is {age_days:.1f} days old.",
                    created, "token_data.included[top_pool].pool_created_at"))
        except ValueError:
            pass

    score = max(0, min(100, 100 - sum(f["deduction"] for f in findings)))
    grade = "green" if score >= 75 else "yellow" if score >= 50 else "red"
    action = {
        "green": "Monitor — no structural red flags found in the data checked.",
        "yellow": "Watch closely — consider trimming size or setting an exit review trigger.",
        "red": "Exit review — structural risks outweigh the position; verify you can actually sell.",
    }[grade]
    return {"score": score, "grade": grade, "findings": findings, "suggested_action": action}


def build_memo(token: dict, scored: dict) -> str:
    """Deterministic due-diligence memo; every figure comes from the snapshot."""
    symbol = token.get("symbol") or "UNKNOWN"
    parts = [f"{symbol} scores {scored['score']}/100 ({scored['grade']})."]
    if token.get("value_usd") is not None:
        parts.append(f"Position value ≈ ${token['value_usd']:,.2f}.")
    if token.get("liquidity_usd") is not None:
        parts.append(f"DEX liquidity ${token['liquidity_usd']:,.0f} (CoinGecko total_reserve_in_usd).")
    if token.get("top10_holder_pct") is not None:
        parts.append(f"Top-10 holders {token['top10_holder_pct']:.1f}% of supply.")
    if token.get("largest_holder_pct") is not None:
        label = token.get("largest_holder_label")
        parts.append(f"Largest single holder {token['largest_holder_pct']:.1f}%"
                     + (f" ({label})" if label else "") + " (CoinGecko top_holders).")
    if token.get("gt_score") is not None:
        parts.append(f"GT Score {token['gt_score']:.0f}/100.")
    top = sorted(scored["findings"], key=lambda f: -f["deduction"])[:2]
    for f in top:
        parts.append(f"Main flag: {f['reason']}")
    if not top:
        parts.append("No rule fired against this token in the checks run.")
    parts.append(scored["suggested_action"])
    return " ".join(parts)
