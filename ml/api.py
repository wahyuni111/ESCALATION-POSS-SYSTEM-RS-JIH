"""Server HTTP API Inferensi ML untuk dihubungkan ke Backend Golang RS JIH.

Cara menjalankan dari root e:\\JIH:
    python ml/api.py
"""

from __future__ import annotations

import json
import os
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

ML_DIR = Path(__file__).resolve().parent
if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))

from src.predictor import RiskPredictorService  # noqa: E402

PREDICTOR = RiskPredictorService()


def _write_json(handler: BaseHTTPRequestHandler, status: int, payload: dict[str, Any]) -> None:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Access-Control-Allow-Origin", "*")
    handler.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
    handler.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
    handler.end_headers()
    handler.wfile.write(body)


class MLRequestHandler(BaseHTTPRequestHandler):
    """Handler REST JSON ringan tanpa dependensi eksternal."""

    def log_message(self, format: str, *args: Any) -> None:
        print(f"[ML-API] {self.address_string()} - {format % args}")

    def do_OPTIONS(self) -> None:
        _write_json(self, HTTPStatus.OK, {"status": "ok"})

    def do_GET(self) -> None:
        if self.path == "/health":
            _write_json(
                self,
                HTTPStatus.OK,
                {
                    "status": "ready",
                    "service": "jih-careguide-ml-api",
                    "model_name": PREDICTOR.model_name,
                    "architecture_mode": PREDICTOR.architecture_mode,
                    "target_definition": PREDICTOR.target_definition,
                    "metrics": PREDICTOR.cv_metrics,
                    "cv_report": PREDICTOR.cv_report,
                    "feature_count": len(PREDICTOR.feature_columns),
                },
            )
            return

        _write_json(self, HTTPStatus.NOT_FOUND, {"success": False, "error": "route not found"})

    def do_POST(self) -> None:
        if self.path != "/predict":
            _write_json(self, HTTPStatus.NOT_FOUND, {"success": False, "error": "route not found"})
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(content_length) if content_length > 0 else b"{}"
            payload = json.loads(raw_body.decode("utf-8"))
            if not isinstance(payload, dict):
                raise ValueError("Payload JSON harus berupa objek.")

            result = PREDICTOR.predict(payload)
            _write_json(self, HTTPStatus.OK, result)
        except Exception as exc:
            _write_json(
                self,
                HTTPStatus.BAD_REQUEST,
                {"success": False, "error": f"Gagal memproses prediksi: {exc}"},
            )


def main() -> None:
    port = int(os.environ.get("ML_PORT", "8000"))
    server = ThreadingHTTPServer(("0.0.0.0", port), MLRequestHandler)
    print("=" * 64)
    print(f"  JIH CareGuide - ML Inference Service ({PREDICTOR.model_name})")
    print(f"  Listening on http://localhost:{port}")
    print(f"  Health : GET  http://localhost:{port}/health")
    print(f"  Predict: POST http://localhost:{port}/predict")
    print("=" * 64)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[ML-API] Server dihentikan.")
        server.server_close()


if __name__ == "__main__":
    main()
