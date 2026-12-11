"""TURN'Y PC 서버 — 칠판(지금은 아이패드)에 그린 캐릭터를 받아 두고, 직원 화면과 나눈다.

켜는 방법: start_server.bat 더블클릭 (또는 이 폴더에서 `py server.py`)
끄는 방법: 검은 창에서 Ctrl+C, 또는 창 닫기

- Python에 기본으로 들어 있는 기능만 쓴다. 따로 설치할 것 없음.
- 그림은 이 PC의 메모리에만 둔다. 파일로 저장하지 않는다. 입장 처리하거나 서버를 끄면 사라진다.
- 인터넷으로 보내는 것은 'AI 색칠'(/api/colorize) 하나뿐이다 (11/23 팀 결정: 색칠을 위해
  Google Gemini로 보내도 된다). 그림은 보내고 받은 뒤 바로 버린다 (다듬은 결과는 캐릭터 그림으로 메모리에만).
  키는 .env 파일의 GEMINI_API_KEY에서 읽는다 (앱 코드에는 넣지 않는다).
  칠판에서 쓰려면 칠판 코드(.env의 BOARD_CODE, 없으면 켤 때마다 새로)가 맞아야 한다.
  보내는 것은 정해진 문장 + 선 그림(PNG)뿐이다. 순번·펜 번호·id는 보내지 않는다.
  AI 색칠 켜짐/꺼짐은 .env의 AI_COLORIZE=on|off로 정한다 (없으면 on, 서버를 켤 때 읽음, 12/9). 꺼져 있으면 아무것도 보내지 않는다.
- 그림 인식(DoodleNet)은 12/5에 없앴다. 인터넷이 없어도 AI 색칠 말고는 다 동작한다.
- 순번(ticket, 대기 번호, 12/3 멘토링): 펜이 처음 닿은 순간 칠판이 /api/ticket으로 받아 간다. 1, 2, 3…
  서버를 다시 켜기 전까지 이어지고, 날짜가 바뀐 뒤 기다리는 캐릭터가 없으면 1부터 다시 시작한다.
  줄 순서(가로 줄·곧 차례 칸, 앞으로 호출)는 순번 순서.
- 펜 번호(bell) = 진동벨 구별용 (11/5 결정: 펜 하나 = 진동벨 하나). 칠판 화면이 bell에 펜 번호를 담아 보낸다.
  같은 펜 번호의 예전 캐릭터는 새 캐릭터로 바꾼다 (같은 펜으로 다시 그림 = 같은 아이 → 순번도 그대로).
  번호 없이 오면 1~20 중 비어 있는 번호를 순서대로 붙인다 (예비 기능).
- 캐릭터 하나는 30분 동안 있다 (11/5 결정). 캐릭터가 된 순간(서버가 받은 순간, bornAt, 12/9)부터 재고
  (그리는 동안은 시간이 가지 않음), 같은 펜으로 다시 그려도 시간은 이어서 간다. 30분이 지나면 서버가 지운다.
- 시계는 '속도'를 곱해서 간다. 서버를 켜면 DEFAULT_SPEED(30배, 30분 → 1분, 시연용)로 시작한다 (12/9).
  칠판·직원 화면은 이 시계 하나만 따른다. 속도는 DEFAULT_SPEED로 고정 (12/9), 칠판 주소 ?speed=N으로만
  바꾸고, 이 PC이거나 칠판 코드가 맞을 때만 바뀐다. 속도를 바꿔도 이미 지난 시간은 그대로다.

주소
  /                칠판 화면: 그리는 화면 = 대기 화면 (app/index.html)
  /wall            직원 화면: 보기 + 캐릭터 2초 길게 눌러 입장 처리 (app/index.html?staff=1)
API (화면들이 쓴다)
  POST   /api/ticket           → { ticket, at } 순번 하나 받기 (at = 받은 시각, 서버 시계)
  POST   /api/drawings         { id?, bell?, ticket?, kind, image, sentAt } → { id, bell, ticket, bornAt }
                               id를 같이 보내면, 같은 id로 다시 보내도 한 번만 들어간다
  GET    /api/state?since=N    { boot, seq, vnow, speed, ai, ids, items, gone, bells, called } — items는 N보다 새 그림만,
                               bells는 지금 사용 중인 펜 번호들 (캐릭터가 화면에 있는 펜),
                               gone은 최근 30초 동안 사라진 캐릭터와 이유 { id: "enter"|"expire"|"replace"|"clear" }
  DELETE /api/drawings/<id>    { code? } 입장 처리(삭제) — 이 PC이거나 칠판 코드가 맞을 때만 (12/8)
  POST   /api/drawings/<id>/call   { called: true|false, code? } 호출 / 호출 취소 — 이 PC이거나 칠판 코드 (12/8)
                               called는 /api/state의 called { id: 호출한 시각 }으로 모든 화면에 알린다
  POST   /api/clear            { code? } 전부 삭제 — 이 PC이거나 칠판 코드가 맞을 때만
  POST   /api/settings         { speed, code? } — 시계 속도 (1~120배, 이 PC이거나 칠판 코드). AI 색칠은 .env로만 (12/9)
                               { bg, code? } — 배경 (sea/meadow/snow/space/white, 이 PC이거나 칠판 코드, 12/11).
                               /api/state의 bg로 모든 화면에 알린다. 서버를 켜면 .env의 BG_DEFAULT, 없으면 white
  POST   /api/check            { code? } → { ok } — 관리자 화면: 이 PC이거나 칠판 코드가 맞는지 (12/9)
  POST   /api/colorize         { id, code, image: PNG, label? } → { image, ms, model, text } — AI 색칠
                               칠판 코드 + 그림당 한 번 + 1분·하루 한도. 이 PC의 시험 페이지는 code·id 없이도 됨
                               id가 있으면 같은 그림을 글자 모델에도 동시에 보내 움직임(walk/fly/swim/other)을 받는다 (12/10).
                               받은 움직임은 그 캐릭터의 motion에 넣고 seq를 올려서 /api/state items로 모든 화면에 알린다
  POST   /api/drawings/<id>/image  { code, image } — AI 색칠 그림으로 바꿈 (rev가 올라가서 다른 화면도 바뀜)
"""

