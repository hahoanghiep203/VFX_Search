from __future__ import annotations

import csv
import io
import json
import os
import sqlite3
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
DB_PATH = Path(os.environ.get("SURVEY_DB_PATH", str(DATA_DIR / "survey_responses.sqlite3")))
MAX_BODY_BYTES = 8 * 1024 * 1024


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS survey_responses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            submitted_at TEXT NOT NULL,
            reviewer TEXT NOT NULL,
            answered_count INTEGER NOT NULL,
            case_count INTEGER NOT NULL,
            remote_addr TEXT,
            user_agent TEXT,
            payload_json TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS survey_case_answers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            response_id INTEGER NOT NULL,
            case_index INTEGER NOT NULL,
            query TEXT NOT NULL,
            target TEXT NOT NULL,
            best TEXT,
            comment TEXT,
            systems_json TEXT NOT NULL,
            system_scores_json TEXT NOT NULL DEFAULT '{}',
            FOREIGN KEY(response_id) REFERENCES survey_responses(id)
        )
        """
    )
    columns = {row[1] for row in conn.execute("PRAGMA table_info(survey_case_answers)").fetchall()}
    if "system_scores_json" not in columns:
        conn.execute("ALTER TABLE survey_case_answers ADD COLUMN system_scores_json TEXT NOT NULL DEFAULT '{}'")
    return conn


def answer_is_filled(answer: dict[str, Any]) -> bool:
    systems = answer.get("systems") or {}
    system_scores = answer.get("system_scores") or {}
    return bool(answer.get("best")) or bool(answer.get("comment")) or any(
        bool(value) for value in system_scores.values()
    ) or any(
        bool(v.get("selected")) or bool(v.get("top1")) or bool(v.get("top5"))
        for v in systems.values()
        if isinstance(v, dict)
    )


def normalize_payload(payload: dict[str, Any]) -> tuple[str, int, int]:
    reviewer = str(payload.get("reviewer") or "").strip()
    if not reviewer:
        raise ValueError("Reviewer name or ID is required.")
    cases = payload.get("cases")
    if not isinstance(cases, list) or not cases:
        raise ValueError("Survey payload has no cases.")
    answered_count = sum(1 for case in cases if answer_is_filled(case.get("answer") or {}))
    if answered_count == 0:
        raise ValueError("Please answer at least one case before submitting.")
    return reviewer, answered_count, len(cases)


def save_response(payload: dict[str, Any], remote_addr: str, user_agent: str) -> dict[str, Any]:
    reviewer, answered_count, case_count = normalize_payload(payload)
    payload["serverReceivedAt"] = utc_now()
    payload_json = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    with connect() as conn:
        cur = conn.execute(
            """
            INSERT INTO survey_responses
            (submitted_at, reviewer, answered_count, case_count, remote_addr, user_agent, payload_json)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (payload["serverReceivedAt"], reviewer, answered_count, case_count, remote_addr, user_agent, payload_json),
        )
        response_id = int(cur.lastrowid)
        rows = []
        for case in payload.get("cases", []):
            answer = case.get("answer") or {}
            if not answer_is_filled(answer):
                continue
            rows.append(
                (
                    response_id,
                    int(case.get("index") or 0),
                    str(case.get("query") or ""),
                    str(case.get("target") or ""),
                    str(answer.get("best") or ""),
                    str(answer.get("comment") or ""),
                    json.dumps(answer.get("systems") or {}, ensure_ascii=False, separators=(",", ":")),
                    json.dumps(answer.get("system_scores") or {}, ensure_ascii=False, separators=(",", ":")),
                )
            )
        conn.executemany(
            """
            INSERT INTO survey_case_answers
            (response_id, case_index, query, target, best, comment, systems_json, system_scores_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )
    return {"ok": True, "id": response_id, "answered": answered_count, "cases": case_count}


def response_rows() -> list[sqlite3.Row]:
    conn = connect()
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        """
        SELECT id, submitted_at, reviewer, answered_count, case_count, remote_addr, user_agent
        FROM survey_responses
        ORDER BY id DESC
        """
    ).fetchall()
    conn.close()
    return rows


def response_csv() -> str:
    conn = connect()
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        """
        SELECT r.id AS response_id, r.submitted_at, r.reviewer, a.case_index, a.query, a.target,
               a.best, a.comment, a.systems_json, a.system_scores_json
        FROM survey_responses r
        JOIN survey_case_answers a ON a.response_id = r.id
        ORDER BY r.id, a.case_index
        """
    ).fetchall()
    conn.close()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "response_id",
            "submitted_at",
            "reviewer",
            "case_index",
            "query",
            "target",
            "best",
            "comment",
            "systems_json",
            "system_scores_json",
        ]
    )
    for row in rows:
        writer.writerow([row[key] for key in row.keys()])
    return output.getvalue()


def site_version() -> dict[str, Any]:
    index_path = ROOT / "index.html"
    stat = index_path.stat()
    return {
        "ok": True,
        "version": f"{stat.st_mtime_ns}-{stat.st_size}",
        "mtime": stat.st_mtime,
        "size": stat.st_size,
    }


class SurveyHandler(SimpleHTTPRequestHandler):
    server_version = "VFXSurveyHTTP/1.0"

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def send_json(self, status: HTTPStatus, data: dict[str, Any]) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        super().end_headers()

    def do_POST(self) -> None:
        if self.path != "/api/responses":
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        try:
            length = int(self.headers.get("Content-Length") or "0")
        except ValueError:
            self.send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "Invalid Content-Length."})
            return
        if length <= 0 or length > MAX_BODY_BYTES:
            self.send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "Invalid request size."})
            return
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            if not isinstance(payload, dict):
                raise ValueError("Expected a JSON object.")
            result = save_response(
                payload,
                self.client_address[0] if self.client_address else "",
                self.headers.get("User-Agent", ""),
            )
        except (json.JSONDecodeError, ValueError) as exc:
            self.send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": str(exc)})
            return
        except Exception as exc:
            self.send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": f"Server error: {exc}"})
            return
        self.send_json(HTTPStatus.CREATED, result)

    def do_GET(self) -> None:
        if self.path.startswith("/api/site-version"):
            self.send_json(HTTPStatus.OK, site_version())
            return
        if self.path.startswith("/api/responses.csv"):
            body = response_csv().encode("utf-8-sig")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/csv; charset=utf-8")
            self.send_header("Content-Disposition", "attachment; filename=vfx_search_survey_responses.csv")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path.startswith("/api/responses"):
            self.send_json(HTTPStatus.OK, {"ok": True, "responses": [dict(row) for row in response_rows()]})
            return
        super().do_GET()


def main() -> None:
    connect().close()
    port = int(os.environ.get("SURVEY_PORT", "25565"))
    host = os.environ.get("SURVEY_HOST", "0.0.0.0")
    server = ThreadingHTTPServer((host, port), SurveyHandler)
    print(f"Serving survey at http://{host}:{port}")
    print(f"Saving responses to {DB_PATH}")
    print("Export collected answers from /api/responses.csv")
    server.serve_forever()


if __name__ == "__main__":
    main()
