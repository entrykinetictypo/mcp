# Entry Typography Harness 0.7

## 스프링과 Ease 조합

뉴핏시코드의 감쇠 바운스와 Ease 조합에서 아이디어를 얻었습니다. 스프링은 초시계 시간으로 감쇠 진동을 계산하고, 모션 경로를 엔트리 공용 함수 호출로 변환합니다. 카메라와 오브젝트가 동시에 움직여도 각 축의 기준값을 따로 유지합니다.

1. 전체 설치 후 Codex에서 "examples/spring.json을 spring.ent로 만들고 EntryJS에서 Marker와 Lock을 추적해 줘"라고 요청하세요.
2. 기본 설치에서는 OPEN.bat의 모션 계획 변환 버튼으로 같은 JSON을 선택하세요.
3. 기존 설치를 업데이트할 때는 개인 파일을 백업하고 기존 설치 경로에 소스와 examples 폴더를 덮어쓴 다음 Codex를 재시작하세요. 새 의존성은 없습니다.

```json
{
  "duration": 2,
  "camera": [{"t":0},{"t":1.6,"rotation":15,"zoom":1.15,"ease":"sine_outin"}],
  "camera_bounces": [{"model":"spring","t":0.4,"duration":1.2,"count":2,"decay":0.4,"zoom":0.08}],
  "text_groups": [{"text":"POP","height":48,"start":0,"transition":0.6,"ease":"cubic_inout",
    "bounces":[{"kind":"position","model":"spring","t":0.4,"duration":1.2,"count":2,"dy":24}]}]
}
```

- 기존 바운스는 그대로 작동합니다. model을 spring으로 지정하면 기준 경로 양쪽으로 진동합니다. count는 왕복 횟수(1~8), decay는 한 주기 뒤 남는 진폭 비율(0 초과 1 미만)입니다. 기본값은 3회, 0.45, 0.8초입니다. 한 주기당 0.16초 이상을 확보하세요. 예를 들어 dy 24, decay 0.4이면 첫 위쪽 진폭은 24, 다음은 9.6입니다.
- 글자와 오브젝트는 position(dx,dy), direction(degrees), scale(amount)을 씁니다. camera_bounces는 dx, dy, zoom, cx, cy를 지원합니다. 회전은 camera 키의 rotation으로 지정합니다. 확대율과 크기는 진동 중에도 양수가 되도록 설정하세요. fixed 자막은 카메라의 영향을 받지 않습니다.
- Ease 이름은 sine, quad, cubic, quart, quint, circ, back, elastic, bounce 중 하나에 _in, _out, _inout, _outin을 붙입니다. 예를 들어 cubic_inout은 앞 절반에 가속하고 뒤 절반에 감속합니다. cubic_outin은 중간에서 느려집니다. 기존 linear, in, out, smooth도 유지됩니다.
- 긴 진동이나 많은 글자를 합성하면 블록 수가 증가합니다. 실제 화면은 엔트리 프레임 간격과 선형 보간에 따라 오차가 생깁니다.
- 전체 설치 환경에서 python test_spring.py로 36가지 조합의 수학적 성질과 4초짜리 EntryJS 합성 예제를 검사합니다. python test_release.py는 예제 빌드와 MCP 도구 호출을 검사합니다.


## 카메라 연출 빠른 시작

기존 등록 폴더를 백업하고 새 버전의 소스와 examples를 같은 위치에 복사한 뒤 Codex를 재시작한다. v0.5와 의존성이 동일하다. 새 설치는 아래 Windows 절을 따른다. 엔트리에서 examples/focus.ent를 열거나 OPEN.bat에서 예제 만들기를 선택한다. 편집은 examples/focus.json에서 시작한다.

다음은 모션 계획에 추가하는 최상위 필드다. GO와 WIDE는 text_groups의 name(생략 시 text) 또는 개별 오브젝트명이다.

