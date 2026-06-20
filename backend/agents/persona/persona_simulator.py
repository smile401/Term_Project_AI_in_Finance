"""
자기 모사(페르소나) 시뮬레이터.
rule-based 라벨 없이 에이전트가 직접 과거 거래의 맥락을 보고 판단한다.
"""
import json
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
from backend.agents.base_agent import BaseAgent

SYSTEM_PROMPT = """당신은 이 특정 투자자의 의사결정 패턴을 깊이 이해하는 행동 금융 코치입니다.
투자자의 거래 메모는 한국어로 작성되어 있습니다.

각 과거 거래에 대해 결정 당시의 시장 맥락(market_snapshot)이 제공됩니다.
이후 결과(forward_return)는 판단 근거로 사용하지 마세요.

분석은 다음 원칙을 따르세요:
- 개인 맞춤형: 날짜/종목/메모를 구체적으로 인용
- 분석적: 패턴 뒤의 심리 메커니즘을 설명
- 비설교적: 판단이 아닌 관찰과 질문 형식

식별할 행동 패턴:
  panic_sell, fomo_buy, disposition_effect, loss_aversion,
  contrarian_buy, disciplined_hold, overconfidence, anchoring, recency_bias, neutral

모든 텍스트 필드는 반드시 자연스러운 한국어로 작성하세요.
JSON 외의 추가 설명은 절대 출력하지 마세요."""


class PersonaSimulator(BaseAgent):
    def simulate(self, ticker: str, analysis_date: str,
                 current_market_context: dict, past_trades: list) -> dict:
        if not past_trades:
            return {
                "has_history": False,
                "message": "과거 거래 내역이 없습니다. 거래를 입력하면 개인화 분석이 활성화됩니다.",
                "predicted_action": None,
                "dominant_pattern": None,
                "investor_style_summary": None,
                "style_description": None,
                "simulation_narrative": None,
                "reasoning_based_on_analysis": None,
                "reflection_prompt": None,
                "past_trade_assessments": [],
                "retrieved_memories": [],
                "agent_vs_persona_divergence": False,
            }

        memory_contexts = []
        for m in past_trades:
            memory_contexts.append({
                "date": m.get("trade_date"),
                "ticker": m.get("ticker"),
                "action": m.get("action"),
                "price": m.get("price"),
                "emotion_tag": m.get("emotion_tag"),
                "user_note": m.get("user_note"),
                "market_snapshot": m.get("market_snapshot"),
                "forward_return": m.get("forward_return"),
            })

        agent_signal = (current_market_context.get("final_signal") or {})
        agent_signal_str = agent_signal.get("final_signal") or agent_signal.get("signal") or "HOLD"

        user_prompt = f"""현재 분석 중인 종목: {ticker} ({analysis_date})

[현재 시장 상황 — 에이전트 분석 결과]
에이전트 최종 신호: {agent_signal_str}
{json.dumps(current_market_context, indent=2, ensure_ascii=False)}

[이 투자자의 유사 과거 거래 (의미 유사도 기반 검색, 최대 3건)]
{json.dumps(memory_contexts, indent=2, ensure_ascii=False)}

지시사항 (모든 텍스트 필드는 반드시 자연스러운 한국어로 작성):

1. 각 과거 거래를 평가하라. market_snapshot만 사용하고 forward_return은 판단 근거로 쓰지 말 것.
   각 거래 메모(user_note)에서 당시 심리를 읽어낼 것.

2. 지배적 패턴 한 줄 요약 (investor_style_summary): 예) "역발상 저가매수형", "FOMO 추격형", "손실회피 장기보유형"

3. 패턴의 심리 메커니즘 설명 (style_description, 2문장): 왜 이런 행동을 반복하는가?

4. 지금 상황에서 이 투자자라면 어떤 행동을 할 것인지 예측 (predicted_action: BUY/HOLD/SELL)

5. simulation_narrative (3문장): 아래 구조를 따를 것.
   - 문장1: 과거 특정 거래를 구체적으로 언급하며 패턴 설명
     예) "YYYY-MM-DD {ticker}에서 [상황]일 때 [행동]하셨던 것처럼..."
   - 문장2: 지금 상황과 연결 — "지금도 비슷한 심리가 작동한다면..."
   - 문장3: 예상 행동과 그 이유

6. integrated_advice (4문장): 핵심 — 아래 흐름을 반드시 따를 것.
   - 문장1: 패턴 기반으로 투자자가 지금 하려는 행동 제시
     예) "패턴상 지금 [X]를 선택하실 가능성이 높습니다."
   - 문장2: 그러나 에이전트 분석에서 나타난 중요한 이슈/근거 언급
     예) "그런데 이번 분석에서는 [구체적 이슈]가 확인됩니다."
   - 문장3: 에이전트 신호({agent_signal_str})가 더 나아보이는 구체적 이유
     예) "이런 점을 고려하면 [에이전트 신호]가 더 적합해 보이는 이유는..."
   - 문장4: 과거 기억 또는 패턴과 연결한 마무리 조언
     예) "[과거 거래] 때와 달리 이번에는 [다른 점]이 있으니..."

7. reflection_prompt (1문장 질문): 과거 특정 거래를 언급한 비설교적 질문

JSON만 반환하세요:
{{
  "past_trade_assessments": [
    {{
      "date": "...", "ticker": "...", "action": "...",
      "price": ..., "user_note": "...",
      "process_quality": "good" | "bad",
      "behavioral_pattern": "...",
      "reasoning": "한 문장 한국어 평가"
    }}
  ],
  "dominant_pattern": "영문 패턴 키워드",
  "investor_style_summary": "한 줄 한국어 스타일 요약",
  "style_description": "2문장 한국어 심리 설명",
  "predicted_action": "BUY" | "HOLD" | "SELL",
  "simulation_narrative": "3문장 한국어 서술",
  "integrated_advice": "4문장 한국어 — 패턴→이슈→에이전트근거→마무리 흐름",
  "reflection_prompt": "1문장 한국어 질문"
}}"""

        from backend.config import MOCK_MODE
        if MOCK_MODE:
            return _mock_response(ticker, past_trades, agent_signal_str)

        result = self.call_structured(SYSTEM_PROMPT, user_prompt)

        if isinstance(result, dict) and not result.get("parse_error") and result.get("investor_style_summary"):
            result["has_history"] = True
            result["retrieved_memories"] = past_trades
            result["agent_vs_persona_divergence"] = (
                result.get("predicted_action", "").upper() != agent_signal_str.upper()
            )
        else:
            # LLM 파싱 실패 시 규칙 기반 폴백
            result = _rule_based_fallback(ticker, past_trades, agent_signal_str)

        return result


