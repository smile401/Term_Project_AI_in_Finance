import json
import hashlib
import os
import time
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from backend.config import CACHE_DIR, MOCK_MODE

RATE_LIMIT_DELAY = 1.0  # Finnhub 무료 60 req/min


def _cache_path(fn_name: str, args, kwargs) -> str:
    key = hashlib.md5(f"{fn_name}_{args}_{sorted(kwargs.items())}".encode()).hexdigest()
    os.makedirs(CACHE_DIR, exist_ok=True)
    return os.path.join(CACHE_DIR, f"{key}.json")


CACHE_TTL_SECONDS = 6 * 3600  # 6시간


def cached(fn):
    """함수명 + 인자를 해시해 JSON 파일로 캐시. TTL=6시간. MOCK_MODE 시 캐시 생략."""
    def wrapper(*args, **kwargs):
        if MOCK_MODE:
            return fn(*args, **kwargs)
        path = _cache_path(fn.__name__, args, kwargs)
        if os.path.exists(path):
            age = time.time() - os.path.getmtime(path)
            if age < CACHE_TTL_SECONDS:
                with open(path, encoding="utf-8") as f:
                    return json.load(f)
            # TTL 만료 — 삭제 후 재조회
            os.remove(path)
        time.sleep(RATE_LIMIT_DELAY)
        result = fn(*args, **kwargs)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False)
        return result
    wrapper.__name__ = fn.__name__
    return wrapper


def clear_cache():
    """캐시 전체 삭제 (테스트용)"""
    if os.path.exists(CACHE_DIR):
        for f in os.listdir(CACHE_DIR):
            if f.endswith(".json"):
                os.remove(os.path.join(CACHE_DIR, f))
