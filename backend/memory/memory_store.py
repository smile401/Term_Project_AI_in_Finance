"""
SQLite CRUD 래퍼. trades / consultation_logs / backtest_results 테이블을 관리한다.
"""
import sqlite3
import json
import uuid
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from backend.config import DB_PATH, BASE_DIR


def _get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """스키마 초기화."""
    schema_path = os.path.join(os.path.dirname(__file__), "schema.sql")
    with open(schema_path, encoding="utf-8") as f:
        schema = f.read()
    with _get_conn() as conn:
        conn.executescript(schema)


# ─── trades ───────────────────────────────────────────────────────────────────

def insert_trade(trade: dict) -> str:
    trade_id = trade.get("id") or str(uuid.uuid4())
    with _get_conn() as conn:
        conn.execute("""
            INSERT OR REPLACE INTO trades
            (id, user_id, ticker, action, trade_date, quantity, price,
             entry_price, days_held, user_note, emotion_tag,
             market_snapshot, forward_return, context_summary, embedding, agent_advice)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            trade_id,
            trade.get("user_id", "default"),
            trade["ticker"],
            trade["action"],
            trade["trade_date"],
            trade.get("quantity"),
            trade["price"],
            trade.get("entry_price"),
            trade.get("days_held"),
            trade.get("user_note"),
            trade.get("emotion_tag"),
            json.dumps(trade.get("market_snapshot")) if trade.get("market_snapshot") else None,
            trade.get("forward_return"),
            trade.get("context_summary"),
            json.dumps(trade.get("embedding")) if trade.get("embedding") else None,
            trade.get("agent_advice"),
        ))
    return trade_id


def get_trades(user_id: str = "default") -> list[dict]:
    with _get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM trades WHERE user_id=? ORDER BY trade_date DESC", (user_id,)
        ).fetchall()
    result = []
    for row in rows:
        d = dict(row)
        if d.get("market_snapshot"):
            try:
                d["market_snapshot"] = json.loads(d["market_snapshot"])
            except Exception:
                pass
        if d.get("embedding"):
            try:
                d["embedding"] = json.loads(d["embedding"])
            except Exception:
                pass
        result.append(d)
    return result


def get_trade(trade_id: str) -> dict | None:
    with _get_conn() as conn:
        row = conn.execute("SELECT * FROM trades WHERE id=?", (trade_id,)).fetchone()
    if not row:
        return None
    d = dict(row)
    for field in ("market_snapshot", "embedding"):
        if d.get(field):
            try:
                d[field] = json.loads(d[field])
            except Exception:
                pass
    return d


def update_trade(trade_id: str, updates: dict) -> bool:
    allowed = {"user_note", "emotion_tag", "quantity", "price", "entry_price",
               "days_held", "forward_return", "context_summary", "agent_advice"}
    filtered = {k: v for k, v in updates.items() if k in allowed}
    if not filtered:
        return False
    set_clause = ", ".join(f"{k}=?" for k in filtered)
    with _get_conn() as conn:
        conn.execute(f"UPDATE trades SET {set_clause} WHERE id=?",
                     list(filtered.values()) + [trade_id])
    return True


def delete_trade(trade_id: str) -> bool:
    with _get_conn() as conn:
        conn.execute("DELETE FROM trades WHERE id=?", (trade_id,))
    return True


def get_trades_with_embeddings(user_id: str = "default") -> list[dict]:
    """RAG 검색용: embedding이 있는 거래만 반환."""
    with _get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM trades WHERE user_id=? AND embedding IS NOT NULL ORDER BY trade_date DESC",
            (user_id,)
        ).fetchall()
    result = []
    for row in rows:
        d = dict(row)
        if d.get("embedding"):
            try:
                d["embedding"] = json.loads(d["embedding"])
            except Exception:
                d["embedding"] = []
        if d.get("market_snapshot"):
            try:
                d["market_snapshot"] = json.loads(d["market_snapshot"])
            except Exception:
                pass
        result.append(d)
    return result


# ─── consultation_logs ────────────────────────────────────────────────────────

def insert_consultation(log: dict) -> str:
    log_id = log.get("id") or str(uuid.uuid4())
    with _get_conn() as conn:
        conn.execute("""
            INSERT OR REPLACE INTO consultation_logs
            (id, user_id, ticker, analysis_date, query, final_signal, signal_summary, full_reasoning, persona_output)
            VALUES (?,?,?,?,?,?,?,?,?)
        """, (
            log_id,
            log.get("user_id", "default"),
            log.get("ticker"),
            log.get("analysis_date"),
            log.get("query"),
            log.get("final_signal"),
            log.get("signal_summary"),
            json.dumps(log.get("full_reasoning")) if log.get("full_reasoning") else None,
            json.dumps(log.get("persona_output")) if log.get("persona_output") else None,
        ))
    return log_id


def get_consultations(user_id: str = "default") -> list[dict]:
    with _get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM consultation_logs WHERE user_id=? ORDER BY analysis_date DESC",
            (user_id,)
        ).fetchall()
    result = []
    for row in rows:
        d = dict(row)
        for field in ("full_reasoning", "persona_output"):
            if d.get(field):
                try:
                    d[field] = json.loads(d[field])
                except Exception:
                    pass
        result.append(d)
    return result


# ─── backtest_results ─────────────────────────────────────────────────────────

def insert_backtest_result(result: dict) -> str:
    result_id = result.get("id") or str(uuid.uuid4())
    with _get_conn() as conn:
        conn.execute("""
            INSERT INTO backtest_results
            (id, user_id, ticker, start_date, end_date, arm, metrics, daily_values, trade_log)
            VALUES (?,?,?,?,?,?,?,?,?)
        """, (
            result_id,
            result.get("user_id", "default"),
            result.get("ticker"),
            result.get("start_date"),
            result.get("end_date"),
            result.get("arm"),
            json.dumps(result.get("metrics")) if result.get("metrics") else None,
            json.dumps(result.get("daily_values")) if result.get("daily_values") else None,
            json.dumps(result.get("trade_log")) if result.get("trade_log") else None,
        ))
    return result_id


def get_backtest_results(user_id: str = "default", ticker: str = None) -> list[dict]:
    query = "SELECT * FROM backtest_results WHERE user_id=?"
    params = [user_id]
    if ticker:
        query += " AND ticker=?"
        params.append(ticker)
    query += " ORDER BY created_at DESC LIMIT 20"
    with _get_conn() as conn:
        rows = conn.execute(query, params).fetchall()
    result = []
    for row in rows:
        d = dict(row)
        for field in ("metrics", "daily_values", "trade_log"):
            if d.get(field):
                try:
                    d[field] = json.loads(d[field])
                except Exception:
                    pass
        result.append(d)
    return result
