"""Small standard-library web server for MarketMesh (no Streamlit runtime)."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import threading
from datetime import date
from http import cookies
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

import networkx as nx

from marketmesh.data_manager import StockDataManager
from marketmesh.graph_algorithms import GraphAlgorithms
from marketmesh.graph_engine import StockGraph
from marketmesh.relationship import RelationshipAnalyzer

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "marketmesh.sqlite3"
DEMO_EMAIL = "demo@marketmesh.local"
DEMO_PASSWORD = "MeshDemo2026!"
SESSIONS: dict[str, str] = {}
SESSIONS_LOCK = threading.Lock()
PBKDF2_ROUNDS = 310_000


def db_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def password_hash(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    derived = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PBKDF2_ROUNDS)
    return f"{salt.hex()}:{derived.hex()}"


def verify_password(password: str, stored: str) -> bool:
    salt_hex, expected = stored.split(":", 1)
    actual = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), PBKDF2_ROUNDS).hex()
    return hmac.compare_digest(actual, expected)


def initialize_database():
    with db_connection() as db:
        db.execute("CREATE TABLE IF NOT EXISTS users (email TEXT PRIMARY KEY, name TEXT NOT NULL, password_hash TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
        db.execute("INSERT OR IGNORE INTO users(email, name, password_hash) VALUES (?, ?, ?)", (DEMO_EMAIL, "MarketMesh Explorer", password_hash(DEMO_PASSWORD)))


def analyze(payload: dict) -> dict:
    dataset = payload.get("dataset", "extended")
    data_dir = ROOT / "data" / ("extended" if dataset == "extended" else "")
    manager = StockDataManager(data_dir)
    available = manager.available_stocks()
    stocks = [symbol for symbol in payload.get("stocks", available) if symbol in available]
    if len(stocks) < 2:
        raise ValueError("Choose at least two available stocks.")
    start = payload.get("start") or None
    end = payload.get("end") or None
    prices = manager.align_close_prices(stocks, start, end)
    returns = manager.calculate_returns(prices)
    if len(returns) < 2:
        raise ValueError("Not enough overlapping trading dates. Choose a broader period.")
    correlations = RelationshipAnalyzer.correlation_matrix(returns)
    threshold = float(payload.get("threshold", .5))
    include_negative = bool(payload.get("includeNegative", False))
    graph = StockGraph().build_graph(stocks, correlations, threshold, include_negative)
    degrees = dict(graph.degree())
    components = sorted((sorted(component) for component in nx.connected_components(graph)), key=lambda x: (-len(x), x[0]))
    euler = GraphAlgorithms.euler_analysis(graph)
    pairs = [{"source": a, "target": b, "weight": round(float(w), 4)} for a, b, w in graph.edges(data="weight")]
    corr_rows = [{"stock": symbol, **{other: round(float(correlations.loc[symbol, other]), 4) for other in stocks}} for symbol in stocks]
    return {
        "stocks": stocks,
        "dates": [str(prices.index.min().date()), str(prices.index.max().date())],
        "alignedDates": len(prices), "observations": len(returns),
        "vertices": graph.number_of_nodes(), "edges": graph.number_of_edges(),
        "components": components,
        "degrees": [{"stock": stock, "degree": degrees[stock]} for stock in sorted(stocks, key=lambda x: (-degrees[x], x))],
        "pairs": pairs, "correlations": corr_rows,
        "cycles": GraphAlgorithms.cycles(graph),
        "euler": {"path": euler["has_path"], "circuit": euler["has_circuit"], "odd": euler["odd_vertices"]},
        "tree": GraphAlgorithms.is_tree(graph),
        "bfs": GraphAlgorithms.bfs(graph, stocks[0]),
        "shortestPath": GraphAlgorithms.shortest_path(graph, stocks[0], stocks[1]),
    }


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT / "web"), **kwargs)

    def log_message(self, fmt, *args):
        print(f"[{self.log_date_time_string()}] {fmt % args}")

    def json_response(self, data, status=200, extra_headers=None):
        raw = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        if extra_headers:
            for key, value in extra_headers.items():
                self.send_header(key, value)
        self.end_headers()
        self.wfile.write(raw)

    def body(self):
        length = min(int(self.headers.get("Content-Length", "0")), 1_000_000)
        try:
            return json.loads(self.rfile.read(length) or b"{}")
        except (json.JSONDecodeError, UnicodeDecodeError):
            raise ValueError("Request body must be valid JSON.")

    def current_user(self):
        jar = cookies.SimpleCookie(self.headers.get("Cookie", ""))
        morsel = jar.get("marketmesh_session")
        if not morsel:
            return None
        with SESSIONS_LOCK:
            email = SESSIONS.get(morsel.value)
        if not email:
            return None
        with db_connection() as db:
            row = db.execute("SELECT email, name FROM users WHERE email = ?", (email,)).fetchone()
        return dict(row) if row else None

    def do_GET(self):
        route = urlparse(self.path).path
        if route == "/api/auth/me":
            user = self.current_user()
            self.json_response({"user": user})
            return
        if route == "/api/datasets":
            self.json_response({"datasets": {
                "extended": StockDataManager(ROOT / "data" / "extended").available_stocks(),
                "classroom": StockDataManager(ROOT / "data").available_stocks(),
            }})
            return
        if route.startswith("/api/"):
            self.json_response({"error": "Not found"}, 404)
            return
        if route == "/":
            self.path = "/index.html"
        return super().do_GET()

    def do_POST(self):
        route = urlparse(self.path).path
        try:
            payload = self.body()
            if route == "/api/auth/signup":
                email = str(payload.get("email", "")).strip().lower()
                name = str(payload.get("name", "")).strip()
                password = str(payload.get("password", ""))
                if not name or len(name) > 80:
                    raise ValueError("Enter a name under 80 characters.")
                if "@" not in email or len(email) > 254:
                    raise ValueError("Enter a valid email address.")
                if len(password) < 8:
                    raise ValueError("Use a password with at least 8 characters.")
                with db_connection() as db:
                    try:
                        db.execute("INSERT INTO users(email, name, password_hash) VALUES (?, ?, ?)", (email, name, password_hash(password)))
                    except sqlite3.IntegrityError:
                        self.json_response({"error": "An account with this email already exists. Log in instead."}, 409)
                        return
                self.login_user(email)
                return
            if route == "/api/auth/login":
                email = str(payload.get("email", "")).strip().lower()
                password = str(payload.get("password", ""))
                with db_connection() as db:
                    row = db.execute("SELECT email, name, password_hash FROM users WHERE email = ?", (email,)).fetchone()
                if not row or not verify_password(password, row["password_hash"]):
                    self.json_response({"error": "Email or password is incorrect."}, 401)
                    return
                self.login_user(email)
                return
            if route == "/api/auth/logout":
                jar = cookies.SimpleCookie(self.headers.get("Cookie", ""))
                morsel = jar.get("marketmesh_session")
                if morsel:
                    with SESSIONS_LOCK:
                        SESSIONS.pop(morsel.value, None)
                self.json_response({"ok": True}, extra_headers={"Set-Cookie": "marketmesh_session=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0"})
                return
            if route == "/api/analyze":
                self.json_response(analyze(payload))
                return
            self.json_response({"error": "Not found"}, 404)
        except ValueError as exc:
            self.json_response({"error": str(exc)}, 400)
        except Exception as exc:
            print(f"Request failed: {exc}")
            self.json_response({"error": "The request could not be completed. Check the selected data and try again."}, 500)

    def login_user(self, email):
        token = secrets.token_urlsafe(32)
        with SESSIONS_LOCK:
            SESSIONS[token] = email
        user = self.current_user_from_email(email)
        self.json_response({"user": user}, extra_headers={"Set-Cookie": f"marketmesh_session={token}; Path=/; HttpOnly; SameSite=Lax; Max-Age=604800"})

    @staticmethod
    def current_user_from_email(email):
        with db_connection() as db:
            row = db.execute("SELECT email, name FROM users WHERE email = ?", (email,)).fetchone()
        return dict(row)


def main():
    initialize_database()
    host = os.environ.get("MARKETMESH_HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8767"))
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"MarketMesh running at http://{host}:{port}")
    print(f"Demo login: {DEMO_EMAIL} / {DEMO_PASSWORD}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