```json
{
  "shots": [
    {"mode":"follow","targets":["GO"],"start":0.6,"end":3,"blend":0.45},
    {"mode":"fit","targets":["GO","WIDE"],"start":3,"end":6,"blend":0.6,"padding":32,"bottom":40,"max_zoom":3}
  ],
  "shakes": [{"t":1.6,"duration":0.65,"hz":5,"dx":10,"dy":6}]
}
```

- follow는 회전과 바운스를 반영한 대상 외곽 사각형의 중심을 따라간다. 확대율과 각도는 camera로 조절하며 x,y로 화면 중심에서 벗어날 수 있다.
- fit은 대상 모양의 폭, 높이, 회전, 크기와 카메라 회전을 계산해 480×270 화면에 맞춘다. padding은 사방 여백, bottom은 하단 추가 공간이다. max_zoom 기본값은 3이다. 여백은 전환이 끝난 구간에 적용한다. 흔들림, 바운스, 수동 오프셋이 추가되면 여백이 줄어들 수 있다.
- shots는 시간순으로 겹치지 않게 작성한다. blend는 시작과 끝에 각각 적용되는 전환 시간으로 0보다 크고 구간의 절반 이하다. 대상은 구간 전체에서 존재해야 한다. 같은 이름이면 모두 포함한다.
- shakes는 초 단위로 지정한다. hz는 0 초과 12 이하이며 dx,dy는 흔들림 강도다. 시간이 지나며 제곱 곡선으로 감쇠한다.
- objects 또는 text_groups에 parallax를 넣는다. 0~4 범위에서 카메라 평행 이동량에 곱하며 기본값은 1이다. 먼 배경은 0.2, 전경은 1.2처럼 지정한다. 추적 대상은 1을 사용한다. 회전과 줌은 공통이다. 자막은 fixed:true로 모든 카메라 효과를 제외한다.
- 추적은 계획의 시간축에서 계산한다. 엔트리에서 실행 중 마우스로 움직인 물체를 실시간으로 재추적하지 않는다. 키를 바꾸면 다시 빌드한다. 자동 구도는 대상의 외곽을 기준으로 하며 글자 간 충돌을 해결하지 않는다.

검증은 전체 설치 후 python test_focus.py를 실행한다. 예제 및 보고서를 다시 생성한다.


## Windows에서 시작하기

ZIP을 고정 폴더에 풀고 INSTALL.bat을 실행한다. 설치 중 인터넷과 일부 설치 승인 절차가 필요하다. 배치 파일의 PowerShell 실행 정책은 해당 프로세스에만 적용된다.

두 설치 모드 모두 64비트 Python 3.12를 사용합니다. 기존 `.venv`가 호환되면 재사용하고, 없으면 설치 경로와 `py -3.12` 등을 확인한 뒤 필요할 때 WinGet으로 설치합니다. WinGet이 없다면 64비트 Python 3.12를 직접 설치한 후 다시 실행하세요. 다른 버전의 가상환경은 `.venv-backup-날짜-시간`으로 보관합니다. 기존 Python을 삭제할 필요가 없습니다.

3.15에서 onnxruntime 설치가 실패한 경우 Codex와 OPEN.bat을 닫고 최신 ZIP의 `INSTALL.bat`과 `windows.ps1`을 기존 폴더에 덮어쓴 뒤 2번을 다시 선택하세요. 설치 폴더의 CMD에서 `.venv\Scripts\python.exe --version`으로 3.12인지 확인하세요.

1. 기본 설치는 Python 3.12과 가상환경의 Pillow, imageio-ffmpeg를 사용한다. OPEN.bat을 실행하면 예제 제작, 모션 계획 JSON을 .ent로 변환, 작품 .ent 또는 project.json 분석이 가능하다. GUI에는 tkinter가 필요하다. 새 파일 이름으로 저장한다.
2. 전체 설치는 기본 도구 외에 Node.js/npm, Codex CLI, EntryJS, Chromium, Whisper를 준비하고 사용자 Codex 설정에 등록한다. Python이나 npm이 없으면 winget으로 설치를 시도한다. winget이 없으면 안내된 프로그램을 직접 설치한다. Node.js는 22 이상을 권장한다. 최초 보컬 분석에는 모델 다운로드가 필요하다. Codex 로그인은 직접 진행한다. 일반 웹 채팅에는 자동 연결되지 않는다.

