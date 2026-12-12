import unittest
from datetime import datetime, timezone

from tailguard.report import live_report, normalize, sample_report
from tailguard.risk import build_memo, score_token
from tailguard.solana import is_valid_address, parse_token_accounts

NOW = datetime(2026, 12, 12, tzinfo=timezone.utc)

HEALTHY = {
    "symbol": "OK", "liquidity_usd": 2_000_000, "top10_holder_pct": 15.0,
    "mint_authority": "no", "freeze_authority": "no", "is_honeypot": "no",
    "gt_score": 85, "price_change_h24_pct": 2.0, "holders_count": 50_000,
    "developer_holding_pct": 1.0, "fdv_usd": 10_000_000,
    "volume_h24_usd": 300_000, "pool_created_at": "2025-01-01T00:00:00Z",
}
RISKY = {
    "symbol": "BAD", "liquidity_usd": 500, "top10_holder_pct": 85.0,
    "mint_authority": "yes", "freeze_authority": "yes", "is_honeypot": "unknown",
    "gt_score": 15, "price_change_h24_pct": -70.0, "holders_count": 40,
    "developer_holding_pct": 25.0, "fdv_usd": 500_000,
    "volume_h24_usd": 100, "pool_created_at": "2026-12-11T12:00:00Z",
}


class TestRiskScoring(unittest.TestCase):
    def test_healthy_token_is_green(self):
        scored = score_token(HEALTHY, now=NOW)
        self.assertEqual(scored["grade"], "green")
        self.assertGreaterEqual(scored["score"], 90)

    def test_risky_token_is_red_and_clamped(self):
        scored = score_token(RISKY, now=NOW)
        self.assertEqual(scored["grade"], "red")
        self.assertGreaterEqual(scored["score"], 0)
        rules = {f["rule"] for f in scored["findings"]}
        self.assertIn("mint_authority_enabled", rules)
        self.assertIn("liquidity_critical", rules)
        self.assertIn("holder_concentration_high", rules)

    def test_every_finding_has_source_and_reason(self):
        for token in (HEALTHY, RISKY, {}):
            for f in score_token(token, now=NOW)["findings"]:
                self.assertTrue(f["source"])
                self.assertTrue(f["reason"])
                self.assertGreater(f["deduction"], 0)

    def test_missing_data_is_penalised_not_ignored(self):
        scored = score_token({}, now=NOW)
        self.assertLess(scored["score"], 100)
        self.assertIn("liquidity_unknown", {f["rule"] for f in scored["findings"]})

    def test_memo_cites_figures(self):
        token = {**HEALTHY, "value_usd": 1234.5}
        memo = build_memo(token, score_token(token, now=NOW))
        self.assertIn("OK scores", memo)
        self.assertIn("$1,234.50", memo)


class TestNormalize(unittest.TestCase):
    def test_merges_documented_response_shapes(self):
        token_data = {"data": {"attributes": {
            "symbol": "WOJAK", "name": "Wojak", "price_usd": "0.002",
            "total_reserve_in_usd": "324836.69", "fdv_usd": "2107721.35",
            "market_cap_usd": "2107721.35", "volume_usd": {"h24": "235212.15"}}},
            "included": [{"attributes": {"reserve_in_usd": "378242.85",
                "pool_created_at": "2025-11-03T20:41:29Z",
                "price_change_percentage": {"h24": "-18.37"}}}]}
        token_info = {"data": {"attributes": {
            "gt_score": 72.7, "gt_verified": True, "mint_authority": "no",
            "freeze_authority": "no", "is_honeypot": "unknown",
            "developer_holding_percentage": "10.72",
            "holders": {"count": 19901,
                        "distribution_percentage": {"top_10": "32.9547"}}}}}
        snap = normalize("Mint111", 1000.0, token_data, token_info)
        self.assertEqual(snap["symbol"], "WOJAK")
        self.assertAlmostEqual(snap["value_usd"], 2.0)
        self.assertAlmostEqual(snap["top10_holder_pct"], 32.9547)
        self.assertAlmostEqual(snap["price_change_h24_pct"], -18.37)


