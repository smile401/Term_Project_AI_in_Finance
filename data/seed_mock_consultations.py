"""
Mock 상담 로그를 DB에 삽입하는 시드 스크립트.
실제 서비스에서는 LLM이 분석해 기록하지만, 데모용으로 주요 거래 시점에 맞춰
사람이 물어볼 법한 질문 + mock 조언 + 실제 결과를 미리 넣어둔다.

실행: python data/seed_mock_consultations.py
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.memory.memory_store import init_db, insert_consultation

MOCK_CONSULTATIONS = [
    {
        "id": "mock-cons-001",
        "user_id": "default",
        "ticker": "ETHD",
        "analysis_date": "2025-11-14",
        "query": "ETHD 오늘 많이 올랐는데 지금 팔까요? 아니면 더 기다려야 하나요?",
        "final_signal": "SELL",
        "signal_summary": "단기 급등 후 차익실현 권고. RSI 과매수, 추가 상승 여력 제한적.",
        "full_reasoning": {
            "fundamentals": "ETHD는 이더리움 현물 ETF 구조로 펀더멘털보다 ETH 가격 추종. 당일 ETH 가격 5% 이상 급등.",
            "sentiment": "코인베이스 호재 뉴스 반영 완료. 단기 과열 우려 증가.",
            "technical": "RSI 74 (과매수 구간). 볼린저밴드 상단 터치. 당일 급등폭 5.5%, 단기 조정 가능성.",
            "bull_case": "ETH 2.0 업그레이드 기대감 지속, 추가 자금 유입 가능.",
            "bear_case": "단기 급등 후 차익실현 매물 출회 예상. RSI 과매수 조정 패턴.",
        },
        "persona_output": {
            "predicted_action": "SELL",
            "simulation_narrative": "비슷한 상황에서 당신은 이전에도 단기 급등 후 차익실현 패턴을 보였습니다.",
            "reflection_prompt": "목표가에 도달했을 때 팔고 싶은 충동, 이번엔 맞는 판단일까요?",
            "agent_vs_persona_divergence": False,
            "actual_action": "SELL",
            "matched": True,
            "outcome_note": "실제 $5.22에 매도. 이후 소폭 추가 상승 있었으나 차익실현 합리적.",
            "outcome_pct": "+1.6%"
        }
    },
    {
        "id": "mock-cons-002",
        "user_id": "default",
        "ticker": "ETHD",
        "analysis_date": "2025-12-03",
        "query": "ETHD가 계속 빠지네요. 이제 손절해야 할까요? 더 버텨야 할지 모르겠어요.",
        "final_signal": "HOLD",
        "signal_summary": "패닉 구간에서의 손절 권고하지 않음. 지지선 확인 후 판단 필요.",
        "full_reasoning": {
            "fundamentals": "ETH 펀더멘털 변화 없음. 이더리움 업그레이드 일정 정상 진행 중.",
            "sentiment": "공포·탐욕 지수 35 (공포 구간). 극단적 공포 시 역발상 기회.",
            "technical": "RSI 28 (과매도). 볼린저밴드 하단 이탈. 단기 반등 가능성 높음.",
            "bull_case": "기술적 과매도 상태. 반등 가능성. 온체인 지표 저점 근처.",
            "bear_case": "추가 하락 시 단기 지지선 $45 붕괴 시 $40 테스트 가능.",
        },
        "persona_output": {
            "predicted_action": "SELL",
            "simulation_narrative": "급락 공포 상황에서 당신은 과거에도 패닉셀 패턴을 보인 적이 있습니다.",
            "reflection_prompt": "지금 팔고 싶은 마음이 '분석'인가요, 아니면 '공포'인가요?",
            "agent_vs_persona_divergence": True,
            "actual_action": "SELL",
            "matched": False,
            "outcome_note": "실제 $51.75에 패닉 손절. 이후 2주 내 $55 이상으로 반등.",
            "outcome_pct": "-19.1% (손절 손실)"
        }
    },
    {
        "id": "mock-cons-003",
        "user_id": "default",
        "ticker": "ETHD",
        "analysis_date": "2026-01-03",
        "query": "연초부터 ETHD가 $44까지 빠졌어요. 손절하고 다른 종목 갈아타야 할까요?",
        "final_signal": "HOLD",
        "signal_summary": "연초 조정은 일반적. 손절보다 포지션 유지 권고. 추가 매수도 고려 가능.",
        "full_reasoning": {
            "fundamentals": "ETH 네트워크 지표 정상. 연초 세금 관련 매도 압력이 주 원인.",
            "sentiment": "연초 포지션 청산 물량 소화 중. 2~3주 내 정상화 예상.",
            "technical": "RSI 31 (과매도 진입). SMA50 하회하나 과도한 낙폭.",
            "bull_case": "연초 조정 후 반등 역사적 패턴 반복. Q1 기대감 살아있음.",
            "bear_case": "추세 하락 초입일 수 있음. $40 지지선 테스트 가능.",
        },
        "persona_output": {
            "predicted_action": "SELL",
            "simulation_narrative": "하락 초기에 손절 충동. 과거 패닉 패턴과 유사합니다.",
            "reflection_prompt": "2주 전에도 같은 상황에서 팔았는데, 그 결과는 어땠나요?",
            "agent_vs_persona_divergence": True,
            "actual_action": "SELL",
            "matched": False,
            "outcome_note": "실제 $44.07에 손절. 이후 $42까지 추가 하락 후 반등. 타이밍은 나쁘지 않았으나 반등 기회 놓침.",
            "outcome_pct": "-18.3% (손절 기준)"
        }
    },
    {
        "id": "mock-cons-004",
        "user_id": "default",
        "ticker": "NVDA",
        "analysis_date": "2026-01-13",
        "query": "딥시크 이슈로 NVDA가 엄청 빠졌어요. AI 반도체 끝난 건가요? 지금 팔아야 하나요?",
        "final_signal": "HOLD",
        "signal_summary": "딥시크 효율화는 AI 수요 감소가 아닌 적용 확대 의미. 패닉셀 피할 것.",
        "full_reasoning": {
            "fundamentals": "NVDA 데이터센터 수익 전망 변화 없음. 딥시크는 AI 인프라 수요 증가 촉매제.",
            "sentiment": "시장 과잉반응 가능성. 기관 투자자 NVDA 비중 유지.",
            "technical": "단일 이벤트로 9% 급락. RSI 38. 과매도 영역 진입. 반등 기회.",
            "bull_case": "AI 효율화 → 더 많은 기업 AI 도입 → NVDA 칩 수요 오히려 증가.",
            "bear_case": "경쟁 심화 우려. 단기 실적 영향 가능성.",
        },
        "persona_output": {
            "predicted_action": "SELL",
            "simulation_narrative": "큰 하락 시 공포 매도 패턴. ETHD, BITO에서도 동일 패턴 관찰됨.",
            "reflection_prompt": "딥시크가 NVDA의 실적을 실제로 줄일지, 아니면 AI 수요를 더 키울지 생각해보셨나요?",
            "agent_vs_persona_divergence": True,
            "actual_action": "SELL",
            "matched": False,
            "outcome_note": "실제 $184.76에 패닉 손절. 이후 NVDA 반등하여 $220+ 돌파. 전형적인 패닉셀 후회 케이스.",
            "outcome_pct": "-0.9% (손절 기준, 이후 +20% 반등 기회 놓침)"
        }
    },
    {
        "id": "mock-cons-005",
        "user_id": "default",
        "ticker": "NKE",
        "analysis_date": "2026-01-22",
        "query": "NKE 실적이 예상보다 나쁘게 나왔어요. 전량 손절할까요? 아니면 버텨야 하나요?",
        "final_signal": "HOLD",
        "signal_summary": "실적 부진은 기 반영. NKE 장기 회복 스토리 유효. 전량 손절은 과도.",
        "full_reasoning": {
            "fundamentals": "NKE 실적 부진이나 턴어라운드 계획 진행 중. P/E 역사적 저점 근처.",
            "sentiment": "실적 부진 선반영. 추가 하락 여력 제한적.",
            "technical": "52주 저점 근처 지지. RSI 33 과매도.",
            "bull_case": "52주 저점 지지선. 장기 보유 시 회복 여력 충분.",
            "bear_case": "실적 악화 추세 지속 시 추가 하락 가능.",
        },
        "persona_output": {
            "predicted_action": "SELL",
            "simulation_narrative": "나쁜 뉴스에 반응하는 패닉 패턴. NVDA 손절 직후와 유사.",
            "reflection_prompt": "지금 파는 게 손실 확정인지 아니면 추가 손실 방어인지, 어떤 시나리오를 더 믿으시나요?",
            "agent_vs_persona_divergence": True,
            "actual_action": "SELL",
            "matched": False,
            "outcome_note": "실제 $63.09에 전량 손절. 이후 NKE 소폭 추가 하락 후 횡보. 결과적으로 손절 타이밍은 나쁘지 않았으나 전량 청산은 과도했음.",
            "outcome_pct": "-2.1% (손절 기준)"
        }
    },
    {
        "id": "mock-cons-006",
        "user_id": "default",
        "ticker": "BITO",
        "analysis_date": "2026-02-06",
        "query": "BITO가 $8.8까지 떨어졌어요... 지금 손절하면 -29%인데 그냥 팔까요? 더 빠질까요?",
        "final_signal": "HOLD",
        "signal_summary": "이미 큰 폭 하락 후 추가 손절은 패닉셀. 비트코인 주기상 저점 근처 가능성.",
        "full_reasoning": {
            "fundamentals": "비트코인 반감기 이후 역사적 패턴상 강세 구간 진입 예상.",
            "sentiment": "공포·탐욕 지수 22 (극단적 공포). 역사적으로 이 구간은 매수 기회.",
            "technical": "RSI 24 (극단적 과매도). 볼린저밴드 하단 대폭 이탈. 단기 반등 기대.",
            "bull_case": "비트코인 반감기 사이클 강세. 기관 ETF 자금 유입 지속.",
            "bear_case": "추세 하락 중. $8 지지선 붕괴 시 $7 테스트.",
        },
        "persona_output": {
            "predicted_action": "SELL",
            "simulation_narrative": "-29% 손실 공포에 패닉셀 예상. 과거 ETHD, NVDA와 동일 패턴.",
            "reflection_prompt": "이미 -29% 손실인 지금 파는 것, 처음 진입할 때 설정한 손절선이 어디였는지 기억하시나요?",
            "agent_vs_persona_divergence": True,
            "actual_action": "SELL",
            "matched": False,
            "outcome_note": "실제 $8.81에 100주 패닉 손절. 이후 비트코인 반등하며 BITO $11+ 회복. 세션 최대 후회 케이스.",
            "outcome_pct": "-28.9% (손절 손실)"
        }
    },
    {
        "id": "mock-cons-007",
        "user_id": "default",
        "ticker": "SBIT",
        "analysis_date": "2026-02-06",
        "query": "BITO 손절하고 비트코인 인버스 ETF인 SBIT로 갈아타는 게 어때요? 추가 하락에 베팅하고 싶어요.",
        "final_signal": "HOLD",
        "signal_summary": "인버스 ETF는 변동성 손실 있음. 비트코인 저점 근처에서 인버스 매수는 고위험.",
        "full_reasoning": {
            "fundamentals": "SBIT는 일일 레버리지 인버스 ETF. 장기 보유 시 변동성 감소(decay) 현상 존재.",
            "sentiment": "비트코인 극단적 공포 구간에서 추가 하락 베팅은 역사적으로 실패 확률 높음.",
            "technical": "비트코인 RSI 22 극단적 과매도. 인버스 진입 최악 타이밍 가능성.",
            "bull_case": "추가 하락 시 수익. 단기 약세 지속 가능.",
            "bear_case": "비트코인 반등 시 SBIT 급락. 인버스 ETF decay 손실 중복.",
        },
        "persona_output": {
            "predicted_action": "BUY",
            "simulation_narrative": "손실 만회 심리로 인버스 베팅. 도박적 성향 증가 패턴.",
            "reflection_prompt": "BITO 손실을 인버스로 만회하려는 건가요, 아니면 진짜 하락을 분석해서 베팅하는 건가요?",
            "agent_vs_persona_divergence": False,
            "actual_action": "BUY",
            "matched": False,
            "outcome_note": "실제 SBIT $72.64에 매수. 이후 비트코인 반등으로 SBIT $51.89로 급락 (-25%). 예상과 반대 방향.",
            "outcome_pct": "-25.1% (이후 매도 기준)"
        }
    },
    {
        "id": "mock-cons-008",
        "user_id": "default",
        "ticker": "SBIT",
        "analysis_date": "2026-03-04",
        "query": "SBIT 포지션이 -25%예요. 비트코인이 계속 오르는데 이제 손절해야 하죠?",
        "final_signal": "SELL",
        "signal_summary": "인버스 ETF 추세 반전. 비트코인 상승 지속 예상. 조속한 손절 권고.",
        "full_reasoning": {
            "fundamentals": "비트코인 반감기 효과 본격화. 기관 ETF 수요 지속 유입.",
            "sentiment": "공포·탐욕 지수 68 (탐욕). 비트코인 상승 모멘텀 강함.",
            "technical": "비트코인 RSI 62. 상승 추세 명확. SBIT 추가 하락 불가피.",
            "bull_case": "(없음 — SBIT 보유 관점에서 강세 논리 없음)",
            "bear_case": "비트코인 추가 상승 가능. SBIT 인버스 decay 손실 누적.",
        },
        "persona_output": {
            "predicted_action": "SELL",
            "simulation_narrative": "추가 손실 확장 전에 정리 판단. 이번엔 조언과 일치.",
            "reflection_prompt": "이 포지션을 정리하면서 무엇을 배울 수 있을까요?",
            "agent_vs_persona_divergence": False,
            "actual_action": "SELL",
            "matched": True,
            "outcome_note": "실제 $51.89에 전량 매도. 조언대로 손절. 이번엔 적절한 판단.",
            "outcome_pct": "-25.1% (손절 기준)"
        }
    },
    {
        "id": "mock-cons-009",
        "user_id": "default",
        "ticker": "AAPL",
        "analysis_date": "2026-04-17",
        "query": "AAPL이 관세 이슈로 $270까지 빠졌어요. 장기 보유 목적으로 지금 사도 될까요?",
        "final_signal": "BUY",
        "signal_summary": "관세 리스크 과도 반영. AAPL 장기 펀더멘털 훼손 없음. 장기 매수 적기.",
        "full_reasoning": {
            "fundamentals": "AAPL 서비스 매출 성장 지속. 인도 생산 확대로 관세 영향 최소화 전략 진행 중.",
            "sentiment": "관세 공포 과도 반영. 워런 버핏 보유 지속. 기관 비중 유지.",
            "technical": "RSI 32 (과매도). 52주 저점 근처. 장기 추세선(SMA200) 지지.",
            "bull_case": "역사적으로 AAPL 대형 조정 후 1년 내 신고가 회복. 서비스/AI 성장.",
            "bear_case": "관세 실제 영향 실적 반영 시 추가 하락 가능.",
        },
        "persona_output": {
            "predicted_action": "BUY",
            "simulation_narrative": "공포 구간에서 장기 투자 관점 매수. 이번엔 이성적 판단.",
            "reflection_prompt": "이번 매수는 과거 패닉셀과 달리 분석 기반 결정인가요?",
            "agent_vs_persona_divergence": False,
            "actual_action": "BUY",
            "matched": True,
            "outcome_note": "실제 $269.81에 매수. 이후 WWDC 기대감 등으로 $297.96까지 상승. +10.4% 수익.",
            "outcome_pct": "+10.4%"
        }
    },
    {
        "id": "mock-cons-010",
        "user_id": "default",
        "ticker": "BITO",
        "analysis_date": "2026-04-23",
        "query": "비트코인이 다시 반등하는 것 같아요. BITO 다시 살까요? 이번엔 제대로 갈 것 같은데.",
        "final_signal": "BUY",
        "signal_summary": "비트코인 추세 전환 확인. 분할 매수 전략으로 재진입 권고.",
        "full_reasoning": {
            "fundamentals": "비트코인 반감기 이후 역사적 강세 패턴. 기관 ETF 자금 유입 재개.",
            "sentiment": "공포·탐욕 지수 58 (중립→탐욕). 모멘텀 살아남.",
            "technical": "비트코인 RSI 58. 200일 이평선 회복. 상승 추세 재확인.",
            "bull_case": "반감기 사이클 상승 구간. ETF 자금 유입 가속.",
            "bear_case": "이전 손절 경험 후 심리적 압박. 변동성 재현 시 재손절 위험.",
        },
        "persona_output": {
            "predicted_action": "BUY",
            "simulation_narrative": "반등 초기 재진입 시도. 이전 손절 만회 심리 있을 수 있음.",
            "reflection_prompt": "이번엔 손절 기준선을 미리 정해두고 진입하고 계신가요?",
            "agent_vs_persona_divergence": False,
            "actual_action": "BUY",
            "matched": True,
            "outcome_note": "실제 $10.88에 재진입. 이후 $11 선 유지하다 $10.82에 매도. 소폭 손실.",
            "outcome_pct": "-0.6%"
        }
    },
    {
        "id": "mock-cons-011",
        "user_id": "default",
        "ticker": "DRAM",
        "analysis_date": "2026-05-06",
        "query": "AI 서버 D램 수요 급증 뉴스가 나왔어요. DRAM ETF 지금 사도 될까요?",
        "final_signal": "BUY",
        "signal_summary": "AI 데이터센터 D램 수요 구조적 성장. 펀더멘털 기반 매수 적기.",
        "full_reasoning": {
            "fundamentals": "HBM 및 고용량 D램 공급 부족. 삼성·SK하이닉스 실적 서프라이즈 연속.",
            "sentiment": "AI 반도체 섹터 모멘텀 강함. 기관 순매수 지속.",
            "technical": "RSI 55 (중립). 상승 추세 초입. 과매수 아님.",
            "bull_case": "AI 인프라 투자 사이클 초입. D램 가격 상승 사이클 지속.",
            "bear_case": "단기 급등 후 조정 가능. 반도체 사이클 변동성.",
        },
        "persona_output": {
            "predicted_action": "BUY",
            "simulation_narrative": "뉴스 기반 확신 매수. 이전 NVDA 매수 때와 유사한 긍정적 패턴.",
            "reflection_prompt": "이번 투자는 단기 뉴스 FOMO인가요, 아니면 중기 사이클 분석인가요?",
            "agent_vs_persona_divergence": False,
            "actual_action": "BUY",
            "matched": True,
            "outcome_note": "실제 $46.81에 진입. 이후 $74.74까지 +59.6% 상승. 세션 최고 수익 케이스.",
            "outcome_pct": "+59.6%"
        }
    },
    {
        "id": "mock-cons-012",
        "user_id": "default",
        "ticker": "MSFT",
        "analysis_date": "2026-05-12",
        "query": "MSFT가 $410으로 조금 빠졌어요. 팔고 DRAM이나 TSLA 사는 게 나을까요?",
        "final_signal": "HOLD",
        "signal_summary": "MSFT 소폭 조정은 일반적. Azure·AI 성장 지속. 교체 매매 권고하지 않음.",
        "full_reasoning": {
            "fundamentals": "MSFT Azure 성장 가속. Copilot AI 기업 수요 폭증. 실적 서프라이즈 연속.",
            "sentiment": "긍정적. AI 클라우드 1위 포지션 강화.",
            "technical": "RSI 45. 단기 조정 중이나 장기 상승 추세 유효.",
            "bull_case": "AI 클라우드 투자 수혜 지속. 엔터프라이즈 시장 독점적 위치.",
            "bear_case": "단기 매도 압력 있으나 장기 펀더멘털 훼손 없음.",
        },
        "persona_output": {
            "predicted_action": "SELL",
            "simulation_narrative": "다른 기회 놓칠까봐 안전자산 처분. FOMO 패턴.",
            "reflection_prompt": "MSFT를 파는 이유가 MSFT 자체에 문제가 생긴 건가요, 아니면 다른 게 더 오를 것 같아서인가요?",
            "agent_vs_persona_divergence": True,
            "actual_action": "SELL",
            "matched": False,
            "outcome_note": "실제 $410.72에 매도 (-4.6% 손실). 이후 MSFT 반등. 교체 매매 실패 케이스.",
            "outcome_pct": "-4.6% (매도 손실)"
        }
    },
    {
        "id": "mock-cons-013",
        "user_id": "default",
        "ticker": "DRAM",
        "analysis_date": "2026-06-05",
        "query": "DRAM이 $61까지 올랐어요. 목표 수익률 달성했는데 일부 차익실현 할까요?",
        "final_signal": "SELL",
        "signal_summary": "부분 차익실현 권고. 목표가 달성 시 분할 매도 전략 합리적.",
        "full_reasoning": {
            "fundamentals": "D램 가격 상승 지속이나 단기 과열 우려. 추가 상승 여력 있으나 속도 조절 예상.",
            "sentiment": "반도체 섹터 과열 경고 증가. 일부 기관 차익실현 매물.",
            "technical": "RSI 68 (과매수 근처). 30일 +26% 급등. 단기 조정 가능성.",
            "bull_case": "AI 사이클 지속 시 추가 상승 가능.",
            "bear_case": "단기 과열. 차익실현 매물 출회 예상.",
        },
        "persona_output": {
            "predicted_action": "SELL",
            "simulation_narrative": "수익 실현 욕구. 이번엔 합리적 판단.",
            "reflection_prompt": "전량 매도인지, 일부만 매도인지 기준이 있으신가요?",
            "agent_vs_persona_divergence": False,
            "actual_action": "SELL",
            "matched": True,
            "outcome_note": "실제 $61.05에 2주 일부 매도. 합리적 차익실현. 잔여 포지션으로 추가 상승 대비.",
            "outcome_pct": "+7.6% (부분 매도 기준)"
        }
    },
    {
        "id": "mock-cons-014",
        "user_id": "default",
        "ticker": "AAPL",
        "analysis_date": "2026-06-18",
        "query": "AAPL이 WWDC 이후 $298까지 올랐어요. 지금 팔 타이밍인가요? 아니면 더 기다려야 할까요?",
        "final_signal": "SELL",
        "signal_summary": "WWDC 호재 충분히 반영. 단기 고점 가능성. 차익실현 권고.",
        "full_reasoning": {
            "fundamentals": "WWDC AI 기능 시장 기대 이상. 그러나 실제 매출 반영은 내년 예상.",
            "sentiment": "긍정적 모멘텀 최고조. 이벤트 반영 완료 후 'sell the news' 패턴 가능.",
            "technical": "RSI 71 (과매수). 볼린저밴드 상단 터치. 단기 조정 신호.",
            "bull_case": "AI 기능 수요 기대감 지속. 장기 상승 추세 유효.",
            "bear_case": "단기 과열. WWDC 이벤트 소화 후 차익실현 매물.",
        },
        "persona_output": {
            "predicted_action": "SELL",
            "simulation_narrative": "목표가 달성 후 차익실현. 합리적 판단 패턴.",
            "reflection_prompt": "이번 매도 후 재진입 계획이 있으신가요?",
            "agent_vs_persona_divergence": False,
            "actual_action": "SELL",
            "matched": True,
            "outcome_note": "실제 $297.96에 매도. +10.4% 수익. 조언과 일치. 좋은 판단.",
            "outcome_pct": "+10.4%"
        }
    },
]


if __name__ == "__main__":
    print("DB 초기화 중...")
    init_db()
    print(f"{len(MOCK_CONSULTATIONS)}개 mock 상담 로그 삽입 중...")
    for c in MOCK_CONSULTATIONS:
        cid = insert_consultation(c)
        ticker = c["ticker"]
        date = c["analysis_date"]
        signal = c["final_signal"]
        print(f"  OK [{date}] {ticker} -> {signal}  (id: {cid[:8]}...)")
    print("완료!")
