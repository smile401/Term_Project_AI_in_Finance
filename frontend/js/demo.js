// 탭 전환
document.querySelectorAll('.nav-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.tab-section').forEach(s => {
      s.classList.remove('active');
      s.classList.add('hidden');
    });
    btn.classList.add('active');
    const tab = document.getElementById('tab-' + btn.dataset.tab);
    tab.classList.remove('hidden');
    tab.classList.add('active');
    if (btn.dataset.tab === 'review') loadConsultations();
  });
});

// 빠른 질문 버튼
document.querySelectorAll('.quick-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.getElementById('inp-query').value = btn.dataset.query;
    document.getElementById('inp-query').focus();
  });
});

// 날짜 기본값
document.getElementById('inp-date').value = new Date().toISOString().slice(0, 10);

// 5-Phase 파이프라인 스텝
const PIPELINE_STEPS = ['펀더멘털', '감성', '기술', '강세 전문가', '약세 전문가', '토론 중재', '트레이더', '리스크+패턴'];
const PIPELINE_MSGS  = [
  '📊 펀더멘털 분석 중 (재무·EPS·내부자거래)...',
  '📰 감성 분석 중 (뉴스·시장심리)...',
  '📈 기술 지표 분석 중 (RSI·MACD·볼린저밴드)...',
  '🐂 강세 전문가 논거 구성 중...',
  '🐻 약세 전문가 논거 구성 중...',
  '⚖️ 토론 중재 중 — 강세/약세 판정 & 통합 보고서...',
  '🤖 트레이더 판단 중 — 중재 보고서 기반 신호 결정...',
  '🪞 최종 어드바이저 — 리스크 + 당신의 과거 패턴 분석...',
];

function showLoading(show) {
  document.getElementById('chat-empty').classList.toggle('hidden', show);
  document.getElementById('result-area').classList.toggle('hidden', !show);
  document.getElementById('loading-box').classList.toggle('hidden', !show);
  document.getElementById('result-box').classList.add('hidden');
}

function animatePipeline() {
  const wrap = document.getElementById('pipeline-mini');
  wrap.innerHTML = PIPELINE_STEPS.map(s => `<span class="pipeline-chip" data-step="${s}">${s}</span>`).join('');
  const chips = wrap.querySelectorAll('.pipeline-chip');
  let i = 0;
  return setInterval(() => {
    if (i > 0) chips[i-1].className = 'pipeline-chip done';
    if (i < chips.length) {
      chips[i].className = 'pipeline-chip active';
      document.getElementById('loading-msg').textContent = PIPELINE_MSGS[i] || '분석 중...';
    }
    i++;
  }, 900);
}

// 분석 실행
document.getElementById('btn-analyze').addEventListener('click', runAnalysis);
document.getElementById('inp-query').addEventListener('keydown', e => { if (e.key === 'Enter') runAnalysis(); });

async function runAnalysis() {
  const ticker = document.getElementById('inp-ticker').value.trim().toUpperCase();
  const date   = document.getElementById('inp-date').value;
  const query  = document.getElementById('inp-query').value.trim();
  if (!ticker) { alert('티커를 입력하세요 (예: AAPL)'); return; }
  if (!date)   { alert('날짜를 입력하세요'); return; }

  showLoading(true);
  const timer = animatePipeline();

  try {
    const data = await apiPost('/api/analyze', { ticker, analysis_date: date, user_id: 'default', query });
    clearInterval(timer);
    try {
      renderResult(data);
    } catch (renderErr) {
      console.error('renderResult 오류:', renderErr, data);
      document.getElementById('loading-box').classList.remove('hidden');
      document.getElementById('loading-msg').textContent = '렌더링 오류: ' + renderErr.message;
    }
  } catch (e) {
    clearInterval(timer);
    console.error('API 오류:', e);
    document.getElementById('loading-box').classList.remove('hidden');
    document.getElementById('loading-msg').textContent = '오류: ' + e.message;
  }
}

function buildSignalNarrative(signal, riskSig, traderSig) {
  const conf = riskSig.confidence ? Math.round(riskSig.confidence * 100) : null;
  const sigColor = signal === 'BUY' ? '#22c55e' : signal === 'SELL' ? '#ef4444' : '#eab308';
  const parts = [];

  // ① 핵심 조언 요약 (advice_summary) — 가장 눈에 띄게
  const advSummary = riskSig.advice_summary || riskSig.risk_notes;
  if (advSummary) {
    parts.push(`<div style="margin-bottom:14px;padding:12px 14px;background:rgba(99,102,241,0.12);border-left:3px solid ${sigColor};border-radius:6px;line-height:1.7;color:#e2e8f0;font-size:14px">${escHtml(advSummary)}</div>`);
  }

  // ② 손절선 / 목표가 / 재매수 목표 인라인 배지
  const sl = riskSig.stop_loss, tp = riskSig.take_profit, te = riskSig.target_entry_price;
  const holdDays = riskSig.hold_days_estimate;
  if (sl || tp || te) {
    const badges = [];
    if (sl)  badges.push(`<span style="background:#ef444422;color:#f87171;padding:4px 10px;border-radius:20px;font-size:12px;font-weight:600">🛑 손절 $${sl}</span>`);
    if (tp)  badges.push(`<span style="background:#22c55e22;color:#4ade80;padding:4px 10px;border-radius:20px;font-size:12px;font-weight:600">🎯 목표 $${tp}</span>`);
    if (te)  badges.push(`<span style="background:#3b82f622;color:#60a5fa;padding:4px 10px;border-radius:20px;font-size:12px;font-weight:600">🔄 재매수 $${te}</span>`);
    if (holdDays) badges.push(`<span style="background:#ffffff11;color:#94a3b8;padding:4px 10px;border-radius:20px;font-size:12px">⏱ ${holdDays}일</span>`);
    parts.push(`<div style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:14px">${badges.join('')}</div>`);
  }

  // ③ 트레이더 판단 근거 (detailed reasoning)
  if (traderSig && traderSig.reasoning) {
    parts.push(`
      <div style="margin-bottom:12px">
        <div style="color:#a78bfa;font-size:11px;font-weight:700;letter-spacing:0.05em;margin-bottom:5px">📋 판단 근거</div>
        <div style="line-height:1.75;color:#cbd5e1;font-size:13px">${escHtml(traderSig.reasoning)}</div>
      </div>`);
  }

  // ④ 핵심 요인
  if (traderSig && traderSig.key_factor) {
    parts.push(`<div style="margin-bottom:10px;padding:8px 12px;background:#ffffff08;border-radius:6px"><span style="color:#a78bfa;font-size:11px;font-weight:700">🔑 핵심 요인 </span><span style="color:#cbd5e1;font-size:13px">${escHtml(traderSig.key_factor)}</span></div>`);
  }

  // ⑤ 리스크 평가 (advice_summary와 다를 때만)
  if (riskSig.risk_notes && riskSig.risk_notes !== advSummary) {
    parts.push(`<div style="margin-bottom:10px;border-left:3px solid #6366f1;padding-left:10px;color:#94a3b8;font-size:12px;line-height:1.6">${escHtml(riskSig.risk_notes)}</div>`);
  }

  // ⑥ 신호 변경 경고
  if (riskSig.signal_changed && riskSig.change_reason) {
    parts.push(`<div style="color:#fbbf24;font-size:12px;margin-bottom:6px;padding:6px 10px;background:#fbbf2410;border-radius:4px">⚠️ 리스크 검토 후 신호 변경: ${escHtml(riskSig.change_reason)}</div>`);
  }

  // ⑦ 신뢰도
  if (conf) {
    parts.push(`<div style="color:#475569;font-size:11px;margin-top:4px">에이전트 신뢰도 ${conf}%</div>`);
  }

  return parts.join('');
}