def _rule_based_fallback(ticker: str, past_trades: list, agent_signal: str) -> dict:
    """LLM 파싱 실패 시 규칙 기반으로 페르소나 내용 생성."""
    actions = [m.get("action") for m in past_trades]
    sell_count = actions.count("SELL")
    buy_count = actions.count("BUY")

    # 지배적 패턴 결정
    notes = [m.get("user_note", "") or "" for m in past_trades]
    all_notes = " ".join(notes).lower()

    if sell_count > buy_count:
        dominant = "disposition_sell_winner"
        style_summary = "차익 실현 선호형 — 수익 구간에서 빠른 매도"
        style_desc = (
            "수익이 나면 빠르게 실현하려는 경향이 있습니다. "
            "이는 처분효과(disposition effect)의 전형으로, 수익을 확정하고 싶은 심리가 더 큰 수익 기회를 막을 수 있습니다."
        )
        predicted = "SELL"
    elif buy_count > sell_count:
        dominant = "contrarian_buy"
        style_summary = "저점 분할 매수형 — 조정 시 추가 매수"
        style_desc = (
            "조정 구간에서 추가 매수하는 역발상 성향이 있습니다. "
            "단기 하락에 흔들리지 않고 장기 관점에서 접근하는 패턴입니다."
        )
        predicted = "BUY"
    else:
        dominant = "neutral"
        style_summary = "균형형 — 매수·매도 비중이 비슷함"
        style_desc = (
            "매수와 매도를 균형 있게 활용하는 편입니다. "
            "상황에 따라 유연하게 대응하는 스타일로 보입니다."
        )
        predicted = "HOLD"

    diverge = predicted != agent_signal.upper()
    ref = past_trades[0] if past_trades else {}
    ref_date = ref.get("trade_date", "")
    ref_ticker = ref.get("ticker", ticker)
    ref_note = ref.get("user_note", "") or ""
    note_hint = ref_note[:50] + "…" if len(ref_note) > 50 else ref_note

    assessments = []
    for m in past_trades:
        action = m.get("action", "")
        note = m.get("user_note", "") or ""
        if action == "SELL" and dominant == "disposition_sell_winner":
            quality, pattern, reasoning = "bad", dominant, "수익 구간에서의 빠른 매도 — 처분효과 패턴"
        elif action == "BUY" and dominant == "contrarian_buy":
            quality, pattern, reasoning = "good", dominant, "조정 시 추가 매수 — 역발상 접근"
        else:
            quality, pattern, reasoning = "good", "neutral", "상황에 맞는 합리적 판단"
        assessments.append({
            "date": m.get("trade_date"), "ticker": m.get("ticker"),
            "action": action, "price": m.get("price"), "user_note": note,
            "process_quality": quality, "behavioral_pattern": pattern, "reasoning": reasoning,
        })

    narrative = (
        f"{ref_date} {ref_ticker} 거래"
        + (f"에서 '{note_hint}'라고 메모하셨던 것처럼, " if note_hint else "처럼, ")
        + f"지금 {ticker} 상황에서도 비슷한 심리가 작동할 수 있습니다. "
        f"현재 에이전트 신호는 {agent_signal}이지만, 패턴상 {predicted}를 선택하실 가능성이 높아 보입니다."
    )

    integrated = (
        f"패턴상 지금 {predicted}를 선택하실 가능성이 높습니다. "
        f"그런데 이번 에이전트 분석에서는 {agent_signal} 신호가 나왔으며, "
        + (f"이는 현재 시장 지표가 {agent_signal} 쪽이 더 합리적임을 시사합니다. " if diverge else f"당신의 패턴과 같은 방향입니다. ")
        + f"과거 {ref_ticker} 거래 경험을 떠올리며, 이번에는 감정보다 분석 결과를 더 신뢰해보시는 것도 좋겠습니다."
    )

    reflection = (
        f"{ref_date} {ref_ticker}에서 비슷한 상황일 때 내린 결정과 그 이후 결과를 지금 돌아보면 어떤 생각이 드시나요?"
    )

    return {
        "has_history": True,
        "fallback": True,
        "dominant_pattern": dominant,
        "investor_style_summary": style_summary,
        "style_description": style_desc,
        "predicted_action": predicted,
        "simulation_narrative": narrative,
        "integrated_advice": integrated,
        "reflection_prompt": reflection,
        "past_trade_assessments": assessments,
        "agent_vs_persona_divergence": diverge,
        "retrieved_memories": past_trades,
    }