class TestLiveVerifiedShapes(unittest.TestCase):
    # Shapes/values live-verified against the Analyst key on 2026-12-12 (USDC).
    def test_top_holders_normalize_and_top10_fallback(self):
        top_holders = {"data": {"attributes": {"holders": [
            {"rank": 2, "address": "WalletB", "label": None, "percentage": "8.3212"},
            {"rank": 1, "address": "WalletA", "label": "Exchange", "percentage": "21.6701"},
        ]}}}
        snap = normalize("Mint111", 1.0, {"data": {"attributes": {}}},
                         {"data": {"attributes": {"holders": {"count": 1000}}}},
                         top_holders)
        self.assertAlmostEqual(snap["largest_holder_pct"], 21.6701)
        self.assertEqual(snap["largest_holder_label"], "Exchange")
        self.assertAlmostEqual(snap["top10_holder_pct"], 29.9913)  # computed fallback

    def test_established_verified_token_not_red(self):
        usdc_like = {
            "symbol": "USDC", "liquidity_usd": 295_962_929.0,
            "top10_holder_pct": 42.5466, "mint_authority": "yes",
            "freeze_authority": "yes", "is_honeypot": "unknown",
            "gt_score": 79.2, "gt_verified": True, "price_change_h24_pct": -0.15,
            "holders_count": 9_680_123, "developer_holding_pct": None,
            "fdv_usd": 8_520_230_035.0, "volume_h24_usd": 482_567_578.0,
            "pool_created_at": "2026-12-11T04:37:36Z",
        }
        scored = score_token(usdc_like, now=NOW)
        self.assertNotEqual(scored["grade"], "red")
        rules = {f["rule"] for f in scored["findings"]}
        self.assertNotIn("pool_brand_new", rules)
        self.assertNotIn("honeypot_unknown", rules)


class TestSolanaParsing(unittest.TestCase):
    def test_parse_token_accounts(self):
        result = {"value": [{"account": {"data": {"parsed": {"info": {
            "mint": "MintAAA", "tokenAmount": {"uiAmount": 12.5, "decimals": 6}}}}}}]}
        self.assertEqual(parse_token_accounts(result),
                         [{"mint": "MintAAA", "amount_ui": 12.5, "decimals": 6}])

    def test_address_validation(self):
        self.assertTrue(is_valid_address("So11111111111111111111111111111111111111112"))
        self.assertFalse(is_valid_address("not an address!"))
        self.assertFalse(is_valid_address(""))


class TestLiveReportParallel(unittest.TestCase):
    def test_live_report_with_fake_clients(self):
        class FakeSolana:
            def get_token_holdings(self, wallet):
                return [{"mint": "MintAAA", "amount_ui": 10.0},
                        {"mint": "MintBBB", "amount_ui": 5.0}]

        class FakeCoinGecko:
            configured = True

            def token_data(self, mint):
                return {"data": {"attributes": {
                    "symbol": mint[-3:], "price_usd": "2",
                    "total_reserve_in_usd": "1000000",
                    "volume_usd": {"h24": "100000"}}}, "included": []}

            def token_info(self, mint):
                return {"data": {"attributes": {
                    "gt_score": 80, "gt_verified": True,
                    "mint_authority": "no", "freeze_authority": "no",
                    "is_honeypot": "no",
                    "holders": {"count": 50000,
                                "distribution_percentage": {"top_10": "10"}}}}}

            def top_holders(self, mint):
                return {"data": {"attributes": {"holders": [
                    {"rank": 1, "address": "W1", "label": None, "percentage": "3.5"}]}}}

        report = live_report("So11111111111111111111111111111111111111112",
                             solana=FakeSolana(), coingecko=FakeCoinGecko())
        self.assertEqual(report["mode"], "live")
        self.assertEqual(report["token_count"], 2)
        self.assertEqual(report["errors"], [])
        self.assertTrue(all(t["largest_holder_pct"] == 3.5 for t in report["tokens"]))


class TestSampleReport(unittest.TestCase):
    def test_sample_is_labelled_and_graded(self):
        report = sample_report()
        self.assertEqual(report["mode"], "sample")
        self.assertEqual(report["token_count"], 3)
        grades = {t["symbol"]: t["grade"] for t in report["tokens"]}
        self.assertEqual(grades["STEADY"], "green")
        self.assertEqual(grades["THINMEME"], "yellow")
        self.assertEqual(grades["RUGRISK"], "red")


if __name__ == "__main__":
    unittest.main()