import json
import os
import posixpath
import secrets
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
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
CODE_HINT = "서버 창에 나온 칠판 코드를 넣어 주세요"  # 관리자 화면에서 코드가 틀렸을 때 안내 (12/9)
DEFAULT_SPEED = 30                   # 서버를 켜면 이 속도 (시연용: 30분 → 1분, 12/9). 보통 속도로 쓰려면 1

# AI 색칠 켜짐/꺼짐: .env의 AI_COLORIZE=on|off (없으면 on). 서버를 켤 때 읽는다 (12/9, 화면에서는 못 바꿈)
ai_enabled = True  # 아래 read_env 뒤에서 .env 값으로 정한다


def ai_state():
    return "켜짐" if ai_enabled else "꺼짐"

lock = threading.Lock()
boot = secrets.token_hex(4)          # 서버를 다시 켜면 바뀐다 → 화면들이 처음부터 다시 받는다
seq = 0
next_bell = 1                        # 다음에 붙일 번호 (1 → 2 → … → 20 → 1)
drawings = {}                        # id → { id, bell, ticket, kind, image, sentAt, bornAt, seq }

# ---- 순번(대기 번호, 12/3 멘토링: 가장 중요한 기능) ----
TICKET_MAX = 9999
next_ticket = 1
ticket_day = time.strftime("%Y-%m-%d")  # 이 날짜의 순번. 날짜가 바뀌고 기다리는 캐릭터가 없으면 1부터

# ---- 시계: 진짜 시간 × 속도. 속도를 바꾸는 순간을 기준점으로 다시 잡아서, 지난 시간이 튀지 않게 한다 ----
speed = float(DEFAULT_SPEED)
clock_real = time.time() * 1000      # 기준점 (진짜 시각, ms)
clock_virtual = clock_real           # 기준점에서의 시계 시각 (ms)


def vnow():
    """지금 시계 시각(ms). lock 안에서 부른다"""
    return clock_virtual + (time.time() * 1000 - clock_real) * speed


def speed_text():
    if speed == 1:
        return "시계 속도 1배 (보통)"
    return "시계 속도 %g배 (30분 → %s, 시연용)" % (speed, ("%g초" % (1800 / speed)) if 1800 / speed < 60 else ("%g분" % round(30 / speed, 1)))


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
    """30분이 지난 캐릭터를 지운다. 호출 중이면 [입장] 전까지 남긴다 (12/9). lock 안에서 부른다"""
    v = vnow()
    for k in [k for k, d in drawings.items() if v - d["bornAt"] >= LIFE_MS and not d.get("calledAt")]:
        print("  → %s 30분이 지나 사라짐" % who(drawings[k]))
        del drawings[k]
        mark_gone(k, "expire")
    now = time.time() * 1000
    for k in [k for k, g in recent_gone.items() if now - g["at"] > GONE_KEEP_MS]:
        del recent_gone[k]


def who(d):
    """서버 창 기록용: '순번 12 (3번 펜)'"""
    return "순번 %s (%d번 펜)" % (d.get("ticket", "?"), d["bell"])


def take_ticket():
    """다음 순번 하나. 날짜가 바뀌었고 기다리는 캐릭터가 없으면 1부터 다시. lock 안에서 부른다"""
    global next_ticket, ticket_day
    today = time.strftime("%Y-%m-%d")
    if today != ticket_day and not drawings:
        next_ticket = 1
        ticket_day = today
        print("  → 날짜가 바뀌어 순번을 1부터 다시 시작")
    ticket = next_ticket
    next_ticket = next_ticket % TICKET_MAX + 1
    return ticket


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


