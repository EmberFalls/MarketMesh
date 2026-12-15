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
import numpy as np
import pandas as pd

from marketmesh.data_manager import StockDataManager
from marketmesh.graph_algorithms import GraphAlgorithms
from marketmesh.graph_engine import StockGraph
from marketmesh.relationship import RelationshipAnalyzer
from marketmesh.stress_test import GraphStressTester
from marketmesh.walk_analysis import WalkAnalyzer
from marketmesh.recurrence import RecurrenceSolver
from marketmesh.modular import ModularArithmeticEngine
from marketmesh.uncertainty import BlockBootstrapCorrelation
from marketmesh.correlation_graphs import path_correlation_bound, realize_threshold_graph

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
    edge_list = list(graph.edges())
    return {
        "stocks": stocks,
        "dates": [str(prices.index.min().date()), str(prices.index.max().date())],
        "alignedDates": len(prices), "observations": len(returns),
        "vertices": graph.number_of_nodes(), "edges": graph.number_of_edges(),
        "components": components,
        "degrees": [{"stock": stock, "degree": degrees[stock]} for stock in sorted(stocks, key=lambda x: (-degrees[x], x))],
        "pairs": pairs, "correlations": corr_rows,
        "adjacency": [[int(graph.has_edge(left, right)) for right in stocks] for left in stocks],
        "edgeLabels": [f"e{i + 1}: {left}-{right}" for i, (left, right) in enumerate(edge_list)],
        "incidence": [[int(symbol in edge) for edge in edge_list] for symbol in stocks],
        "cycles": GraphAlgorithms.cycles(graph),
        "euler": {"path": euler["has_path"], "circuit": euler["has_circuit"], "odd": euler["odd_vertices"]},
        "tree": GraphAlgorithms.is_tree(graph),
        "bfs": GraphAlgorithms.bfs(graph, stocks[0]),
        "shortestPath": GraphAlgorithms.shortest_path(graph, stocks[0], stocks[1]),
    }


def load_return_frame(payload: dict):
    dataset = payload.get("dataset", "extended")
    if dataset not in {"extended", "classroom"}:
        raise ValueError("Choose a supported dataset.")
    data_dir = ROOT / "data" / ("extended" if dataset == "extended" else "")
    manager = StockDataManager(data_dir)
    available = manager.available_stocks()
    stocks = list(dict.fromkeys(symbol for symbol in payload.get("stocks", available) if symbol in available))
    if len(stocks) < 2:
        raise ValueError("Choose at least two available stocks.")
    if len(stocks) > 30:
        raise ValueError("Choose at most 30 stocks for these analyses.")
    prices = manager.align_close_prices(stocks, payload.get("start") or None, payload.get("end") or None)
    returns = manager.calculate_returns(prices)
    if len(returns) < 2:
        raise ValueError("Not enough overlapping trading dates. Choose a broader period.")
    return stocks, prices, returns


def _graph_summary(stocks, returns, threshold, include_negative=False):
    correlations = RelationshipAnalyzer.correlation_matrix(returns)
    graph = StockGraph().build_graph(stocks, correlations, float(threshold), include_negative)
    groups = list(nx.connected_components(graph))
    return correlations, graph, {
        "vertices": graph.number_of_nodes(), "edges": graph.number_of_edges(),
        "components": len(groups), "largestComponent": max(map(len, groups), default=0),
    }


def threshold_sweep(payload: dict) -> dict:
    stocks, prices, returns = load_return_frame(payload)
    include_negative = bool(payload.get("includeNegative", False))
    values = sorted(set([round(i / 10, 2) for i in range(1, 10)] + [round(float(payload.get("threshold", .5)), 2)]))
    rows = []
    for threshold in values:
        _, _, summary = _graph_summary(stocks, returns, threshold, include_negative)
        rows.append({"threshold": threshold, **summary})
    return {"thresholds": rows, "observations": len(returns), "dates": [str(returns.index.min().date()), str(returns.index.max().date())]}