function formatAgentObj(obj, keys) {
  const labelMap = {
    signal:'신호', confidence:'신뢰도', reasoning:'판단 근거', key_factor:'핵심 요인',
    final_signal:'최종 신호', risk_notes:'리스크 평가', change_reason:'변경 이유',
    stop_loss:'손절선', take_profit:'목표가', advice_summary:'조언 요약',
    position_size_pct:'권장 비중', hold_days_estimate:'예상 기간',
  };
  return keys.filter(k => obj[k] != null && obj[k] !== '' && obj[k] !== false).map(k => {
    let val = obj[k];
    if (k === 'confidence') val = Math.round(val * 100) + '%';
    if (k === 'position_size_pct') val = val + '%';
    if (k === 'hold_days_estimate') val = val + '일';
    return `[${labelMap[k] || k}]\n${val}`;
  }).join('\n\n');
}

function renderResult(data) {
  document.getElementById('loading-box').classList.add('hidden');
  document.getElementById('result-box').classList.remove('hidden');

  const sig = data.final_signal || {};
  const traderSig = data.trader_signal || {};
  const signal = (sig.final_signal || sig.signal || 'HOLD').toUpperCase();
  const banner = document.getElementById('signal-banner');
  banner.textContent = signal;
  banner.className = 'signal-banner ' + signal;
  document.getElementById('signal-meta').innerHTML = buildSignalNarrative(signal, sig, traderSig);

  // 구체적 조언 카드 — signal이 있으면 항상 표시
  const advice = data.advice || sig;
  const adviceBox = document.getElementById('advice-box');
  const hasPriceTarget = advice.stop_loss || advice.take_profit || advice.target_entry_price;
  const hasAdviceContent = advice.summary || advice.advice_summary || advice.risk_notes || hasPriceTarget;
  if (hasAdviceContent) {
    adviceBox.classList.remove('hidden');
    document.getElementById('advice-summary-text').textContent = advice.summary || advice.advice_summary || advice.risk_notes || '';
    const grid = document.getElementById('advice-grid');
    const items = [];
    if (advice.stop_loss)          items.push(['🛑 손절선', `$${advice.stop_loss}`, 'sell']);
    if (advice.take_profit)        items.push(['🎯 목표가', `$${advice.take_profit}`, 'buy']);
    if (advice.target_entry_price) items.push(['🔄 재매수 목표', `$${advice.target_entry_price}`, 'buy']);
    if (advice.hold_days_estimate) items.push(['⏱ 예상 기간', `${advice.hold_days_estimate}일`, '']);
    grid.innerHTML = items.map(([label, val, cls]) =>
      `<div class="advice-item"><div class="advice-item-label">${label}</div><div class="advice-item-value ${cls}">${val}</div></div>`
    ).join('');

    // 백테스트 결과
    const bt = data.backtest || {};
    const btEl = document.getElementById('backtest-result');
    if (bt.price_at_advice) {
      btEl.classList.remove('hidden');
      const r7  = bt.return_7d  != null ? `<strong style="color:${bt.return_7d>=0?'var(--green)':'var(--red)'}">${bt.return_7d>=0?'+':''}${bt.return_7d}%</strong>` : '—';
      const r14 = bt.return_14d != null ? `<strong style="color:${bt.return_14d>=0?'var(--green)':'var(--red)'}">${bt.return_14d>=0?'+':''}${bt.return_14d}%</strong>` : '—';
      const r30 = bt.return_30d != null ? `<strong style="color:${bt.return_30d>=0?'var(--green)':'var(--red)'}">${bt.return_30d>=0?'+':''}${bt.return_30d}%</strong>` : '—';
      const reached = bt.target_reached
        ? `✓ <strong>${bt.days_to_target}일 후</strong> 목표가 $${bt.target_reach_price} 도달`
        : (bt.target_price ? '✗ 아직 목표가 미달성' : '');
      btEl.innerHTML = `
        <strong>📊 조언 이후 실제 흐름</strong> (조언일 기준 $${bt.price_at_advice?.toFixed(2)})<br>
        7일 후: ${r7} &nbsp;|&nbsp; 14일 후: ${r14} &nbsp;|&nbsp; 30일 후: ${r30}<br>
        ${reached ? reached + '<br>' : ''}
        현재가: <strong>$${bt.price_now?.toFixed(2)}</strong>
      `;
    } else {
      btEl.classList.add('hidden');
    }
  } else {
    adviceBox.classList.add('hidden');
  }

  // 페르소나 — 개인화 분석 (FinalAdvisorAgent 통합 결과)
  const persona = data.persona;
  const pbox = document.getElementById('persona-box');
  if (persona && (persona.has_history || persona.simulation_narrative)) {
    pbox.classList.remove('hidden');
    const agentSig = (data.advice?.signal || data.final_signal?.final_signal || 'HOLD').toUpperCase();
    const mySig = (persona.predicted_action || 'HOLD').toUpperCase();
    const diverge = persona.agent_vs_persona_divergence;
    const sigColor = s => s === 'BUY' ? 'var(--green)' : s === 'SELL' ? 'var(--red)' : 'var(--yellow)';

    // 과거 거래 카드 (assessments와 memories를 매칭, 중복 제거)
    const memories = persona.retrieved_memories || [];
    const assessments = persona.past_trade_assessments || [];

    // assessments가 있으면 우선 사용, 없으면 memories에서 변환
    const rawCards = assessments.length > 0 ? assessments : memories.map(m => ({
      date: m.trade_date, ticker: m.ticker, action: m.action, price: m.price,
      user_note: m.user_note, process_quality: 'good', reasoning: '',
    }));

    // 중복 제거: date+ticker+action+price 기준
    const seen = new Set();
    const tradeCards = rawCards.filter(t => {
      const key = `${t.date||''}|${t.ticker||''}|${t.action||''}|${t.price||''}`;
      if (seen.has(key)) return false;
      seen.add(key);
      return true;
    });

    // memories도 tradeCards와 같은 순서로 정렬 (forward_return 매핑용)
    const memByKey = {};
    memories.forEach(m => {
      const k = `${m.trade_date||''}|${m.ticker||''}|${m.action||''}|${m.price||''}`;
      memByKey[k] = m;
    });

    const memHtml = tradeCards.length ? `
      <div class="persona-section-title">📂 참고한 과거 거래 — 패턴 분석</div>
      <div class="persona-memories">
        ${tradeCards.map((t) => {
          const memKey = `${t.date||''}|${t.ticker||''}|${t.action||''}|${t.price||''}`;
          const mem = memByKey[memKey] || {};
          const fwd = mem.forward_return != null
            ? `<div class="mem-fwd">이후 30일: <strong style="color:${mem.forward_return>=0?'var(--green)':'var(--red)'}">${mem.forward_return>=0?'+':''}${(mem.forward_return*100).toFixed(1)}%</strong></div>`
            : '';
          const quality = t.process_quality === 'bad'
            ? '<span class="mem-badge bad">판단 아쉬움</span>'
            : '<span class="mem-badge good">합리적 판단</span>';
          return `<div class="persona-memory-card">
            <div class="mem-header">
              <span class="mem-date">${t.date || ''}</span>
              <span class="mem-ticker">${t.ticker || ''}</span>
              <span class="mem-action" style="color:${t.action==='BUY'?'var(--green)':'var(--red)'}">${t.action || ''} $${t.price || ''}</span>
              ${quality}
            </div>
            ${t.user_note ? `<div class="mem-note">"${escHtml(t.user_note)}"</div>` : ''}
            ${t.reasoning ? `<div class="mem-reasoning">${escHtml(t.reasoning)}</div>` : ''}
            ${fwd}
          </div>`;
        }).join('')}
      </div>
    ` : '';

    const noHistory = persona.no_trade_history;
    document.getElementById('persona-content').innerHTML = `
      <!-- 스타일 진단 -->
      <div class="persona-style-row">
        <div class="persona-style-badge" style="${noHistory ? 'opacity:0.6' : ''}">${escHtml(persona.investor_style_summary || '패턴 분석 중')}</div>
        ${noHistory ? '<div class="muted" style="font-size:12px">거래 기록 없음 — 기록 추가 시 개인화 분석 활성화</div>'
          : diverge ? '<div class="divergence-badge">⚠️ 에이전트 신호와 불일치 — 패턴 주의</div>'
          : '<div class="match-badge-ok">✓ 에이전트 신호와 일치</div>'}
      </div>
      <div class="persona-style-desc">${escHtml(persona.style_description || '')}</div>

      <!-- 에이전트 vs 나 비교 -->
      ${!noHistory ? `<div class="persona-compare-row">
        <div class="persona-compare-item">
          <div class="persona-compare-label">🤖 에이전트 신호</div>
          <div class="persona-compare-sig" style="color:${sigColor(agentSig)}">${agentSig}</div>
        </div>
        <div class="persona-compare-arrow">${diverge ? '⚡' : '='}</div>
        <div class="persona-compare-item">
          <div class="persona-compare-label">🪞 원래 당신이라면</div>
          <div class="persona-compare-sig" style="color:${sigColor(mySig)}">${mySig}</div>
        </div>
      </div>` : ''}

      ${memHtml}

      <!-- 시뮬레이션: 지금 이 상황이라면 -->
      ${persona.simulation_narrative ? `
      <div class="persona-section-title">🎭 지금 이 상황이라면 — 패턴 시뮬레이션</div>
      <div class="persona-narrative">${persona.simulation_narrative.split(/\n+/).filter(Boolean).map(p => `<p style="margin:0 0 8px">${escHtml(p)}</p>`).join('')}</div>
      ` : ''}

      <!-- 통합 설득 조언 -->
      ${(persona.integrated_advice || persona.reasoning_based_on_analysis) ? `
      <div class="persona-section-title">💡 최종 어드바이저의 설득 — 왜 이 방향인가</div>
      <div class="persona-advice-text">${(persona.integrated_advice || persona.reasoning_based_on_analysis).split(/\n+/).filter(Boolean).map(p => `<p style="margin:0 0 10px;line-height:1.75">${escHtml(p)}</p>`).join('')}</div>
      ` : ''}

      <!-- 반성 질문 -->
      <div class="persona-reflection">💭 ${escHtml(persona.reflection_prompt || '')}</div>
    `;
  } else {
    pbox.classList.add('hidden');
  }

  // 아코디언 — 5-Phase 전체 보고서
  const accordion = document.getElementById('agent-reports');
  accordion.innerHTML = '';
  const reports = data.agent_reports || {};
  const allReports = {
    fundamentals: reports.fundamentals,
    sentiment:    reports.sentiment,
    technical:    reports.technical,
    bull_case:    reports.bull_case,
    bear_case:    reports.bear_case,
    mediation:    reports.mediation || data.mediation_report,
    trader: data.trader_signal && Object.keys(data.trader_signal).length
      ? formatAgentObj(data.trader_signal, ['signal','confidence','reasoning','key_factor','price_thesis'])
      : null,
    final_advisor: sig && Object.keys(sig).length
      ? formatAgentObj(sig, ['final_signal','confidence','risk_notes','signal_changed','change_reason','stop_loss','take_profit','target_entry_price','advice_summary','position_size_pct','hold_days_estimate'])
      : null,
  };
  const labels = {
    fundamentals:  '📋 펀더멘털 분석',
    sentiment:     '📰 감성 분석',
    technical:     '📈 기술 분석',
    bull_case:     '🐂 강세 전문가',
    bear_case:     '🐻 약세 전문가',
    mediation:     '⚖️ 토론 중재 보고서',
    trader:        '🤖 트레이더 판단',
    final_advisor: '🪞 최종 어드바이저 (리스크+패턴)',
  };
  Object.entries(labels).forEach(([k, label]) => {
    const txt = allReports[k];
    if (!txt) return;
    const item = document.createElement('div');
    item.className = 'acc-item';
    // 중재 보고서와 최종 어드바이저는 기본 열림
    const isOpen = (k === 'mediation' || k === 'final_advisor') ? ' open' : '';
    item.innerHTML = `<div class="acc-header">${label}<span>${isOpen ? '▲' : '▼'}</span></div><div class="acc-body${isOpen}">${escHtml(String(txt))}</div>`;
    item.querySelector('.acc-header').addEventListener('click', () => {
      const body = item.querySelector('.acc-body');
      body.classList.toggle('open');
      item.querySelector('.acc-header span').textContent = body.classList.contains('open') ? '▲' : '▼';
    });
    accordion.appendChild(item);
  });

  document.getElementById('toggle-reports').onclick = function() {
    accordion.classList.toggle('hidden');
    this.querySelector('.toggle-icon').textContent = accordion.classList.contains('hidden') ? '▶' : '▼';
  };
}

