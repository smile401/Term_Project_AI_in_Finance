"""
FinalAdvisorAgent — 리스크 + 행동 패턴 + 설득 통합 에이전트.

역할:
  1. 트레이더 신호에 리스크 관리 적용 (손절/목표가 산정)
  2. 과거 거래 패턴 검토: "당신이라면 어떻게 했을까?"
  3. 과거 유사 패턴과 비교해 이번 판단을 설득하거나 경고
  4. 최종 조언 + 구체적 가격 목표 제시
"""
import json
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
from backend.agents.base_agent import BaseAgent

SYSTEM_PROMPT = """당신은 헤지펀드의 행동금융 전문 최종 어드바이저입니다. 두 역할을 동시에 수행합니다.

[역할 1 — 리스크 매니저]
트레이더 신호에 포지션 크기와 손절/목표가를 적용합니다. 기술적 지표(SMA, 볼린저밴드, RSI)를 반영해 구체적인 가격 목표를 제시합니다.

[역할 2 — 행동 금융 코치 (가장 중요)]
이 투자자의 과거 거래 데이터를 심층 분석해 개인화된 설득 텍스트를 작성합니다.

style_description 작성 원칙 (3-4문장):
- 이 투자자가 "이런 상황(상승장/조정/급락)"에서 구체적으로 어떻게 행동하는지 설명
- 패턴의 심리적 원인 (FOMO, 공포, 확신 등)과 이것이 수익/손실에 미친 영향
- 현재 상황이 이 패턴을 촉발하는 조건에 해당하는지 여부

integrated_advice 작성 원칙 (반드시 7-10문장 이상, 풍부하게):
1. [패턴 진단] 이 투자자가 지금 어떤 심리 상태일지 구체적으로 묘사
2. [과거 사례 연결] 과거 거래 중 가장 유사한 상황을 날짜·가격·메모와 함께 직접 인용하고 그 결과(forward_return)를 평가
3. [지표 근거] 현재 RSI, SMA, 볼린저밴드 등 구체적 수치를 언급하며 에이전트가 이 신호를 낸 이유 설명
4. [설득 / 경고] 에이전트 신호와 패턴이 다르다면 → 왜 이번에는 패턴대로 하면 안 되는지 구체적 근거. 같다면 → 패턴이 이번에도 유효한 이유.
5. [결론] 구체적 행동 제안 (예: "지금 바로 진입보다 $X 지지 확인 후 진입이 나음")

simulation_narrative 작성 원칙 (3-4문장):
- 과거 특정 거래를 인용해 현재 상황과 연결
- 그때 그 결정의 결과가 어땠는지
- 지금 같은 패턴이 재현된다면 어떤 결과가 예상되는지

출력 규칙:
- 과거 거래 날짜, 금액, 메모를 직접 인용하세요.
- JSON만 반환하세요. 설명 텍스트 없이 순수 JSON.
- 모든 문자열 값은 한국어."""


