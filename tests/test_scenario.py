"""
MirrorInvest 통합 테스트 시나리오.
MOCK_MODE=true 로 실행하면 Claude API / Finnhub API 호출 없이 전체 파이프라인을 검증한다.

실행법:
  cd mirrorinvest
  MOCK_MODE=true python tests/test_scenario.py
"""

import os
import sys
import json
import time
import unittest

# 프로젝트 루트를 경로에 추가
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("MOCK_MODE", "true")
os.environ.setdefault("FINNHUB_API_KEY", "mock_key")
os.environ.setdefault("ANTHROPIC_API_KEY", "mock_key")

# ------------------------------------------------------------------
# 헬퍼: Flask 테스트 클라이언트 생성
# ------------------------------------------------------------------
def make_test_client():
    from backend.app import create_app
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


class TestTools(unittest.TestCase):
    """캐시 매니저 + 기술 지표 단위 테스트."""

    def test_cache_manager(self):
        from backend.tools.cache_manager import cached

        call_count = {"n": 0}

        @cached
        def dummy_fn(x, y):
            call_count["n"] += 1
            return {"sum": x + y}

        result1 = dummy_fn(1, 2)
        result2 = dummy_fn(1, 2)
        self.assertEqual(result1, {"sum": 3})
        self.assertEqual(result1, result2)
        # 2번째 호출은 캐시 히트여야 함
        self.assertEqual(call_count["n"], 1, "두 번째 호출은 캐시 히트여야 함")
        print("✓ cache_manager: 캐시 히트 확인")

    def test_technical_tools(self):
        from backend.tools.technical_tools import (
            compute_rsi, compute_macd, build_technical_summary
        )
        import numpy as np

        prices = [100 + i * 0.5 + (i % 3) * (-2) for i in range(50)]

        rsi = compute_rsi(prices, 14)
        self.assertIsInstance(rsi, float)
        self.assertTrue(0 <= rsi <= 100, f"RSI 범위 오류: {rsi}")

        macd = compute_macd(prices)
        self.assertIn("macd", macd)
        self.assertIn("signal", macd)

        # build_technical_summary는 candles dict를 받음
        mock_candles = {
            "c": prices,
            "o": [p - 0.5 for p in prices],
            "h": [p + 1 for p in prices],
            "l": [p - 1 for p in prices],
            "v": [1_000_000] * len(prices),
            "t": list(range(len(prices))),
            "s": "ok",
        }
        summary = build_technical_summary(mock_candles)
        self.assertIn("rsi_14", summary)
        self.assertIn("latest_close", summary)
        print("✓ technical_tools: RSI, MACD, build_technical_summary 정상")


class TestMemory(unittest.TestCase):
    """DB 저장 + 임베딩 + RAG 검색 테스트."""

    def setUp(self):
        # 테스트 전용 DB 경로
        import tempfile
        self.tmp_db = tempfile.mktemp(suffix=".db")
        os.environ["DB_PATH"] = self.tmp_db
        # config를 재로드 해서 새 DB 경로 반영
        import importlib
        import backend.config as cfg
        importlib.reload(cfg)
        from backend.memory.memory_store import init_db
        init_db()

    def tearDown(self):
        if os.path.exists(self.tmp_db):
            os.remove(self.tmp_db)

    def test_insert_and_retrieve_trade(self):
        from backend.memory.memory_store import insert_trade, get_trades, get_trade

        trade = {
            "user_id": "test_user",
            "ticker": "AAPL",
            "action": "BUY",
            "trade_date": "2024-01-15",
            "price": 185.0,
            "emotion_tag": "confident",
            "user_note": "실적 발표 전 기대 매수",
            "context_summary": "AAPL BUY 2024-01-15 confident 실적 발표 전 기대 매수",
            "embedding": [0.1, 0.2, 0.3],
        }
        trade_id = insert_trade(trade)
        self.assertIsNotNone(trade_id)

        trades = get_trades("test_user")
        self.assertEqual(len(trades), 1)
        self.assertEqual(trades[0]["ticker"], "AAPL")

        fetched = get_trade(trade_id)
        self.assertEqual(fetched["action"], "BUY")
        print("✓ memory_store: insert / get_trades / get_trade 정상")

    def test_rag_retrieval(self):
        from backend.memory.memory_store import insert_trade
        from backend.memory.rag_retriever import retrieve_similar_memories

        trades_data = [
            {
                "user_id": "test_user", "ticker": "TSLA", "action": "SELL",
                "trade_date": "2024-02-10", "price": 220.0,
                "emotion_tag": "panic",
                "user_note": "급락 후 패닉 매도",
                "context_summary": "TSLA SELL 2024-02-10 panic 급락 후 패닉 매도 RSI 28 하락추세",
                "embedding": None,
            },
            {
                "user_id": "test_user", "ticker": "NVDA", "action": "BUY",
                "trade_date": "2024-01-20", "price": 580.0,
                "emotion_tag": "fomo",
                "user_note": "AI 붐 FOMO 매수",
                "context_summary": "NVDA BUY 2024-01-20 fomo AI 모멘텀 추격 매수",
                "embedding": None,
            },
        ]

        for t in trades_data:
            from backend.memory.embedder import embed_text
            t["embedding"] = embed_text(t["context_summary"])
            insert_trade(t)

        results = retrieve_similar_memories(
            "test_user",
            query_text="하락 후 매도 패닉",
            top_k=2,
        )
        self.assertIsInstance(results, list)
        if results:
            self.assertIn("ticker", results[0])
        print(f"✓ rag_retriever: {len(results)}건 검색됨")