// ── 판단 돌아보기 상세 차트 ────────────────────────────────────────────────
let reviewDetailChart = null;

async function loadReviewChart(ticker, consultDate) {
  const chartMsg = document.getElementById('review-chart-msg');
  if (!ticker) { chartMsg.textContent = '종목 정보 없음'; return; }
  chartMsg.textContent = '로딩 중...';
  if (reviewDetailChart) { reviewDetailChart.destroy(); reviewDetailChart = null; }

  let priceData;
  try {
    priceData = await apiFetch(`/api/price-history?ticker=${encodeURIComponent(ticker)}&user_id=default`);
  } catch (e) {
    chartMsg.textContent = '차트 데이터 로드 실패: ' + e.message;
    return;
  }

  const allPrices = priceData.prices || [];
  const tradePins = priceData.trade_pins || [];
  if (allPrices.length === 0) { chartMsg.textContent = '가격 데이터 없음'; return; }

  // 상담일 기준 ±60 거래일 필터
  const consultIdx = allPrices.findIndex(p => p.date >= consultDate);
  const centerIdx = consultIdx >= 0 ? consultIdx : allPrices.length - 1;
  const sliceStart = Math.max(0, centerIdx - 60);
  const sliceEnd   = Math.min(allPrices.length, centerIdx + 30);
  const prices = allPrices.slice(sliceStart, sliceEnd);

  const labels = prices.map(p => p.date);
  const closes = prices.map(p => p.close);
  const consultLabelIdx = labels.indexOf(consultDate);

  // 거래 핀 표시
  const buyPoints  = labels.map((d, i) => tradePins.find(t => t.date === d && t.action === 'BUY')  ? closes[i] : null);
  const sellPoints = labels.map((d, i) => tradePins.find(t => t.date === d && t.action === 'SELL') ? closes[i] : null);

  // 상담일 수직선 플러그인
  const consultLinePlugin = {
    id: 'consultLine',
    afterDraw(chart) {
      if (consultLabelIdx < 0) return;
      const { ctx, chartArea, scales } = chart;
      const x = scales.x.getPixelForValue(consultLabelIdx);
      ctx.save();
      ctx.strokeStyle = 'rgba(251,191,36,0.85)';
      ctx.lineWidth = 2;
      ctx.setLineDash([5, 4]);
      ctx.beginPath();
      ctx.moveTo(x, chartArea.top);
      ctx.lineTo(x, chartArea.bottom);
      ctx.stroke();
      // 라벨
      ctx.setLineDash([]);
      ctx.fillStyle = 'rgba(251,191,36,0.9)';
      ctx.font = '11px sans-serif';
      ctx.fillText('📅 상담일', x + 4, chartArea.top + 14);
      ctx.restore();
    }
  };

  const dataSource = priceData.source === 'yfinance' ? 'yfinance 실제 데이터' : '데이터';
  chartMsg.textContent = `${ticker} · 상담일 ${consultDate} 전후 60거래일 · ${dataSource}`;

  const ctx = document.getElementById('review-detail-chart').getContext('2d');
  reviewDetailChart = new Chart(ctx, {
    type: 'line',
    plugins: [consultLinePlugin],
    data: {
      labels,
      datasets: [
        {
          label: `${ticker} 종가`,
          data: closes,
          borderColor: '#6366f1',
          backgroundColor: 'rgba(99,102,241,0.06)',
          borderWidth: 1.5,
          pointRadius: 0,
          tension: 0.2,
          fill: true,
          order: 3,
        },
        {
          label: '매수',
          data: buyPoints,
          type: 'scatter',
          pointStyle: 'triangle',
          pointRadius: 8,
          pointBackgroundColor: '#22c55e',
          borderColor: '#22c55e',
          showLine: false,
          order: 1,
        },
        {
          label: '매도',
          data: sellPoints,
          type: 'scatter',
          pointStyle: 'triangle',
          pointRadius: 8,
          rotation: 180,
          pointBackgroundColor: '#ef4444',
          borderColor: '#ef4444',
          showLine: false,
          order: 2,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: 'index', intersect: false },
      plugins: {
        legend: { labels: { color: '#94a3b8', font: { size: 10 } } },
        tooltip: {
          callbacks: {
            label: ctx2 => {
              if (ctx2.dataset.label === '매수') {
                const pin = tradePins.find(t => t.date === labels[ctx2.dataIndex] && t.action === 'BUY');
                return pin ? `▲ 매수 $${pin.price}` : '';
              }
              if (ctx2.dataset.label === '매도') {
                const pin = tradePins.find(t => t.date === labels[ctx2.dataIndex] && t.action === 'SELL');
                return pin ? `▼ 매도 $${pin.price}` : '';
              }
              return `$${ctx2.parsed.y?.toFixed(2)}`;
            },
          },
          backgroundColor: '#1a1d27', borderColor: '#2d3148', borderWidth: 1,
          titleColor: '#e2e8f0', bodyColor: '#94a3b8',
        },
      },
      scales: {
        x: {
          ticks: { color: '#64748b', maxTicksLimit: 6, font: { size: 10 } },
          grid: { color: '#1a1d27' },
        },
        y: {
          ticks: { color: '#64748b', font: { size: 10 }, callback: v => '$' + v.toFixed(0) },
          grid: { color: '#22263a' },
        },
      },
    },
  });
}

// ── 종목 가격 차트 ──────────────────────────────────────────────────────────
let priceChart = null;

document.getElementById('chart-ticker-select').addEventListener('change', async function() {
  const ticker = this.value;
  if (!ticker) return;
  document.getElementById('price-chart-empty').classList.add('hidden');
  try {
    const data = await apiFetch(`/api/price-history?ticker=${ticker}&user_id=default`);
    renderPriceChart(ticker, data);
  } catch (e) {
    document.getElementById('price-chart-empty').textContent = '차트 로드 실패: ' + e.message;
    document.getElementById('price-chart-empty').classList.remove('hidden');
  }
});

function renderPriceChart(ticker, data) {
  const prices      = data.prices || [];
  const tradePins   = data.trade_pins || [];
  const consultPins = data.consult_pins || [];

  if (priceChart) { priceChart.destroy(); priceChart = null; }

  const labels = prices.map(p => p.date);
  const closes = prices.map(p => p.close);

  // 핀 데이터셋 — 매수(▲), 매도(▼), 상담(◆)
  const buyPoints    = labels.map((d, i) => {
    const pin = tradePins.find(t => t.date === d && t.action === 'BUY');
    return pin ? closes[i] : null;
  });
  const sellPoints   = labels.map((d, i) => {
    const pin = tradePins.find(t => t.date === d && t.action === 'SELL');
    return pin ? closes[i] : null;
  });
  const consultPoints = labels.map((d, i) => {
    const pin = consultPins.find(c => c.date === d);
    return pin ? closes[i] : null;
  });

  const ctx = document.getElementById('price-chart').getContext('2d');
  priceChart = new Chart(ctx, {
    type: 'line',
    data: {
      labels,
      datasets: [
        {
          label: `${ticker} 종가`,
          data: closes,
          borderColor: '#6366f1',
          backgroundColor: 'rgba(99,102,241,0.06)',
          borderWidth: 1.5,
          pointRadius: 0,
          tension: 0.3,
          fill: true,
          order: 4,
        },
        {
          label: '매수',
          data: buyPoints,
          type: 'scatter',
          pointStyle: 'triangle',
          pointRadius: 9,
          pointBackgroundColor: '#22c55e',
          borderColor: '#22c55e',
          showLine: false,
          order: 1,
        },
        {
          label: '매도',
          data: sellPoints,
          type: 'scatter',
          pointStyle: 'triangle',
          pointRadius: 9,
          rotation: 180,
          pointBackgroundColor: '#ef4444',
          borderColor: '#ef4444',
          showLine: false,
          order: 2,
        },
        {
          label: '상담',
          data: consultPoints,
          type: 'scatter',
          pointStyle: 'rectRot',
          pointRadius: 8,
          pointBackgroundColor: '#a78bfa',
          borderColor: '#a78bfa',
          showLine: false,
          order: 3,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: 'index', intersect: false },
      plugins: {
        legend: { labels: { color: '#94a3b8', font: { size: 11 } } },
        tooltip: {
          callbacks: {
            label: function(ctx) {
              const date = labels[ctx.dataIndex];
              if (ctx.dataset.label === '매수') {
                const pin = tradePins.find(t => t.date === date && t.action === 'BUY');
                return pin ? `▲ 매수 $${pin.price} × ${pin.qty || '?'}주` : '';
              }
              if (ctx.dataset.label === '매도') {
                const pin = tradePins.find(t => t.date === date && t.action === 'SELL');
                return pin ? `▼ 매도 $${pin.price} × ${pin.qty || '?'}주` : '';
              }
              if (ctx.dataset.label === '상담') {
                const pin = consultPins.find(c => c.date === date);
                return pin ? `◆ 상담: ${pin.signal} — ${(pin.query||'').slice(0,30)}` : '';
              }
              return `$${ctx.parsed.y?.toFixed(2)}`;
            },
            afterLabel: function(ctx) {
              const date = labels[ctx.dataIndex];
              if (ctx.dataset.label === '매수' || ctx.dataset.label === '매도') {
                const pin = tradePins.find(t => t.date === date);
                return pin?.note ? (pin.note.slice(0, 40) + (pin.note.length > 40 ? '…' : '')) : '';
              }
              if (ctx.dataset.label === '상담') {
                const pin = consultPins.find(c => c.date === date);
                if (!pin) return '';
                const a = pin.advice || {};
                const parts = [];
                if (a.target_entry_price) parts.push(`재매수 목표: $${a.target_entry_price}`);
                if (a.stop_loss)          parts.push(`손절선: $${a.stop_loss}`);
                if (a.outcome_pct)        parts.push(`결과: ${a.outcome_pct}`);
                return parts;
              }
              return '';
            }
          },
          backgroundColor: '#1a1d27',
          borderColor: '#2d3148',
          borderWidth: 1,
          titleColor: '#e2e8f0',
          bodyColor: '#94a3b8',
        },
      },
      scales: {
        x: {
          ticks: { color: '#64748b', maxTicksLimit: 8, font: { size: 10 } },
          grid: { color: '#1a1d27' },
        },
        y: {
          ticks: { color: '#64748b', font: { size: 10 }, callback: v => '$' + v.toFixed(0) },
          grid: { color: '#22263a' },
        },
      },
    },
  });
}

// 거래 추가
document.getElementById('t-action').addEventListener('change', function() {
  document.getElementById('entry-group').style.display = this.value === 'SELL' ? '' : 'none';
});
document.getElementById('entry-group').style.display = 'none';

document.getElementById('btn-add-trade').addEventListener('click', async () => {
  const ticker = document.getElementById('t-ticker').value.trim().toUpperCase();
  const date   = document.getElementById('t-date').value;
  const action = document.getElementById('t-action').value;
  const price  = parseFloat(document.getElementById('t-price').value);
  const qty    = parseFloat(document.getElementById('t-qty').value) || null;
  const entry  = parseFloat(document.getElementById('t-entry').value) || null;
  const note   = document.getElementById('t-note').value.trim();
  if (!ticker || !date || !price) { alert('티커, 날짜, 가격은 필수입니다.'); return; }

  const msg = document.getElementById('trade-save-msg');
  msg.style.color = 'var(--green)';
  msg.textContent = '저장 중...';
  try {
    await apiPost('/api/trades', { ticker, trade_date: date, action, price, quantity: qty, entry_price: entry, user_note: note, user_id: 'default' });
    msg.textContent = '✓ 저장됨';
    ['t-ticker','t-price','t-qty','t-entry','t-note'].forEach(id => document.getElementById(id).value = '');
    loadTrades();
    setTimeout(() => { msg.textContent = ''; }, 2000);
  } catch (e) {
    msg.style.color = 'var(--red)';
    msg.textContent = '오류: ' + e.message;
  }
});

// JSON 업로드
document.getElementById('file-upload').addEventListener('change', async function() {
  const file = this.files[0];
  if (!file) return;
  const msg = document.getElementById('trade-save-msg');
  try {
    const json = JSON.parse(await file.text());
    msg.style.color = 'var(--green)';
    msg.textContent = '업로드 중...';
    const res = await apiPost('/api/trades/bulk', json);
    msg.textContent = `✓ ${res.inserted || 0}건 저장됨`;
    loadTrades();
    setTimeout(() => { msg.textContent = ''; }, 3000);
  } catch (e) {
    msg.style.color = 'var(--red)';
    msg.textContent = '오류: ' + e.message;
  }
  this.value = '';
});

// 접기/펼치기
let tableCollapsed = false;
document.getElementById('btn-collapse').addEventListener('click', () => {
  tableCollapsed = !tableCollapsed;
  document.getElementById('trade-table-wrap').style.display = tableCollapsed ? 'none' : '';
  document.getElementById('btn-collapse').textContent = tableCollapsed ? '펼치기 ▼' : '접기 ▲';
});

// 정렬/필터
document.getElementById('sort-by').addEventListener('change', renderTradeTable);
document.getElementById('filter-action').addEventListener('change', renderTradeTable);

let allTrades = [];

async function loadTrades() {
  try {
    const res = await apiFetch('/api/trades?user_id=default');
    allTrades = res.trades || [];
    document.getElementById('trade-count').textContent = allTrades.length;
    renderTradeTable();
  } catch (e) { console.error(e); }
}

function calcPnl(t) {
  if (t.action !== 'SELL' || !t.entry_price || !t.price) return null;
  return ((t.price - t.entry_price) / t.entry_price) * 100;
}

function escHtml(str) {
  return String(str).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

function renderTradeTable() {
  const sortBy = document.getElementById('sort-by').value;
  const filterAction = document.getElementById('filter-action').value;
  let trades = [...allTrades];
  if (filterAction) trades = trades.filter(t => t.action === filterAction);
  trades.sort((a, b) => {
    if (sortBy === 'date-desc') return b.trade_date.localeCompare(a.trade_date);
    if (sortBy === 'date-asc')  return a.trade_date.localeCompare(b.trade_date);
    if (sortBy === 'ticker')    return a.ticker.localeCompare(b.ticker);
    if (sortBy === 'pnl') { const pa = calcPnl(a), pb = calcPnl(b); if (pa==null&&pb==null)return 0; if(pa==null)return 1; if(pb==null)return -1; return pb-pa; }
    return 0;
  });

  const tbody = document.getElementById('trade-tbody');
  const empty = document.getElementById('trade-empty');
  if (trades.length === 0) { tbody.innerHTML = ''; empty.classList.remove('hidden'); return; }
  empty.classList.add('hidden');

  tbody.innerHTML = trades.map(t => {
    const pnl = calcPnl(t);
    const pnlStr = pnl !== null ? `<span class="${pnl>=0?'pnl-pos':'pnl-neg'}">${pnl>=0?'+':''}${pnl.toFixed(1)}%</span>` : '—';
    const badge = t.action === 'BUY' ? '<span class="badge-buy">매수</span>' : '<span class="badge-sell">매도</span>';
    const note = t.user_note ? `<span class="note-cell" title="${escHtml(t.user_note)}">${escHtml(t.user_note.slice(0,30))}${t.user_note.length>30?'…':''}</span>` : '—';
    return `<tr>
      <td>${t.trade_date}</td>
      <td><strong>${t.ticker}</strong></td>
      <td>${badge}</td>
      <td>$${Number(t.price).toFixed(2)}</td>
      <td>${t.quantity||'—'}</td>
      <td>${pnlStr}</td>
      <td>${note}</td>
      <td><button class="btn-danger" onclick="deleteTrade('${t.id}')">✕</button></td>
    </tr>`;
  }).join('');
}

async function deleteTrade(id) {
  if (!confirm('삭제하시겠습니까?')) return;
  await apiFetch(`/api/trades/${id}`, { method: 'DELETE' });
  loadTrades();
}

// ── 판단 돌아보기: 타임라인 ──────────────────────────────────────────────────

let allConsultations = [];
let reviewFilter = 'all';

// 필터 버튼
document.querySelectorAll('.review-filter-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.review-filter-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    reviewFilter = btn.dataset.filter;
    renderTimeline();
  });
});

