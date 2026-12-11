let lastCriteria = {};

function formatPrice(val, currency = "USD") {
  if (val === null || val === undefined) return "N/A";
  return `${currency === "USD" ? "$" : currency + " "}${Number(val).toFixed(2)}`;
}

function formatNumber(val, decimals = 2) {
  if (val === null || val === undefined) return "N/A";
  return Number(val).toFixed(decimals);
}

function formatPercent(val) {
  if (val === null || val === undefined) return "N/A";
  return `${(Number(val) * 100).toFixed(2)}%`;
}

function formatMarketCap(val) {
  if (val === null || val === undefined) return "N/A";
  const num = Number(val);
  if (num >= 1e12) return `$${(num / 1e12).toFixed(2)}T`;
  if (num >= 1e9) return `$${(num / 1e9).toFixed(2)}B`;
  if (num >= 1e6) return `$${(num / 1e6).toFixed(2)}M`;
  return `$${num.toLocaleString()}`;
}

// A. Quick Stock Search
document.getElementById("quick-search-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const input = document.getElementById("quick-search-input");
  const resultBox = document.getElementById("quick-search-result");
  const symbol = input.value.trim().toUpperCase();
  if (!symbol) return;

  resultBox.classList.remove("hidden", "error-text");
  resultBox.textContent = `Looking up ${symbol}...`;

  try {
    const res = await fetch(`/api/stock?symbol=${encodeURIComponent(symbol)}`);
    const data = await res.json();
    if (!res.ok || data.error) {
      resultBox.classList.add("error-text");
      resultBox.textContent = data.error || "Failed to fetch stock.";
      return;
    }

    const s = data.stock;
    resultBox.textContent =
      `${s.companyName} (${s.symbol}) | Price: ${formatPrice(s.currentPrice, s.currency)} | ` +
      `P/E: ${formatNumber(s.peRatio)} | Market Cap: ${formatMarketCap(s.marketCap)} | ` +
      `Sector: ${s.sector}`;
  } catch (err) {
    resultBox.classList.add("error-text");
    resultBox.textContent = `Request failed: ${err.message}`;
  }
});