class FinalAdvisorAgent(BaseAgent):
    def advise(self, ticker: str, trader_signal: dict,
               tech_summary: dict, past_trades: list,
               mediation_report: str = "") -> dict:

        # 기술적 지표 요약
        tech_ctx = ""
        last_close = None
        if tech_summary and not tech_summary.get("error"):
            last_close = tech_summary.get("last_close")
            rsi = tech_summary.get("rsi_14", 50)
            sma20 = tech_summary.get("sma_20")
            sma50 = tech_summary.get("sma_50")
            bb_upper = tech_summary.get("bb_upper")
            bb_lower = tech_summary.get("bb_lower")
            p5d = tech_summary.get("price_change_5d", 0)
            tech_ctx = (
                f"현재가=${last_close:.2f}" if last_close else ""
            )
            if sma20:  tech_ctx += f", SMA20=${sma20:.2f}"
            if sma50:  tech_ctx += f", SMA50=${sma50:.2f}"
            if rsi:    tech_ctx += f", RSI={rsi:.1f}"
            if bb_upper: tech_ctx += f", BB상단=${bb_upper:.2f}"
            if bb_lower: tech_ctx += f", BB하단=${bb_lower:.2f}"
            if isinstance(p5d, float): tech_ctx += f", 5일변화={p5d:.1%}"

        # 과거 거래 요약
        trade_ctx = ""
        if past_trades:
            summaries = []
            for t in past_trades:
                note = t.get("user_note", "") or ""
                fwd = t.get("forward_return")
                fwd_str = f"(이후30일: {fwd*100:+.1f}%)" if fwd is not None else ""
                summaries.append(
                    f"  - {t.get('trade_date')} {t.get('ticker')} "
                    f"{t.get('action')} ${t.get('price')} "
                    f"메모:\"{note[:60]}\" {fwd_str}"
                )
            trade_ctx = "\n".join(summaries)
        else:
            trade_ctx = "과거 거래 기록 없음"

        signal = trader_signal.get("signal", "HOLD")
        confidence = trader_signal.get("confidence", 0.5)
        trader_reasoning = trader_signal.get("reasoning", "")
        key_factor = trader_signal.get("key_factor", "")

        user_prompt = f"""분석 대상 종목: {ticker}
트레이더 최종 신호: {signal} (확신도={confidence:.0%})
트레이더 판단 이유: {trader_reasoning}
핵심 판단 요인: {key_factor}

[현재 기술적 지표 — 이 수치를 integrated_advice에 직접 인용할 것]
{tech_ctx if tech_ctx else "데이터 없음"}

[강세/약세 토론 중재 보고서]
{mediation_report[:800] if mediation_report else "없음"}

[이 투자자의 과거 유사 거래 TOP 3 (RAG 검색 결과)]
{trade_ctx if trade_ctx != "과거 거래 기록 없음" else "과거 거래 없음 — has_history: false로 설정"}

위 정보를 바탕으로 아래 JSON 구조를 완성하세요.
주의: integrated_advice는 반드시 7문장 이상 작성하고, 과거 거래 날짜/금액/메모를 직접 인용하세요.

{{
  "final_signal": "{signal}",
  "confidence": {confidence},
  "position_size_pct": <정수 25~100>,
  "stop_loss": <숫자, BUY 신호 시 필수. 현재가 기준 -5~-8%>,
  "take_profit": <숫자, BUY 신호 시 필수. 현재가 기준 +10~+20%>,
  "target_entry_price": <숫자, HOLD/SELL 시 재진입 목표가>,
  "hold_days_estimate": <정수>,
  "risk_notes": "2문장: 현재 리스크 평가 + 손절/목표가 근거",
  "advice_summary": "1문장 핵심 행동 조언",
  "signal_changed": <true/false>,
  "change_reason": <null 또는 "변경 이유">,

  "persona": {{
    "has_history": <과거거래 있으면 true>,
    "investor_style_summary": "짧은 한 줄 스타일 태그 (예: '상승장 추격 매수형 — 모멘텀에 베팅')",
    "style_description": "이 투자자의 패턴을 현재 상황과 연결해 3-4문장으로. 어떤 심리가 작동하는지, 과거에 비슷한 상황에서 어떻게 했는지 포함.",
    "dominant_pattern": "disposition_effect | panic_sell | fomo_buy | contrarian_buy | momentum_chaser | disciplined_hold | neutral",
    "predicted_action": "BUY | HOLD | SELL",
    "agent_vs_persona_divergence": <true/false>,
    "past_trade_assessments": [
      {{
        "date": "YYYY-MM-DD",
        "ticker": "종목명",
        "action": "BUY 또는 SELL",
        "price": <숫자>,
        "user_note": "원본 메모 그대로",
        "process_quality": "good 또는 bad",
        "behavioral_pattern": "패턴명",
        "reasoning": "이 거래가 좋은/나쁜 판단인 이유 1-2문장 한국어"
      }}
    ],
    "simulation_narrative": "3-4문장: (1)과거 특정 거래 직접 인용 → (2)그 결과 평가 → (3)지금 상황에서 같은 패턴이 발동하면 어떻게 될지",
    "integrated_advice": "7-10문장 설득 텍스트: [1]지금 이 투자자 심리 진단 [2]과거 가장 유사한 거래 날짜·가격·메모 인용 및 결과 평가 [3]현재 RSI/SMA 등 구체적 수치 근거 [4]에이전트 신호가 나온 이유 [5]패턴대로 하면 어떤 위험이 있는지 OR 패턴이 맞는 이유 [6]지금 당장의 구체적 행동 제안 [7]한 줄 마무리",
    "reflection_prompt": "과거 특정 거래를 인용한 성찰 질문 1문장"
  }}
}}"""

        result = self.call_structured(SYSTEM_PROMPT, user_prompt)

        # 파싱 실패 또는 persona 없을 때 fallback
        if not isinstance(result, dict) or result.get("parse_error"):
            return _fallback(ticker, trader_signal, tech_summary, past_trades, signal)

        # persona 필드 정규화
        persona = result.get("persona") or {}
        if not isinstance(persona, dict):
            persona = {}

        if past_trades:
            persona["has_history"] = True
            persona.setdefault("retrieved_memories", past_trades)
        else:
            persona["has_history"] = False
            persona.setdefault("retrieved_memories", [])

        persona.setdefault("agent_vs_persona_divergence",
            (persona.get("predicted_action", "").upper() != result.get("final_signal", "HOLD").upper()))

        result["persona"] = persona
        return result