async function loadConsultations() {
  document.getElementById('review-timeline-loading').classList.remove('hidden');
  try {
    const res = await apiFetch('/api/consultations?user_id=default');
    allConsultations = res.consultations || [];
    document.getElementById('review-timeline-loading').classList.add('hidden');
    renderTimeline();
  } catch (e) {
    document.getElementById('review-timeline-loading').textContent = '로드 오류: ' + e.message;
  }
}

function getConsultationMatched(c) {
  const persona = c.persona_output || {};
  if (persona.matched !== undefined) return persona.matched;
  if (persona.actual_action && c.final_signal) {
    return persona.actual_action.toUpperCase() === c.final_signal.toUpperCase();
  }
  return null;
}

function renderTimeline() {
  let list = [...allConsultations];
  if (reviewFilter === 'matched')    list = list.filter(c => getConsultationMatched(c) === true);
  if (reviewFilter === 'mismatched') list = list.filter(c => getConsultationMatched(c) === false);
  if (['BUY','SELL','HOLD'].includes(reviewFilter)) list = list.filter(c => c.final_signal === reviewFilter);

  const timeline = document.getElementById('review-timeline');
  const empty = document.getElementById('review-timeline-empty');

  if (list.length === 0) {
    timeline.innerHTML = '';
    empty.classList.remove('hidden');
    return;
  }
  empty.classList.add('hidden');

  timeline.innerHTML = list.map((c, i) => {
    const matched = getConsultationMatched(c);
    const matchClass = matched === true ? 'matched' : matched === false ? 'mismatched' : '';
    const matchIcon = matched === true ? '<span class="match-icon" style="color:var(--green)">✓</span>'
                    : matched === false ? '<span class="match-icon" style="color:var(--red)">✗</span>' : '';
    const signal = (c.final_signal || 'HOLD').toUpperCase();
    const persona = c.persona_output || {};
    const outcomePct = persona.outcome_pct || '';
    const outColor = outcomePct.startsWith('+') ? 'var(--green)' : outcomePct.startsWith('-') ? 'var(--red)' : 'var(--muted)';
    const query = c.query || '(질문 기록 없음)';

    return `<div class="timeline-item ${matchClass}" data-idx="${i}" onclick="selectConsultation(${i})">
      <div class="timeline-header">
        <span class="timeline-date">${c.analysis_date}</span>
        <div style="display:flex;align-items:center;gap:6px">
          ${matchIcon}
          <span class="timeline-ticker">${c.ticker || '—'}</span>
          <span class="timeline-signal ${signal}">${signal}</span>
        </div>
      </div>
      <div class="timeline-query" title="${escHtml(query)}">${escHtml(query.slice(0, 55))}${query.length > 55 ? '…' : ''}</div>
      ${outcomePct ? `<div class="timeline-outcome" style="color:${outColor}">${outcomePct}</div>` : ''}
    </div>`;
  }).join('');
}

