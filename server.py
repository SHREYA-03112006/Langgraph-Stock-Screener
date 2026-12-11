import json
import os
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Optional
from urllib.parse import parse_qs, urlparse

from flow import OLLAMA_MODEL, analyze_stock_with_ai, run_agent_query
from tool import VALID_SCREEN_TYPES, compare_stocks, get_stock_details, screen_stocks

STATIC_DIR = Path(__file__).parent / "static"


def _parse_optional_float(value: Any) -> Optional[float]:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


class StockScreenerHandler(SimpleHTTPRequestHandler):
    """Serves static frontend files and JSON API endpoints."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(STATIC_DIR), **kwargs)

    def _send_json(self, payload: dict[str, Any], status: int = HTTPStatus.OK) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", 0))
        if length <= 0:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        return json.loads(raw)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        params = parse_qs(parsed.query)

        if path == "/api/health":
            self._send_json({
                "status": "ok",
                "ollama_model": OLLAMA_MODEL,
                "screen_types": VALID_SCREEN_TYPES,
            })
            return

        if path == "/api/stock":
            symbol = params.get("symbol", [""])[0]
            result = get_stock_details(symbol)
            status = HTTPStatus.BAD_REQUEST if "error" in result else HTTPStatus.OK
            self._send_json(result, status=status)
            return

        if path == "/api/compare":
            symbol1 = params.get("symbol1", [""])[0]
            symbol2 = params.get("symbol2", [""])[0]
            result = compare_stocks(symbol1, symbol2)
            status = HTTPStatus.BAD_REQUEST if "error" in result else HTTPStatus.OK
            self._send_json(result, status=status)
            return

        # Serve index.html for root
        if path == "/":
            self.path = "/index.html"
        super().do_GET()

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        try:
            body = self._read_json_body()
        except json.JSONDecodeError:
            self._send_json({"error": "Invalid JSON request body."}, status=HTTPStatus.BAD_REQUEST)
            return

        if path == "/api/screen":
            screen_type = body.get("screen_type") or "undervalued_growth_stocks"
            offset = int(body.get("offset") or 0)
            result = screen_stocks(
                screen_type=screen_type,
                offset=offset,
                min_pe=_parse_optional_float(body.get("min_pe")),
                max_pe=_parse_optional_float(body.get("max_pe")),
                min_market_cap=_parse_optional_float(body.get("min_market_cap")),
                min_revenue_growth=_parse_optional_float(body.get("min_revenue_growth")),
                min_profit_margin=_parse_optional_float(body.get("min_profit_margin")),
            )
            status = HTTPStatus.BAD_REQUEST if "error" in result else HTTPStatus.OK
            self._send_json(result, status=status)
            return

        if path == "/api/analyze":
            stock = body.get("stock")
            criteria = body.get("criteria")
            if not stock and body.get("symbol"):
                lookup = get_stock_details(body["symbol"])
                if "error" in lookup:
                    self._send_json(lookup, status=HTTPStatus.BAD_REQUEST)
                    return
                stock = lookup["stock"]

            result = analyze_stock_with_ai(stock, criteria=criteria)
            status = HTTPStatus.BAD_GATEWAY if "error" in result else HTTPStatus.OK
            self._send_json(result, status=status)
            return

        if path == "/api/chat":
            prompt = body.get("prompt", "")
            result = run_agent_query(prompt)
            status = HTTPStatus.BAD_GATEWAY if "error" in result else HTTPStatus.OK
            self._send_json(result, status=status)
            return

        self._send_json({"error": "Endpoint not found."}, status=HTTPStatus.NOT_FOUND)


def run_server() -> None:
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8000"))
    server = ThreadingHTTPServer((host, port), StockScreenerHandler)
    print(f"Stock Screener server running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        server.server_close()


if __name__ == "__main__":
    run_server()
