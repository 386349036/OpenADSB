from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import re
import socket
import sqlite3
import subprocess
import threading
import time
from urllib.parse import parse_qs, urlsplit


DATABASE = Path(__file__).with_name("adsb-history.sqlite")
FRAME = re.compile(rb"\*([0-9a-fA-F]{14}|[0-9a-fA-F]{28});")
PAGE_SIZE = 100
ALLOWED_ORIGINS = {"http://127.0.0.1:8080", "http://localhost:8080"}
CONTROL_ORIGIN = "http://127.0.0.1:8769"
DUMP1090 = Path(__file__).with_name("dump1090.exe").resolve()
CONTROL_PAGE = Path(__file__).with_name("adsb-control.html")
control_lock = threading.Lock()
raw_connected = threading.Event()
online_lock = threading.Lock()
online_snapshot = (0, {})
STATION_CONFIG = Path(__file__).with_name("station.json")


def find_receiver(stop=False):
    command = (
        "$receiver = @(Get-Process -Name dump1090 -ErrorAction SilentlyContinue | "
        "Where-Object { $_.Path -eq $env:ADSB_RECEIVER_PATH }); "
    )
    command += (
        "if ($receiver) { $receiver | Stop-Process -ErrorAction Stop; "
        "$receiver | Wait-Process -Timeout 5 -ErrorAction SilentlyContinue }"
        if stop else "$receiver | ForEach-Object Id"
    )
    import os
    result = subprocess.run(
        ["pwsh.exe", "-NoProfile", "-NonInteractive", "-Command", command],
        env={**os.environ, "ADSB_RECEIVER_PATH": str(DUMP1090)},
        capture_output=True, text=True, check=True, timeout=10,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    return bool(result.stdout.strip())


def receiver_status():
    return {"running": find_receiver(), "connected": raw_connected.is_set()}


def control_receiver(action):
    with control_lock:
        if action in {"stop", "restart"}:
            find_receiver(stop=True)
        if action in {"start", "restart"} and not find_receiver():
            log_path = DUMP1090.with_name("receiver-control.log")
            with log_path.open("ab") as log:
                subprocess.Popen(
                    [str(DUMP1090), "--net", "--raw"], cwd=DUMP1090.parent,
                    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=log,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                )
        return receiver_status()


def online_traffic():
    global online_snapshot
    try:
        station = json.loads(STATION_CONFIG.read_text(encoding="utf-8-sig"))
        latitude = float(station["latitude"])
        longitude = float(station["longitude"])
        if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
            raise ValueError("Invalid station coordinates")
    except (OSError, ValueError, KeyError, TypeError):
        return {"ok": False, "reason": "station-unconfigured", "aircraft": []}
    online_url = f"https://api.adsb.lol/v2/lat/{latitude:g}/lon/{longitude:g}/dist/100"
    with online_lock:
        last_fetch, payload = online_snapshot
        if time.monotonic() - last_fetch < 30:
            return payload
        try:
            result = subprocess.run(
                ["pwsh.exe", "-NoProfile", "-NonInteractive", "-Command",
                 f"(Invoke-WebRequest -ErrorAction Stop -TimeoutSec 8 '{online_url}').Content"],
                capture_output=True, encoding="utf-8", check=True, timeout=11,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
            decoded = json.loads(result.stdout)
            aircraft = decoded["ac"]
            if not isinstance(aircraft, list):
                raise ValueError("Unexpected API response")
            payload = {"ok": True, "aircraft": aircraft}
        except (OSError, ValueError, KeyError, subprocess.SubprocessError):
            payload = {"ok": False, "aircraft": []}
        online_snapshot = (time.monotonic(), payload)
        return payload


def connect_database():
    return sqlite3.connect(DATABASE, timeout=5)


def collect():
    while True:
        try:
            with sqlite3.connect(DATABASE, timeout=5) as database:
                with socket.create_connection(("127.0.0.1", 30002), timeout=3) as stream:
                    stream.settimeout(None)
                    raw_connected.set()
                    with stream.makefile("rb") as records:
                        for line in records:
                            match = FRAME.fullmatch(line.strip())
                            if match:
                                with database:
                                    database.execute(
                                        "INSERT INTO messages (received, frame) VALUES (?, ?)",
                                        (time.time(), match[1].decode("ascii").upper()),
                                    )
        except OSError:
            pass
        finally:
            raw_connected.clear()
        time.sleep(2)


class HistoryHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        # The recorder is launched with pythonw, which has no stderr console.
        pass

    def do_GET(self):
        url = urlsplit(self.path)
        if url.path == "/control":
            page = CONTROL_PAGE.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(page)))
            self.end_headers()
            self.wfile.write(page)
            return
        if url.path == "/control/status":
            try:
                self.send_json(receiver_status())
            except (OSError, subprocess.SubprocessError):
                self.send_json({"error": "暂时无法读取接收程序状态。"}, status=503)
            return
        if url.path == "/online-aircraft":
            self.send_json(online_traffic())
            return
        if url.path != "/history":
            self.send_error(404)
            return
        query = parse_qs(url.query)
        try:
            start = float(query["start"][0])
            end = float(query["end"][0])
            page = int(query.get("page", ["1"])[0])
            if not (0 <= start < end <= 253402300799 and 1 <= page <= 1000000):
                raise ValueError("Invalid range")
        except (KeyError, ValueError, OverflowError):
            self.send_error(400)
            return

        with connect_database() as database:
            database.execute("BEGIN")
            count = database.execute(
                "SELECT COUNT(*) FROM messages WHERE received BETWEEN ? AND ?", (start, end)
            ).fetchone()[0]
            records = database.execute(
                """SELECT received, frame FROM messages WHERE received BETWEEN ? AND ?
                   ORDER BY received DESC, id DESC LIMIT ? OFFSET ?""",
                (start, end, PAGE_SIZE, (page - 1) * PAGE_SIZE),
            ).fetchall()
        self.send_json({
            "connected": raw_connected.is_set(),
            "total": count,
            "pageSize": PAGE_SIZE,
            "frames": [
                {"time": datetime.fromtimestamp(when).astimezone().isoformat(timespec="milliseconds"),
                 "df": int(frame[:2], 16) >> 3, "raw": frame}
                for when, frame in records
            ],
        })

    def do_POST(self):
        if self.headers.get("Origin") != CONTROL_ORIGIN:
            self.send_error(403)
            return
        actions = {"/control/start": "start", "/control/restart": "restart", "/control/stop": "stop"}
        action = actions.get(self.path)
        if not action:
            self.send_error(404)
            return
        try:
            self.send_json(control_receiver(action))
        except (OSError, subprocess.SubprocessError):
            self.send_json({"error": "操作失败。请检查接收程序是否被其他软件占用。"}, status=503)

    def send_json(self, payload, status=200):
        data = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        origin = self.headers.get("Origin")
        if origin in ALLOWED_ORIGINS:
            self.send_header("Access-Control-Allow-Origin", origin)
        self.send_header("Vary", "Origin")
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    with connect_database() as database:
        database.execute("PRAGMA journal_mode=WAL")
        database.execute("""CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY, received REAL NOT NULL, frame TEXT NOT NULL
        )""")
        database.execute("CREATE INDEX IF NOT EXISTS messages_received ON messages(received)")
    with ThreadingHTTPServer(("127.0.0.1", 8769), HistoryHandler) as server:
        threading.Thread(target=collect, daemon=True).start()
        server.serve_forever()