async function selectConsultation(idx) {
  // 선택 표시
  document.querySelectorAll('.timeline-item').forEach((el, i) => {
    el.classList.toggle('selected', i === idx);
  });

  const list = getFilteredConsultations();
  const c = list[idx];
  if (!c) return;

  document.getElementById('review-detail-empty').classList.add('hidden');
  document.getElementById('review-detail').classList.remove('hidden');

  // 가격 차트 로드 (비동기)
  loadReviewChart(c.ticker, c.analysis_date);

  // 질문 & 메타
  document.getElementById('detail-query').textContent = c.query || '(질문 기록 없음)';
  document.getElementById('detail-meta').innerHTML = `<strong>${c.ticker}</strong> · ${c.analysis_date} · 상담 ID: ${(c.id||'').slice(0,8)}`;

  // 신호
  const signal = (c.final_signal || 'HOLD').toUpperCase();
  const sigEl = document.getElementById('detail-signal');
  sigEl.textContent = signal;
  sigEl.className = 'review-signal-big ' + signal;
  document.getElementById('detail-summary').textContent = c.signal_summary || '';

  // 실제 행동
  const persona = c.persona_output || {};
  const actual = persona.actual_action || '기록 없음';
  const actualEl = document.getElementById('detail-actual');
  actualEl.textContent = actual;
  actualEl.className = 'review-signal-big ' + (actual === 'BUY' ? 'BUY' : actual === 'SELL' ? 'SELL' : '');

  const matched = getConsultationMatched(c);
  const badge = document.getElementById('detail-match-badge');
  if (matched === true) {
    badge.innerHTML = '<span class="match-badge-ok">✓ 조언과 일치</span>';
  } else if (matched === false) {
    badge.innerHTML = '<span class="match-badge-ng">✗ 조언과 달리 행동</span>';
  } else {
    badge.innerHTML = '';
  }

  // 결과
  const outcomePct = persona.outcome_pct || '';
  const outcomeEl = document.getElementById('detail-outcome');
  if (outcomePct) {
    outcomeEl.textContent = outcomePct;
    outcomeEl.className = 'review-signal-big ' + (outcomePct.startsWith('+') ? 'pnl-pos' : outcomePct.startsWith('-') ? 'pnl-neg' : '');
  } else {
    outcomeEl.textContent = '—';
    outcomeEl.className = 'review-signal-big';
  }
  document.getElementById('detail-outcome-note').textContent = persona.outcome_note || '';

  // 페르소나
  const personaWrap = document.getElementById('detail-persona-wrap');
  if (persona.simulation_narrative || persona.reflection_prompt) {
    personaWrap.classList.remove('hidden');
    document.getElementById('detail-narrative').textContent = persona.simulation_narrative || '';
    document.getElementById('detail-reflection').textContent = persona.reflection_prompt ? '💭 ' + persona.reflection_prompt : '';
  } else {
    personaWrap.classList.add('hidden');
  }

  // "조언을 들었다면?" 백테스트 섹션
  await renderIfListenedSection(c);

  // 근거 아코디언
  const reasoning = c.full_reasoning;
  const reasoningWrap = document.getElementById('detail-reasoning-wrap');
  const accordion = document.getElementById('detail-reasoning-accordion');
  if (reasoning) {
    reasoningWrap.classList.remove('hidden');
    accordion.innerHTML = '';
    const reasonLabels = {
      fundamentals:  '📋 펀더멘털 분석',
      sentiment:     '📰 감성 분석',
      technical:     '📈 기술 분석',
      bull_case:     '🐂 강세 전문가',
      bear_case:     '🐻 약세 전문가',
      mediation:     '⚖️ 토론 중재 보고서',
      trader:        '🤖 트레이더 판단',
      final_advisor: '🪞 최종 어드바이저 (리스크+패턴)',
      risk:          '⚖️ 리스크 검토 (구버전)',
    };
    const entries = Array.isArray(reasoning)
      ? reasoning.map(r => [r.agent, r.output])
      : Object.entries(reasoning);
    entries.forEach(([k, txt]) => {
      if (!txt) return;
      const txtStr = typeof txt === 'object' ? formatAgentObj(txt, Object.keys(txt)) : String(txt);
      const label = reasonLabels[k] || k;
      const item = document.createElement('div');
      item.className = 'acc-item';
      item.innerHTML = `<div class="acc-header">${label}<span>▼</span></div><div class="acc-body">${escHtml(txtStr)}</div>`;
      item.querySelector('.acc-header').addEventListener('click', () => item.querySelector('.acc-body').classList.toggle('open'));
      accordion.appendChild(item);
    });

    document.getElementById('detail-reasoning-toggle').onclick = function() {
      accordion.classList.toggle('hidden');
      this.querySelector('span').textContent = accordion.classList.contains('hidden') ? '▶' : '▼';
    };
  } else {
    reasoningWrap.classList.add('hidden');
  }
}

