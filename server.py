"""TURN'Y PC 서버 — 칠판(지금은 아이패드)에 그린 캐릭터를 받아 두고, 직원 화면과 나눈다.

켜는 방법: start_server.bat 더블클릭 (또는 이 폴더에서 `py server.py`)
끄는 방법: 검은 창에서 Ctrl+C, 또는 창 닫기

- Python에 기본으로 들어 있는 기능만 쓴다. 따로 설치할 것 없음.
- 그림은 이 PC의 메모리에만 둔다. 파일로 저장하지 않고, 인터넷으로 보내지 않는다.
  입장 처리하거나 서버를 끄면 사라진다.
- 번호 = 펜 번호 (11/5 결정: 펜 하나 = 진동벨 하나). 칠판 화면이 bell에 펜 번호를 담아 보낸다.
  같은 번호의 예전 캐릭터는 새 캐릭터로 바꾼다 (같은 펜으로 다시 그림 = 같은 아이).
  번호 없이 오면 1~20 중 비어 있는 번호를 순서대로 붙인다 (예비 기능).
- 캐릭터 하나는 30분 동안 있다 (11/5 결정). 처음 그린 시각(bornAt)부터 재고, 같은 펜으로 다시
  그려도 시간은 이어서 간다. 30분이 지나면 서버가 지운다 (모든 화면에서 사라진다).
- 시계는 '속도'를 곱해서 간다. 칠판 주소에 ?speed=10 을 붙여 열면 10배 빠르게 (시연용).
  속도를 바꿔도 이미 지난 시간은 그대로다.

주소
  /                칠판 화면: 그리는 화면 = 대기 화면 (app/index.html)
  /wall            직원 화면: 보기 + 캐릭터 2초 길게 눌러 입장 처리 (app/index.html?staff=1)
API (화면들이 쓴다)
  POST   /api/drawings         { id?, bell?, kind, image, sentAt } → { id, bell, bornAt }
                               id를 같이 보내면, 같은 id로 다시 보내도 한 번만 들어간다
  GET    /api/state?since=N    { boot, seq, vnow, speed, ids, items, gone } — items는 N보다 새 그림만,
                               gone은 최근 30초 동안 사라진 캐릭터와 이유 { id: "enter"|"expire"|"replace"|"clear" }
  DELETE /api/drawings/<id>    입장 처리(삭제)
  POST   /api/clear            전부 삭제
  POST   /api/settings         { speed } — 시계 속도 (1~120배)
"""

import json
import os
import posixpath
import secrets
import socket
import sys
import threading
import time
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlsplit

ROOT = os.path.dirname(os.path.abspath(__file__))
PORTS = range(8000, 8011)            # 8000이 쓰이고 있으면 8001, 8002 … 순서로 시도
SERVE_DIRS = ("/app/", "/convert/")  # 아이패드에 보여 줄 폴더 (.git, docs, samples는 보여 주지 않음)
MAX_BODY = 4 * 1024 * 1024           # 그림 한 장 최대 4MB
BELL_MAX = 20
KINDS = ("동물", "식물", "기타")
PNG_PREFIX = "data:image/png;base64,"

ID_CHARS = set("0123456789abcdef")
LIFE_MS = 30 * 60 * 1000             # 캐릭터 하나가 있는 시간: 30분 (11/5 결정)
SPEED_MAX = 120

lock = threading.Lock()
boot = secrets.token_hex(4)          # 서버를 다시 켜면 바뀐다 → 화면들이 처음부터 다시 받는다
seq = 0
next_bell = 1                        # 다음에 붙일 번호 (1 → 2 → … → 20 → 1)
drawings = {}                        # id → { id, bell, kind, image, sentAt, bornAt, seq }

# ---- 시계: 진짜 시간 × 속도. 속도를 바꾸는 순간을 기준점으로 다시 잡아서, 지난 시간이 튀지 않게 한다 ----
speed = 1.0
clock_real = time.time() * 1000      # 기준점 (진짜 시각, ms)
clock_virtual = clock_real           # 기준점에서의 시계 시각 (ms)


def vnow():
    """지금 시계 시각(ms). lock 안에서 부른다"""
    return clock_virtual + (time.time() * 1000 - clock_real) * speed


def set_speed(new_speed):
    global speed, clock_real, clock_virtual
    now = time.time() * 1000
    clock_virtual = clock_virtual + (now - clock_real) * speed
    clock_real = now
    speed = new_speed


# 최근에 사라진 캐릭터와 그 이유. 화면들이 '입장(걸어 나감)'과 '30분 끝(깜빡이며 사라짐)'을 구별하게 한다
GONE_KEEP_MS = 30 * 1000
recent_gone = {}                     # id → { "why": ..., "at": 진짜 시각(ms) }


def mark_gone(drawing_id, why):
    """lock 안에서 부른다"""
    recent_gone[drawing_id] = {"why": why, "at": time.time() * 1000}