기존 v0.4가 다른 폴더에 등록되어 있으면 사용자 설정 보호를 위해 등록 단계가 멈춘다. 기존 경로를 확인하고 새 폴더로 교체하려면 새 폴더 CMD에서 다음을 실행한다.

```bat
codex mcp get entry_typography
.venv\Scripts\python.exe register.py --replace
codex mcp list
```

등록 후 Codex를 재시작한다. 이전 작업 파일은 자동으로 이동하지 않는다. 별도 PowerShell 스크립트 setup.ps1은 기존 수동 설치용이다.

## 카메라 합성

examples/camera.json과 examples/camera.ent가 동일한 4초 무음 예제다. 계획 JSON 최상단에 다음처럼 camera 배열을 넣는다.

```json
"camera": [
  {"t":0},
  {"t":2,"x":30,"y":15,"zoom":1.4,"rotation":90,"ease":"linear"},
  {"t":4,"x":0,"y":0,"zoom":1,"rotation":0,"ease":"smooth"}
]
```

t는 초 단위이며 오름차순으로 작성한다. x/y는 화면 속 장면의 이동량이다. 오른쪽과 위쪽이 양수다. zoom은 배율이고 rotation은 시계 방향 각도다. cx,cy는 확대와 회전의 중심이며 기본값은 화면 중앙이다. 생략한 값은 직전 키에서 이어진다. ease는 도착 키에서 지정한다.

각 오브젝트의 이동·원호·회전·크기와 로컬 바운스를 먼저 계산하고 카메라 확대·회전·이동, 카메라 바운스를 차례로 합성한다. fixed:true로 설정한 자막은 화면에 고정되고 자체 모션은 유지된다. 카메라 없이 로컬 모션과 바운스를 겹치려면 최상단에 compose_motion:true를 넣는다. 기존 v0.4의 정지 구간 제한은 합성을 끈 경우만 적용된다.

내보낸 프로젝트는 글자별 오브젝트와 공용 카메라 합성 함수로 움직인다. 계산한 경로를 짧은 선형 보간 구간으로 근사하므로 급격한 변화에서 오차가 생길 수 있고 복잡한 장면일수록 블록 수가 늘어난다. 카메라 전체 연출을 바꿀 때는 원본 계획을 편집하고 다시 빌드한다.

## 실제 작품 분석

OPEN.bat 또는 entry_analyze_reference를 사용한다. 결과 JSON의 insights에는 함수 이름과 호출 관계(call_graph), 정의를 찾지 못한 호출(unresolved), 직접 호출이 발견되지 않은 함수(no_incoming_calls), 신호 송수신, 시간 조건 후보, 수식 패턴과 연속 호출 후보가 들어간다. 시간은 알려진 하네스 함수와 초시계 상수 비교에서만 추출한다. 분기와 반복문의 실제 실행 순서는 정적 분석만으로 알 수 없다. 보고서에 오브젝트명, 함수 라벨이 들어가므로 공개 전 검토한다. 분석 대상과 보고서는 자동으로 학습하거나 업로드하지 않는다.

## 검증

test_release.py는 제작과 MCP 분석을 검사한다. 전체 설치 후 test_camera.py를 실행하면 예제와 측정 보고서를 다시 만든다. 설치 방법은 이 문서 상단의 v0.5 절을 우선한다.


## v0.4 바운스

examples/bounce.ent를 엔트리에서 열어 실행한다. 예제 시간 단위는 초다. 기존 entry_build_typography가 examples/bounce.json 형식을 읽고 실제 사용자 정의 함수를 만든다. 같은 종류의 바운스는 한 정의를 공유하고, 튀는 횟수만큼 호출한다.

objects 또는 text_groups의 bounces 배열에 필요한 항목을 넣는다. 아래는 한 트랙에 적용한 예시다.

```json
"bounces": [
  {"kind":"position","t":1,"dx":0,"dy":40,"duration":0.8,"count":3,"decay":0.45},
  {"kind":"scale","t":2,"amount":0.3,"duration":0.7},
  {"kind":"direction","t":3,"degrees":-20,"duration":0.7}
]
```