async function renderIfListenedSection(c) {
  const wrap = document.getElementById('detail-if-listened-wrap');
  if (!wrap) return;
  const persona = c.persona_output || {};
  const ticker = c.ticker;
  const adviceDate = c.analysis_date;
  const signal = (c.final_signal || 'HOLD').toUpperCase();

  // 저장된 조언 수치 (persona_output에 저장해뒀음)
  const stopLoss       = persona.stop_loss;
  const takeProfit     = persona.take_profit;
  const targetEntry    = persona.target_entry_price;
  const holdDays       = persona.hold_days_estimate;
  const adviceSummary  = persona.advice_summary;

  // 백테스트 데이터 (저장된 것 또는 새로 조회)
  let bt = persona.backtest || {};

  if (!bt.price_at_advice && ticker && adviceDate) {
    try {
      bt = await apiPost('/api/backtest-advice', {
        ticker, advice_date: adviceDate, signal,
        target_price: takeProfit || targetEntry || null,
      });
    } catch(e) {}
  }

  const hasData = bt.price_at_advice || stopLoss || takeProfit || targetEntry;
  if (!hasData) { wrap.classList.add('hidden'); return; }

  wrap.classList.remove('hidden');

  const pColor = v => v >= 0 ? 'var(--green)' : 'var(--red)';
  const pSign  = v => v >= 0 ? '+' : '';

  // 목표가 달성 여부
  let targetHtml = '';
  if (bt.target_reached) {
    targetHtml = `<div style="color:var(--green);margin-top:8px">✅ <strong>${bt.days_to_target}일 후</strong> 목표 도달 ($${bt.target_reach_price?.toFixed(2)})</div>`;
  } else if (takeProfit || targetEntry) {
    const tp = takeProfit || targetEntry;
    const pct = bt.price_at_advice ? ((tp - bt.price_at_advice) / bt.price_at_advice * 100).toFixed(1) : '?';
    targetHtml = `<div style="color:var(--muted);margin-top:8px">📍 목표 미달성 — 현재가 $${bt.price_now?.toFixed(2)} (목표 $${tp}, ${pct}% 차이)</div>`;
  }

  // 손절 여부 분석
  let stopHtml = '';
  if (stopLoss && bt.price_at_advice) {
    const priceData = await apiFetch(`/api/price-history?ticker=${encodeURIComponent(ticker)}&user_id=default`).catch(() => null);
    if (priceData) {
      const after = (priceData.prices || []).filter(p => p.date > adviceDate);
      const hitStop = after.find(p => p.low <= stopLoss);
      if (hitStop) {
        const daysToStop = after.indexOf(hitStop) + 1;
        stopHtml = `<div style="color:var(--red);margin-top:6px">🛑 손절선 $${stopLoss} → <strong>${daysToStop}일 후</strong> 터치 (${hitStop.date})</div>`;
      } else {
        stopHtml = `<div style="color:var(--green);margin-top:6px">🛡 손절선 $${stopLoss} — 현재까지 터치하지 않음</div>`;
      }
    }
  }

  // 조언 요약
  const summaryHtml = adviceSummary
    ? `<div style="margin-bottom:12px;color:#a78bfa;font-style:italic">"${escHtml(adviceSummary)}"</div>`
    : '';

  // 보유 기간 조언
  const holdHtml = holdDays
    ? `<div style="color:var(--muted);font-size:12px;margin-top:6px">⏱ 당시 권장 보유 기간: <strong style="color:#e2e8f0">${holdDays}일</strong></div>`
    : '';

  // 수익률 표
  const r7  = bt.return_7d  != null ? `<span style="color:${pColor(bt.return_7d)}">${pSign(bt.return_7d)}${bt.return_7d}%</span>` : '—';
  const r14 = bt.return_14d != null ? `<span style="color:${pColor(bt.return_14d)}">${pSign(bt.return_14d)}${bt.return_14d}%</span>` : '—';
  const r30 = bt.return_30d != null ? `<span style="color:${pColor(bt.return_30d)}">${pSign(bt.return_30d)}${bt.return_30d}%</span>` : '—';

  const priceRow = bt.price_at_advice ? `
    <div style="display:flex;gap:20px;flex-wrap:wrap;margin-bottom:10px">
      <div><div style="color:var(--muted);font-size:11px">조언 당시 가격</div><div style="font-size:16px;font-weight:700">$${bt.price_at_advice.toFixed(2)}</div></div>
      <div><div style="color:var(--muted);font-size:11px">7일 후</div><div style="font-size:15px;font-weight:600">${r7}</div></div>
      <div><div style="color:var(--muted);font-size:11px">14일 후</div><div style="font-size:15px;font-weight:600">${r14}</div></div>
      <div><div style="color:var(--muted);font-size:11px">30일 후</div><div style="font-size:15px;font-weight:600">${r30}</div></div>
      <div><div style="color:var(--muted);font-size:11px">현재가</div><div style="font-size:16px;font-weight:700">$${bt.price_now?.toFixed(2) || '—'}</div></div>
    </div>` : '';

  const priceTargets = (stopLoss || takeProfit || targetEntry) ? `
    <div style="display:flex;gap:12px;flex-wrap:wrap;margin-bottom:10px">
      ${stopLoss    ? `<div style="background:rgba(239,68,68,0.1);border:1px solid rgba(239,68,68,0.3);padding:6px 12px;border-radius:8px"><div style="color:#ef4444;font-size:10px;font-weight:600">🛑 손절선</div><div style="font-size:14px;font-weight:700">$${stopLoss}</div></div>` : ''}
      ${takeProfit  ? `<div style="background:rgba(34,197,94,0.1);border:1px solid rgba(34,197,94,0.3);padding:6px 12px;border-radius:8px"><div style="color:#22c55e;font-size:10px;font-weight:600">🎯 목표가</div><div style="font-size:14px;font-weight:700">$${takeProfit}</div></div>` : ''}
      ${targetEntry ? `<div style="background:rgba(99,102,241,0.1);border:1px solid rgba(99,102,241,0.3);padding:6px 12px;border-radius:8px"><div style="color:#818cf8;font-size:10px;font-weight:600">🔄 재매수 목표</div><div style="font-size:14px;font-weight:700">$${targetEntry}</div></div>` : ''}
    </div>` : '';

  wrap.innerHTML = `
    <div style="border-bottom:1px solid #2d3148;padding-bottom:10px;margin-bottom:12px">
      <span style="font-weight:700;color:#e2e8f0">🔮 조언을 따랐다면?</span>
      <span style="margin-left:8px;font-size:12px;color:var(--muted)">${ticker} · ${adviceDate} · <span class="review-signal-big ${signal}" style="font-size:13px;padding:2px 8px">${signal}</span></span>
    </div>
    ${summaryHtml}
    ${priceTargets}
    ${priceRow}
    ${targetHtml}
    ${stopHtml}
    ${holdHtml}
  `;
}

function getFilteredConsultations() {
  let list = [...allConsultations];
  if (reviewFilter === 'matched')    list = list.filter(c => getConsultationMatched(c) === true);
  if (reviewFilter === 'mismatched') list = list.filter(c => getConsultationMatched(c) === false);
  if (['BUY','SELL','HOLD'].includes(reviewFilter)) list = list.filter(c => c.final_signal === reviewFilter);
  return list;
}

// 초기 로드
loadTrades();
