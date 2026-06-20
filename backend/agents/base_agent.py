"""
모든 에이전트의 기반 클래스.

LLM 호출 우선순위:
  1. USE_OPENROUTER=true  → OpenRouter API (openai 라이브러리, OpenAI 호환)
  2. USE_CLAUDE_CLI=true  → 로컬 Claude Code CLI subprocess
  3. 둘 다 false          → Anthropic SDK 직접 호출

MOCK_MODE=true 이면 모든 LLM 호출을 건너뛰고 mock 응답을 반환한다.
"""
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from backend.config import (
    MOCK_MODE, USE_OPENROUTER, USE_CLAUDE_CLI,
    OPENROUTER_API_KEY, OPENROUTER_MODEL, OPENROUTER_BASE_URL,
)

# Finnhub 도구 정의 (Anthropic SDK tool_use 전용)
FINNHUB_TOOL_SCHEMAS = [
    {
        "name": "get_company_profile",
        "description": "Get company sector, market cap, exchange, industry",
        "input_schema": {"type": "object", "properties": {"ticker": {"type": "string"}}, "required": ["ticker"]}
    },
    {
        "name": "get_basic_financials",
        "description": "Get P/E, P/B, EPS, 52-week high/low, revenue growth, gross margin",
        "input_schema": {"type": "object", "properties": {"ticker": {"type": "string"}}, "required": ["ticker"]}
    },
    {
        "name": "get_earnings",
        "description": "Get last 4 quarters EPS actual vs estimate and surprise",
        "input_schema": {"type": "object", "properties": {"ticker": {"type": "string"}}, "required": ["ticker"]}
    },
    {
        "name": "get_insider_transactions",
        "description": "Get recent insider buy/sell transactions by executives",
        "input_schema": {"type": "object", "properties": {"ticker": {"type": "string"}}, "required": ["ticker"]}
    },
    {
        "name": "get_company_news",
        "description": "Get news headlines for a date range (end_date <= analysis_date)",
        "input_schema": {
            "type": "object",
            "properties": {
                "ticker": {"type": "string"},
                "start_date": {"type": "string"},
                "end_date": {"type": "string"}
            },
            "required": ["ticker", "start_date", "end_date"]
        }
    },
    {
        "name": "get_news_sentiment",
        "description": "Get Finnhub sentiment: bullishPercent, bearishPercent",
        "input_schema": {"type": "object", "properties": {"ticker": {"type": "string"}}, "required": ["ticker"]}
    },
    {
        "name": "get_candles_by_date",
        "description": "Get OHLCV candlestick data ending at end_date",
        "input_schema": {
            "type": "object",
            "properties": {
                "ticker": {"type": "string"},
                "end_date": {"type": "string"},
                "days": {"type": "integer"},
                "resolution": {"type": "string"}
            },
            "required": ["ticker", "end_date"]
        }
    },
]


def _build_tool_registry():
    from backend.tools.finnhub_tools import (
        get_company_profile, get_basic_financials, get_earnings,
        get_insider_transactions, get_company_news, get_news_sentiment,
        get_candles_by_date,
    )
    return {
        "get_company_profile": get_company_profile,
        "get_basic_financials": get_basic_financials,
        "get_earnings": get_earnings,
        "get_insider_transactions": get_insider_transactions,
        "get_company_news": get_company_news,
        "get_news_sentiment": get_news_sentiment,
        "get_candles_by_date": get_candles_by_date,
    }


def _clean_text(text: str) -> str:
    """
    LLM이 한국어 출력 도중 영어 garbage를 섞어낼 때 필터링.
    - 줄 단위로 검사: 영어 단어가 70% 이상이면 해당 줄 제거
    - 연속된 긴 무의미 영어 단어 뭉치 제거 (20자 이상 영어 단어)
    """
    import unicodedata
    lines = text.split('\n')
    clean_lines = []
    for line in lines:
        stripped = line.strip()
        if not stripped:
            clean_lines.append(line)
            continue
        # 20자 이상 영어 단어가 있으면 garbage 줄로 판단
        if re.search(r'[A-Za-z]{20,}', stripped):
            continue
        # 한글 비율 계산
        korean_chars = sum(1 for c in stripped if '가' <= c <= '힣' or 'ㄱ' <= c <= 'ㆎ')
        alpha_chars  = sum(1 for c in stripped if c.isalpha())
        if alpha_chars > 10:
            eng_chars = alpha_chars - korean_chars
            if eng_chars / alpha_chars > 0.75 and korean_chars < 5:
                continue  # 영어가 75% 이상, 한글 5자 미만 → garbage
        clean_lines.append(line)
    result = '\n'.join(clean_lines)
    # 연속 빈 줄 3개 이상 → 1개로
    result = re.sub(r'\n{3,}', '\n\n', result)
    return result.strip()


