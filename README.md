# 🪞 MirrorInvest

> **판단의 질을 비추는 개인화 투자 행동 코칭 시스템**
>
> 멀티에이전트 분석 파이프라인 + 자기 모사 시뮬레이션으로 투자자가 자신의 반복 패턴을 스스로 인식하도록 돕습니다.
> 결과가 좋았는지가 아니라, **결정 당시의 맥락에서 그 판단이 합리적이었는지**를 기준으로 평가합니다.

---

## 필요한 API 키

| 서비스 | 용도 | 비용 | 발급 주소 |
|--------|------|------|-----------|
| **Finnhub** | 미국 주식 가격·재무·뉴스 데이터 | 무료 (60 req/min) | [finnhub.io](https://finnhub.io) → Sign Up → Dashboard → API Key |
| **Claude Code CLI** | LLM 분석 (기본값) | 구독 정액제 포함 | 이미 설치된 `claude` CLI 사용 — 별도 키 불필요 |
| **Anthropic API** | LLM 분석 (선택) | 토큰당 과금 | `USE_CLAUDE_CLI=false` 로 전환 시 필요 |

### LLM 호출 방식 (우선순위 순)

| 우선순위 | 설정 | 방식 | 비고 |
|----------|------|------|------|
| 1 | `USE_OPENROUTER=true` | OpenRouter API | **기본값** — 키만 있으면 됨 |
| 2 | `USE_CLAUDE_CLI=true` | 로컬 Claude Code CLI subprocess | 정액 구독 인증 사용 |
| 3 | 둘 다 false | Anthropic SDK 직접 호출 | `ANTHROPIC_API_KEY` 필요 |

**OpenRouter 모델 선택**: [openrouter.ai/models](https://openrouter.ai/models) 에서 원하는 모델 ID를 복사해 `.env`의 `OPENROUTER_MODEL=` 뒤에 붙여넣으세요.

```env
# 예시
OPENROUTER_MODEL=google/gemini-flash-1.5
OPENROUTER_MODEL=meta-llama/llama-3-8b-instruct
OPENROUTER_MODEL=mistralai/mistral-7b-instruct
```

---

## 시스템 요구사항

- Python **3.10** 이상
- pip 패키지 매니저
- 인터넷 연결 (Finnhub/Anthropic API 호출 시)

---

## 설치

### 1. 저장소 클론 / 폴더 이동

```bash
cd mirrorinvest
```

### 2. 가상환경 생성 (권장)

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. 패키지 설치

```bash
pip install -r requirements.txt
```

주요 패키지:

| 패키지 | 버전 | 역할 |
|--------|------|------|
| `flask` | ≥3.0 | 웹 서버 |
| `anthropic` | ≥0.40 | Claude API (tool_use 포함) |
| `langgraph` | ≥0.2 | 에이전트 파이프라인 오케스트레이션 |
| `finnhub-python` | ≥2.4 | 주식 데이터 API |
| `sentence-transformers` | ≥3.0 | 거래내역 임베딩 (RAG) |
| `pandas` / `numpy` | - | 기술 지표 계산 |
| `python-dotenv` | ≥1.0 | 환경변수 로드 |

> `sentence-transformers` 최초 실행 시 모델 파일(~90MB)을 자동 다운로드합니다.

### 4. 환경변수 설정

```bash
cp .env.example .env
```

`.env` 파일을 열고 아래 값을 채웁니다:

```env
FINNHUB_API_KEY=your_finnhub_api_key_here
ANTHROPIC_API_KEY=sk-ant-your_anthropic_api_key_here

# 분석 시 사용할 Claude 모델
DEMO_MODEL=claude-sonnet-4-6

# 백테스트 시 사용할 모델 (비용 절감용 경량 모델)
BACKTEST_MODEL=claude-haiku-4-5-20251001

# true로 설정하면 실제 API 없이 가짜 응답으로 테스트
MOCK_MODE=false
```

---

## 실행

### 개발 서버 시작

```bash
# 실제 API 사용
python backend/app.py

# API 키 없이 테스트 (MOCK_MODE)
MOCK_MODE=true python backend/app.py
```

서버가 시작되면 브라우저에서 접속:

```
http://localhost:5000
```

### Windows PowerShell에서 MOCK_MODE 지정

```powershell
$env:MOCK_MODE="true"; python backend/app.py
```

---

## 화면 구성 (단일 페이지 대시보드)

| 섹션 | 내용 |
|------|------|
| **① 종목 분석** | 티커 + 날짜 입력 → 분석 실행 버튼 |
| **② 에이전트 파이프라인** | 펀더멘털 → 감성 → 기술 → 강세/약세 → 트레이더 → 리스크 진행 표시 |
| **③ 최종 결과** | BUY/HOLD/SELL 신호 + 신뢰도 + 에이전트별 보고서 (아코디언) |
| **④ 자기 모사 시뮬레이션** | 유사 과거 거래 참조 → "당신이라면 SELL할 것 같습니다" + 반성 질문 |
| **⑤ 내 거래내역** | 거래 입력 폼, 30일 수익률 바 차트, 감정 태그 도넛 차트, 거래 목록 |
| **⑥ 3-Arm 백테스트** | Baseline / 일반 메모리 / 개인화 누적 수익률 비교 + Sharpe·MDD 테이블 |

---

## 내 거래내역 업로드

직접 UI에서 한 건씩 입력하거나, JSON 파일로 일괄 업로드할 수 있습니다.

### JSON 형식

```json
{
  "trades": [
    {
      "ticker": "AAPL",
      "action": "BUY",
      "trade_date": "2024-01-15",
      "price": 185.50,
      "entry_price": null,
      "days_held": null,
      "emotion_tag": "confident",
      "user_note": "실적 발표 전 매수. AI 사이클 초입이라 판단."
    },
    {
      "ticker": "TSLA",
      "action": "SELL",
      "trade_date": "2024-02-20",
      "price": 195.00,
      "entry_price": 245.00,
      "days_held": 60,
      "emotion_tag": "panic",
      "user_note": "연속 하락에 겁나서 손절. 이후 반등 후회."
    }
  ]
}
```

| 필드 | 필수 | 설명 |
|------|------|------|
| `ticker` | ✓ | 미국 주식 티커 (대문자) |
| `action` | ✓ | `BUY` / `SELL` / `HOLD` |
| `trade_date` | ✓ | `YYYY-MM-DD` 형식 |
| `price` | ✓ | 거래 체결가 (USD) |
| `entry_price` | - | SELL 시 원 매수가 (처분효과 분석용) |
| `days_held` | - | SELL 시 보유 일수 |
| `emotion_tag` | - | `panic` / `fomo` / `confident` / `neutral` / `regret` |
| `user_note` | - | 당시 메모 (시뮬레이션 품질에 직접 영향) |

업로드 후 시스템이 자동으로:
- 거래일 당시 Finnhub 시장 데이터를 가져와 **market_snapshot** 저장
- 가능하면 **30일 선행 수익률** 계산
- **RAG 임베딩** 생성 (자기 모사 시뮬레이션에 활용)

---

## MOCK_MODE 테스트

API 키 없이 전체 파이프라인을 단계별로 확인하는 방법입니다.

### 1단계 — 가상환경 + 패키지 설치

```powershell
cd mirrorinvest
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 2단계 — MOCK_MODE로 Flask 서버 실행

```powershell
# Windows PowerShell
$env:MOCK_MODE="true"; python backend/app.py

# macOS / Linux
MOCK_MODE=true python backend/app.py
```

서버 시작 후 브라우저에서 접속: `http://localhost:5000`

### 3단계 — 거래내역 JSON 업로드 테스트

브라우저 UI에서 직접 업로드하거나, PowerShell로 API 직접 호출:

```powershell
curl -X POST http://localhost:5000/api/trades/bulk `
  -H "Content-Type: application/json" `
  -d (Get-Content data/sample_trades.json -Raw)
```

### 4단계 — 분석 API 테스트

```powershell
curl -X POST http://localhost:5000/api/analyze `
  -H "Content-Type: application/json" `
  -d '{"ticker":"AAPL","analysis_date":"2026-01-05","user_id":"default"}'
```

MOCK_MODE에서는 실제 LLM/Finnhub 호출 없이 mock 응답이 즉시 반환됩니다.

### 5단계 — 통합 테스트 스크립트 실행

```powershell
$env:MOCK_MODE="true"; python tests/test_scenario.py
```

테스트 항목:
- 캐시 매니저 캐시 히트 확인
- RSI / MACD / 기술 지표 계산
- SQLite 거래 저장 + RAG 검색
- MOCK_MODE 전체 에이전트 파이프라인 실행
- 페르소나 시뮬레이터 실행
- Flask API 엔드포인트 응답 확인

---

## 프로젝트 구조

```
mirrorinvest/
├── backend/
│   ├── app.py                        # Flask 진입점
│   ├── config.py                     # 환경변수 로드
│   ├── tools/
│   │   ├── finnhub_tools.py          # Finnhub API 래퍼 + MOCK_MODE
│   │   ├── technical_tools.py        # RSI / MACD / 볼린저밴드
│   │   └── cache_manager.py          # JSON 파일 캐시 (rate limit 대응)
│   ├── agents/
│   │   ├── base_agent.py             # Claude tool_use 루프
│   │   ├── analysts/                 # 펀더멘털 / 감성 / 기술 분석 에이전트
│   │   ├── researchers/              # 강세 / 약세 논거 합성
│   │   ├── trader/                   # 트레이더 신호 생성
│   │   ├── risk_mgmt/                # 리스크 검토 + 최종 신호
│   │   └── persona/                  # 자기 모사 시뮬레이션
│   ├── graph/
│   │   └── trading_graph.py          # LangGraph StateGraph
│   ├── memory/
│   │   ├── schema.sql                # SQLite DDL
│   │   ├── memory_store.py           # CRUD
│   │   ├── embedder.py               # sentence-transformers
│   │   └── rag_retriever.py          # 코사인 유사도 검색
│   ├── backtest/
│   │   ├── backtest_engine.py        # 3-arm 백테스트
│   │   ├── portfolio_tracker.py      # 섀도우 포트폴리오
│   │   └── metrics.py                # Sharpe / MDD / 수익률
│   └── api/
│       ├── routes_analysis.py        # /api/analyze, /api/simulate
│       ├── routes_memory.py          # /api/trades (CRUD + bulk + stats)
│       └── routes_backtest.py        # /api/backtest
├── frontend/
│   ├── index.html                    # 단일 페이지 대시보드
│   ├── css/style.css
│   └── js/
│       ├── api.js                    # fetch 공통 래퍼
│       ├── demo.js                   # 분석 / 거래추가 / 백테스트 핸들러
│       ├── charts.js                 # Chart.js 렌더링
│       ├── results.js                # 에이전트 결과 + 페르소나 렌더링
│       └── portfolio.js              # 거래 테이블 + 모달
├── data/
│   ├── mirrorinvest.db               # SQLite (자동 생성)
│   ├── cache/                        # Finnhub 캐시 JSON (자동 생성)
│   └── sample_trades.json            # 거래내역 업로드 템플릿
├── tests/
│   └── test_scenario.py              # MOCK_MODE 통합 테스트
├── .env.example
├── requirements.txt
└── README.md
```

---

---

## 3-Arm 백테스트 실험 (experiment/)

> 보고서 지표용 독립 실험 모듈. `mirrorinvest/` 시스템을 **수정하지 않고** import만 사용.

### 실험 목적

| Arm | 전략 | 목적 |
|-----|------|------|
| **A** | AI 에이전트 (5-phase 파이프라인) | AI 코칭의 직접 효과 측정 |
| **B** | 페르소나 (사용자 행동 패턴 모사) | 행동편향의 경제적 비용 측정 |
| **C** | Buy & Hold | 시장 기준선 |

- **AAPL (Warm Start)**: 직접 거래 이력으로 페르소나 RAG 작동
- **COKE (Cold Start)**: 타 종목 이력으로 투자 스타일 추론 → "데이터 축적 가치" 검증

### 추가 패키지 설치

```powershell
# mirrorinvest 가상환경 활성화 후
pip install matplotlib
```

### 실험 실행

```powershell
# Term_Project 폴더에서 실행
cd c:\Users\Administrator\Desktop\AI_Finance\Term_Project

# 기본 실행 (AAPL + COKE, 2026-05-01 ~ 06-10, 월·목 리밸런싱)
python -m experiment.run_experiment

# 옵션 지정
python -m experiment.run_experiment --tickers AAPL COKE --start 2026-05-01 --end 2026-06-10

# 캐시 무시하고 LLM 재실행 (시간 오래 걸림 — 종목당 최대 26회 LLM 호출)
python -m experiment.run_experiment --no-cache

# 기존 결과로 차트만 재생성
python -m experiment.run_experiment --chart-only

# 차트 생략하고 수치만 확인
python -m experiment.run_experiment --no-chart
```

### 출력 파일

```
Term_Project/experiment/
├── results/
│   ├── AAPL_result.json          # AAPL 전체 수치 결과
│   ├── COKE_result.json          # COKE 전체 수치 결과
│   └── cache/                    # LLM 파이프라인 캐시 (재실행 시 재사용)
│       ├── AAPL_2026-05-04_pipeline.json
│       └── ...
└── output/
    ├── experiment_summary.png    # 4-패널 합성 요약 차트
    ├── AAPL_comparison.png       # AAPL 3-arm 누적 수익률
    ├── COKE_comparison.png       # COKE 3-arm 누적 수익률
    ├── signal_alignment.png      # Warm vs Cold Start 신호 일치율
    └── decision_timeline.png     # 결정 타임라인 히트맵
```

### 성과 지표 (터미널 출력 예시)

```
──────────────────────────────────────────────────────────────
  AAPL 성과 요약
  지표                   AI 에이전트     페르소나     Buy&Hold
  ──────────────────────────────────────────────────────────
  누적 수익률             +3.21%      -1.05%       +2.10%
  Sharpe Ratio            1.2450      -0.3200       0.8900
  MDD                      2.10%       5.40%        2.10%
  변동성(연율)             0.1820       0.2340       0.1820
```

### 기존 시스템과의 격리

- `experiment/` 는 `mirrorinvest/`의 Python 모듈만 import
- 공유 DB(`mirrorinvest.db`)는 **읽기 전용** (`get_trades()` 조회만 사용)
- LLM 캐시는 `experiment/results/cache/`에 별도 저장 (mirrorinvest 캐시와 분리)
- `mirrorinvest/` 내 어떤 파일도 수정하지 않음

---

## 자주 발생하는 문제

**`ModuleNotFoundError: No module named 'finnhub'`**
→ `pip install -r requirements.txt` 재실행, 가상환경 활성화 확인

**`sqlite3.OperationalError: no such table`**
→ `data/` 디렉토리가 없으면 자동 생성됩니다. 서버 첫 실행 시 DB가 초기화됩니다.

**Finnhub `403 Forbidden`**
→ `.env` 의 `FINNHUB_API_KEY` 확인. 무료 티어는 US 주식만 지원합니다.

**`sentence_transformers` 모델 다운로드 실패**
→ 인터넷 연결 확인. 오프라인 환경에서는 임베딩이 영벡터로 폴백됩니다 (RAG 검색 정확도 저하).

**Anthropic `AuthenticationError`**
→ `.env` 의 `ANTHROPIC_API_KEY` 확인. `MOCK_MODE=true` 로 API 없이 테스트 가능합니다.