def expire_old():
    """30분이 지난 캐릭터를 지운다. lock 안에서 부른다"""
    v = vnow()
    for k in [k for k, d in drawings.items() if v - d["bornAt"] >= LIFE_MS]:
        print("  → %d번 30분이 지나 사라짐" % drawings[k]["bell"])
        del drawings[k]
        mark_gone(k, "expire")
    now = time.time() * 1000
    for k in [k for k, g in recent_gone.items() if now - g["at"] > GONE_KEEP_MS]:
        del recent_gone[k]


def take_bell():
    """next_bell부터 순서대로 비어 있는 번호를 고른다. 20개가 모두 쓰이면 None. lock 안에서 부른다"""
    global next_bell
    used = {d["bell"] for d in drawings.values()}
    for i in range(BELL_MAX):
        bell = (next_bell - 1 + i) % BELL_MAX + 1
        if bell not in used:
            next_bell = bell % BELL_MAX + 1
            return bell
    return None


class Handler(SimpleHTTPRequestHandler):
    # 윈도우는 .js 종류를 잘못 알려 줄 때가 있어서 직접 정해 둔다
    extensions_map = {
        ".html": "text/html; charset=utf-8",
        ".js": "text/javascript; charset=utf-8",
        ".css": "text/css; charset=utf-8",
        ".json": "application/json; charset=utf-8",
        ".png": "image/png",
        ".svg": "image/svg+xml",
        "": "application/octet-stream",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    # 아이패드가 옛날 파일을 기억하지 않게 한다 (고친 뒤 새로고침만 하면 바로 반영)
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    # 대기 화면이 0.7초마다 묻는 요청은 창에 찍지 않는다
    def log_message(self, fmt, *args):
        if self.path.startswith("/api/state"):
            return
        sys.stderr.write("%s  %s\n" % (time.strftime("%H:%M:%S"), fmt % args))

    # ---- 보내기 도우미 ----
    def send_json(self, data, status=HTTPStatus.OK):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_error_json(self, status, message):
        self.send_json({"error": message}, status)

    def read_json(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0 or length > MAX_BODY:
            return None
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return None

    # app/, convert/ 안의 파일만 보여 준다. '../' 같은 길로 다른 폴더를 여는 것도 막는다
    def is_public(self, path):
        clean = posixpath.normpath(unquote(path))
        return (clean + "/").startswith(SERVE_DIRS)

    # ---- GET ----
    def do_GET(self):
        url = urlsplit(self.path)
        if url.path == "/":
            return self.redirect("/app/" + ("?" + url.query if url.query else ""))  # ?speed=10 등은 그대로 넘긴다
        if url.path in ("/wall", "/wall/"):
            return self.redirect("/app/?staff=1" + ("&" + url.query if url.query else ""))
        if url.path == "/api/state":
            return self.api_state(url)
        if self.is_public(url.path):
            return super().do_GET()
        self.send_error(HTTPStatus.NOT_FOUND)

    def do_HEAD(self):
        if self.is_public(urlsplit(self.path).path):
            return super().do_HEAD()
        self.send_error(HTTPStatus.NOT_FOUND)

    def redirect(self, to):
        self.send_response(HTTPStatus.FOUND)
        self.send_header("Location", to)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def api_state(self, url):
        try:
            since = int(parse_qs(url.query).get("since", ["0"])[0])
        except ValueError:
            since = 0
        with lock:
            expire_old()
            ordered = sorted(drawings.values(), key=lambda d: d["seq"])
            data = {
                "boot": boot,
                "seq": seq,
                "vnow": vnow(),
                "speed": speed,
                "ids": [d["id"] for d in ordered],
                "items": [d for d in ordered if d["seq"] > since],
                "gone": {k: g["why"] for k, g in recent_gone.items()},
            }
        self.send_json(data)

    # ---- POST ----
    def do_POST(self):
        path = urlsplit(self.path).path
        if path == "/api/drawings":
            return self.api_add()
        if path == "/api/clear":
            with lock:
                for k in list(drawings):
                    mark_gone(k, "clear")
                drawings.clear()
            print("  → 전부 삭제")
            return self.send_json({"ok": True})
        if path == "/api/settings":
            data = self.read_json()
            new_speed = data.get("speed") if isinstance(data, dict) else None
            if not isinstance(new_speed, (int, float)) or not 1 <= new_speed <= SPEED_MAX:
                return self.send_error_json(HTTPStatus.BAD_REQUEST, "speed는 1~%d" % SPEED_MAX)
            with lock:
                changed = new_speed != speed
                set_speed(float(new_speed))
            if changed:
                print("  → 시계 속도 %g배%s" % (new_speed, " (시연용 빠르게 보기)" if new_speed > 1 else ""))
            return self.send_json({"speed": new_speed})
        self.send_error_json(HTTPStatus.NOT_FOUND, "없는 주소")

    def api_add(self):
        global seq
        data = self.read_json()
        if not isinstance(data, dict):
            return self.send_error_json(HTTPStatus.BAD_REQUEST, "그림 데이터를 읽을 수 없음 (4MB 이하)")
        client_id = data.get("id")
        bell = data.get("bell")
        kind = data.get("kind")
        image = data.get("image")
        sent_at = data.get("sentAt")
        if client_id is not None and not (
            isinstance(client_id, str) and 8 <= len(client_id) <= 32 and set(client_id) <= ID_CHARS
        ):
            return self.send_error_json(HTTPStatus.BAD_REQUEST, "id가 올바르지 않음")
        if bell is not None and (not isinstance(bell, int) or not 1 <= bell <= BELL_MAX):
            return self.send_error_json(HTTPStatus.BAD_REQUEST, "벨 번호는 1~%d" % BELL_MAX)
        if kind not in KINDS:
            kind = "기타"
        if not isinstance(image, str) or not image.startswith(PNG_PREFIX):
            return self.send_error_json(HTTPStatus.BAD_REQUEST, "PNG 그림이 아님")
        if not isinstance(sent_at, (int, float)):
            sent_at = int(time.time() * 1000)
        with lock:
            expire_old()
            # 같은 id로 다시 온 것(앱이 응답을 못 받아 다시 보냄)이면 한 번만 넣는다
            if client_id and client_id in drawings:
                same = drawings[client_id]
                return self.send_json({"id": same["id"], "bell": same["bell"], "bornAt": same["bornAt"]})
            born_at = vnow()
            if bell is None:
                bell = take_bell()  # 번호 없이 온 경우만 (예비)
                if bell is None:
                    return self.send_error_json(HTTPStatus.CONFLICT, "대기 인원이 가득 찼어요 (%d명)" % BELL_MAX)
            else:
                # 펜 번호: 같은 번호(같은 펜 = 같은 아이)의 예전 캐릭터는 지우고, 30분 시간은 이어서 간다
                for old in [k for k, d in drawings.items() if d["bell"] == bell]:
                    born_at = min(born_at, drawings[old]["bornAt"])
                    del drawings[old]
                    mark_gone(old, "replace")
            seq += 1
            new_id = client_id or secrets.token_hex(8)
            drawings[new_id] = {
                "id": new_id, "bell": bell, "kind": kind, "image": image,
                "sentAt": sent_at, "bornAt": born_at, "seq": seq,
            }
            count = len(drawings)
        print("  → %d번 캐릭터 받음 (%s, %dKB) · 지금 %d명 대기" % (bell, kind, len(image) // 1024, count))
        self.send_json({"id": new_id, "bell": bell, "bornAt": born_at})

    # ---- DELETE ----
    def do_DELETE(self):
        path = urlsplit(self.path).path
        if not path.startswith("/api/drawings/"):
            return self.send_error_json(HTTPStatus.NOT_FOUND, "없는 주소")
        target = path.rsplit("/", 1)[-1]
        with lock:
            gone = drawings.pop(target, None)
            if gone:
                mark_gone(target, "enter")  # 입장: 화면들에서 오른쪽으로 걸어 나간다
            count = len(drawings)
        if gone:
            print("  → %d번 입장 처리(삭제) · 지금 %d명 대기" % (gone["bell"], count))
        self.send_json({"ok": True})


def lan_addresses():
    """이 PC의 와이파이(같은 네트워크) 주소들. 보통 192.168.x.x 또는 10.x.x.x"""
    found = []
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))  # 실제로 보내지는 않는다. 주소만 알아낸다
        found.append(s.getsockname()[0])
        s.close()
    except OSError:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            found.append(info[4][0])
    except OSError:
        pass
    result = []
    for ip in found:
        if not ip.startswith("127.") and ip not in result:
            result.append(ip)
    return result


def main():
    try:
        sys.stdout.reconfigure(errors="replace", line_buffering=True)
        sys.stderr.reconfigure(errors="replace", line_buffering=True)
    except AttributeError:
        pass

    server = None
    for port in PORTS:
        try:
            server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
            break
        except OSError:
            continue
    if server is None:
        print("서버를 켤 수 없어요: 8000~8010번 포트가 모두 쓰이고 있어요. 열려 있는 서버 창을 닫고 다시 켜 주세요.")
        return
    server.daemon_threads = True
    port = server.server_address[1]

    print("=" * 60)
    print(" TURN'Y PC 서버가 켜졌어요 (끄려면 이 창에서 Ctrl+C)")
    print("=" * 60)
    addrs = lan_addresses()
    if not addrs:
        print(" 와이파이 주소를 찾지 못했어요. 와이파이에 연결됐는지 확인해 주세요.")
    for ip in addrs:
        print(" 칠판(아이패드)에서 열 주소:  http://%s:%d" % (ip, port))
        print("   (직원용 입장 처리 화면:   http://%s:%d/wall)" % (ip, port))
        print("-" * 60)
    if len(addrs) > 1:
        print(" 주소가 여러 개면 와이파이 주소(보통 192.168.로 시작)를 쓰세요.")
    print(" 이 PC에서 바로 보기:  http://localhost:%d" % port)
    print(" 시연용 빠르게 보기(10배, 30분 → 3분):  칠판 주소 끝에 /?speed=10")
    print(" 처음 켤 때 'Windows 방화벽' 창이 뜨면 [허용]을 눌러 주세요.")
    print(" 그림은 메모리에만 있어요. 이 창을 닫으면 모두 사라져요.")
    print("=" * 60)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n서버를 껐어요.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
