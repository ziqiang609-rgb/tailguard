# TailGuard demo video script (≤3 minutes)

Target runtime **2:40–2:55**. English narration below is ~400 words
(~150 wpm). Record at 1280×800 or larger, dark UI as-is. Pre-run the live
report once before recording so the page is warm; if live data is slow on
the day, cut from "Run risk report" straight to the loaded report — do not
speed up footage of numbers changing. Numbers in the narration are from a
real run on 2026-12-12; if your recorded run shows different figures, read
the figures on screen instead.

## Script

### 0:00–0:25 — The problem (sample report on screen)

**Screen:** Landing page with the labelled sample report already loaded.
Slow scroll from the header to the summary cards.

> "Every Solana wallet collects long-tail tokens — airdrops, meme coins,
> dust you can't sell. The danger isn't the price chart. It's thin
> liquidity, concentrated holders, and mint authority still switched on —
> and you usually find out when you try to exit. TailGuard reviews what
> you already hold, before that moment."

### 0:25–0:55 — What it does (paste wallet, run live report)

**Screen:** Paste a real wallet address, click **Run risk report**, cut to
the loaded live report. Hold on the summary cards: tokens reviewed,
position value, value in red-rated tokens, grade counts.

> "Paste any Solana wallet. TailGuard reads its real holdings over Solana
> RPC — both SPL Token and Token-2022 — then pulls CoinGecko onchain data
> for every token: DEX liquidity, holder concentration, GT Score, mint
> and freeze authority, honeypot status. In this run: thirty tokens
> reviewed, twenty-one rated red, eight yellow, one green. That ratio is
> the long tail in one picture."

### 0:55–1:40 — Receipts, not vibes (red token card close-up)

**Screen:** Scroll to the first red card. Zoom/highlight the findings list
so the grey source fields are readable
(`token_data.total_reserve_in_usd`,
`token_info.holders.distribution_percentage.top_10`, …).

> "Most risk tools give you a score and ask you to trust it. TailGuard
> shows its work. Every deduction names the exact CoinGecko field behind
> it. This token: minus thirty-five — total DEX liquidity is under a
> hundred dollars, from `total_reserve_in_usd`. Minus twenty-five — the
> top ten holders control over ninety percent of supply. Freeze authority
> still enabled. Developer wallet holding eighty percent. Each token gets
> a due-diligence memo and one suggested action: exit review, monitor, or
> hold. No black box, no invented numbers."

### 1:40–2:10 — Missing data is a risk, not a pass (notes line + unknown token)

**Screen:** Scroll back to the summary notes ("tokens not indexed by
CoinGecko yet — scored as unverified"), then to an unknown/unindexed token
card if present.

> "And when CoinGecko has no data on a token, TailGuard doesn't call it
> safe. Missing data is penalised as unverified — honeypot status unknown
> still costs points. In the long tail, 'no data' is exactly where rugs
> live, so the agent treats silence as a warning, not a pass."

### 2:10–2:40 — The contrast (USDC green card)

**Screen:** Scroll to the USDC card (green). Hold on score, liquidity and
the softened authority findings.

> "Same wallet, same rules: USDC scores green. Deep liquidity, high GT
> Score — and notice the judgement call: mint and freeze authority are
> still flagged, but softened, because for a GT-verified established
> token that authority is issuer-held. The model is strict with dust and
> sane about blue chips. That contrast — red dust versus green USDC in
> one wallet — is the whole product."

### 2:40–2:55 — Close (header + footer attribution)

**Screen:** Scroll to top; end card with project name, repo/demo links,
CoinGecko attribution visible in footer.

> "TailGuard is read-only: no trading, no signing, no custody, no price
> predictions. It just answers one question with receipts — which of the
> tokens you already hold can actually hurt you? Built with CoinGecko
> onchain data and Solana RPC. Thanks for watching."

## Recording checklist

- [ ] Live report pre-run; wallet address ready to paste (use a public
      wallet you are comfortable showing; values on screen are public
      onchain data)
- [ ] Browser zoom ~110–125% so source fields are legible
- [ ] No `.env`, terminal with keys, or notifications on screen
- [ ] Sample-data banner visible in the opening shot (honesty about demo
      mode), live mode labelled in the summary line later
- [ ] CoinGecko attribution in footer visible in the closing shot
- [ ] Export ≤3:00, upload unlisted/public (YouTube/Loom/X), link must be
      viewable by anyone with the link