class TestAgentMock(unittest.TestCase):
    """MOCK_MODE에서 에이전트 파이프라인 실행 테스트."""

    def test_full_pipeline_mock(self):
        """전체 파이프라인을 MOCK_MODE로 실행."""
        from backend.graph.trading_graph import run_pipeline
        state = run_pipeline("AAPL", "2024-03-15", "test_user")
        self.assertIn("final_signal", state)
        final = state["final_signal"]
        self.assertIsInstance(final, dict)
        signal = final.get("final_signal") or final.get("signal")
        self.assertIn(signal, ["BUY", "HOLD", "SELL"])
        print(f"✓ full_pipeline (MOCK): 최종 신호 = {signal}")

    def test_persona_simulator_mock(self):
        """PersonaSimulator MOCK 실행."""
        from backend.agents.persona.persona_simulator import PersonaSimulator

        mock_trades = [
            {
                "ticker": "TSLA",
                "action": "SELL",
                "trade_date": "2023-10-15",
                "emotion_tag": "panic",
                "user_note": "급락 후 패닉 매도",
                "forward_return": 0.18,
                "context_summary": "TSLA SELL panic 급락",
            }
        ]
        current_ctx = {
            "ticker": "AAPL",
            "analysis_date": "2024-03-15",
            "final_signal": "HOLD",
        }

        sim = PersonaSimulator()
        result = sim.simulate("AAPL", "2024-03-15", current_ctx, mock_trades)
        self.assertIn("predicted_action", result)
        self.assertIn("has_history", result)
        self.assertTrue(result["has_history"])
        print(f"✓ persona_simulator (MOCK): 예측 행동 = {result['predicted_action']}")


class TestFlaskAPI(unittest.TestCase):
    """Flask API 엔드포인트 연기 테스트 (MOCK_MODE)."""

    def setUp(self):
        import tempfile
        self.tmp_db = tempfile.mktemp(suffix=".db")
        os.environ["DB_PATH"] = self.tmp_db
        import importlib, backend.config as cfg
        importlib.reload(cfg)
        self.client = make_test_client()

    def tearDown(self):
        if os.path.exists(self.tmp_db):
            os.remove(self.tmp_db)

    def test_health(self):
        res = self.client.get("/health")
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.data)
        self.assertEqual(data["status"], "ok")
        print("✓ GET /health 정상")

    def test_create_and_list_trades(self):
        trade_payload = {
            "user_id": "test",
            "ticker": "AAPL",
            "action": "BUY",
            "trade_date": "2024-01-10",
            "price": 185.0,
            "emotion_tag": "confident",
            "user_note": "테스트 거래",
        }
        res = self.client.post(
            "/api/trades",
            data=json.dumps(trade_payload),
            content_type="application/json",
        )
        self.assertIn(res.status_code, [200, 201])
        print("✓ POST /api/trades 정상")

        res2 = self.client.get("/api/trades?user_id=test")
        self.assertEqual(res2.status_code, 200)
        data = json.loads(res2.data)
        self.assertGreaterEqual(data["count"], 1)
        print(f"✓ GET /api/trades: {data['count']}건 반환")

    def test_trade_stats(self):
        res = self.client.get("/api/trades/stats?user_id=test")
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.data)
        self.assertIn("total_trades", data)
        print("✓ GET /api/trades/stats 정상")

    def test_analyze_mock(self):
        """분석 API — MOCK_MODE이므로 실제 Claude/Finnhub 호출 없음."""
        payload = {
            "ticker": "AAPL",
            "analysis_date": "2024-03-15",
            "user_id": "test",
        }
        res = self.client.post(
            "/api/analyze",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.data)
        self.assertIn("final_signal", data)
        print(f"✓ POST /api/analyze (MOCK): 신호 = {data['final_signal']}")


def run_all():
    print("=" * 60)
    print("MirrorInvest 테스트 시나리오")
    print(f"MOCK_MODE = {os.environ.get('MOCK_MODE', 'false')}")
    print("=" * 60)

    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    for cls in [TestTools, TestMemory, TestAgentMock, TestFlaskAPI]:
        suite.addTests(loader.loadTestsFromTestCase(cls))

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    print("\n" + "=" * 60)
    print(f"결과: {result.testsRun}개 테스트 / "
          f"실패 {len(result.failures)} / 오류 {len(result.errors)}")
    print("=" * 60)
    return len(result.failures) + len(result.errors) == 0


if __name__ == "__main__":
    success = run_all()
    sys.exit(0 if success else 1)
