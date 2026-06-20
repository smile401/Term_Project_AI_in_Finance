-- MirrorInvest SQLite 스키마

CREATE TABLE IF NOT EXISTS trades (
    id               TEXT PRIMARY KEY,
    user_id          TEXT NOT NULL DEFAULT 'default',
    ticker           TEXT NOT NULL,
    action           TEXT NOT NULL CHECK(action IN ('BUY','SELL','HOLD')),
    trade_date       TEXT NOT NULL,
    quantity         REAL,
    price            REAL NOT NULL,
    entry_price      REAL,
    days_held        INTEGER,
    user_note        TEXT,
    emotion_tag      TEXT CHECK(emotion_tag IN ('panic','fomo','confident','neutral','regret', NULL)),
    market_snapshot  TEXT,       -- JSON: 당시 OHLCV 요약·RSI·뉴스 헤드라인
    forward_return   REAL,       -- 30일 선행 수익률 (과거 거래만)
    context_summary  TEXT,       -- 임베딩용 텍스트
    embedding        TEXT,       -- JSON float list (384차원)
    agent_advice     TEXT,       -- 당시 에이전트 조언 (상담 후 저장)
    created_at       TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS consultation_logs (
    id               TEXT PRIMARY KEY,
    user_id          TEXT NOT NULL DEFAULT 'default',
    ticker           TEXT,
    analysis_date    TEXT,
    query            TEXT,       -- 사용자가 물어본 질문
    final_signal     TEXT,
    signal_summary   TEXT,       -- 한 줄 요약 (UI 표시용)
    full_reasoning   TEXT,       -- JSON: 전 에이전트 출력
    persona_output   TEXT,       -- JSON: 자기 모사 결과
    created_at       TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS backtest_results (
    id               TEXT PRIMARY KEY,
    user_id          TEXT,
    ticker           TEXT,
    start_date       TEXT,
    end_date         TEXT,
    arm              TEXT,       -- baseline / general_memory / personalized
    metrics          TEXT,       -- JSON
    daily_values     TEXT,       -- JSON array [{date, value}]
    trade_log        TEXT,       -- JSON
    created_at       TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_trades_user ON trades(user_id);
CREATE INDEX IF NOT EXISTS idx_trades_date ON trades(trade_date);
CREATE INDEX IF NOT EXISTS idx_logs_user ON consultation_logs(user_id);