# ---- AI 색칠 시험 (11/23 팀 결정) — 숫자·이름은 여기 한 곳에 모아 둔다 ----
ENV_PATH = os.path.join(ROOT, ".env")
GEMINI_MODEL = "gemini-3.1-flash-lite-image"   # 가장 싼 이미지 모델 (Nano Banana 2 Lite, 결과는 1024px만)
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent"
GEMINI_TIMEOUT = 15                             # 초. 이보다 오래 걸리면 기다리지 않는다
LABEL_MAX = 40
# 영어로 보낸다 (모델이 영어 지시를 더 잘 따른다). {label} = 그림 인식 결과 (예: cat)
COLORIZE_PROMPT = (
    "This is a child's line drawing. It shows: {label}. Color it in. "
    "Keep every line exactly as it is: same shape, same position, same thickness. "
    "Fill only the areas inside the lines with colors that suit this {label}. "
    "Keep the background plain white. Do not add new objects, text, shadows or background details."
)
# 이름 없이 보낼 때 (11/24): 무엇을 그렸는지 모델이 스스로 알아보게 한다
COLORIZE_PROMPT_NO_LABEL = (
    "This is a child's line drawing. First figure out by yourself what the child drew, "
    "then color it in with colors that suit that thing. "
    "Keep every line exactly as it is: same shape, same position, same thickness. "
    "Fill only the areas inside the lines. "
    "Keep the background plain white. Do not add new objects, text, shadows or background details."
)


# ---- AI가 그림을 보고 움직임 정하기 (12/10) — AI 색칠이 켜져 있을 때, 색칠과 같은 선 그림·같은 한도로 ----
MOTION_MODEL = "gemini-3.1-flash-lite"         # 그림을 보는 글자 모델 (2.5-flash-lite는 새 사용자에게 막혀 있음, 12/10 확인)
MOTION_TIMEOUT = 3                              # 초. 넘으면 기다리지 않고 other (지금 기울기)
MOTIONS = ("walk", "fly", "swim", "other")      # 이 넷 중 하나만 받는다 (JSON, 정해진 값만)
MOTION_PROMPT = (
    "This is a child's drawing. Choose how this character should move: "
    "walk = animals or people that walk, fly = birds, butterflies, insects with wings or planes, "
    "swim = fish or sea creatures, other = anything else."
)


# 칠판(아이패드)에서 쓸 때의 보호 (11/24): 칠판 코드 + 그림당 한 번 + 1분·하루 한도
COLORIZE_PER_MIN = 10                # 1분에 이만큼까지
COLORIZE_PER_DAY = 100               # 하루에 이만큼까지 (약 3.4달러)
COLORIZE_PER_PEN = 3                 # 펜 하나(같은 캐릭터 30분 동안, 다시 그려도 이어서)당 이만큼까지 (11/24)


def read_env(name):
    """.env에서 name=값 을 읽는다. 요청마다 읽으므로 값을 넣은 뒤 서버를 다시 켤 필요가 없다"""
    try:
        with open(ENV_PATH, encoding="utf-8-sig") as f:
            for line in f:
                key, sep, value = line.strip().partition("=")
                if sep and key.strip() == name:
                    return value.strip().strip('"').strip("'")
    except OSError:
        pass
    return ""


def read_env_key():
    return read_env("GEMINI_API_KEY")


# 칠판 코드: .env의 BOARD_CODE를 쓴다 (아이패드 홈 화면 주소가 안 바뀌게).
# 없으면 서버를 켤 때마다 4자리 숫자를 새로 만든다. 서버 창에만 보이고, 칠판 주소에 ?code=로 붙는다
BOARD_CODE = read_env("BOARD_CODE") or "%04d" % secrets.randbelow(10000)
BOARD_CODE_FIXED = bool(read_env("BOARD_CODE"))
ai_enabled = read_env("AI_COLORIZE").lower() != "off"
# 배경 (12/11): 관리자 화면에서 고르고, 서버가 기억해서 모든 화면에 같게. 그림 파일은 app/bg/<이름>.jpg (git 제외)
BACKGROUNDS = {"sea": "바다", "meadow": "들판", "snow": "눈", "space": "우주", "white": "흰색"}
background = read_env("BG_DEFAULT").lower()
if background not in BACKGROUNDS:
    background = "white"

colorize_times = []                  # 최근 1분 동안 보낸 시각들 (lock 안에서)
colorize_day = {"date": "", "count": 0}


def take_colorize_quota():
    """한도 안이면 하나 쓰고 None, 넘으면 이유. lock 안에서 부른다"""
    now = time.time()
    today = time.strftime("%Y-%m-%d")
    if colorize_day["date"] != today:
        colorize_day.update(date=today, count=0)
    colorize_times[:] = [t for t in colorize_times if now - t < 60]
    if colorize_day["count"] >= COLORIZE_PER_DAY:
        return "오늘 AI 색칠 한도(%d장)를 다 썼어요" % COLORIZE_PER_DAY
    if len(colorize_times) >= COLORIZE_PER_MIN:
        return "1분에 %d장까지만 색칠해요. 잠시 뒤에 다시 돼요" % COLORIZE_PER_MIN
    colorize_times.append(now)
    colorize_day["count"] += 1
    return None


class ColorizeError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


