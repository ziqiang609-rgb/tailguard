# Superteam Earn submission draft — TailGuard

> Draft for the Long Tail: AI Agents track. Replace the `TODO` links
> before submitting. Deadline: 2026-12-15 23:59 UTC.

## Title

TailGuard — Solana long-tail holdings risk agent

## One-liner

Paste a Solana wallet; TailGuard reviews every long-tail token you hold
with CoinGecko onchain data and flags the ones that can hurt you — with
receipts for every deduction.

## The problem

Every active Solana wallet accumulates long-tail tokens: airdrops, meme
coins, dust positions. Holders can't tell a thin-liquidity meme from a
mint-authority rug until they try to sell — at which point exit depth,
holder concentration and freeze authority decide what their position is
actually worth. Existing tools mostly score tokens you are about to buy.
Almost nothing audits the tokens you already hold.

## The solution

TailGuard is a read-only risk agent for your existing holdings:

1. Paste any Solana wallet address (or open a deep link,
   `/?wallet=<address>`).
2. It enumerates the wallet's real token holdings via Solana RPC.
3. For each token it pulls CoinGecko onchain market + security data and
   applies a transparent rule model (start at 100, deduct per fired rule;
   🟢 ≥75 / 🟡 50–74 / 🔴 <50).
4. Each token gets a graded card: due-diligence memo, key metrics,
   itemised findings, and one suggested action (exit review / monitor /
   hold). The summary shows how much value sits in red-rated tokens.

Two design choices matter:

- **Receipts, not vibes.** Every deduction cites the exact CoinGecko
  field behind it (e.g. `token_data.total_reserve_in_usd`,
  `token_info.holders.distribution_percentage.top_10`). No invented
  numbers; a judge can trace each claim back to the API response.
- **Missing data is penalised, never treated as safe.** Tokens CoinGecko
  hasn't indexed yet, or with unknown honeypot status, lose points as
  *unverified* — in the long tail, silence is where rugs live. Conversely,
  for GT-verified established tokens (deep liquidity, ≥100k holders, e.g.
  USDC) issuer-held mint/freeze authority is flagged but softened, so the
  model stays strict with dust and sane about blue chips.

In a live run on 2026-12-12, one real wallet's 30 reviewed tokens graded
21 red / 8 yellow / 1 green (USDC) — the long tail in one picture.

Read-only by design: no trading, no wallet signing, no custody, no price
predictions. Risk screening only, not financial advice.

## How CoinGecko API is used

CoinGecko data drives every number in the report (network id `solana`):

- `GET /onchain/networks/solana/tokens/{address}?include=top_pools`
  (Token Data) — price, position value, FDV/market cap, total DEX
  liquidity (`total_reserve_in_usd`), 24h volume; top pool's 24h price
  change, reserve and creation date.
- `GET /onchain/networks/solana/tokens/{address}/info` (Token Info) —
  GT Score + verified flag, holder count and top-10 concentration
  (`holders.distribution_percentage.top_10`), mint/freeze authority,
  honeypot flag, developer holding %.
- `GET /onchain/networks/solana/tokens/{address}/top_holders`
  (Analyst+) — largest single holder % (+ label) in the memo; top-10
  concentration fallback when Token Info distribution is missing.

The hackathon Analyst key is used via the pro host with the
`x-cg-pro-api-key` header, read from the environment only (never
committed). CoinGecko is credited in the UI footer wherever its data is
shown. Without a key, the app serves a clearly labelled fictional sample
report so the full pipeline can be reviewed end to end.

## How Solana is used

- `getTokenAccountsByOwner` (jsonParsed) for both the SPL Token program
  and Token-2022, enumerating the wallet's real holdings and balances —
  the report starts from what the user actually owns.
- `getBalance` for native SOL.
- RPC endpoint configurable via `SOLANA_RPC_URL` (public mainnet-beta by
  default).
- Strictly read-only JSON-RPC: no wallet connection, signing, or
  transactions.

## Tech stack

Python 3.10+ standard library only (zero dependencies): `http.server`
backend + JSON API, vanilla HTML/CSS/JS frontend, `unittest` test suite
(12 tests: scoring, normalization, parsing, sample data). Parallel
CoinGecko fetches (8 workers) keep a 30-token live report to ~10 seconds.

## Links

- Live demo: TODO (deployment URL)
- GitHub repo (public): TODO
- Demo video (≤3 min): TODO
- Screenshots: `docs/screenshots/` in the repo (sample report, live
  report, findings with source fields, red dust vs green USDC)

## Built during the hackathon

Built from scratch during the hackathon period (from 2026-12-12) for the
AI Agents track. One project, one track.
