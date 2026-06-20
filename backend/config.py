import os
from dotenv import load_dotenv

load_dotenv()

FINNHUB_API_KEY    = os.getenv("FINNHUB_API_KEY", "")
ANTHROPIC_API_KEY  = os.getenv("ANTHROPIC_API_KEY", "")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_MODEL   = os.getenv("OPENROUTER_MODEL", "")  # 비어 있으면 실행 시 에러 안내

# 호출 방식 (우선순위: openrouter > claude_cli > anthropic)
USE_OPENROUTER = os.getenv("USE_OPENROUTER", "true").lower() == "true"
USE_CLAUDE_CLI = os.getenv("USE_CLAUDE_CLI", "false").lower() == "true"

MOCK_MODE = os.getenv("MOCK_MODE", "false").lower() == "true"

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

# 분석용 모델 (OPENROUTER_MODEL 우선, 없으면 기본값)
DEMO_MODEL     = os.getenv("OPENROUTER_MODEL") or os.getenv("DEMO_MODEL", "")
BACKTEST_MODEL = os.getenv("BACKTEST_MODEL", DEMO_MODEL)

BASE_DIR  = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR  = os.path.join(BASE_DIR, "data")
CACHE_DIR = os.path.join(DATA_DIR, "cache")
DB_PATH   = os.path.join(DATA_DIR, "mirrorinvest.db")
