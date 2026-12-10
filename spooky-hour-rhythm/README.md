# 👻 SPOOKY HOUR – Rhythm

검정과 붉은색 포스터 감성의 웹 리듬게임. 별도 설치 없이 브라우저에서 바로 플레이할 수 있어요.
(A black-and-red, Halloween-poster style rhythm game that runs entirely in the browser.)

## 플레이

`index.html`을 브라우저로 열면 끝이에요. (곡 3개의 오디오가 파일 안에 들어 있어서 인터넷 연결 없이도 동작해요. 폰트만 Google Fonts를 쓰고, 없으면 기본 서체로 대체돼요.)

### 조작

| 노트 | 키보드 | 터치 |
|---|---|---|
| 일반 노트 | `A` `S` `D` `F` | 레인 터치 |
| 롱 노트 | 꾹 눌렀다 떼기 | 꾹 누르기 |
| 스와이프 노트 | `←` `↑` `↓` `→` | 해당 방향으로 스와이프 |
| 전체 롱 노트 | `Space` 꾹 | 두 손가락 이상 꾹 |

`ESC` 또는 오른쪽 위 **II** 버튼으로 일시정지, `[` `]` 로 싱크 보정(옵션 화면에서도 가능).

### 곡

| 곡 | BPM | 길이 | 분위기 |
|---|---|---|---|
| ROLLING PUMPKIN | 144 | 2:30 | Halloween (메인곡) |
| RHYTHM RUSH | 172.8 | 2:30 | 빠른 일렉트로닉 |
| SNAKE | 100 | 2:00 | 잔잔한 8비트 |

### 시스템

- **난이도** EASY / NORMAL / HARD – 노트 수, 판정 범위, 라이프 감소량(−1% / −1.8% / −3%)이 달라져요. 라이프가 0이 되면 게임오버.
- **피버 모드** – 20연속(Miss 없이) 처리하면 발동, 점수 +5%. Good 또는 Miss가 나오면 종료.
- **집중 모드** – 옵션에서 이펙트 줄이기(Miss는 "HISS!" 글자만, 피버 유령 없음).
- **기록** – 곡/난이도별 최고 기록, 3칸 저장 슬롯(저장 이후 기록도 계속 누적), 초기화. 기록은 브라우저 `localStorage`에 저장돼요.

## GitHub Pages로 배포

1. 이 폴더를 저장소에 올리기 (`index.html`이 루트에 있어야 해요)
2. **Settings → Pages → Build and deployment → Deploy from a branch**
3. Branch: `main` / `/ (root)` 선택 후 저장
4. 잠시 뒤 `https://<사용자명>.github.io/<저장소명>/` 에서 플레이

## 폴더 구조

```
index.html              # 완성된 단일 파일 게임 (오디오 포함, 약 10MB)
assets/                 # 곡(mp3)과 채보용 멜로디 데이터(json)
tools/
  game_template.html    # 게임 소스 (오디오 자리에 __AUDIO__ 등 플레이스홀더)
  build.py              # 템플릿 + assets → index.html
  make_rush.py          # RHYTHM RUSH 합성
  make_snake.py         # SNAKE 합성
  make_pumpkin.py       # ROLLING PUMPKIN 합성
```

## 직접 수정하고 다시 빌드하기

게임 코드는 `tools/game_template.html`을 고치고, 저장소 루트에서 다음을 실행해요.

```bash
python tools/build.py        # index.html 재생성
```

곡은 코드로 합성한 거예요(저작권 있는 소스 없음). 다시 만들려면 `numpy`와 `ffmpeg`가 필요해요.

```bash
pip install numpy
python tools/make_rush.py     # → assets/rhythm_rush.mp3
python tools/make_snake.py    # → assets/snake.mp3, assets/snake_mel.json
python tools/make_pumpkin.py  # → assets/rolling_pumpkin.mp3, assets/pumpkin_mel.json
python tools/build.py
```

`snake_mel.json`, `pumpkin_mel.json`은 곡의 멜로디(마디, 스텝, 음높이, 길이)이고, SNAKE와 ROLLING PUMPKIN의 채보를 여기서 자동으로 만들어요. RHYTHM RUSH의 채보는 `game_template.html` 안의 패턴으로 생성해요.

## 라이선스

원하는 라이선스를 추가하세요 (예: MIT).