- 좌표는 현재 위치에서 dx, dy만큼 이동한다. 크기 amount 0.3은 최대 130%, -0.2는 최소 80%다. 방향 degrees는 오브젝트의 회전각 변화량이다.
- t는 작품 시작 기준이다. 글자 그룹에는 stagger(글자당 지연 초)를 추가할 수 있다. 기본 duration 0.8초, count 3회(1~8), decay 0.45(0 초과 1 이하). 반동마다 높이는 decay배, 시간은 그 제곱근 배로 줄인다. 가장 짧은 반동은 0.05초 이상으로 지정한다.
- 프로젝트 최상위 카메라 예시 `"camera_bounces":[{"t":4,"duration":1,"dx":8,"dy":-4,"zoom":0.12,"cx":0,"cy":0}]`. 기준점(cx,cy)에서 각 오브젝트의 위치와 크기를 함께 변환한다. zoom 0.12는 12% 확대다. 배경이나 자막 그룹에 `"fixed":true`를 지정하면 카메라 대상에서 제외된다.
- 정지 구간의 단독 바운스는 공용 함수를 사용하며 이동이나 다른 바운스와 겹치면 자동 합성합니다.
- 예제 검증은 설치 후 하네스 폴더에서 `python test_bounce.py`로 실행한다. 이 명령은 예제와 예제 보고서를 다시 생성한다.
- v0.3을 이미 등록했다면 기존 등록 경로에 새 버전의 소스 파일을 덮어쓰고 Codex를 재시작한다. 개인 작업 파일을 먼저 백업한다. 새 경로에 설치하면 등록 경로도 갱신해야 한다.

엔트리 키네틱 타이포그래피를 반복 제작하고, 실제 EntryJS 플레이어에서 실행 품질을 측정하는 로컬 도구다. 프레임 전체를 모양으로 재생하지 않고 글자별 오브젝트, 사용자 정의 함수, 시간 기반 모션을 생성한다.

## 기능

- JSON → .ent 변환. 글자별 PNG 모양 1개 및 실제 좌표·크기·회전·투명도 블록 생성.
- 공통 `wait until` 및 제어 속성별 `ease` 함수. 함수 내부 진행률은 호출 지역변수이므로 서로 다른 글자의 동시 실행이 독립적이다.
- 장면 그룹별 신호로 필요한 오브젝트만 실행. 전체 195개 오브젝트가 시작부터 시간 조건을 검사하는 구조를 줄인다.
- 실제 파일의 사용자 정의 함수, 블록 수, 누락된 리소스 점검.
- EntryJS 4.0.26의 최소 재생 화면에서 엔진 틱 간격, 캔버스 갱신 간격, 오브젝트 최초 표시 시간, 음원 위치와 예정 시각 차이를 JSON에 기록.
- 사용자가 제공한 로컬 MP3/WAV 선택 및 FFmpeg 기반 구간 자르기. 음원 없는 데모도 제공한다.

이 패키지는 엔트리 오프라인 앱을 직접 조작하는 기존 entry-offline-mcp와 함께 사용할 수 있다. 기존 서버의 코드는 수정하지 않는다. 새 MCP는 파일 작성·실행 검증에 집중한다. ChatGPT의 현재 세션에는 자동으로 설치되지 않으며 MCP를 등록할 수 있는 클라이언트에서 실행한다.

## 1. 설치

Python 3.10 이상, Node.js 22 이상이 필요하다. Windows PowerShell, macOS, Linux에서 패키지 압축을 풀고 해당 디렉터리에서 실행한다.

```sh
python -m pip install -r requirements.txt
npm install --ignore-scripts
python -m playwright install chromium
```