def _mock_response(ticker: str, past_trades: list, agent_signal: str) -> dict:
    """MOCK_MODE에서도 RAG 결과 기반으로 의미있는 응답 생성."""
    actions = [m.get("action") for m in past_trades]
    sell_count = actions.count("SELL")
    dominant = "panic_sell" if sell_count >= len(actions) / 2 else "neutral"
    tickers_seen = [m.get("ticker") for m in past_trades if m.get("ticker")]
    ref_ticker = tickers_seen[0] if tickers_seen else ticker
    ref_note = next((m.get("user_note") for m in past_trades if m.get("user_note")), "")
    ref_date = past_trades[0].get("trade_date", "") if past_trades else ""
    predicted = "SELL" if dominant == "panic_sell" else "HOLD"
    diverge = predicted != agent_signal.upper()

    assessments = []
    for m in past_trades:
        assessments.append({
            "date": m.get("trade_date"),
            "ticker": m.get("ticker"),
            "action": m.get("action"),
            "price": m.get("price"),
            "user_note": m.get("user_note") or "",
            "process_quality": "bad" if m.get("action") == "SELL" and dominant == "panic_sell" else "good",
            "behavioral_pattern": dominant,
            "reasoning": "급락 시 감정적 매도 패턴" if dominant == "panic_sell" else "중립적 보유 판단",
        })

    note_hint = ref_note[:40] + "…" if len(ref_note) > 40 else ref_note

    return {
        "has_history": True,
        "mock": True,
        "dominant_pattern": dominant,
        "investor_style_summary": "급락 시 패닉 매도형" if dominant == "panic_sell" else "신중한 관망형",
        "style_description": (
            f"시장이 갑자기 하락할 때 손실 확대를 막으려는 심리가 강하게 작동합니다. "
            f"'{note_hint}'처럼 불안감이 판단을 앞서는 경향이 있습니다. "
            f"이런 패턴은 단기적으로 손실을 줄이지만 장기 수익을 놓치는 경우가 많습니다."
        ) if dominant == "panic_sell" else (
            "시장 변동성에 흔들리지 않고 상황을 지켜보는 편입니다. "
            "감정보다 분석을 우선시하는 경향이 보입니다."
        ),
        "predicted_action": predicted,
        "simulation_narrative": (
            f"{ref_date} {ref_ticker} 거래처럼, 지금도 비슷한 충동이 올 수 있습니다. "
            f"당시 '{note_hint}' 라고 메모하셨는데, "
            f"지금 {ticker}의 상황도 그때와 구조적으로 유사합니다. "
            f"아마 지금도 {predicted}를 선택하고 싶은 충동이 강할 것입니다."
        ),
        "integrated_advice": (
            f"패턴상 지금 {predicted}를 선택하실 가능성이 높습니다. "
            f"그런데 이번 에이전트 분석에서는 {'에이전트와 다른 방향의 시그널이 확인됩니다.' if diverge else '에이전트도 같은 방향을 가리키고 있습니다.'} "
            + (f"에이전트 신호 {agent_signal}가 더 적합해 보이는 이유는, 감정적 충동보다 데이터 기반 판단이 과거 유사 상황에서 더 나은 결과를 보였기 때문입니다. " if diverge else f"{agent_signal} 신호는 당신의 판단과 일치하지만, 감정이 아닌 분석에 근거한 결정인지 한 번 더 확인해보시길 권합니다. ")
            + f"{ref_date} {ref_ticker} 거래 때와 현재 상황을 비교해보면 이번 결정에 도움이 될 것입니다."
        ),
        "reflection_prompt": (
            f"{ref_date} {ref_ticker}에서 비슷한 느낌이 들었을 때 내린 결정, 지금 다시 봐도 같은 선택을 하시겠어요?"
        ),
        "past_trade_assessments": assessments,
        "agent_vs_persona_divergence": diverge,
        "retrieved_memories": past_trades,
    }