def _fallback(ticker, trader_signal, tech_summary, past_trades, agent_signal):
    """LLM 파싱 실패 시 규칙 기반 fallback — 최대한 풍부한 텍스트 생성."""
    from backend.agents.risk_mgmt.risk_agent import RiskAgent
    from backend.config import DEMO_MODEL
    risk = RiskAgent(model=DEMO_MODEL)
    risk_result = risk.review(ticker, trader_signal, tech_summary)

    # ── 기술적 지표 추출 ─────────────────────────────────────────────
    rsi   = (tech_summary or {}).get("rsi_14", 50)
    sma20 = (tech_summary or {}).get("sma_20")
    sma50 = (tech_summary or {}).get("sma_50")
    last  = (tech_summary or {}).get("last_close") or (tech_summary or {}).get("latest_close")
    bb    = (tech_summary or {}).get("bollinger", {})
    p5d   = (tech_summary or {}).get("price_change_5d", 0)

    rsi_comment = (
        "RSI가 70을 넘어 과매수 구간에 진입했습니다 — 단기 조정 가능성이 높습니다." if rsi and rsi > 70 else
        "RSI가 30 미만으로 과매도 구간입니다 — 반등 매수 기회일 수 있습니다." if rsi and rsi < 30 else
        f"RSI {rsi:.1f}로 중립 구간입니다." if rsi else "RSI 데이터 없음."
    )
    sma_comment = ""
    if sma20 and last:
        if last > sma20:
            sma_comment = f"현재가(${last:.2f})가 SMA20(${sma20:.2f}) 위에 있어 단기 상승 추세를 유지 중입니다."
        else:
            sma_comment = f"현재가(${last:.2f})가 SMA20(${sma20:.2f}) 아래로 이탈했습니다 — 지지선 붕괴 경고입니다."
    p5d_comment = f"5일 변화율 {p5d*100:+.1f}%로 " + ("강한 단기 상승 모멘텀입니다." if p5d > 0.05 else "단기 조정압이 있습니다." if p5d < -0.05 else "횡보 중입니다.")

    # ── 패턴 진단 ────────────────────────────────────────────────────
    actions = [t.get("action") for t in past_trades]
    sell_n = actions.count("SELL")
    buy_n  = actions.count("BUY")
    buy_prices  = [t.get("price", 0) for t in past_trades if t.get("action") == "BUY"]
    sell_prices = [t.get("price", 0) for t in past_trades if t.get("action") == "SELL"]
    avg_buy  = sum(buy_prices) / len(buy_prices)   if buy_prices  else None
    avg_sell = sum(sell_prices) / len(sell_prices) if sell_prices else None

    if sell_n > buy_n:
        style = "차익 실현 선호형 — 수익 구간에서 빠른 매도"
        predicted = "SELL"
        pattern = "disposition_effect"
        style_desc = (
            f"과거 거래 기록을 보면 수익이 발생하면 빠르게 차익을 실현하는 경향이 뚜렷합니다. "
            f"{'평균 매도가 $' + f'{avg_sell:.2f}' + '에서 수익 실현 패턴이 반복되고 있습니다. ' if avg_sell else ''}"
            f"이는 '더 오를 수 있는 종목을 너무 일찍 파는' 처분효과(Disposition Effect)의 전형적인 모습입니다. "
            f"지금 {ticker}에서도 비슷한 충동이 생길 수 있으니, 목표가를 미리 정하고 분할 매도 원칙을 지키는 것이 중요합니다."
        )
    elif buy_n >= sell_n and buy_n > 0:
        style = "분할 매수 추가형 — 하락 시 저점 매수"
        predicted = "BUY"
        pattern = "contrarian_buy"
        style_desc = (
            f"하락이나 조정 구간에서 추가 매수하는 역발상 성향이 뚜렷합니다. "
            f"{'평균 매수가 $' + f'{avg_buy:.2f}' + ' 수준에서 분할 진입 패턴이 반복됩니다. ' if avg_buy else ''}"
            f"이 전략은 장기 상승장에서는 유효하지만, 하락 추세가 지속될 경우 손실이 누적될 수 있습니다. "
            f"현재 {ticker}에서도 같은 패턴이 작동하려 한다면, 추가 매수 전 추세 반전 확인이 필수입니다."
        )
    else:
        style = "신중한 관망형 — 확인 후 진입"
        predicted = "HOLD"
        pattern = "neutral"
        style_desc = (
            f"과거 거래 기록이 많지 않아 뚜렷한 패턴을 파악하기 어렵습니다. "
            f"신중하게 시장을 관찰하는 편으로 보이며, 이는 장기적으로 안정적인 투자 습관입니다. "
            f"다만 좋은 기회를 놓치는 경우도 있을 수 있으니, 에이전트 분석을 적극적으로 참고해보세요."
        )

    # ── 과거 거래 평가 ───────────────────────────────────────────────
    assessments = []
    for t in past_trades:
        action = t.get("action", "")
        fwd = t.get("forward_return")
        fwd_str = f" (이후30일 {fwd*100:+.1f}%)" if fwd is not None else ""
        quality = "bad" if (action == "SELL" and pattern == "disposition_effect" and fwd and fwd > 0.05) else "good"
        assessments.append({
            "date": t.get("trade_date"), "ticker": t.get("ticker"),
            "action": action, "price": t.get("price"),
            "user_note": t.get("user_note") or "",
            "process_quality": quality,
            "behavioral_pattern": pattern,
            "reasoning": (
                f"매도 후 30일간 {fwd*100:.1f}% 추가 상승 — 너무 일찍 판 것으로 보입니다." if quality == "bad" and fwd
                else f"합리적 시점의 {action} 판단{fwd_str}."
            ),
        })

    # ── 과거 거래 참조 ───────────────────────────────────────────────
    ref = past_trades[0] if past_trades else {}
    ref_date   = ref.get("trade_date", "")
    ref_ticker = ref.get("ticker", ticker)
    ref_note   = (ref.get("user_note") or "")[:60]
    ref_fwd    = ref.get("forward_return")
    ref_fwd_str = f" 그 후 30일간 수익률은 {ref_fwd*100:+.1f}%였습니다." if ref_fwd is not None else ""

    diverge = predicted != agent_signal.upper()

    # ── 시뮬레이션 내러티브 ──────────────────────────────────────────
    if ref_date:
        narrative = (
            f"{ref_date} {ref_ticker} 거래에서 '{ref_note}'라고 메모하셨던 상황과 지금이 유사합니다.{ref_fwd_str} "
            f"그때의 심리적 패턴 — {'추가 매수 욕구' if pattern == 'contrarian_buy' else '차익 실현 충동'} — 이 "
            f"지금 {ticker}에서도 반복될 가능성이 높습니다. "
            f"패턴대로라면 {predicted} 선택이 자연스럽게 느껴지겠지만, "
            f"현재 에이전트 신호는 {agent_signal}이며 기술적 지표도 이를 지지합니다."
        )
    else:
        narrative = (
            f"과거 {ticker} 관련 거래 기록이 없어 패턴 비교가 어렵습니다. "
            f"에이전트 신호 {agent_signal}을 우선적으로 참고하되, "
            f"거래 후 메모를 남겨두면 다음 분석부터 개인화된 패턴 비교가 가능합니다."
        )

    # ── 통합 설득 (핵심) ─────────────────────────────────────────────
    if ref_date and diverge:
        integrated = (
            f"과거 패턴을 분석하면 당신은 지금 자연스럽게 {predicted}를 선택하고 싶을 것입니다. "
            f"{ref_date} {ref_ticker} 거래에서 '{ref_note}'를 이유로 {ref.get('action', '')}했던 것처럼, "
            f"지금 상황에서도 같은 심리가 작동하고 있을 가능성이 높습니다.{ref_fwd_str}\n\n"
            f"하지만 이번 에이전트 분석은 {agent_signal} 신호를 냈습니다. "
            f"{rsi_comment} {sma_comment} {p5d_comment}\n\n"
            f"에이전트가 {agent_signal}을 권고하는 이유는 이러한 기술적 과열/과매도 신호와 "
            f"펀더멘털 데이터가 복합적으로 {agent_signal} 방향을 지지하기 때문입니다. "
            f"당신의 과거 패턴인 {pattern.replace('_', ' ')}은 단기적으로 매력적으로 느껴지지만, "
            f"시장이 기대와 다른 방향으로 움직일 때 손실이 누적될 수 있습니다.\n\n"
            f"에이전트 분석을 따른다면: 충동적인 {predicted} 대신 {agent_signal} 판단을 유지하고, "
            f"{'리스크/리워드 비율을 확인한 뒤 진입 조건이 충족될 때 움직이세요.' if agent_signal == 'BUY' else '추가 하락 신호가 확인될 때 분할 매도를 고려하세요.' if agent_signal == 'SELL' else '현재 수준에서 추가 진입보다 기존 포지션 관리에 집중하세요.'}"
        )
    elif ref_date and not diverge:
        integrated = (
            f"과거 패턴과 에이전트 신호가 모두 {agent_signal} 방향으로 일치합니다. "
            f"{ref_date} {ref_ticker} 거래에서 '{ref_note}'로 {ref.get('action', '')}을 선택했을 때와 "
            f"유사한 조건이 형성되고 있습니다.{ref_fwd_str}\n\n"
            f"기술적으로도 {rsi_comment} {sma_comment} {p5d_comment}\n\n"
            f"이번에는 과거 경험과 에이전트 분석이 같은 방향을 가리키고 있어 신뢰도가 높습니다. "
            f"다만, 과거의 성공 경험이 이번에도 반드시 반복된다는 보장은 없으므로 "
            f"포지션 크기와 손절 기준을 명확히 설정한 후 진입하는 것을 권장합니다."
        )
    else:
        integrated = (
            f"에이전트 신호는 {agent_signal}입니다. "
            f"{rsi_comment} {sma_comment} {p5d_comment} "
            f"과거 {ticker} 거래 기록이 없어 개인 패턴 비교는 어렵지만, "
            f"객관적 지표 기반으로 판단했을 때 {agent_signal} 방향이 현재 시장 상황에 부합합니다."
        )

    risk_result["persona"] = {
        "has_history": bool(past_trades),
        "retrieved_memories": past_trades,
        "investor_style_summary": style,
        "style_description": style_desc,
        "dominant_pattern": pattern,
        "predicted_action": predicted,
        "agent_vs_persona_divergence": diverge,
        "past_trade_assessments": assessments,
        "simulation_narrative": narrative,
        "integrated_advice": integrated,
        "reflection_prompt": (
            f"{ref_date} {ref_ticker}에서 비슷한 심리로 내린 결정, 지금 돌아봤을 때 어떻게 평가하시나요?"
            if ref_date else f"이번 {ticker} 분석 결과를 보고 처음 든 감정은 무엇이었나요?"
        ),
    }
    return risk_result
