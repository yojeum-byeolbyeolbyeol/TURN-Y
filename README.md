# TURN'Y

병원 대기실의 큰 전자칠판에 아이들이 그림을 그리면, 그 그림이 캐릭터가 되어 화면을 걸어 다니는 대기 안내 웹앱입니다.
그림을 그리기 시작하면 순번(대기 번호)을 받고, 기다리는 동안 캐릭터가 점점 커지며, 직원 화면에서 호출·입장을 처리합니다.
지금은 전자칠판 대신 아이패드(가로 화면)로 만들었습니다.

## 필요한 것
- Windows PC와 Python 3 (설치할 패키지 없음, 표준 기능만 씀)
- 아이패드나 다른 기기는 PC와 **같은 와이파이**에 연결
- (AI 색칠을 쓸 때) Google Gemini API 키

프로젝트 폴더에 `.env` 파일을 만들어 넣습니다. 이 파일은 저장소에 올라가지 않습니다.

```
GEMINI_API_KEY=여기에_키
BOARD_CODE=1234
AI_COLORIZE=on
BG_DEFAULT=white
```

| 이름 | 뜻 |
|---|---|
| `GEMINI_API_KEY` | AI 색칠·움직임 정하기에 쓰는 키. 없으면 AI 없이 동작 |
| `BOARD_CODE` | 칠판 코드(숫자). 없으면 서버를 켤 때마다 4자리를 새로 만듦 |
| `AI_COLORIZE` | `on` 또는 `off` (없으면 on) |
| `BG_DEFAULT` | 처음 배경: `sea` / `meadow` / `snow` / `space` / `white` (없으면 white) |

## 실행 방법
1. `start_server.bat`을 더블클릭합니다. 서버 창에 PC 주소와 칠판 코드가 나옵니다.
2. 칠판(아이패드 Safari): `http://PC주소:8000/?code=칠판코드`
3. 관리자 화면: `http://PC주소:8000/wall?code=칠판코드` (서버 PC에서는 `http://localhost:8000/wall`)

처음 켤 때 Windows 방화벽 창이 뜨면 [허용]을 누릅니다.

## 배경 이미지
배경 그림(`app/bg/sea.jpg`, `meadow.jpg`, `snow.jpg`, `space.jpg`)은 출처 확인 전이라 **저장소에 없습니다**.
같은 이름의 그림(2560×1440 권장)을 `app/bg/` 폴더에 직접 넣어 주세요. 그림이 없으면 그 배경은 흰색으로 보입니다.

## 개인정보
아이 그림은 PC 서버 메모리에만 두고 파일로 저장하지 않습니다. AI 색칠이 켜져 있을 때만 선 그림을 Google Gemini API로 보내며, 순번·펜 번호는 보내지 않습니다.