def rolling_windows(payload: dict) -> dict:
    stocks, prices, returns = load_return_frame(payload)
    window = int(payload.get("window", 60))
    step = int(payload.get("step", max(1, window // 4)))
    if not 20 <= window <= 1000 or step < 1 or step > window:
        raise ValueError("Use a window from 20–1000 observations and a step from 1 to the window size.")
    if len(returns) < window:
        raise ValueError(f"The selected period has {len(returns)} returns. Choose a window of at most that size.")
    threshold = float(payload.get("threshold", .5))
    include_negative = bool(payload.get("includeNegative", False))
    rows = []
    for start in range(0, len(returns) - window + 1, step):
        chunk = returns.iloc[start:start + window]
        _, _, summary = _graph_summary(stocks, chunk, threshold, include_negative)
        rows.append({"start": str(chunk.index[0].date()), "end": str(chunk.index[-1].date()), **summary})
    return {"windows": rows, "window": window, "step": step, "threshold": threshold, "observations": len(returns)}


def uncertainty_analysis(payload: dict) -> dict:
    stocks, prices, returns = load_return_frame(payload)
    if len(stocks) > 15:
        raise ValueError("Select at most 15 stocks to keep this exploratory resampling responsive.")
    replicates = int(payload.get("replicates", 200))
    block_length = int(payload.get("blockLength", 5))
    level = float(payload.get("confidence", .95))
    result = BlockBootstrapCorrelation.estimate(
        returns, threshold=float(payload.get("threshold", .5)),
        include_negative=bool(payload.get("includeNegative", False)),
        bootstrap_replicates=replicates, block_length=block_length,
        confidence_level=level, random_state=0,
    )
    rows = []
    for row in result.edge_table().to_dict(orient="records"):
        rows.append({key: (None if pd.isna(value) else float(value) if isinstance(value, (np.floating, float)) else value)
                     for key, value in row.items()})
    certain, possible = result.graphs()
    return {"rows": rows, "observations": result.observations, "replicates": result.bootstrap_replicates,
            "blockLength": result.block_length, "confidence": result.confidence_level,
            "simultaneousCriticalValue": result.simultaneous_critical_value,
            "certainEdges": certain.number_of_edges(), "possibleEdges": possible.number_of_edges(),
            "warning": "Exploratory circular-block bootstrap bands. Coverage is not validated for all return processes and must not be treated as research-grade confidence intervals."}


def walk_analysis(payload: dict) -> dict:
    data = analyze(payload)
    graph = nx.Graph()
    graph.add_nodes_from(data["stocks"])
    graph.add_edges_from((edge["source"], edge["target"]) for edge in data["pairs"])
    source, target = payload.get("source"), payload.get("target")
    maximum = int(payload.get("maxLength", 5))
    if not source or not target:
        raise ValueError("Choose a source and target company.")
    if maximum < 0 or maximum > 8:
        raise ValueError("Walk length must be between 0 and 8.")
    sequence = WalkAnalyzer(graph).count_walks(source, target, maximum)
    return {"source": source, "target": target, "counts": sequence,
            "polynomial": " + ".join(f"{count}x^{i}" for i, count in enumerate(sequence) if count) or "0",
            "note": "Counts use powers of the binary adjacency matrix. This is a finite walk sequence, not a closed-form generating function."}


def return_state_analysis(payload: dict) -> dict:
    stocks, prices, returns = load_return_frame(payload)
    symbol = payload.get("stock")
    if symbol not in returns:
        raise ValueError("Choose a company from the selected stock list.")
    tolerance = float(payload.get("neutralBand", 0.0))
    if not 0 <= tolerance <= .1:
        raise ValueError("Neutral band must be between 0 and 10%.")
    values = returns[symbol].to_numpy(dtype=float)
    states = ["Up" if value > tolerance else "Down" if value < -tolerance else "Flat" for value in values]
    labels = ["Up", "Down", "Flat"]
    counts = {source: {target: 0 for target in labels} for source in labels}
    for source, target in zip(states, states[1:]):
        counts[source][target] += 1
    probabilities = {source: ({target: counts[source][target] / sum(counts[source].values()) for target in labels}
                              if sum(counts[source].values()) else {target: None for target in labels}) for source in labels}
    runs = []
    if states:
        last, length = states[0], 1
        for state in states[1:]:
            if state == last: length += 1
            else: runs.append({"state": last, "length": length}); last, length = state, 1
        runs.append({"state": last, "length": length})
    return {"stock": symbol, "observations": len(states), "labels": labels, "counts": counts,
            "probabilities": probabilities, "longestRun": max(runs, key=lambda item: item["length"], default=None),
            "runs": runs, "warning": "Descriptive transitions in the selected historical sample. They do not establish a predictive Markov model."}


def portfolio_analysis(payload: dict) -> dict:
    stocks, prices, returns = load_return_frame(payload)
    if len(stocks) > 15:
        raise ValueError("Choose at most 15 stocks for the portfolio comparison.")
    supplied = payload.get("weights")
    if supplied is None:
        raw_weights = np.ones(len(stocks), dtype=float)
    elif isinstance(supplied, dict):
        try:
            raw_weights = np.array([float(supplied[symbol]) for symbol in stocks], dtype=float)
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError("Enter one numeric weight for each selected company.") from exc
    else:
        raw_weights = np.array(supplied, dtype=float)
    if raw_weights.size != len(stocks) or not np.isfinite(raw_weights).all() or (raw_weights < 0).any() or raw_weights.sum() <= 0:
        raise ValueError("Weights must be nonnegative, finite, and have a positive total.")
    weights = raw_weights / raw_weights.sum()
    risk_free = float(payload.get("riskFreeRate", 0.0))
    if not -0.05 <= risk_free <= 0.20:
        raise ValueError("Annual risk-free assumption must be between -5% and 20%.")

    def stats(series):
        values = np.asarray(series, dtype=float)
        wealth = np.cumprod(1 + values)
        n = len(values)
        total_return = float(wealth[-1] - 1)
        annual_return = float(wealth[-1] ** (252 / n) - 1) if wealth[-1] > 0 else -1.0
        volatility = float(np.std(values, ddof=1) * np.sqrt(252)) if n > 1 else 0.0
        daily_rf = (1 + risk_free) ** (1 / 252) - 1
        excess = values - daily_rf
        downside = np.minimum(excess, 0)
        downside_deviation = float(np.sqrt(np.mean(downside ** 2)) * np.sqrt(252))
        q05 = float(np.quantile(values, .05))
        peak = np.maximum.accumulate(np.concatenate(([1.0], wealth)))[1:]
        max_drawdown = float(np.min(wealth / peak - 1)) if n else 0.0
        return {"cumulativeReturn": total_return, "annualizedReturn": annual_return,
                "annualizedVolatility": volatility, "maximumDrawdown": max_drawdown,
                "sharpe": float(np.mean(excess) * np.sqrt(252) / (np.std(values, ddof=1) or 1)) if n > 1 else None,
                "sortino": float(np.mean(excess) * 252 / downside_deviation) if downside_deviation > 0 else None,
                "dailyVaR95": -q05, "dailyCVaR95": -float(np.mean(values[values <= q05]))}

    portfolio_returns = returns.mul(weights, axis=1).sum(axis=1)
    equal_returns = returns.mean(axis=1)
    correlation = returns.corr()
    return {"stocks": stocks, "weights": {symbol: float(weight) for symbol, weight in zip(stocks, weights)},
            "portfolio": stats(portfolio_returns), "equalWeight": stats(equal_returns),
            "assetCorrelations": [{"stock": symbol, **{other: (None if pd.isna(correlation.loc[symbol, other]) else float(correlation.loc[symbol, other])) for other in stocks}} for symbol in stocks],
            "observations": len(returns), "dates": [str(returns.index.min().date()), str(returns.index.max().date())],
            "riskFreeRate": risk_free,
            "warning": "Historical portfolio analysis only. Results depend on the selected dates and weights and do not predict future returns or recommend a security or allocation."}


def math_calculation(payload: dict) -> dict:
    kind = payload.get("kind")
    if kind == "recurrence":
        if payload.get("order") == 1:
            result = RecurrenceSolver.describe_first_order(int(payload["c1"]), int(payload.get("constant", 0)), int(payload["a0"]), int(payload["terms"]))
        else:
            result = RecurrenceSolver.describe(int(payload["c1"]), int(payload["c2"]), int(payload.get("constant", 0)), int(payload["a0"]), int(payload["a1"]), int(payload["terms"]))
        return result
    if kind == "crt":
        result, modulus, details = ModularArithmeticEngine.chinese_remainder(payload["residues"], payload["moduli"])
        return {"solution": result, "modulus": modulus, "details": details}
    if kind == "gcd":
        value, steps = ModularArithmeticEngine.gcd(int(payload["a"]), int(payload["b"]))
        return {"gcd": value, "steps": steps}
    if kind == "extended-gcd":
        value, x, y = ModularArithmeticEngine.extended_gcd(int(payload["a"]), int(payload["b"]))
        return {"gcd": value, "x": x, "y": y, "identity": f"{payload['a']}×{x} + {payload['b']}×{y} = {value}"}
    if kind == "inverse":
        value = ModularArithmeticEngine.modular_inverse(int(payload["a"]), int(payload["modulus"]))
        return {"inverse": value, "message": "No inverse exists because the value and modulus are not coprime." if value is None else f"{payload['a']} × {value} ≡ 1 (mod {payload['modulus']})"}
    if kind == "prime":
        value = int(payload["a"])
        return {"value": value, "prime": ModularArithmeticEngine.is_prime(value), "factorization": ModularArithmeticEngine.prime_factorization(value) if value > 0 else None}
    if kind == "factor":
        value = int(payload["a"])
        return {"value": value, "factorization": ModularArithmeticEngine.prime_factorization(value)}
    if kind == "phi":
        value = int(payload["a"])
        return {"value": value, "phi": ModularArithmeticEngine.phi(value), "factors": ModularArithmeticEngine.prime_factorization(value)}
    if kind == "power":
        value, steps = ModularArithmeticEngine.modular_power_trace(int(payload["a"]), int(payload["exponent"]), int(payload["modulus"]))
        return {"value": value, "steps": steps}
    if kind == "fermat":
        a, prime = int(payload["a"]), int(payload["modulus"])
        return {"value": ModularArithmeticEngine.fermat_demo(a, prime), "expression": f"{a}^({prime}-1) mod {prime}"}
    if kind == "congruence":
        a, b, modulus = int(payload["a"]), int(payload["b"]), int(payload["modulus"])
        return {"solutions": ModularArithmeticEngine.solve_congruence(a, b, modulus), "expression": f"{a}x ≡ {b} (mod {modulus})"}
    raise ValueError("Choose a supported mathematics calculation.")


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
            if route == "/api/threshold-sweep":
                self.json_response(threshold_sweep(payload))
                return
            if route == "/api/rolling-windows":
                self.json_response(rolling_windows(payload))
                return
            if route == "/api/edge-uncertainty":
                self.json_response(uncertainty_analysis(payload))
                return
            if route == "/api/walks":
                self.json_response(walk_analysis(payload))
                return
            if route == "/api/return-states":
                self.json_response(return_state_analysis(payload))
                return
            if route == "/api/portfolio-analysis":
                self.json_response(portfolio_analysis(payload))
                return
            if route == "/api/math":
                self.json_response(math_calculation(payload))
                return
            if route == "/api/path-bound":
                self.json_response(path_correlation_bound(payload.get("threshold", .7), payload.get("length", 2)))
                return
            if route == "/api/graph-feasibility":
                self.json_response(realize_threshold_graph(payload.get("nodes", []), payload.get("edges", []), payload.get("threshold", .5)))
                return
            if route == "/api/stress-test":
                data = analyze(payload)
                graph = nx.Graph()
                graph.add_nodes_from(data["stocks"])
                graph.add_edges_from((edge["source"], edge["target"]) for edge in data["pairs"])
                mode = payload.get("mode")
                subject = payload.get("subject")
                if mode == "vertex" and subject in graph:
                    result = GraphStressTester.remove_node(graph, subject, data["stocks"][0])
                elif mode == "edge" and isinstance(subject, list) and len(subject) == 2 and graph.has_edge(*subject):
                    result = GraphStressTester.remove_edge(graph, subject[0], subject[1], data["stocks"][0])
                else:
                    raise ValueError("Choose an existing company or relationship to remove.")
                self.json_response({"before": result["before"], "after": result["after"]})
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