Linux는 Chromium 실행 라이브러리가 추가로 필요할 수 있다. 음원 구간 추출을 사용할 때만 FFmpeg를 PATH에 설치한다. 엔진 패키지는 약 90MB이며 Chromium도 설치되므로 처음 설치할 때 시간이 걸릴 수 있다. 이미 EntryJS 또는 Chromium이 준비된 경우 환경 변수 `ENTRY_ENGINE_DIR`, `ENTRY_NODE_MODULES`, `CHROMIUM_PATH`를 지정해 재사용할 수 있다.

## 2. 첫 실행

```sh
python harness.py build examples/demo.json demo_new.ent
python harness.py inspect demo_new.ent
python harness.py test demo_new.ent --seconds 4 --runs 2 --output demo_new_report.json
```

`examples/demo.ent`는 미리 빌드한 무음 테스트 작품이다. 엔트리 오프라인에서 열어 시작하기를 누르면 된다.

## 3. MCP 등록

Codex CLI의 config.toml 또는 호환 MCP 클라이언트에 stdio 서버를 등록한다. Windows 경로 예시는 `codex-config.example.toml`에 있다. Python 가상 환경 사용 시에는 해당 환경의 Python 실행 파일을 지정한다. `ENTRY_WORKSPACE`는 작품·음원·에셋을 넣을 폴더의 절대 경로로 지정한다. MCP 경로를 해당 폴더 안으로 제한하며, 생성 도구는 기존 출력 파일을 덮어쓰지 않는다.

| 도구 | 역할 |
|---|---|
| entry_workspace | 작업 경로와 계획 형식 확인 |
| entry_build_typography | JSON에서 실제 .ent 생성 |
| entry_inspect_project | 작품 구조와 리소스 검사 |
| entry_benchmark_project | EntryJS 반복 실행 및 JSON 측정 결과 |

기존 entry-offline-mcp를 연결하면 완성된 .ent를 실제 데스크톱 엔트리로 열어 UI에서 확인할 수 있다. 두 MCP를 동시에 등록할 수 있다.

## 4. 제작 계획 JSON

`examples/demo.json`을 복사해 수정한다.

- `duration`은 전체 시간(초). 키프레임 시간은 항상 잘라낸 음원의 0초를 기준으로 한다.
- `audio`는 JSON 파일 기준 상대 경로의 사용자 제공 음원이다. `audio_start`, `audio_end`를 함께 추가하면 FFmpeg로 그 구간만 잘라 내보낸다.
- `groups`는 이름과 시작 시각으로 구성된다. 배경과 글자를 같은 그룹에 넣으면 해당 구간 시작에서만 신호를 받는다.
- `objects`는 개별 이미지 또는 단색 배경, 레이어, 키프레임, 종료 시각을 가진다.
- 키프레임 `t`는 시간, `x`·`y`는 엔트리 원점 기준 좌표, `scale`은 배율, `rotation`은 도 단위, `alpha`는 투명도(0=불투명, 100=투명)다. 생략된 속성은 이전 키프레임에서 이어받는다. `ease`는 linear/out/in/smooth를 지원한다. 키프레임은 시간순으로 작성한다.
- `text_groups`는 글자별 오브젝트 자동 생성용이다. text, height, start, stagger, transition, end, group, motion, color, x, y를 설정한다. motion은 drop/slide/spin/zoom/rise이다. 글꼴 파일이 필요하면 font에 상대 경로를 넣는다. 자막은 한 줄 이미지 또는 커스텀 글꼴을 사용하는 별도의 그룹·오브젝트로 구성할 수 있다.
- 모션을 더 다양하게 만들려면 글자별로 원하는 `objects.keys`를 직접 설계할 수 있다. 이징 함수 끝에서 목표 위치를 정확하게 설정한다.

## 5. 제작 및 검증 절차

