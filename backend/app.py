"""
MirrorInvest Flask 진입점.
실행: python backend/app.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Flask, send_from_directory
from flask_cors import CORS

from backend.api.routes_analysis import bp as analysis_bp
from backend.api.routes_memory import bp as memory_bp
from backend.api.routes_backtest import bp as backtest_bp
from backend.api.routes_chart import bp as chart_bp
from backend.memory.memory_store import init_db, get_consultations, insert_consultation

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")


def _seed_mock_consultations_if_empty():
    """상담 로그가 하나도 없을 때만 mock 데이터를 자동 삽입."""
    if get_consultations():
        return
    try:
        seed_path = os.path.join(BASE_DIR, "data", "seed_mock_consultations.py")
        if not os.path.exists(seed_path):
            return
        import importlib.util
        spec = importlib.util.spec_from_file_location("seed", seed_path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for c in mod.MOCK_CONSULTATIONS:
            insert_consultation(c)
        print(f"[MirrorInvest] mock 상담 {len(mod.MOCK_CONSULTATIONS)}개 자동 삽입 완료")
    except Exception as e:
        print(f"[MirrorInvest] mock 상담 자동 삽입 실패 (무시): {e}")


def create_app():
    app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path="")
    CORS(app)

    # DB 초기화
    init_db()
    _seed_mock_consultations_if_empty()

    # Blueprint 등록
    app.register_blueprint(analysis_bp)
    app.register_blueprint(memory_bp)
    app.register_blueprint(backtest_bp)
    app.register_blueprint(chart_bp)

    @app.route("/")
    def index():
        return send_from_directory(FRONTEND_DIR, "index.html")

    @app.route("/health")
    def health():
        return {"status": "ok", "service": "MirrorInvest"}

    return app


if __name__ == "__main__":
    app = create_app()
    print("=" * 50)
    print("MirrorInvest 서버 시작")
    print("URL: http://localhost:5000")
    print("MOCK_MODE:", os.getenv("MOCK_MODE", "false"))
    print("=" * 50)
    app.run(debug=True, port=5000)
