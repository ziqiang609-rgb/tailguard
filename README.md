# TailGuard 🛡️

**Paste a Solana wallet. TailGuard reviews every long-tail token you hold with
CoinGecko onchain data and flags the ones that can hurt you — with receipts.**

Built for the Superteam Earn × CoinGecko *Long Tail: AI Agents* hackathon
(AI Agents track). Long-tail holders can't tell a thin-liquidity meme from a
mint-authority rug until they try to sell. TailGuard reads the wallet, pulls
CoinGecko market + security data for each holding, applies transparent risk
rules, and writes a due-diligence memo per token. Every deduction cites the
exact CoinGecko field behind it. Read-only by design: no trading, no signing,
no custody, no price predictions.

![Sample report overview](docs/screenshots/01-sample-report.png)
*Sample mode (fictional data, labelled in the UI): summary cards plus the
red-rated token card.*

![Live report overview](docs/screenshots/02-live-report.png)
*Live mode on a real public wallet (2026-12-12): 30 tokens reviewed,
21 red / 8 yellow / 1 green. Tokens CoinGecko hasn't indexed are scored
as unverified, not assumed safe.*

![Findings with CoinGecko source fields](docs/screenshots/03-findings-with-sources.png)
*Every deduction cites the exact CoinGecko field behind it.*

![Red dust vs green USDC in the same live report](docs/screenshots/04-live-red-vs-usdc-green.png)
*Same wallet, same rules: a 0/100 dust token vs USDC at 75/100 (green),
with issuer-held authority flagged but softened for the verified token.
Two cards from the same live report, stacked.*

## Quick start

Zero dependencies — Python 3.10+ standard library only.

```bash
# Demo mode (fictional sample data, clearly labelled in the UI):
python3 app.py
# open http://127.0.0.1:8765

# Live mode:
cp .env.example .env   # add your COINGECKO_API_KEY (Analyst key, tier=pro)
python3 app.py
```

Then paste any Solana wallet address and run the report. Without a key the
app automatically serves the labelled sample report so the full pipeline can
be reviewed end to end.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## How CoinGecko API is used

CoinGecko data drives every number in the report. Endpoints verified against
[docs.coingecko.com](https://docs.coingecko.com) (2026-12-12); network id
`solana` (GeckoTerminal id, per the onchain docs):

| Endpoint | What it powers |
|---|---|
| `GET /onchain/networks/solana/tokens/{address}?include=top_pools` (Token Data) | Price, position value, FDV/market cap, total DEX liquidity (`total_reserve_in_usd`), 24h volume; top pool's 24h price change, reserve and creation date |
| `GET /onchain/networks/solana/tokens/{address}/info` (Token Info) | GT Score + verified flag, holder count and top-10 concentration (`holders.distribution_percentage.top_10`), mint/freeze authority, honeypot flag, developer holding % |
| `GET /onchain/networks/solana/tokens/{address}/top_holders` (Analyst+) | Largest single holder % (+ label) in the memo; top-10 concentration fallback when Token Info distribution is missing. Response shape live-verified 2026-12-12 (`data.attributes.holders[]` = rank/address/label/amount/percentage/value) |

Auth: Analyst/paid keys call `https://pro-api.coingecko.com/api/v3` with the
`x-cg-pro-api-key` header (`COINGECKO_API_TIER=pro`, the default); Demo keys
use `https://api.coingecko.com/api/v3` with `x-cg-demo-api-key`
(`COINGECKO_API_TIER=demo`). The key is read from the environment only —
never committed (`.env` is gitignored; see `.env.example`).

Attribution: the UI footer credits CoinGecko wherever its data is shown.

## How Solana is used

- `getTokenAccountsByOwner` (jsonParsed) for both the SPL Token program
  (`Tokenkeg…`) and Token-2022 (`TokenzQd…`) to enumerate the wallet's real
  holdings and balances — the report starts from what the user actually owns.
- `getBalance` for native SOL (client method; surfaced in the report next).
- RPC endpoint configurable via `SOLANA_RPC_URL` (public mainnet-beta default).
- Strictly read-only JSON-RPC: no wallet connection, signing, or transactions.

## Risk model (transparent rules, `tailguard/risk.py`)

Start at 100, deduct per fired rule, grade 🟢 ≥75 / 🟡 50–74 / 🔴 <50:
thin/critical DEX liquidity, top-10 holder concentration, mint & freeze
authority still enabled, honeypot flag (or unknown), low GT Score, extreme
24h moves, tiny holder base, developer holding, FDV-vs-liquidity gap, dead
24h volume, brand-new top pool. Missing data is penalised as *unverified*,
never treated as safe. Each finding shows its deduction, reason, observed
value and CoinGecko source field. For GT-verified established tokens (deep
liquidity + ≥100k holders, e.g. USDC) issuer-held mint/freeze authority is
softened and new-top-pool / honeypot-unknown noise is skipped — live data
showed those signals misfire on mature tokens.

## Project layout

```
app.py                  # stdlib HTTP server + JSON API (/api/report, /api/health)
tailguard/
  solana.py             # Solana JSON-RPC reads
  coingecko.py          # CoinGecko onchain client (env-only key)
  risk.py               # scoring rules + memo builder
  report.py             # holdings -> CoinGecko -> graded report
  sample_data.py        # fictional demo holdings (labelled everywhere)
static/                 # vanilla HTML/CSS/JS UI
tests/test_risk.py      # scoring / normalization / parsing / sample tests
docs/screenshots/       # submission screenshots (sample, live, findings, contrast)
docs/demo-script.md     # ≤3-minute demo video script
docs/submission-draft.md # Superteam Earn submission copy draft
```

## Status / TODO before submission

- [x] Wire the live Analyst key and verify live responses end to end
      (incl. `top_holders` response shape) — done 2026-12-12: token_data /
      token_info / top_holders verified on USDC; live wallet report
      (27 tokens, mode=live, 0 errors, ~8s with parallel fetch)
- [x] Screenshots in `docs/screenshots/` + embedded above (2026-12-12)
- [ ] ≤3-minute demo video (YouTube/Loom/X)
- [ ] Public GitHub repo + live demo deployment
- [ ] Daily brief mode (same report, scheduled) — stretch

## Disclaimer

Risk screening only — not financial advice. Sample mode uses fictional data
and says so on screen.