def _fix_json(text: str) -> str:
    """LLM이 자주 내뱉는 JSON 문법 오류 수정."""
    # trailing comma before } or ]
    text = re.sub(r',\s*([}\]])', r'\1', text)
    # single quotes → double quotes (단, 이미 쌍따옴표 안에 있는 것 제외)
    # 간단히 처리: 값이나 키가 '...'로 감싸진 경우
    text = re.sub(r"(?<![\\])'((?:[^'\\]|\\.)*)'", lambda m: '"' + m.group(1).replace('"', '\\"') + '"', text)
    return text


def _parse_json(text: str) -> dict:
    """LLM 응답에서 JSON 추출. trailing comma 등 흔한 오류 자동 수정."""
    clean = text.strip()
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", clean)
    if fence:
        clean = fence.group(1).strip()

    for attempt in [clean, _fix_json(clean)]:
        try:
            return json.loads(attempt)
        except json.JSONDecodeError:
            m = re.search(r"\{[\s\S]*\}", attempt)
            if m:
                try:
                    return json.loads(m.group())
                except Exception:
                    try:
                        return json.loads(_fix_json(m.group()))
                    except Exception:
                        pass
    return {"raw_text": text, "parse_error": True}


class BaseAgent:
    def __init__(self, model: str = None, max_tokens: int = 2048):
        # 모델: 인자 > OPENROUTER_MODEL > 경고
        self.model = model or OPENROUTER_MODEL or None
        self.max_tokens = max_tokens
        self._or_client = None      # OpenRouter (openai 라이브러리)
        self._anthropic_client = None
        self._tool_registry = None

    # ── 클라이언트 초기화 ────────────────────────────────────────────────
    @property
    def or_client(self):
        """OpenRouter 클라이언트 (openai 라이브러리, base_url만 변경)."""
        if self._or_client is None:
            from openai import OpenAI
            self._or_client = OpenAI(
                api_key=OPENROUTER_API_KEY,
                base_url=OPENROUTER_BASE_URL,
            )
        return self._or_client

    @property
    def anthropic_client(self):
        if self._anthropic_client is None:
            import anthropic
            self._anthropic_client = anthropic.Anthropic()
        return self._anthropic_client

    @property
    def tool_registry(self):
        if self._tool_registry is None:
            self._tool_registry = _build_tool_registry()
        return self._tool_registry

    def _require_model(self):
        if not self.model:
            raise ValueError(
                "모델이 지정되지 않았습니다.\n"
                ".env 의 OPENROUTER_MODEL 에 사용할 모델을 입력하세요.\n"
                "예시: OPENROUTER_MODEL=google/gemini-flash-1.5\n"
                "목록: https://openrouter.ai/models"
            )

    # ── OpenRouter 호출 ─────────────────────────────────────────────────
    def _call_openrouter(self, system_prompt: str, user_prompt: str) -> str:
        self._require_model()
        try:
            response = self.or_client.chat.completions.create(
                model=self.model,
                max_tokens=self.max_tokens,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user",   "content": user_prompt},
                ],
                extra_headers={
                    "HTTP-Referer": "https://mirrorinvest.local",
                    "X-Title": "MirrorInvest",
                },
            )
            content = response.choices[0].message.content
            if content is None:
                # 일부 무료 모델은 content=None + finish_reason='error' 반환
                fr = response.choices[0].finish_reason
                raise RuntimeError(f"OpenRouter returned empty content (finish_reason={fr}). 모델({self.model})이 요청을 거부했거나 오류 발생.")
            return content
        except Exception as e:
            print(f"  [OpenRouter ERROR] model={self.model} | {e}", flush=True)
            raise

    # ── Claude CLI 호출 ─────────────────────────────────────────────────
    def _call_cli(self, prompt: str) -> str:
        cmd = ["claude", "-p", prompt]
        try:
            result = subprocess.run(
                cmd, capture_output=True, text=True,
                timeout=120, encoding="utf-8",
            )
            output = result.stdout.strip()
            if not output and result.stderr:
                raise RuntimeError(result.stderr.strip())
            return output
        except FileNotFoundError:
            raise RuntimeError("Claude Code CLI를 찾을 수 없습니다. PATH를 확인하세요.")

    # ── 공통 인터페이스 ──────────────────────────────────────────────────
    def call(self, system_prompt: str, user_prompt: str) -> str:
        """단순 텍스트 응답."""
        if MOCK_MODE:
            return f"[MOCK] {user_prompt[:120]}..."

        if USE_OPENROUTER:
            raw = self._call_openrouter(system_prompt, user_prompt)
        elif USE_CLAUDE_CLI:
            raw = self._call_cli(f"{system_prompt}\n\n{user_prompt}")
        else:
            resp = self.anthropic_client.messages.create(
                model=self.model or "claude-haiku-4-5-20251001",
                max_tokens=self.max_tokens,
                system=system_prompt,
                messages=[{"role": "user", "content": user_prompt}],
            )
            raw = resp.content[0].text
        return _clean_text(raw)

    def call_structured(self, system_prompt: str, user_prompt: str) -> dict:
        """JSON 구조화 응답."""
        if MOCK_MODE:
            return {
                "mock": True, "signal": "HOLD", "confidence": 0.62,
                "final_signal": "HOLD", "position_size_pct": 50,
                "risk_notes": "Mock mode — 실제 LLM 분석 없이 샘플 응답입니다.",
                "signal_changed": False, "change_reason": None,
                "stop_loss": None, "take_profit": None,
                "target_entry_price": None,
                "advice_summary": "현재 포지션 유지 권고 (MOCK 응답)",
                "hold_days_estimate": 14,
                "predicted_action": "HOLD", "pattern_name": "neutral",
                "simulation_narrative": "Mock 시뮬레이션: 과거 패턴 기반 예측.",
                "reflection_prompt": "이 판단은 분석에 근거한 것인가요, 감정에 근거한 것인가요?",
                "has_history": False, "retrieved_memories": [],
            }
        json_instruction = "\n\nRespond with valid JSON only. No markdown fences, no explanation outside JSON."
        text = self.call(system_prompt + json_instruction, user_prompt)
        return _parse_json(text)

    def run_with_tools(self, system_prompt: str, user_prompt: str,
                       prefetched_data: dict = None) -> str:
        """
        데이터를 포함해 분석 실행.

        OpenRouter / CLI 모드: prefetched_data를 프롬프트에 주입 후 단일 호출.
        Anthropic SDK 모드: tool_use 루프 사용.
        """
        if MOCK_MODE:
            return "[MOCK TOOL RESPONSE] Analyzed with mock data."

        if USE_OPENROUTER or USE_CLAUDE_CLI:
            enriched = user_prompt
            if prefetched_data:
                data_str = json.dumps(prefetched_data, ensure_ascii=False, indent=2)[:6000]
                enriched = f"{user_prompt}\n\n[Market Data]\n{data_str}"

            if USE_OPENROUTER:
                return _clean_text(self._call_openrouter(system_prompt, enriched))
            return _clean_text(self._call_cli(f"{system_prompt}\n\n{enriched}"))

        # Anthropic SDK tool_use 루프
        messages = [{"role": "user", "content": user_prompt}]
        for _ in range(8):
            response = self.anthropic_client.messages.create(
                model=self.model or "claude-haiku-4-5-20251001",
                max_tokens=self.max_tokens,
                system=system_prompt,
                tools=FINNHUB_TOOL_SCHEMAS,
                messages=messages,
            )
            if response.stop_reason == "end_turn":
                for block in reversed(response.content):
                    if hasattr(block, "text"):
                        return _clean_text(block.text)
                return ""

            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    fn = self.tool_registry.get(block.name)
                    try:
                        result = fn(**block.input) if fn else {"error": f"Unknown: {block.name}"}
                    except Exception as e:
                        result = {"error": str(e)}
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": json.dumps(result, ensure_ascii=False)[:4000],
                    })
            messages.append({"role": "assistant", "content": response.content})
            messages.append({"role": "user", "content": tool_results})

        return "[Max iterations reached]"