// B & C. Stock Screener + Results Table
document.getElementById("screener-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const btn = document.getElementById("run-screener-btn");
  const statusEl = document.getElementById("screener-status");
  const tbody = document.getElementById("results-body");

  const minMarketCapB = document.getElementById("min-market-cap").value;
  const payload = {
    screen_type: document.getElementById("screen-type").value,
    min_pe: document.getElementById("min-pe").value || null,
    max_pe: document.getElementById("max-pe").value || null,
    min_market_cap: minMarketCapB ? Number(minMarketCapB) * 1e9 : null,
    min_revenue_growth: document.getElementById("min-revenue-growth").value || null,
    min_profit_margin: document.getElementById("min-profit-margin").value || null,
  };
  lastCriteria = payload;

  btn.disabled = true;
  statusEl.className = "status-text";
  statusEl.textContent = "Running screener against Yahoo Finance...";

  try {
    const res = await fetch("/api/screen", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();

    if (!res.ok || data.error) {
      statusEl.className = "status-text error";
      statusEl.textContent = data.error || "Screener failed.";
      return;
    }

    const stocks = data.results || [];
    statusEl.textContent = `Found ${stocks.length} matching stock(s).`;

    if (stocks.length === 0) {
      tbody.innerHTML = `<tr><td colspan="8" class="empty-cell">No stocks matched your criteria. Try relaxing the filters.</td></tr>`;
      return;
    }

    tbody.innerHTML = "";
    stocks.forEach((stock) => {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td>${stock.companyName}</td>
        <td><strong>${stock.symbol}</strong></td>
        <td>${formatPrice(stock.currentPrice, stock.currency)}</td>
        <td>${formatNumber(stock.peRatio)}</td>
        <td>${formatMarketCap(stock.marketCap)}</td>
        <td>${formatPercent(stock.revenueGrowth)}</td>
        <td>${formatPercent(stock.profitMargins)}</td>
        <td><button type="button" class="btn-secondary analyze-btn">Analyze</button></td>
      `;
      tr.querySelector(".analyze-btn").addEventListener("click", () => analyzeStock(stock));
      tbody.appendChild(tr);
    });
  } catch (err) {
    statusEl.className = "status-text error";
    statusEl.textContent = `Request failed: ${err.message}`;
  } finally {
    btn.disabled = false;
  }
});

// D. AI Stock Analysis
async function analyzeStock(stock) {
  const output = document.getElementById("analysis-output");
  output.classList.remove("error-text");
  output.textContent = `Generating AI analysis for ${stock.companyName} (${stock.symbol}) using LangGraph + Ollama...`;
  document.getElementById("analysis").scrollIntoView({ behavior: "smooth" });

  try {
    const res = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ stock, criteria: lastCriteria }),
    });
    const data = await res.json();
    if (!res.ok || data.error) {
      output.classList.add("error-text");
      output.textContent = data.error || "AI analysis failed.";
      return;
    }
    output.textContent = data.response;
  } catch (err) {
    output.classList.add("error-text");
    output.textContent = `Request failed: ${err.message}`;
  }
}

document.getElementById("chat-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const input = document.getElementById("chat-input");
  const output = document.getElementById("analysis-output");
  const prompt = input.value.trim();
  if (!prompt) return;

  output.classList.remove("error-text");
  output.textContent = "Querying LangGraph + Ollama...";

  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ prompt }),
    });
    const data = await res.json();
    if (!res.ok || data.error) {
      output.classList.add("error-text");
      output.textContent = data.error || "Query failed.";
      return;
    }
    output.textContent = data.response;
  } catch (err) {
    output.classList.add("error-text");
    output.textContent = `Request failed: ${err.message}`;
  }
});

// E. Stock Comparison
document.getElementById("compare-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const s1 = document.getElementById("compare-symbol-1").value.trim().toUpperCase();
  const s2 = document.getElementById("compare-symbol-2").value.trim().toUpperCase();
  const statusEl = document.getElementById("compare-status");
  const table = document.getElementById("compare-table");
  const tbody = document.getElementById("compare-body");

  if (!s1 || !s2) return;
  statusEl.className = "status-text";
  statusEl.textContent = `Comparing ${s1} vs ${s2}...`;

  try {
    const res = await fetch(`/api/compare?symbol1=${encodeURIComponent(s1)}&symbol2=${encodeURIComponent(s2)}`);
    const data = await res.json();
    if (!res.ok || data.error) {
      statusEl.className = "status-text error";
      statusEl.textContent = data.error || "Comparison failed.";
      table.classList.add("hidden");
      return;
    }

    const a = data.stock1;
    const b = data.stock2;
    statusEl.textContent = "";
    document.getElementById("compare-head-1").textContent = `${a.companyName} (${a.symbol})`;
    document.getElementById("compare-head-2").textContent = `${b.companyName} (${b.symbol})`;

    const rows = [
      ["Current Price", formatPrice(a.currentPrice, a.currency), formatPrice(b.currentPrice, b.currency)],
      ["P/E Ratio", formatNumber(a.peRatio), formatNumber(b.peRatio)],
      ["Market Cap", formatMarketCap(a.marketCap), formatMarketCap(b.marketCap)],
      ["Revenue Growth", formatPercent(a.revenueGrowth), formatPercent(b.revenueGrowth)],
      ["Profit Margin", formatPercent(a.profitMargins), formatPercent(b.profitMargins)],
      ["52-Week High", formatPrice(a.fiftyTwoWeekHigh, a.currency), formatPrice(b.fiftyTwoWeekHigh, b.currency)],
      ["52-Week Low", formatPrice(a.fiftyTwoWeekLow, b.currency), formatPrice(b.fiftyTwoWeekLow, b.currency)],
      ["Sector", a.sector, b.sector],
      ["Exchange", a.exchange, b.exchange],
    ];

    tbody.innerHTML = rows
      .map(([label, v1, v2]) => `<tr><td><strong>${label}</strong></td><td>${v1}</td><td>${v2}</td></tr>`)
      .join("");
    table.classList.remove("hidden");
  } catch (err) {
    statusEl.className = "status-text error";
    statusEl.textContent = `Request failed: ${err.message}`;
  }
});
