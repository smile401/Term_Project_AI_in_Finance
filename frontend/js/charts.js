// Chart.js 렌더링 모듈
let portfolioChart = null;
let emotionChart = null;
let backtestChart = null;

function renderPortfolioChart(trades) {
  const ctx = document.getElementById("chart-portfolio");
  if (!ctx) return;

  // 거래 날짜순 정렬 후 forward_return 기반 누적 수익률
  const sorted = [...trades]
    .filter(t => t.forward_return != null)
    .sort((a, b) => a.trade_date.localeCompare(b.trade_date));

  const labels = sorted.map(t => t.trade_date);
  const returns = sorted.map(t => (t.forward_return * 100).toFixed(2));

  if (portfolioChart) portfolioChart.destroy();
  portfolioChart = new Chart(ctx, {
    type: "bar",
    data: {
      labels,
      datasets: [{
        label: "30일 수익률 (%)",
        data: returns,
        backgroundColor: returns.map(r => r >= 0 ? "rgba(76,175,125,0.6)" : "rgba(224,92,92,0.6)"),
        borderColor: returns.map(r => r >= 0 ? "#4caf7d" : "#e05c5c"),
        borderWidth: 1,
      }]
    },
    options: {
      responsive: true,
      plugins: { legend: { labels: { color: "#7880a0" } } },
      scales: {
        x: { ticks: { color: "#7880a0", maxTicksLimit: 8 }, grid: { color: "#2d3148" } },
        y: { ticks: { color: "#7880a0" }, grid: { color: "#2d3148" } },
      }
    }
  });
}

function renderEmotionChart(stats) {
  const ctx = document.getElementById("chart-emotion");
  if (!ctx || !stats) return;
  const dist = stats.emotion_distribution || {};
  const labels = Object.keys(dist);
  const values = Object.values(dist);
  const colors = ["#e05c5c","#ffa500","#4caf7d","#7880a0","#e8a838"];

  if (emotionChart) emotionChart.destroy();
  emotionChart = new Chart(ctx, {
    type: "doughnut",
    data: {
      labels,
      datasets: [{
        data: values,
        backgroundColor: colors.slice(0, labels.length),
        borderWidth: 0,
      }]
    },
    options: {
      responsive: true,
      plugins: {
        legend: { labels: { color: "#7880a0", font: { size: 11 } } },
      }
    }
  });
}

function renderBacktestChart(results) {
  const ctx = document.getElementById("chart-backtest");
  if (!ctx || !results || !results.arms) return;

  const arms = results.arms;
  const colors = { baseline: "#6c8eef", general_memory: "#4caf7d", personalized: "#e8a838" };
  const labels_map = { baseline: "A: Baseline", general_memory: "B: 일반 메모리", personalized: "C: 개인화" };

  // 모든 arm의 날짜를 합쳐서 정렬
  const allDates = new Set();
  Object.values(arms).forEach(arm => {
    (arm.daily_values || []).forEach(d => allDates.add(d.date));
  });
  const dates = [...allDates].sort();

  const datasets = Object.entries(arms).map(([armName, armData]) => {
    const valueMap = {};
    (armData.daily_values || []).forEach(d => { valueMap[d.date] = d.value; });
    const initial = results.initial_capital || 10000;
    const data = dates.map(d => {
      const v = valueMap[d];
      return v != null ? (((v - initial) / initial) * 100).toFixed(2) : null;
    });
    return {
      label: labels_map[armName] || armName,
      data,
      borderColor: colors[armName] || "#888",
      backgroundColor: "transparent",
      tension: 0.3,
      borderWidth: 2,
      pointRadius: 2,
    };
  });

  if (backtestChart) backtestChart.destroy();
  backtestChart = new Chart(ctx, {
    type: "line",
    data: { labels: dates, datasets },
    options: {
      responsive: true,
      plugins: { legend: { labels: { color: "#7880a0" } } },
      scales: {
        x: { ticks: { color: "#7880a0", maxTicksLimit: 8 }, grid: { color: "#2d3148" } },
        y: {
          ticks: { color: "#7880a0", callback: v => v + "%" },
          grid: { color: "#2d3148" },
        }
      }
    }
  });

  // 지표 테이블
  const tbody = document.getElementById("bt-metrics-body");
  if (!tbody) return;
  const metricLabels = {
    cumulative_return: "누적 수익률",
    sharpe_ratio: "샤프 지수",
    max_drawdown: "최대 낙폭 (MDD)",
    volatility: "연율 변동성",
  };
  tbody.innerHTML = "";
  Object.entries(metricLabels).forEach(([key, label]) => {
    const row = document.createElement("tr");
    const isReturn = key === "cumulative_return";
    const fmtPct = v => (v * 100).toFixed(2) + "%";
    const fmt2 = v => typeof v === "number" ? (isReturn || key === "max_drawdown" || key === "volatility" ? fmtPct(v) : v.toFixed(3)) : "--";
    row.innerHTML = `
      <td>${label}</td>
      <td>${fmt2(arms.baseline?.metrics?.[key])}</td>
      <td>${fmt2(arms.general_memory?.metrics?.[key])}</td>
      <td>${fmt2(arms.personalized?.metrics?.[key])}</td>
    `;
    tbody.appendChild(row);
  });
}