1. 제공받은 음원과 가사, 구간을 기록한다. 음원은 직접 제공된 파일만 사용한다.
2. BPM 및 실제 보컬 발음 시각을 먼저 조사해 시작·끝 시각을 정한다.
3. 각 구간의 타이포 배치, 글자 강조, 색상, 등장과 퇴장, 카메라 변화 등을 설계한다. 같은 모션을 반복하지 않도록 전후 구간과 비교한다.
4. 글자별 에셋 및 그룹·키프레임을 생성한다. 공통 함수에 시간 보간을 맡긴다. 처음에는 레이어와 시각을 검증한다.
5. inspect에서 누락 에셋, 함수 오류를 점검한다.
6. benchmark를 최소 두 번 실행한다. 엔진 지연과 캔버스 지연을 각각 비교하고, 예정 시각보다 100ms 이상 늦거나 빠른 글자를 조사한다. 정적인 구간에서는 캔버스 갱신이 줄어드는 것이 정상일 수 있으므로 틱 지연과 함께 확인한다.
7. 필요하면 이미지 크기, 동시 움직임 수, 이징 함수 호출을 개선한 후 다시 실행한다. 프레임 저하와 실제 보컬 싱크는 별도 평가 항목이다.

## 제한 사항

- 공식 EntryJS 최소 플레이어에서 실행하며 데스크톱 엔트리 앱과 온라인 편집기 화면의 전체 UI 및 환경을 재현하지 않는다. 플레이어 실행에 불필요한 UI 외부 모듈에는 호환용 간단한 객체를 사용한다. 블록·타이머·소리·렌더링은 EntryJS에서 실행한다.
- 음원 재생 위치와 설정된 등장 시각 간 차이를 측정한다. 보컬을 자동 인식하거나 실제 발음 타임스탬프를 자동 확정하지 않는다.
- 렉 수치는 측정 컴퓨터에 따라 다르다. 캔버스 갱신 횟수는 물리 디스플레이의 FPS와 같지 않다.
- 현재 일반 이징과 키프레임 조합을 지원한다. 완전한 카메라 엔진, 에디터 실시간 수정, 자동 가사 분석, 자동 저작품 분류는 아직 없다. 공통 함수는 속성 조합 및 이징 종류별로 생성된다.
- MCP 연결은 JSON-RPC stdio 초기화·도구 호출로 시험했다. 모든 클라이언트에서의 설치 및 Windows/macOS 실행은 검증하지 않았다.

## v0.2: Windows 자동 등록 및 보컬 싱크


`codex mcp list`에 entry_typography가 enabled로 표시되면 Codex를 새로 시작하고 압축을 푼 폴더를 작업 폴더로 연다. `AGENTS.md`는 제작 규칙이다. IDE의 Codex에서 동일한 사용자 설정을 읽으면 사용할 수 있다. 일반 ChatGPT 웹 채팅은 PC의 로컬 stdio 서버를 자동으로 사용하지 않는다. 이미 설치가 끝난 경우 `.venv\Scripts\python.exe register.py`만 실행해도 된다.

### 보컬 자동 타이밍

1. 원본 음원과 사용자가 제공한 가사 텍스트 파일을 작업 폴더에 둔다.
2. 아래처럼 원본 시간 범위를 지정해 단어별 인식 타이밍을 추출한다. 최초 실행 때 음성인식 모델을 다운로드한다. 음원은 FFmpeg로 로컬에서 PCM으로 읽고 로컬 CPU 추론한다.
3. JSON의 `words`를 확인한다. `start/end`는 잘라낸 구간 기준, `source_start/source_end`는 원본 기준이다. `matched`는 인식 단어와 가사 텍스트가 순서대로 일치한 경우, `review`는 낮은 인식 확률 등 검토가 필요한 경우, `unmatched`는 일치하지 않은 경우다. 확률은 실제 발음 동기 정확도의 보증이 아니다.
4. 계획 JSON의 각 `text_groups`에 0부터 시작하는 `vocal_word_start`를 지정하면 일치하는 단어 시간으로 시작 시점을 갱신할 수 있다. 원본 음원 구간과 계획의 duration/audio_start는 일치해야 한다. 어절 시작이 장면 신호보다 빠르면 명시적인 오류를 반환한다. 끝 시간/이후 키프레임도 다시 확인해야 한다. 미인식 단어의 시간은 추측하지 않는다.

```powershell
.venv\Scripts\python.exe vocal.py align song.mp3 lyrics.txt timing.json --start 45.5 --end 56.7 --model small.en --language en
.venv\Scripts\python.exe vocal.py apply plan.json timing.json synced.json
.venv\Scripts\python.exe harness.py build synced.json result.ent
```