def post_gemini(model, body, key, timeout):
    """Gemini generateContent에 보내고 답(JSON)을 돌려준다. 실패하면 ColorizeError"""
    req = urllib.request.Request(
        GEMINI_URL % model,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": key},  # 키는 주소가 아니라 헤더에
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            return json.loads(res.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = ""
        try:
            detail = (json.loads(e.read().decode("utf-8")).get("error") or {}).get("message", "")[:200]
        except (ValueError, UnicodeDecodeError, AttributeError, OSError):
            pass
        if e.code == 429:
            raise ColorizeError(429, "요청이 너무 많거나 사용 한도·결제 문제예요 (429). 잠시 뒤 다시 해 보세요. %s" % detail)
        if e.code in (401, 403) or (e.code == 400 and "API key" in detail):
            raise ColorizeError(502, "키가 맞지 않거나 이 키로 쓸 수 없는 모델이에요 (%d). %s" % (e.code, detail))
        raise ColorizeError(502, "Gemini 오류 %d: %s" % (e.code, detail))
    except urllib.error.URLError as e:
        if isinstance(e.reason, (socket.timeout, TimeoutError)):
            raise ColorizeError(504, "%d초가 넘어서 기다리지 않았어요" % timeout)
        raise ColorizeError(502, "인터넷에 연결할 수 없어요 (%s)" % e.reason)
    except (socket.timeout, TimeoutError):
        raise ColorizeError(504, "%d초가 넘어서 기다리지 않았어요" % timeout)
    except (ValueError, UnicodeDecodeError):
        raise ColorizeError(502, "Gemini 답을 읽을 수 없어요")


def ask_motion(key, png_b64):
    """그림을 글자 모델에 보내 움직임 하나(MOTIONS)를 받는다. 실패하면 ColorizeError"""
    body = {
        "contents": [{"parts": [
            {"text": MOTION_PROMPT},
            {"inline_data": {"mime_type": "image/png", "data": png_b64}},
        ]}],
        "generationConfig": {
            "mediaResolution": "MEDIA_RESOLUTION_LOW",   # 그림 토큰 약 1080 → 260 (싸게, 종류만 알면 됨)
            "responseMimeType": "application/json",
            "responseSchema": {"type": "OBJECT", "required": ["motion"],
                               "properties": {"motion": {"type": "STRING", "enum": list(MOTIONS)}}},
        },
    }
    data = post_gemini(MOTION_MODEL, body, key, MOTION_TIMEOUT + 5)
    try:
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        motion = json.loads(text).get("motion")
    except (KeyError, IndexError, TypeError, ValueError, AttributeError):
        raise ColorizeError(502, "움직임 답을 읽을 수 없어요")
    return motion if motion in MOTIONS else "other"   # 정해진 넷이 아니면 other


def motion_worker(drawing_id, key, png_b64):
    """색칠과 따로 돈다. MOTION_TIMEOUT초 안에 오면 캐릭터에 넣고 모든 화면에 알린다. 아니면 other 그대로"""
    global seq
    box = {}
    start = time.time()

    def work():
        try:
            box["ok"] = ask_motion(key, png_b64)
        except ColorizeError as e:
            box["err"] = e.message
        except Exception as e:  # 예상 못 한 오류도 서버를 멈추지 않게
            box["err"] = "알 수 없는 오류: %s" % e
        box["sec"] = time.time() - start

    t = threading.Thread(target=work, daemon=True)
    t.start()
    t.join(MOTION_TIMEOUT)
    with lock:
        d = drawings.get(drawing_id)
        name = who(d) if d else "(없는 캐릭터)"
        if "ok" in box and d is not None:
            seq += 1
            d["motion"] = box["ok"]
            d["seq"] = seq                   # 화면들이 '새로 바뀐 것'으로 받아 간다
    if "ok" in box:
        print("  → %s 움직임: %s (%.1f초)%s" % (name, box["ok"], box["sec"], "" if d is not None else " · 캐릭터가 없어서 버림"))
    elif "err" in box:
        print("  → %s 움직임: other (실패 %.1f초: %s)" % (name, box["sec"], box["err"]))
    else:
        print("  → %s 움직임: other (%d초 넘음)" % (name, MOTION_TIMEOUT))
        t.join(MOTION_TIMEOUT + 5)           # 늦게라도 오면 실제 걸린 시간만 적는다 (쓰지는 않음)
        if "sec" in box:
            print("    (늦게 온 답: %s, %.1f초 · 버림)" % (box.get("ok", "실패"), box["sec"]))


def call_gemini(key, png_b64, label):
    """call_gemini_once를 따로 돌리고 전체 GEMINI_TIMEOUT초만 기다린다.
    (urllib의 timeout은 '조금씩 오다 멈춘 시간'만 재서, 답이 천천히 오면 전체 시간으로는 끊지 못한다)"""
    box = {}

    def work():
        try:
            box["ok"] = call_gemini_once(key, png_b64, label)
        except ColorizeError as e:
            box["err"] = e
        except Exception as e:  # 예상 못 한 오류도 서버를 멈추지 않게
            box["err"] = ColorizeError(502, "알 수 없는 오류: %s" % e)

    t = threading.Thread(target=work, daemon=True)
    t.start()
    t.join(GEMINI_TIMEOUT)
    if t.is_alive():  # 늦게 온 답은 그 스레드가 받아서 버린다
        raise ColorizeError(504, "%d초가 넘어서 기다리지 않았어요" % GEMINI_TIMEOUT)
    if "err" in box:
        raise box["err"]
    return box["ok"]


def call_gemini_once(key, png_b64, label):
    """그림(PNG base64)을 Gemini에 보내 색칠된 그림을 받는다 → (mime, base64). 실패하면 ColorizeError"""
    body = {
        "contents": [{
            "parts": [
                {"text": COLORIZE_PROMPT.format(label=label) if label else COLORIZE_PROMPT_NO_LABEL},
                {"inline_data": {"mime_type": "image/png", "data": png_b64}},
            ],
        }],
        "generationConfig": {
            "responseModalities": ["TEXT", "IMAGE"],
            "imageConfig": {"aspectRatio": "1:1"},
        },
    }
    data = post_gemini(GEMINI_MODEL, body, key, GEMINI_TIMEOUT)

    candidates = data.get("candidates") or []
    parts = ((candidates[0].get("content") or {}).get("parts") or []) if candidates else []
    said = " ".join(p.get("text", "") for p in parts if not p.get("thought")).strip()[:200]  # 모델이 같이 보낸 글 (있으면)
    for part in parts:
        inline = part.get("inlineData") or part.get("inline_data")
        if inline and inline.get("data"):
            return inline.get("mimeType") or inline.get("mime_type") or "image/png", inline["data"], said
    why = (data.get("promptFeedback") or {}).get("blockReason") or (candidates[0].get("finishReason") if candidates else "")
    raise ColorizeError(502, "그림을 만들어 주지 않았어요 (%s) %s" % (why or "이유 모름", said))


class Handler(SimpleHTTPRequestHandler):
    # 윈도우는 .js 종류를 잘못 알려 줄 때가 있어서 직접 정해 둔다
    extensions_map = {
        ".html": "text/html; charset=utf-8",
        ".js": "text/javascript; charset=utf-8",
        ".css": "text/css; charset=utf-8",
        ".json": "application/json; charset=utf-8",
        ".png": "image/png",
        ".jpg": "image/jpeg",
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
        try:
            self.wfile.write(body)
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
            pass  # 화면이 먼저 기다리기를 그만두고 연결을 끊은 경우. 서버는 그냥 넘어간다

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
                "ai": ai_enabled,  # AI 색칠 켜짐/꺼짐 (12/5)
                "bg": background,  # 배경 (12/11)
                "ids": [d["id"] for d in ordered],
                "items": [d for d in ordered if d["seq"] > since],
                "gone": {k: g["why"] for k, g in recent_gone.items()},
                "bells": sorted({d["bell"] for d in drawings.values()}),  # 사용 중인 펜 (11/24 펜 돌려쓰기)
                # 호출된 캐릭터 { id: 호출한 시각 } (12/8). 그림을 다시 보내지 않게 따로 보낸다
                "called": {d["id"]: d["calledAt"] for d in drawings.values() if d.get("calledAt")},
            }
        self.send_json(data)

    # ---- POST ----
    def do_POST(self):
        path = urlsplit(self.path).path
        if path == "/api/drawings":
            return self.api_add()
        if path == "/api/ticket":
            # 순번 하나 (펜이 새 그림에 처음 닿은 순간 칠판이 받아 간다, 12/3)
            with lock:
                ticket = take_ticket()
                at = vnow()
            return self.send_json({"ticket": ticket, "at": at})
        if path == "/api/colorize":
            return self.api_colorize()
        if path.startswith("/api/drawings/") and path.endswith("/call"):
            return self.api_call(path[len("/api/drawings/"):-len("/call")])
        if path.startswith("/api/drawings/") and path.endswith("/image"):
            return self.api_replace_image(path[len("/api/drawings/"):-len("/image")])
        if path == "/api/clear":
            # 같은 와이파이의 아무나 전부 지우지 못하게: 이 PC이거나 칠판 코드가 맞을 때만 (11/24)
            if not self.code_ok(self.read_json()):
                return self.send_error_json(HTTPStatus.FORBIDDEN, "전부 삭제는 서버를 켠 PC나 칠판 코드로만 할 수 있어요")
            with lock:
                for k in list(drawings):
                    mark_gone(k, "clear")
                drawings.clear()
            print("  → 전부 삭제")
            return self.send_json({"ok": True})
        if path == "/api/check":
            # 관리자 화면이 열자마자 묻는다: 이 PC이거나 칠판 코드가 맞는지 (12/9)
            return self.send_json({"ok": self.code_ok(self.read_json())})
        if path == "/api/settings":
            data = self.read_json()
            if isinstance(data, dict) and "ai" in data:
                # AI 색칠은 화면에서 바꾸지 않는다 (12/9)
                return self.send_error_json(HTTPStatus.BAD_REQUEST, "AI 색칠은 .env의 AI_COLORIZE로 정해요 (서버를 다시 켜면 적용)")
            if isinstance(data, dict) and "bg" in data:
                return self.set_background(data)
            new_speed = data.get("speed") if isinstance(data, dict) else None
            if isinstance(new_speed, bool) or not isinstance(new_speed, (int, float)) or not 1 <= new_speed <= SPEED_MAX:
                return self.send_error_json(HTTPStatus.BAD_REQUEST, "speed는 1~%d" % SPEED_MAX)
            # 어느 화면을 새로고침해도 속도가 바뀌지 않게: 이 PC이거나 칠판 코드가 맞을 때만 (12/9)
            if not self.code_ok(data):
                print("  → 시계 속도 바꾸기 막음 (칠판 코드가 맞지 않음)")
                return self.send_error_json(
                    HTTPStatus.FORBIDDEN, "시계 속도를 바꾸지 못했어요: 칠판 코드가 맞지 않아요. " + CODE_HINT)
            with lock:
                changed = new_speed != speed
                set_speed(float(new_speed))
            if changed:
                print("  → %s" % speed_text())
            return self.send_json({"speed": new_speed})
        self.send_error_json(HTTPStatus.NOT_FOUND, "없는 주소")

    def set_background(self, data):
        """배경 바꾸기 (12/11). 호출·입장처럼 이 PC이거나 칠판 코드가 맞을 때만"""
        global background
        bg = data.get("bg")
        if bg not in BACKGROUNDS:
            return self.send_error_json(HTTPStatus.BAD_REQUEST, "bg는 sea/meadow/snow/space/white 중 하나")
        if not self.code_ok(data):
            print("  → 배경 바꾸기 막음 (칠판 코드가 맞지 않음)")
            return self.send_error_json(HTTPStatus.FORBIDDEN, "배경을 바꾸지 못했어요: 칠판 코드가 맞지 않아요. " + CODE_HINT)
        with lock:
            changed = bg != background
            background = bg
        if changed:
            print("  → 배경: %s" % BACKGROUNDS[bg])
        return self.send_json({"bg": bg})

    def api_add(self):
        global seq, next_ticket
        data = self.read_json()
        if not isinstance(data, dict):
            return self.send_error_json(HTTPStatus.BAD_REQUEST, "그림 데이터를 읽을 수 없음 (4MB 이하)")
        client_id = data.get("id")
        bell = data.get("bell")
        ticket = data.get("ticket")
        if not (isinstance(ticket, int) and not isinstance(ticket, bool) and 1 <= ticket <= TICKET_MAX):
            ticket = None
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
                return self.send_json({"id": same["id"], "bell": same["bell"], "ticket": same["ticket"],
                                       "bornAt": same["bornAt"]})
            now = vnow()
            # 30분(대기 시간)은 캐릭터가 된 순간부터 (12/9: 그리는 동안은 시간이 가지 않는다). 순번은 펜이 처음 닿은 순간 그대로
            born_at = now
            colorize_count = 0
            old_ticket = None
            if bell is None:
                bell = take_bell()  # 번호 없이 온 경우만 (예비)
                if bell is None:
                    return self.send_error_json(HTTPStatus.CONFLICT, "대기 인원이 가득 찼어요 (%d명)" % BELL_MAX)
            else:
                # 펜 번호: 같은 번호(같은 펜 = 같은 아이)의 예전 캐릭터는 지우고, 30분 시간과
                # AI 색칠 횟수(펜당 COLORIZE_PER_PEN번)는 이어서 간다. 순번도 예전 것 그대로 (12/3)
                for old in [k for k, d in drawings.items() if d["bell"] == bell]:
                    born_at = min(born_at, drawings[old]["bornAt"])
                    colorize_count = max(colorize_count, drawings[old].get("colorizeCount", 0))
                    old_ticket = drawings[old].get("ticket")
                    del drawings[old]
                    mark_gone(old, "replace")
            if old_ticket is not None:
                ticket = old_ticket
            elif ticket is None:
                ticket = take_ticket()  # 순번 없이 온 경우 (칠판이 순번을 못 받았을 때)
            elif ticket >= next_ticket:
                next_ticket = ticket % TICKET_MAX + 1  # 서버를 다시 켠 뒤 칠판이 예전 순번을 보내면 다음 번호를 그 뒤로
            seq += 1
            new_id = client_id or secrets.token_hex(8)
            drawings[new_id] = {
                "id": new_id, "bell": bell, "ticket": ticket, "kind": kind, "image": image,
                "sentAt": sent_at, "bornAt": born_at, "seq": seq, "rev": 0, "colorizeCount": colorize_count,
            }
            count = len(drawings)
            name = who(drawings[new_id])
        print("  → %s 캐릭터 받음 (%s, %dKB) · 지금 %d명 대기" % (name, kind, len(image) // 1024, count))
        self.send_json({"id": new_id, "bell": bell, "ticket": ticket, "bornAt": born_at})

    def is_local(self):
        return self.client_address[0] in ("127.0.0.1", "::1")

    def code_ok(self, data):
        """칠판 코드 확인. 이 PC에서 연 화면(시험 페이지)은 코드 없이도 된다"""
        code = data.get("code") if isinstance(data, dict) else None
        return self.is_local() or (
            isinstance(code, str) and secrets.compare_digest(code.encode("utf-8"), BOARD_CODE.encode("utf-8")))

    def api_colorize(self):
        # 같은 와이파이의 아무나 우리 키로 돈을 쓰지 못하게 (11/24):
        # 칠판 코드가 맞아야 하고, 서버가 받은 캐릭터(id)에만 한 번씩, 1분·하루 한도 안에서만 보낸다.
        # 이 PC에서 연 시험 페이지는 코드·id 없이도 된다 (한도는 같이 센다)
        data = self.read_json()
        if not ai_enabled:
            # 꺼져 있으면 Google에 아무것도 보내지 않는다 (시험 페이지도 마찬가지, 12/5)
            return self.send_error_json(HTTPStatus.FORBIDDEN, "AI 색칠이 꺼져 있어요 (.env의 AI_COLORIZE=on으로 바꾸고 서버를 다시 켜요)")
        if not isinstance(data, dict):
            return self.send_error_json(HTTPStatus.BAD_REQUEST, "그림 데이터를 읽을 수 없음 (4MB 이하)")
        if not self.code_ok(data):
            return self.send_error_json(HTTPStatus.FORBIDDEN, "칠판 코드가 맞지 않아요 (서버 창에 나온 칠판 주소로 열어 주세요)")
        image = data.get("image")
        label = data.get("label")
        drawing_id = data.get("id")
        if not isinstance(image, str) or not image.startswith(PNG_PREFIX):
            return self.send_error_json(HTTPStatus.BAD_REQUEST, "PNG 그림이 아님")
        if drawing_id is None and not self.is_local():
            return self.send_error_json(HTTPStatus.BAD_REQUEST, "어느 캐릭터인지(id)가 없어요")
        label = " ".join(str(label or "").replace("_", " ").split())[:LABEL_MAX]
        key = read_env_key()
        if not key:
            return self.send_error_json(HTTPStatus.SERVICE_UNAVAILABLE, "키가 없어요: .env 파일의 GEMINI_API_KEY= 뒤에 키를 넣어 주세요")
        with lock:
            if drawing_id is not None:
                d = drawings.get(drawing_id) if isinstance(drawing_id, str) else None
                if d is None:
                    return self.send_error_json(HTTPStatus.NOT_FOUND, "없는 캐릭터예요 (다시 그렸거나 입장함)")
                if d.get("colorizeTried"):
                    return self.send_error_json(HTTPStatus.CONFLICT, "이 캐릭터는 이미 색칠을 보냈어요")
                if d.get("colorizeCount", 0) >= COLORIZE_PER_PEN:
                    return self.send_error_json(
                        HTTPStatus.TOO_MANY_REQUESTS, "이 펜은 AI 색칠을 %d번 다 썼어요" % COLORIZE_PER_PEN)
            over = take_colorize_quota()
            if over:
                return self.send_error_json(HTTPStatus.TOO_MANY_REQUESTS, over)
            if drawing_id is not None:
                d["colorizeTried"] = True
                d["colorizeCount"] = d.get("colorizeCount", 0) + 1
        if drawing_id is not None:
            # 같은 그림·같은 한도로 움직임도 동시에 (12/10). 칠판 캐릭터에만 (시험 페이지는 색칠만)
            threading.Thread(target=motion_worker, args=(drawing_id, key, image[len(PNG_PREFIX):]), daemon=True).start()
        start = time.time()
        try:
            mime, out_b64, said = call_gemini(key, image[len(PNG_PREFIX):], label)
        except ColorizeError as e:
            print("  → AI 색칠 실패 (%.1f초): %s" % (time.time() - start, e.message))
            return self.send_error_json(e.status, e.message)
        ms = int((time.time() - start) * 1000)
        # 그림은 저장하지 않는다. 돌려주고 나면 이 함수가 끝나면서 메모리에서 사라진다
        print("  → AI 색칠 %.1f초 (%s, 받은 그림 %dKB)" % (ms / 1000, label or "이름 없이", len(out_b64) * 3 // 4 // 1024))
        self.send_json({"image": "data:%s;base64,%s" % (mime, out_b64), "ms": ms, "model": GEMINI_MODEL,
                        "label": label, "text": said})

    def api_replace_image(self, drawing_id):
        """칠판이 다듬은 AI 색칠 그림으로 캐릭터 그림을 바꾼다. rev를 올려서 다른 화면들도 받아 가게 한다"""
        global seq
        data = self.read_json()
        if not isinstance(data, dict):
            return self.send_error_json(HTTPStatus.BAD_REQUEST, "그림 데이터를 읽을 수 없음 (4MB 이하)")
        if not self.code_ok(data):
            return self.send_error_json(HTTPStatus.FORBIDDEN, "칠판 코드가 맞지 않아요")
        image = data.get("image")
        if not isinstance(image, str) or not image.startswith(PNG_PREFIX):
            return self.send_error_json(HTTPStatus.BAD_REQUEST, "PNG 그림이 아님")
        with lock:
            d = drawings.get(drawing_id)
            if d is None:
                return self.send_error_json(HTTPStatus.NOT_FOUND, "없는 캐릭터예요 (다시 그렸거나 입장함)")
            seq += 1
            d["image"] = image
            d["rev"] = d.get("rev", 0) + 1
            d["colorized"] = True
            d["seq"] = seq                   # 화면들이 '새로 바뀐 것'으로 받아 간다
            name, rev = who(d), d["rev"]
        print("  → %s 캐릭터 그림을 AI 색칠 그림으로 바꿈 (%dKB)" % (name, len(image) // 1024))
        self.send_json({"id": drawing_id, "rev": rev})

    def api_call(self, drawing_id):
        """호출 / 호출 취소 (12/8). 진동벨이 없어서 화면에서 캐릭터가 흔들리며 문 쪽으로 간다.
        이 PC이거나 칠판 코드가 맞을 때만"""
        data = self.read_json()
        if not self.code_ok(data):
            print("  → 호출 막음 (칠판 코드가 맞지 않음)")
            return self.send_error_json(HTTPStatus.FORBIDDEN, "호출하지 못했어요: 칠판 코드가 맞지 않아요. " + CODE_HINT)
        called = data.get("called") if isinstance(data, dict) else None
        if not isinstance(called, bool):
            return self.send_error_json(HTTPStatus.BAD_REQUEST, "called는 true/false")
        with lock:
            d = drawings.get(drawing_id)
            if not d:
                return self.send_error_json(HTTPStatus.NOT_FOUND, "그 캐릭터가 없어요 (이미 나갔어요)")
            changed = bool(d.get("calledAt")) != called
            if called and not d.get("calledAt"):
                d["calledAt"] = time.time() * 1000
            elif not called:
                d.pop("calledAt", None)
            name = who(d)
        if changed:
            print("  → %s %s" % (name, "호출" if called else "호출 취소"))
        self.send_json({"id": drawing_id, "called": called})

    # ---- DELETE ----
    def do_DELETE(self):
        path = urlsplit(self.path).path
        if not path.startswith("/api/drawings/"):
            return self.send_error_json(HTTPStatus.NOT_FOUND, "없는 주소")
        target = path.rsplit("/", 1)[-1]
        # 입장 처리도 이 PC이거나 칠판 코드가 맞을 때만 (12/8). 코드는 { code } 본문으로
        if not self.code_ok(self.read_json()):
            print("  → 입장 처리 막음 (칠판 코드가 맞지 않음)")
            return self.send_error_json(HTTPStatus.FORBIDDEN, "입장 처리를 못 했어요: 칠판 코드가 맞지 않아요. " + CODE_HINT)
        with lock:
            gone = drawings.pop(target, None)
            if gone:
                mark_gone(target, "enter")  # 입장: 화면들에서 오른쪽으로 걸어 나간다
            count = len(drawings)
        if gone:
            print("  → %s 입장 처리(삭제) · 지금 %d명 대기" % (who(gone), count))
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
        print(" 칠판(아이패드)에서 열 주소:  http://%s:%d/?code=%s" % (ip, port, BOARD_CODE))
        print(" 관리자 화면(직원용):         http://%s:%d/wall?code=%s" % (ip, port, BOARD_CODE))
        print("-" * 60)
    if len(addrs) > 1:
        print(" 주소가 여러 개면 와이파이 주소(보통 192.168.로 시작)를 쓰세요.")
    print(" 이 PC에서 바로 보기:  http://localhost:%d" % port)
    print(" %s (고정. 바꾸려면 server.py 위쪽 DEFAULT_SPEED)" % speed_text())
    print(" 처음 켤 때 'Windows 방화벽' 창이 뜨면 [허용]을 눌러 주세요.")
    print(" 그림은 메모리에만 있어요. 이 창을 닫으면 모두 사라져요.")
    print(" 순번은 1부터 시작해요. 서버를 다시 켜거나, 날짜가 바뀐 뒤 기다리는 아이가 없으면 1부터 다시.")
    print(" 배경: %s (.env BG_DEFAULT=sea/meadow/snow/space/white, 없으면 흰색) · 관리자 화면에서 바꿀 수 있어요" % BACKGROUNDS[background])
    print(" AI 색칠: %s (.env) · 바꾸려면 .env에 AI_COLORIZE=on 또는 off를 넣고 서버를 다시 켜요" % ai_state())
    print("   Gemini 키 %s · 칠판 코드 %s (%s) · 한도 1분 %d장, 하루 %d장, 펜당 %d번"
          % ("있음" if read_env_key() else "없음 - .env에 넣어 주세요", BOARD_CODE,
             ".env에 고정" if BOARD_CODE_FIXED else "켤 때마다 바뀜. 고정하려면 .env에 BOARD_CODE=숫자",
             COLORIZE_PER_MIN, COLORIZE_PER_DAY, COLORIZE_PER_PEN))
    print(" AI 색칠 시험 페이지: http://localhost:%d/convert/colorize_test.html" % port)
    print("=" * 60)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n서버를 껐어요.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
