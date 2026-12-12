const $ = (s) => document.querySelector(s);
const fmtUsd = (v) => v == null ? "—" : "$" + Number(v).toLocaleString(undefined, {maximumFractionDigits: 2});
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));

async function loadReport(params) {
  $("#status").textContent = "Running report…";
  try {
    const res = await fetch("/api/report?" + new URLSearchParams(params));
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || res.statusText);
    render(data);
    $("#status").textContent = "";
  } catch (e) {
    $("#status").textContent = "⚠️ " + e.message;
  }
}

function render(r) {
  $("#sample-banner").hidden = r.mode !== "sample";
  const s = $("#summary");
  s.hidden = false;
  s.innerHTML = `
    <div class="cards">
      <div class="card"><span class="num">${r.token_count}</span><span>tokens reviewed</span></div>
      <div class="card"><span class="num">${fmtUsd(r.total_value_usd)}</span><span>position value</span></div>
      <div class="card red"><span class="num">${fmtUsd(r.value_in_red_usd)}</span><span>in red-rated tokens</span></div>
      <div class="card"><span class="num">🟢 ${r.grade_counts.green} · 🟡 ${r.grade_counts.yellow} · 🔴 ${r.grade_counts.red}</span><span>grades</span></div>
    </div>
    <p class="muted">Wallet ${esc(r.wallet)} · ${r.mode === "sample" ? "SAMPLE DATA" : "live CoinGecko + Solana RPC"} · ${esc(r.generated_at)}</p>
    ${r.errors.length ? `<p class="muted">Notes: ${r.errors.map(esc).join("; ")}</p>` : ""}`;

  $("#tokens").innerHTML = r.tokens.map(t => `
    <article class="token ${t.grade}">
      <header>
        <h2>${t.grade === "green" ? "🟢" : t.grade === "yellow" ? "🟡" : "🔴"}
            ${esc(t.symbol || "UNKNOWN")} <small>${esc(t.name || "")}</small></h2>
        <span class="score">${t.score}/100</span>
      </header>
      <p class="memo">${esc(t.memo)}</p>
      <dl>
        <div><dt>Position</dt><dd>${fmtUsd(t.value_usd)}</dd></div>
        <div><dt>DEX liquidity</dt><dd>${fmtUsd(t.liquidity_usd)}</dd></div>
        <div><dt>Top-10 holders</dt><dd>${t.top10_holder_pct == null ? "—" : t.top10_holder_pct.toFixed(1) + "%"}</dd></div>
        <div><dt>GT Score</dt><dd>${t.gt_score == null ? "—" : Math.round(t.gt_score) + "/100"}</dd></div>
        <div><dt>24h move</dt><dd>${t.price_change_h24_pct == null ? "—" : t.price_change_h24_pct.toFixed(1) + "%"}</dd></div>
        <div><dt>Mint / freeze auth</dt><dd>${esc(t.mint_authority || "?")} / ${esc(t.freeze_authority || "?")}</dd></div>
      </dl>
      ${t.findings.length ? `<ul class="findings">${t.findings.map(f => `
        <li><strong>−${f.deduction}</strong> ${esc(f.reason)}
            <code>${esc(f.source)}</code></li>`).join("")}</ul>`
        : `<p class="muted">No risk rule fired.</p>`}
      <p class="action">${esc(t.suggested_action)}</p>
    </article>`).join("");
}

$("#report-form").addEventListener("submit", (e) => {
  e.preventDefault();
  loadReport({wallet: $("#wallet").value.trim()});
});
$("#demo-btn").addEventListener("click", () => loadReport({demo: "1"}));
// Deep link: /?wallet=<address> runs that wallet's live report on load;
// otherwise show the labelled sample report first.
const initialWallet = new URLSearchParams(location.search).get("wallet");
if (initialWallet) {
  $("#wallet").value = initialWallet;
  loadReport({wallet: initialWallet});
} else {
  loadReport({demo: "1"});
}