MCP 추가 도구: `entry_align_vocals`, `entry_apply_vocal_timing`. 직접 CLI 사용도 가능하다. 이 방식은 ASR 단어 타임스탬프를 추정하는 기능이며 보컬 분리, 음소 강제 정렬, 음절 경계의 정밀 측정은 아직 구현하지 않았다. 노래의 반주와 반복 가사에서 오차가 생길 수 있다. 모델을 내려받을 수 없는 환경에서는 로컬 모델 디렉터리를 CLI `--model`에 지정할 수 있다.

### 디자인/모션/혼합 모드

계획 파일에 `"mode":"design"`, `"mode":"motion"`, `"mode":"hybrid"` 중 하나를 선택한다. 이것은 제작 의도 및 검수 기준을 지정하는 것이며 그 자체로 스타일을 자동 생성하지 않는다. `examples/motion.json`은 모션 중심 무음 예제다. `text_groups`에는 fan, orbit, swing 모션과 진입 이후의 `after` 키프레임 배열을 추가할 수 있다. 각 after 항목은 t (절대 구간 시각), dx, dy (정착 위치 상대), scale, rotation, alpha (투명도 0–100), ease, stagger를 지정한다. 시간은 이전 키보다 반드시 커야 한다. 직접 작성하는 objects의 keys를 활용하면 기본 프리셋을 사용하지 않고도 임의의 경로를 만들 수 있다.

작가별 연구 및 검수 기준은 STYLE_GUIDE.md를 참고한다. 사용자 요청 없이 기존 작품의 모양·장면·음악을 복제하지 않는다.

## v0.3: 8인 레퍼런스 카탈로그와 고급 모션

8명의 공개 프로필 목록(총 341개 공개 작품, 예술 분류 175개)과 공개 기술 자료를 연구했다. 전체 작품을 재생하거나 코드 분석한 것은 아니다. 튜포는 썸네일을 일부 확인했고 Trick_, 메이니, bpdq는 공개 함수 설명과 실제 편집기 메뉴를 확인했다.

- `entry_reference_catalog`: 작가별 공개 목록 통계, 대표 작품, 기술 자료, 확인 범위, 적용 아이디어 반환.
- `entry_analyze_reference`: 사용자가 직접 제공한 로컬 .ent 또는 project.json의 정적 구조 분석. 파일에서 미디어를 추출하거나 재생하지 않는다. 오브젝트, 사용자 함수, 신호, 타이머, 루프, 모션, 복제 관련 블록 통계를 기록한다.
- `entry_benchmark_project`에 `trace_names` (최대 8개 정확한 오브젝트 이름) 추가. 실제 엔진의 좌표/크기/회전 샘플을 약 0.1초 간격으로 JSON에 기록. 추적은 약간의 측정 오버헤드를 발생시킬 수 있다.
- 11가지 곡선: linear, out(사인 out), in(제곱 in), smooth(사인 in-out), sine_in, cubic_in, cubic_out, circ_in, circ_out, back_out, elastic_out. 뒤의 두 곡선은 위치/회전에만 지원하고 크기와 투명도 변경과는 동시에 사용할 수 없다.
- 키프레임의 `arc`: 시작점에서 목표점까지 원호 이동. 0(직선) 또는 부호 있는 5~270도. 양수는 Entry의 x 오른쪽/y 위 좌표에서 반시계. 예시: `{"t":1.6,"x":100,"y":-50,"arc":180,"ease":"linear"}`. 글자 진입은 `entry_arc`, 후속 키는 `after[].arc`로 지정. 기존 프리셋과 독립적이다. 카메라 전용 리그, 비균일 축 스케일, 전체 곡선 조절 파라미터는 아직 구현하지 않았다.

```powershell
.venv\Scripts\python.exe reference.py catalog
.venv\Scripts\python.exe reference.py analyze example.ent --output analysis.json
.venv\Scripts\python.exe harness.py build examples/advanced_motion.json advanced.ent
```
