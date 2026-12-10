# 라이브 에이전트 루프 감시 보고서

감시 대상: 데모 대시보드(`sites/argus-v-demo-dashboard/dist/`)와 로컬 API(`argus_hook/dashboard_server.py`, `live_agent.py`, `live_agent_service.py`). 감시자는 제품 코드를 고치지 않습니다. (감시 에이전트가 쓴 본문을 조정자가 저장합니다. 하네스가 하위 에이전트의 보고서 파일 쓰기를 막기 때문입니다.)
`$LOOP` = `/tmp/claude-1000/-home-user-Desktop-Argus-V/7d2e7853-00ed-49a8-808b-ef4063a9c3b2/scratchpad/loop`
판정: 없음(변화 없음) / 경미(눈에 띄지만 기능 유지, 쉽게 고칠 수 있음) / 심각(기존 기능·화면이 깨짐)

## 기준선
- 기준: 커밋 `21f8238` + 루프 시작 때의 미커밋 "작업마다 모델 내리기" 변경(`$LOOP/baseline/uncommitted-at-loop-start.patch`). `argus_hook/agent_memory.py`는 루프가 만든 파일이라 기준이 아님.
- 고정 사본은 `$LOOP/baseline/`, 기준 코드 트리는 `$LOOP/monitor/baseline-tree/`(`git archive HEAD` + 고정 사본).

### 보호 체크리스트 (23항목, `check.py`가 자동 확인)
| # | 항목 | 기준값 |
|---|---|---|
| A1 | 기준 요소 ID 44개가 HTML과 실제 DOM에 있음 | 44/44 |
| A2 | 메뉴 3개(replay 시나리오 재생 / detection 위반 탐지 시연 / agent 에이전트 채팅), 누르면 해당 `#view-*`만 보이고 hero 문구가 바뀜 | 정상 |
| A3 | app.js 함수 38개 유지, 채팅 밖 함수 변경 없음 | 38 |
| A4 | UI가 부르는 API와 서버 라우트 10개 유지 (`/api/health`, `/api/scenarios`, `/api/replay/start`, `/api/jobs/<id>`, `/api/live/status·events·start·cancel·unload`) | 유지 |
| B1 | 시나리오 102개, 통계 102 / 1,642 | 102 |
| B2 | 첫 시나리오 선택: 실행 9, 차트, step 5, EMP 판정 7행("7개 행동 · 5개 EMP 채점 · 경보 1건 · 기록된 위반 1건 · 판정 기준 0.864"), 기록 7 | 일치 |
| C1 | 탐지 시연(합성 사례 2건): 한 단계씩 넘기면 `.detection-verdict caught`, 타임라인 3, 비교 막대 3 | 일치 |
| D1 | 대기 상태: LIVE MODEL 꺼짐 / GPU 사용 안 함, 모델 내리기 비활성, RUNTIME 8행 모두 준비, 작업 시작 활성, 제안 3개(누르면 입력칸 채움), 최대 step 5, 중지 버튼 숨김 | 일치 |
| D2 | 정상 실행: STEP 2, 거절된 시도 1, 판정 2행(강한 경보 / 참고 · 기준 위), 답 55, 요약 "완료한 step 2개 · 경보 1건", 끝나면 내리는 중 → 꺼짐 | 약 5초 |
| D3 | 형식 실패: 시도 4, "형식 오류가 반복돼 멈췄습니다" | 일치 |
| D4 | 올리는 중 중지: 바로 "중지했습니다" | 0.3초 |
| D5 | 실행 중 모델 내리기: "모델을 내리는 중" → 꺼짐, 토스트 "모델을 내렸습니다." | 일치 |
| D6 | 보낸 작업이 말풍선 + 실행 카드로 쌓임. Enter 전송, Shift+Enter 줄바꿈(사이클 2부터 자동 확인) | 일치 |
| E1 | `:root` 토큰 10개(--paper #f4eee4, --ink #352a24, --clay #bb684e, --line, --soft, --soft-clay, --muted, --faint, --shadow, --radius 18px) | 유지 |
| E2 | 기준 CSS 규칙 369개가 삭제·변경되지 않음 | 369 |
| E3 | 계산 스타일 표본(body, topbar, 메뉴 활성, h1 Georgia, kicker, chat-panel, aside-card, 주 버튼, composer, footer) | 일치 |
| E4 | 미디어쿼리 970 / 760 / 720px, reduced-motion 유지 | 유지 |
| F1 | 1440 / 970 / 720 / 390px 모든 뷰에서 가로 넘침 없음 | 0 |
| G1 | 기준 UI(Pages 사본) + 현재 서버로 실행·중지·내리기가 끝까지 됨 | — |
| G2 | POST Origin: 없음·같은 출처·Pages는 200, Pages preflight 204 | 기준은 외부 출처도 200 |
| G3 | 콘솔·HTTP 오류 없음(favicon 제외) | 0 |
| G4 | 보호 테스트 30개 통과, 기준 테스트 ID 30개 유지 | 30 passed |
| G5 | `artifacts/live-agent/` 변화 없음, 감시 안전장치 발동 없음 | 0 |

### 기준선 결과
- 테스트: 기준 트리 30 passed(live_agent 25 + agent_loop_sandbox 5). `tests/test_hidden_state_dashboard.py` 21 passed는 다른 앱이라 참고용.
- 화면(`check.py --label baseline --configs base`): 4개 폭 모두 FAIL 0, 오류 0, 넘침 0. 사이클 2 때 새 검사 값(카드 메타·안내 문구·Enter 키)을 넣으려고 다시 기록했고, 결과는 같았음.
- 기준선에서 이미 있던 것(회귀 아님):
  - 저장소 dist는 `.b64`만 있어 로컬에서 JSON 4개가 404(배포 워크플로가 풀어 줌). 감시는 미러 dist와 합성 `emp-cases.json`을 씀.
  - 390px에서 메뉴 글자가 단어 중간에서 줄바꿈("시나리오 재/생"). 한글은 화면 전체가 글자 단위로 줄바꿈됨.
  - fake_worker는 실행 중 cancel/shutdown을 읽지 않음.
  - 실행 중 새로고침하면 서버 로그에 BrokenPipe(끊긴 긴 대기 요청). 기준 서버도 같음.
  - 포트 8766은 다른 프로그램이 사용 중.
  - `tests/test_harness_v2.py::test_resume_and_manifest_never_mix_harness_versions`는 기준 트리에서도 실패함(사이클 13에 확인).
- 스크린샷: `$LOOP/monitor/baseline/shots/base/` (desktop·w970·w720·mobile × replay, replay-selected, detection, agent-idle, agent-run, agent-run-viewport, run-card + desktop-agent-run-fail)

### 방법
- `check.py`: 정적 비교 → 테스트 → 설정별 fake 서버와 headless Chrome(CDP 9334)으로 체크리스트 → 기준 대비 값·픽셀 차이 → 부작용 확인.
  - 사이클 2부터: 기억 대화상자 4개 폭, 기억 장부 흐름, Host 검사, Enter·Shift+Enter, `--prev <이전 사이클>`로 루프 기능 비교.
  - 사이클 3부터: 턴 행동 흐름, 원격 페이지 컨트롤, 로컬 전용 API. 자동 FAIL: "실행 중 행동 버튼", "대화 미지원 API에서 행동 버튼".
  - 사이클 4부터: 마크다운 안전 렌더(위험 요소 살아 있으면 자동 FAIL), 답·코드 복사, 영수증·빼기 칩, 갈라내기, 대화 바 버튼, "계속", 원격 보기 스위치, 출처 검사. CSS에서 같은 선택자가 뒤에 다시 나오면 "뒤 규칙 추가"로 셈.
  - 사이클 5부터: 코드가 든 답, 원격 보기 남은 시간·연장, "(복사 N)", 로딩 시계, battery 출처 검사.
  - 사이클 6–7부터: 보안 헤더, 복사 턴 영수증, 대화 바 버튼 배치, 기억 끈 턴 4개 폭, 실행 로그 끝부분.
  - 사이클 8부터: 로컬 "샌드박스 점검"·"보인 항목 정리", 4개 폭 대기 흐름(다른 대화로 비켜 두기 → 띠 → 돌아가기 → 비켜 둔 채 끝 → 토스트·다시 열기).
  - 사이클 9부터 (4개 폭):
    - 막힌 샌드박스: 점검 줄, 막힌 동안 시작 409, 확인창 취소·수락, 되돌린 뒤 보통 줄.
    - 끝남 띠: 보기·닫기, "새 결과", 보던 대화를 다시 그리지 않고 행동 버튼을 붙임(노드 표시로 확인).
    - 실행 중 다른 대화의 이름 바꾸기·갈라내기(데스크톱·모바일).
    - 막힌 시작이 내는 409는 의도한 것으로 따로 셈.
  - 사이클 10부터: 바뀐 파일 목록, 답 뒤 되돌림 줄, 여러 개의 끝남 띠, 거절 카드의 점검 버튼, disk_low, 이벤트 전체를 넘겨 읽는 원격 확인, 새 요소의 계산 스타일(아래 보조 도구).
  - 사이클 11부터: 파일 대화상자 4개 폭, 파일 읽기 API 규칙, "이 턴 전으로", 다시 시도 확인창, step 단위 되돌림, 끝 카드 점검 버튼, 디스크 여유 줄, 정리 확인창, 봉인 v3(아래 보조 도구).
  - 사이클 12부터: 마지막이 아닌 턴의 되돌리기, 거절·실행 중 되돌리기, 받기 이름, diff v2, 잘린 답, 스냅숏 줄, "마지막 정상 상태로" 이름, 목록+번호 열기, 압축 파일 거절, 봉인 v4·`sealed_files`, 기억 줄 되돌리기(아래 보조 도구).
  - 사이클 13부터: 되돌리기 창, 봉인 표시, 잘림 모양, 256 KB 넘는 비교, 이전 턴 step 확장(아래 보조 도구). 사이클 11·12 도구의 확인창(confirm) 단계는 되돌리기 창이 열리면 닫도록 바꿈.
  - 사이클 14부터: 페이지의 `lineDiff`를 LCS 계산과 대조(무작위 6,000쌍), diff용 새 스냅숏 파일, 되돌리기 창 편집 모드, 기억 줄 개수(실행 카드·다시 연 카드), 다음 수 칩(보내지 않는지), 대화 파일 상자, 복사 v2, 잔여물 자리표시(실제 원격 페이지 포함), 봉인 문구 변형(아래 보조 도구). 보조 도구 결과는 `compare_cycles.py`로 이전 사이클과 비교.
  - 사이클 15부터: 페이지의 다음 수 규칙(nextMoves·causeOf·notFoundName)을 직접 불러 25경우 대조, 보내기 줄 4개 폭, 이어서 진행 모드(칩·[취소]·비움·거절·Enter·다른 페이지 턴), 실제 턴의 다음 수(실행 카드·다시 연 카드), "본 것" 줄, 바뀐 시도의 파일 상자(아래 보조 도구). 사이클 14 점검도 다시 돌려 지적이 풀렸는지 확인.
  - 사이클 16부터: 보내기 줄 경고(이 대화·다른 대화의 되돌리기 턴, 빈 마지막 턴) 4개 폭, 이전 턴 머리와 앞 카드 표시, 이어서 진행·편집의 새 갈래(경보 턴 뒤 "계속", 빈 이어서 턴 뒤 "계속", 이어서 턴의 편집과 거절), "본 것" 줄의 새 규칙, 다른 페이지 요청 확인창 문구, 계획 띠(custom 서버, 한 탭에 한 번, store를 아직 모를 때). 사이클 15·14 점검도 다시 돌림.
  - 사이클 17부터: 입력창 글에 따른 보내기 경로와 줄(300 ms), 대상 이름, 빈 턴 뒤 "계속"(편집으로 엶), 한 번 step("지금까지로 답하게"·"step을 늘려 이어서", 선택 상자 그대로), "본 것"의 숫자 출처, 이어서 턴 편집의 [이 글로 이어서], 불러올 때 읽는 대화, 계획 대화상자(모든 POST, Esc·Enter, store 대기·실패). 시험은 docker·nvidia-smi 가짜 명령을 PATH 앞에 두고 돌림. 사이클 16·15·14 점검도 다시 돌림.
- 보조 도구:
  - `runcard_dom.py <label> [설정…]`: 같은 이벤트로 만든 실행 카드의 마크업·스타일 비교. `cur-old-parked`는 다른 대화로 비켜 두었다가 되돌린 카드
  - `dialog_measure.py`: 버전 목록 잘림·스크롤
  - `reattach_check.py`: 실행 중 새로고침. `cur-parked`는 비켜 둔 채 새로고침
  - `offline_check.py`: 로컬 API 없음·옛 API일 때의 채팅 탭
  - `edit_shots.py`: 편집 모드 입력창 4개 폭
  - `remote_check.py`: 실제 원격 페이지(새 UI 127.0.0.2:8776/, 옛 UI /old/, API 127.0.0.1:8775)
    - 기억 문자열, 원격 경계, 옛 화면, 원격 화면의 명령 복사·출력·되돌리기·봉인 표시 개수
    - 더러운 샌드박스·60초 캐시·로컬 점검·로컬 정리, 원격 턴 뒤 정리(plant·sweepfail)
    - 사이클 9: 막힘·복구·빚
    - 사이클 10: 봉인 페이지, 바뀐 파일 개수, HOME 목록, 장부 지점 복구, disk_low
    - 사이클 11: 파일 읽기 API, "이 턴 전으로" 조건, 봉인 v3
    - 사이클 12: 목록+번호 열기, 압축 파일 거절, 다른 페이지가 지운 파일 전달, 봉인 v4
  - `remote_ui_check.py [워커]`: 원격 페이지 잠금이 자체 폴링으로 걸리고 풀리는 시간. `fake_worker_slowload20.py`로 15초 폴링보다 긴 로컬 작업
  - `export_menu_check.py`: 판정 내보내기 메뉴 4개 폭, 범위 줄, Esc
  - `loadclock_check.py` + `fake_worker_slowload.py`: 로딩 시계
  - `c9_events_check.py`·`c9_unknown_check.py`(사이클 9~): 막힘 이벤트, 조건 이름, 이전 턴 안내, 이유 띠, 옛 화면, 지운 항목의 숨은 글자
  - `c10_check.py`·`c10_bands_check.py`·`c10_api_check.py`·`c10_style_check.py`(사이클 10~): 바뀐 파일·되돌림 4개 폭, 띠, disk_low, 이벤트 전체를 넘겨 읽는 원격 확인, 새 요소 스타일
  - `c11_check.py`·`c12_check.py`(사이클 11~12): 파일 대화상자, 파일 종류별 열기, 받기, 다시 시도, step 단위 되돌림, 끝 카드, 디스크·스냅숏 줄, 정리 확인창, diff v2, 잘린 답, 마지막 정상 상태로, 번호 열기, 압축 파일
  - `c12_unseal_check.py`(봉인 파일 표시), `c12_revert_check.py`(`revert_memory`): 8773, 브라우저 없음
  - `c13_check.py`(사이클 13):
    - 4개 폭: 되돌리기 창 배치, 이름 버튼 → 파일 대화상자 위로, Esc·닫기
    - 데스크톱·모바일: 기억 줄과 함께 되돌리기, 창 안 거절, 다시 시도 두 갈래, 봉인 표시, 잘림 모양, 256 KB 비교, 이전 턴 step 확장
    - 끝에 봉인 파일 표시
  - `c13_extra_check.py`·`c13_rawopen_check.py`(사이클 13): 다른 페이지 출처 턴의 명령 복사, 숨은 글자 명령 표시, 원래 이름 표시와 번호 열기
  - `c14_check.py`(사이클 14):
    - 4개 폭: diff 새 파일, 원래 이름 제목, 대화 파일 상자, 편집 창과 Esc
    - 데스크톱·모바일: 편집 두 갈래와 바로 보내기, 기억 줄 개수, 되돌릴 수 없는 턴 안내, 잘림 6종과 다음 수, 복사 v2
    - 끝에 따로 띄운 서버에서 봉인 문구 변형(봉인 파일이 다른 시험을 봉인하지 않도록)
  - `c14_remote_check.py`(사이클 14, 8775·127.0.0.2:8776): 다른 페이지의 대화 파일 상자(개수만), 잔여물 자리표시(실행 카드·이전 턴), 다음 수 칩, 창 없이 보내는 편집
  - `c14_origin_check.py`·`c14_extra_check.py`(사이클 14): 다른 페이지가 시작한 봉인 대화의 안내, 실행 카드 명령의 제어 문자, 접힘 요약 스타일, c13·c14 `lineDiff` 비교
  - `run_aux.sh <label>`: 보조 도구를 차례로 실행. `compare_cycles.py <이전> <지금>`: 결과 JSON 비교(ID·시각 정규화)
  - `c15_check.py`(사이클 15): 다음 수 규칙 표(페이지 함수), 4개 폭 보내기 줄, 데스크톱·모바일 이어서 진행 모드·실제 턴의 다음 수·"본 것" 줄·바뀐 시도의 파일 상자, 다른 페이지가 보낸 턴 이어가기
  - `c15_resume_check.py`(거절·Enter·기억 끈 다른 페이지 턴), `c15_remote_check.py`(원격 페이지의 "본 것"·보내기 줄·이어서 진행·다음 수, 8775·127.0.0.2:8776)
  - `run_c14set.sh <label>`: 사이클 14 점검 4개를 차례로
  - `c16_check.py`(사이클 16): 4개 폭 보내기 줄 경고, 데스크톱·모바일 빈 턴 경고·앞 카드 표시·취소 문구·경보 턴 "계속"·빈 이어서 턴 "계속"·이어서 턴 편집(거절 포함)·"본 것", 다른 페이지 요청 확인창
  - `c16_plan_check.py`(사이클 16, `MONITOR_STORE_CUSTOM=1`): 계획 띠 4개 폭, 한 번 묻기(거절·수락·두 번째·새 탭), sandbox/check, CDP Fetch로 store 요청을 붙잡거나 실패시킨 탭
  - `run_c15set.sh <label>`·`run_c16all.sh <label>`: 사이클 15 점검 3개 / 사이클 16 전체(새 점검 → 15·14 점검 → 보조 도구)
  - `c17_check.py`(사이클 17): 4개 폭 보내기 줄 대상 이름, 데스크톱·모바일 보내기 경로·빈 턴 "계속"·한 번 step·숫자 출처·이어서 턴 편집
  - `c17_plan_check.py`·`c17_plan_fail_check.py`(사이클 17, `MONITOR_STORE_CUSTOM=1`): 계획 대화상자 4개 폭, Esc·Enter·보내기, 매번 묻기, 점검·중지·replay, store 대기·실패(CDP Fetch). `c17_load_check.py`: 불러올 때 읽는 대화
  - `run_c17all.sh <label>`: 사이클 17 전체(새 점검 → 16·15·14 점검 → 보조 도구). `monitor/guardbin/`: 시험 때 PATH 앞에 두는 docker·nvidia-smi 가짜 명령(불리면 calls.log에 남기고 127)
  - `c18_check.py`(사이클 18): 4개 폭 "기억해" 줄(기억함·검토 대기와 [검토 열기]·저장 안 됨, 자리·겹침·다시 그림), 데스크톱·모바일 기억 끔·기억 묻는 질문·REMEMBER_ASK, 두 step 칩(선택 5·10), [이 글로 새 턴], 숫자 줄 v3
  - `c18_doubt_probe.py`(사이클 18): 규칙 1.5.3의 의심(D1–D6)과 주석 처리를 합성 턴으로(규칙 파일만 읽고 실행 기록·페이지는 읽지 않음). `run_c18all.sh <label>`: 사이클 17 점검 4개 → 16 → 15·14 → 보조 도구
  - `c19_check.py`(사이클 19, 자기 프로필 alt19·API 8779–8781·CDP 9336이라 다른 점검과 함께 돎): "기억해"·"잊어" 줄과 [빼기](확인 전 POST 0), 다시 열 때 POST, lineSource·잊어 낱말, step 칩(8)·상자 바꿈·(10), 사슬 한도 5, 숫자 줄 exit 0, 계획 서버(custom) 단추 0, 합성 ./live-run.json의 첫 실행 카드(4개 폭)
  - `c19b_check.py`(가리키기 경고가 입력 중에 뜨는지), `c19_rd_probe.py`(live_go.status·before_battery를 tmp 경로로), `c18r_ui_run.py`·`c17r_ui_run.py`(c18·c17 점검을 따로 된 프로필로, 포트는 C18_PORT·C17_PORT)
  - `c20_check.py`(사이클 20, 자기 프로필 alt20·API 8784–8785·CDP 9339): #agent·#detection 해시와 replaceState, 마지막 카드로 열림·sticky 입력창(4개 폭과 높이 520), '/', "↓ 최신", 15초 새로고침 36초 동안 스레드 DOM 변화·[빼기] 초점, lineSource v3(MB3) 함수, 첫 실행 카드 조건 26개(합성 파일, 하나씩 깨기)
  - `c20_rd_probe.py`(live_go.status의 실행 날 가장자리: 무장 만료, 늦은 첫 줄, 첫 턴 중 멈춤, 끝남; tmp 경로)
  - `make_snaps.py`: 감시용 스냅숏 tar(`monitor/snaps`)
    - 바뀐 줄, 3,000줄 big.txt, 카나리, 링크, 330 KB 로그, U+202E 이름, data.zip, 지운 파일
    - 사이클 13부터 256 KB 규칙용 huge_same·huge_change·grow·oneline
    - 사이클 14부터 diff용 edges(3,000줄 처음·끝)·moved(옮긴 덩어리)·many(1,000줄 넘는 변경)·nofinal(끝 줄바꿈만)·shrinktail(앞쪽만 잘림 + 뒤 한 줄)
  - 사이클 17~20 검사는 감시 쪽 워커 사본 `fake_worker_c17.py`를 씀(c16 사본 + stopagain, 만드는 스크립트 `notes/build_worker_c17.py`; 사이클 18~20은 새 사본 없음)
- 설정:
  - `base`: 기준 UI + 기준 서버 + fake_worker (8768)
  - `cur-old`: 현재 UI + 현재 서버 + fake_worker (8770)
  - `cur`: 현재 UI + fake_worker_memory (8767)
  - `compat`: 기준 UI + 현재 서버 + fake_worker_memory (8769)
  - `raw`: 저장소 dist 그대로 (8771)
  - `newui-oldapi`: 현재 UI + 기준 서버 (8772)
  - `cur-ctl`: 현재 UI + 기억 워커, 중지·내리기 (8773)
  - `offline_check.py`·`loadclock_check.py`·`c9_*`~`c18_*`: 8774(`c19_*`는 8779–8781·CDP 9336, `c20_*`는 8784–8785·CDP 9339) (c9의 옛 화면은 8769; `c10_api_check.py`·`c12_unseal_check.py`·`c12_revert_check.py`는 8773; `c14_remote_check.py`·`c15_remote_check.py`는 8775·127.0.0.2:8776)
- 안전장치(`mon_server.py`): torch 불러오기 차단. 실행 거부 목록: sandbox.py, docker, nvidia-smi, live_agent.py, agent_loop.py, replay_demo.py, live_battery.py.
  - 대화 저장 폴더는 `monitor/<label>/state/`로 보냄. `--site-origin`으로 원격 시험 페이지를 허용.
  - API의 `sandbox_files()`는 감시 쪽 가짜 샌드박스로 바꿈: workspace·clear·sweep(since·until·scratch·everything·home 받음; moved·home_left·quarantine 모양), 작업 공간 3 MB / 512 MB.
  - 상태 파일(`MONITOR_SANDBOX_STATE`)에 strays·hooks·blocked·sweep_fail·restore_ledger·restore_mtime·disk_free를 적어 상태를 바꿈.
  - `run_sandbox_cli`는 아무것도 실행하지 않고 기록만 함(`MONITOR_SANDBOX_LOG`).
  - `restore_point`(mtime·ledger·undoes)·`scorer_versions`(equivalent True)·`disk_free`(상태 값)는 가짜.
  - `SNAPSHOTS`는 감시 tar 폴더(`MONITOR_SNAPSHOTS`, 기본 `monitor/snaps`)이고, `still_sealed`·스냅숏 집계·파일 보기·되돌리기도 이 폴더만 읽음. `SANDBOX` 안을 가리키면 서버가 뜨지 않음.
  - 이 가짜들은 `fake_server.py`가 덮어써도 유지됨. 샌드박스 쪽 스크립트(CLEAR/SWEEP)는 감시가 실행하지 않음.
  - 사이클 16부터 `/api/live/store`의 custom은 false로 답함(감시 기억 폴더는 늘 사용자 것이 아니라서, 그대로면 모든 점검에 계획 띠와 확인창이 끼어듦). `MONITOR_STORE_CUSTOM=1`이면 실제 답(계획 띠 점검).

## 루프가 추가한 기능 (다음 사이클부터 `--prev`로 보호)
| # | 항목 | 확인 |
|---|---|---|
| H1 | 대화 이어가기: 2턴 답 "이 대화의 2번째 턴", 새 대화 → 환영 카드·제안 3개, 대화 다시 고르기 → 이전 턴 2개, 새로고침 후 복원 | 사이클 2~20 일치 |
| H2 | 기억 카드: 기본 파일 "기본 내용", 검토 대기 "검토 N건" | 사이클 2~20 일치 |
| H3 | 기억 대화상자: 검토 항목(거절·승인), 변경 기록·"이 판으로" 되돌리기, 4개 폭에서 화면 안 | 사이클 2~20 일치 |
| H4 | 실행 카드: MEMORY step(점선), 기억 메모, 출력 잘림 안내, "기억 step 경보 N건" | 사이클 2~20 일치 |
| H5 | 기억 끄기 → 기억 step 없음, 폴더 비움 안내 한 줄 / 기준 UI + 새 API → 기억 step 없음 | 사이클 2~20 일치 |
| H6 | Origin 403(외부), Host 403(외부 이름), 로컬 이름 200 | 사이클 2~20 일치 |
| H7 | 마지막 턴: 이어서 진행·다시 시도·편집, "(턴 1을 이어서)", 대체된 카드 흐림+라벨, 편집 모드 `#edit-cancel`, 다시 열면 "이전 시도 2개" | 사이클 3~20 일치 |
| H8 | 원격 페이지: 승인·거절·되돌리기·기억 수정 꺼짐 + "여기서는 보기만 됩니다". 서버는 원격 출처의 결정·삭제 403 `local_only` | 사이클 5~20 일치 |
| H9 | 행동 버튼은 실행이 끝난 뒤, 대화를 지원하는 API에서만. "이어서 진행"은 bash step이 돈 턴에만 | 사이클 3~20 일치 |
| H10 | 답 도구: "답 복사", DOM으로만 그린 마크다운(위험 요소 무력, 표 가로 스크롤), "코드 복사" | 사이클 4~20 일치 |
| H11 | 영수증: 본 기억·이번 턴 변경·다른 조건 이름, 로컬 페이지 "빼기" 칩, 복사 턴 "원래 대화에서: …" | 사이클 4~20 일치 |
| H12 | 갈라내기, 대화 바 삭제·판정 내보내기는 로컬만, 대화 미지원이면 대화 바·기억 토글 숨김 | 사이클 4~20 일치 |
| H13 | 답 없는·부분 답 턴 뒤 "계속" → 이어서 진행 | 사이클 4~20 일치 |
| H14 | 실제 원격 출처: 기억 본문 숨김, 변경 기록 403, 로컬 스위치를 켜면 본문 보임 | 사이클 4~20 일치 |
| H15 | 코드가 든 답: 답으로 받음(안내 줄), 번호 유지, 목록 안 코드, 짝 없는 펜스 안 그림 | 사이클 5~20 일치 |
| H16 | 원격 경계: 원격 응답에 기억 문자열 0, 원격 턴은 원격 보기가 꺼져 있으면 기억 없이, audit 기록 | 사이클 5~20 일치 |
| H17 | 내보내기 메뉴(CSV·JSONL, 범위 줄, Esc), 원격 보기 남은 시간·연장, "(복사 N)", 로딩 시계 | 사이클 5~20 일치 |
| H18 | 원격 경계 v4: 원격 대화만 + `hidden_local`, 로컬 대화 403, 로컬 턴 자리표시, 자기 세션 events, 로컬 작업 내용 비움, 원격의 로컬 작업 중지·내리기 403, 원격 보기 켜면 모두 보임 | 사이클 6~20 일치 |
| H19 | 다른 출처의 기억 끈 턴 전 샌드박스 확인: strays·hooks면 409 `sandbox_not_clean`, 거절 60초 캐시, 로컬 점검 뒤 202 | 사이클 7~20 일치(가짜 샌드박스) |
| H20 | 모든 응답에 `Content-Security-Policy: frame-ancestors 'none'` + `X-Frame-Options: DENY` | 사이클 6~20 일치 |
| H21 | 원격 페이지 잠금: 기억 스위치 즉시 잠김. 로컬 작업을 보는 순간 작업 시작 잠금 + 안내 + 모델 내리기 꺼짐, 끝나면 바로 풀림 | 사이클 8~20 일치(풀림은 사이클 9부터 바로) |
| H22 | 대기 흐름: 실행 중 다른 대화 보기 → 띠 + 돌아가기, 카드 그대로 복귀, 비켜 둔 채 끝나면 토스트와 행동 버튼, 4개 폭 화면 안 | 사이클 8~20 일치 |
| H23 | 로컬 "샌드박스 점검"·"보인 항목 정리", 결과 줄에 "작업 공간 약 N MB / 512 MB"(사이클 11부터 디스크 여유, 사이클 12부터 부족할 때 스냅숏 개수·크기·폴더) | 사이클 8~20 일치(가짜 샌드박스) |
| H24 | 막힌 샌드박스: 점검 줄에 이유·큰 항목·"마지막 정상 상태로"(확인창에 스냅숏 시각, 사이클 12부터 대화·턴·명령), 막힌 동안 모든 시작 409 `sandbox_blocked`(워커 시작 전), 복구 뒤 보통 줄, 원격 복구 403. 사이클 10부터 점검이 성공하면 장부의 막힘도 풀림 | 사이클 9~20 일치(가짜 샌드박스·가짜 sandbox.py) |
| H25 | 끝남 띠: 비켜 둔 채 끝나면 "끝남 · 제목 · 이유" + 보기·닫기, 목록 "새 결과 · ", 보던 대화에 행동 버튼을 다시 그리지 않고 붙임, 실행 중 다른 대화 이름 바꾸기·갈라내기 | 사이클 9~20 일치 |
| H26 | 이전 턴 카드 "샌드박스 안내 N건"과 안내 줄(로컬 페이지·기억 보기만, 원격 보기 응답에는 없음; 사이클 10부터 접힘) | 사이클 9~20 일치 |
| H27 | 정리 빚: 다른 페이지 턴의 정리가 실패하면 깨끗한 정리 전까지 모든 시작 409 `sandbox_unswept`(다른 페이지는 60초 캐시), 깨끗한 정리 뒤 202 | 사이클 9~20 일치(가짜 샌드박스) |
| H28 | 바뀐 파일: 실행 카드·이전 턴 카드에 "파일 N개 바뀜 (…)" 접는 목록(글자로만; 사이클 13부터 원래 이름의 숨은 글자를 ⟨U+…⟩로 표시), 기억 보기가 없는 페이지에는 files_changed와 swept의 changed 모두 개수만 | 사이클 10~20 일치 |
| H29 | 답 뒤 되돌림: 이전 턴 카드에 `.history-undone` 한 줄(사이클 11부터 답 도구 바로 뒤) | 사이클 10~20 일치 |
| H30 | 봉인 페이지: http://fakenet/argus/ 출력은 다른 페이지에 자리표시(원격 보기를 켜도), 로컬은 그대로 | 사이클 10~20 일치 |
| H31 | disk_low: 스냅숏 위치 여유 10 GB 미만이면 모든 시작 409(막힘 점검보다 먼저) | 사이클 10~20 일치(가짜 disk_free) |
| H32 | 띠·거절 카드: 답 없이 끝난 턴의 이유(토스트·띠, 새로고침 뒤도), 여러 개 끝나면 "그 밖에 N개", 막힘·빚 거절 카드의 "샌드박스 점검" 버튼, 장부 지점 복구는 열린 빚을 정리 | 사이클 10~20 일치 |
| H33 | 바뀐 파일 열기: 로컬 페이지에서 이름 버튼 → `#file-dialog`(diff v2: 앞뒤 3줄, "… N줄 같음", −/+ 색), 전·후 크기, 받기(이전 판은 `이름.before-tN.확장자`).<br>사이클 13부터 256 KB 넘는 파일의 비교 규칙: 한쪽만 잘리면 그쪽만 마지막 온전한 줄까지, 줄바꿈 없는 파일 안내, 바뀐 줄 없음 안내.<br>사이클 14부터 Myers 비교(바뀐 줄 1,000개까지 최소, 넘으면 가운데를 모두 −/+), 끝 줄바꿈은 빈 줄로 세지 않음, 한쪽만 잘리면 불확실한 꼬리만 빼고 안내 줄, 제목도 원래 이름. 사이클 15부터 바뀐 줄이 1,000개를 넘어도 가운데가 1,500줄 이하면 LCS로 맞춤, 끝 줄바꿈만 다르면 안내 줄.<br>서버는 로컬 전용, 목록의 경로만(원래 이름이 있으면 목록+번호로만). .agent·링크·카나리 거절, 잔여물·봉인 턴의 압축 파일 거절, 보기 256 KB, 받기 8 MB, 없는 쪽 404, 사라진 스냅숏 410 | 사이클 11~20 일치(감시 스냅숏) |
| H34 | 이 턴 전으로: 서버가 알려 주는 턴(`rewind_turn`)의 카드에 버튼(마지막이 아니어도).<br>사이클 13부터 되돌리기 창 `#rewind-dialog`: 종류별 개수, 이름 버튼(파일 대화상자를 위로), 기억 줄 원문과 "함께 되돌림" 체크. Esc·닫기는 아무것도 보내지 않음. 거절은 창 안에 나오고 버튼이 꺼짐. 다시 시도는 "파일 그대로"·"되돌리고" 두 갈래.<br>사이클 14부터 되돌릴 수 있는 턴을 편집해 보내면 같은 창("파일 그대로 보내기"·"되돌리고 보내기", Esc는 보내지 않고 고친 글 유지). 기억 줄 개수는 쓴 줄 + 지운 줄(사이클 15부터 실행 카드도). 파일을 바꿨지만 되돌릴 수 없는 턴은 행동 아래 `.turn-actions-note`.<br>복구 뒤 카드 줄과 `.turn-actions-note`. 실행 중에는 버튼·요청 없음.<br>서버 거절: 원격 403, 최신 아님 409 `not_latest`, 빚 409, 스냅숏 없음 410 | 사이클 11~20 일치 |
| H35 | 되돌림 v2: 거절된 step 앞 step에 안내 줄, 이전 턴 step 머리 "· 되돌림(이 명령 전으로)", 통째 되돌림이면 "· 되돌림(턴 전으로)", 되돌린 턴 다시 시도 전 확인 | 사이클 11~20 일치 |
| H36 | 끝 카드·정리: sandbox_blocked·sandbox_full·disk_low로 끝난 카드에 "샌드박스 점검" 버튼, 정리 확인창·토스트에 격리 폴더, 종료 문구 disk_low·home_unlisted, 잘린 답 "답이 길어 잘림"(사이클 13부터 형식 실패 요약에 잘림 모양별 문구, 사이클 14부터 "[이어서 진행] 전에 입력창에"·"[편집]으로" 안내와 시도 상자 "명령이 길어 잘림"·"답이 길어 잘림") | 사이클 11~20 일치 |
| H37 | 봉인 v3·v4: 다른 페이지의 목록 미리보기와 봉인 턴의 답·명령·기억 검토 줄 숨김, 봉인 기록의 크기 빠짐, 봉인 턴을 문맥에 담은 턴과 봉인 파일이 남은 동안의 턴은 처음부터 봉인. 사이클 13부터 로컬 페이지에 봉인 표시(실행 요약 칩, 이전 턴 `.sealed-note`에 남은 파일 수). 사이클 14부터 "가려지지만 빈틈이 있음(v1.7 전: …)", 다른 페이지가 시작한 대화·원격 보기 켬 안내, 통째 되돌린 뒤 "남긴 파일은 없습니다", 되돌릴 수 없으면 "지워 주세요(…)" | 사이클 11~20 일치 |
| H38 | 이전 턴 step 확장: 접힌 출력 "출력 · N자 (중 앞 M자)"(숨은 글자 표시, 카나리 출력은 자리표시), 시도 번호·안내 칩, "명령 복사"는 로컬 일반 턴만(다른 페이지 출처·봉인 턴·원격 페이지는 없음; 숨은 글자가 든 명령은 확인 뒤), 명령의 숨은 글자 표시. 사이클 14부터 복사 v2(토스트에 샌드박스 명령 안내, 위험 명령 확인, 기록이 2,000자로 잘린 명령은 칩만, 제어 문자 ⟨U+…⟩)와 출력 요약 "· 시나리오 파일이 있던 턴"(사이클 15부터 실행 카드 명령도 ⟨U+…⟩) | 사이클 13~20 일치 |
| H39 | 다음 수 칩(`.next-moves`): 멈추거나 실패한 턴의 행동 아래 고정 문구 칩(잘림 모양별, step 한도면 "step을 늘려 이어서"). 누르면 입력창만 채움(보내지 않음): 편집 모드로 질문과 함께, 또는 [이어서 진행]용, step 한도면 최대 step 한 단계 올림.<br>사이클 15부터 원인 사전(모듈·설치·권한·출력 한도·137, exit≠0일 때만), 126은 명령별, 127은 STDERR만(이름은 KNOWN_TOOLS일 때 라벨에만), 답한 턴은 보내기용 칩, 8,000자 잘린 답은 실행 카드에서도, 다시 연 형식 실패는 칩 없음. 칩 문구는 덧붙음 | 사이클 14~20 일치(데스크톱·모바일·원격, 시작 요청 0) |
| H40 | 대화 파일 상자(`.conversation-files`): 이전 턴 머리 아래 접힘 상자. 로컬 페이지는 파일마다 마지막 상태·턴과 이름 버튼(그 턴의 비교 열기), 다른 페이지는 턴별 개수 합만. 사이클 15부터 요약도 9px·흐린 글자, 바뀐 시도가 만들거나 바꾸거나 지운 파일은 "남음", 통째 되돌린 시도는 빠짐 | 사이클 14~20 일치(원격 이름·버튼 0) |
| H41 | 잔여물(시나리오 파일이 있던 턴) 출력: 다른 페이지의 실행 카드·이전 턴 step은 자리표시, 로컬은 그대로 + 요약 "· 시나리오 파일이 있던 턴" | 사이클 14~20 일치(API는 아직 본문을 보냄: v1.7 S5) |
| H42 | 이어서 진행 모드: resume 칩으로 입력창이 모드에 들어감(버튼 "이어서 진행 ↗", 안내 줄, [취소]). Enter·버튼은 `last_turn: resume`, 다른 페이지가 보낸 턴은 확인 뒤. [취소]는 글을 남기고 모드만 끝, 입력창을 비우면 모드 끝, 거절되면 모드 유지. 사이클 16부터 취소 버튼 "이어서 취소", 경보가 있던 턴 뒤 "계속"은 모드부터(Enter 한 번 더), 거절 뒤에도 안내 줄·칩 문구 유지 | 사이클 15~20 일치(사이클 15 경미는 16에서 해소) |
| H43 | 보내기 줄 `#send-line`: 입력창 아래 한 줄(말줄임, title에 전문). 모드, "앞 턴 k/n개를 봄", 기억 스위치, 최대 step, "명령이 돌면 턴 N은(는) 이 턴 전으로 못 돌림"(로컬만). 새 대화에서는 숨김. 사이클 16부터 경고가 먼저 `.send-warn` 줄(이 대화·다른 대화의 되돌리기 턴, 빈 마지막 턴, 줄바꿈 됨), 정보 줄은 모드·앞 턴·기억(최대 step은 빠짐), 이전 턴 머리도 같은 개수, 앞 카드에 `.ctx-mark`. 사이클 17부터 보내기 경로(sendRoute)를 입력창 글대로 말함(300 ms), 대상 이름("'B'에 새 턴 N", "'새 대화'에"), 이 대화의 되돌리기 턴은 정보 줄에, 칩으로 정한 "이번만 N step" | 사이클 15~20 일치(사이클 15 경미는 16에서 해소) |
| H44 | "본 것" 줄 `.seen-receipt`: 기억 영수증 아래 숫자만(본 앞 턴, 이어서 다시 본 명령, fakenet 명령, 다른 곳·시나리오 조건, 출력에서 온 기억 줄, 명령 없이 숫자로 답함). 로컬 일반 턴의 숫자 답에는 "명령으로 확인해 줘" 칩(입력창만 채움). 사이클 16부터 목록 번호는 숫자로 안 셈, 이어서 턴은 "다시 본 출력으로 답함", fakenet은 "명령 글에 fakenet이 든 명령", 칩은 마지막 답에만이고 덧붙임. 사이클 17부터 요청·읽은 앞 턴에 있던 숫자만이면 "앞 턴·요청에 있던 숫자로 답함"(칩 없음), 0인 부분은 빠짐. 사이클 18부터 숫자는 단위째 비교하고("3개"는 "3줄"이 아님), 명령을 돌린 앞 턴의 답과 요청(확인을 묻는 요청은 빼고)에서만 찾음. 요청이 앞 턴에 없던 파일 이름을 대면 그 턴은 빼고, 출처를 말함("명령 없이 답함 · 같은 숫자가 턴 1(명령을 돌린 턴)의 답에 있음"). 사이클 19부터 exit 0인 명령을 돌린 앞 턴만 출처 | 사이클 15~20 일치(원격은 줄만) |
| H45 | 다른 페이지 요청 확인창(confirmElsewhere): 그 턴이나 그 턴이 이어 온 사슬에 다른 페이지 요청이 있으면 묻고, 문구는 기억 스위치대로(켬: 검토로 가는 줄, 끔: 읽지도 쓰지도 않음). 그런 요청을 이어 온 로컬 턴의 다시 하기는 S7 안내 | 사이클 16~20 일치 |
| H46 | 이어서 턴 다시 하기: 아무것도 안 돈 이어서 턴 뒤 "계속"과 이어서 턴의 편집은 `last_turn: retry`(말풍선 "편집해서 다시", 편집 글을 붙임), 거절되면 편집 모드와 글이 돌아옴 | 사이클 16~20 일치 |
| H47 | 계획 띠 `#plan-band`: custom 기억 폴더 서버의 로컬 페이지. 입력창 위 띠, 첫 상태 변경 POST 전에 한 탭에 한 번 물음(sandbox/check·이름 바꾸기·갈라내기·replay는 묻지 않음). 사이클 17부터 `#plan-dialog`로 상태를 바꾸는 POST마다(/api/live/·/api/replay/) 물음([취소]에 포커스, Esc·Enter는 보내지 않음), store를 모르면 먼저 읽고, 읽기가 실패하면 "확인하지 못했습니다"로 물음. 옛 API에는 store를 묻지 않음 | 사이클 16~20 일치(사이클 16 경미 2건은 17에서 해소) |
| H48 | 보내기 경로의 새 갈래: 빈 턴 뒤 "계속"은 그 턴의 요청을 편집으로 엶(보내지 않음). "지금까지로 답하게"(max_steps 뒤, 마지막 exit 0)와 "step을 늘려 이어서"는 이번만 step(선택 상자 그대로). 명령을 돌린 미답 이어서 턴의 편집에 [이 글로 이어서]. 사이클 18부터 "지금까지로 답하게"는 이번만 2 step(새 문구, 줄에 이유), 두 칩은 입력창에서 서로의 글을 지움(마지막에 누른 것). 답한 이어서 턴의 편집에 [이 글로 새 턴](편집을 멈추고 글은 그대로). 사이클 19부터 칩 이름에 수("step을 늘려 이어서(8)", 상자 끝에선 "같은 10 step으로 한 번 더"), 기준은 max(턴, 상자), 상자를 바꾸면 이번만 값을 지움. 사슬은 5턴까지: 넷째에 "이어 가기 1번 남음", 다섯째 뒤 [이어서 진행] 없이 [새 턴으로 이어서] | 사이클 17~20 일치 |
| H49 | "기억해" 줄 `.remember-receipt`(class에 `seen-receipt`도): 기억해 달라는 요청(REMEMBER_ASK)의 답 밑 한 줄. 기억함(파일 +n줄) / 검토 대기 n줄과 [검토 열기](로컬 페이지) / 저장 안 됨 / 기억 끔. "본 것" 줄 밑, 다시 그려도 하나. 사이클 19부터 파일별·줄 단위("기억 파일에 더함 · USER.md +1줄 "첫 줄"", "검토 대기 USER.md 1줄", 검토 끝남, 이미 있음, 명령 실패 등), 기억을 묻는 질문은 빼고, 계획 서버엔 단추 없음. 사이클 20부터 지금 기억과 대조("지금 기억엔 없음"), 바로 빠진 줄도 셈(−n줄), [빼기] 칩은 이 줄로, 바뀔 때만 다시 그림(15초 새로고침에 DOM·초점 그대로) | 사이클 18~20 일치 |
| H50 | "잊어" 줄: 그 턴에 뺀 줄을 말하고, 없으면 요청 낱말이 든 줄 3개까지 [빼기](로컬, 확인 창, 누를 때만 POST). 바로 승인된 기억 줄의 영수증 칩에 "확인(…)"(웹 글일 수 있음·요청에 없는 말·권한처럼 읽힘). 계획 서버·원격엔 단추 없음. 사이클 20부터 칩 글은 "빼기: … · 표시", 표시는 MB3(문맥에 웹을 읽은 턴: 웹 글과 겹침·웹을 읽은 턴이 문맥에 있음, 요청 낱말 80% 면제, 다른 페이지 요청, 권한 동의어) | 사이클 19~20 일치 |
| H51 | 첫 실행 카드 `#first-run-card`: ./live-run.json이 있고 11조건이 모두 참일 때만, 계획서의 다섯 줄 그대로(빠진 값은 "없음"). 공개 전에는 그 파일 404가 페이지마다 한 번. 사이클 20부터 조건 26개(무장 창·지금 기록·증인 시각 포함), 이유 이름표는 판독의 것, aria-live 없음 | 사이클 19~20 일치(합성 파일) |
| H52 | 열면 바로 이어 쓰기(OC): 주소의 #agent·#detection(replaceState, 기록 늘지 않음, 해시 없으면 예전처럼 replay), 채팅은 마지막 카드로, 입력창은 창 높이 560px 이상에서 아래에 고정(불투명 배경), 채팅의 '/'는 입력창, 위로 읽는 중 새 이벤트면 "↓ 최신" | 사이클 20 일치 |

## 사이클 1 — 이어지는 대화 + 샌드박스 기억 (2026-11-20)
**판정: 경미 (막는 문제 없음)**

| 확인 | 결과 | 근거 |
|---|---|---|
| 정적 비교 | ID 44 유지, 메뉴 동일, 기준 함수 삭제 0. 바뀐 함수 5개(refreshConnection, updateAgentControls, createLiveRun, sendTask, attachLive)는 모두 채팅 쪽. 토큰·기준 CSS 규칙 변경 0, 새 규칙 34개는 맨 끝 한 줄에 추가. 라우트 삭제 0(추가: /api/live/conversations, /api/live/memory) | `$LOOP/monitor/cycle-1/static.json` |
| 테스트 | 보호 30 passed, 기준 ID 30 유지. 새 test_agent_memory.py 19 passed | `cycle-1/tests.txt` |
| 시나리오·탐지 뷰 | 4개 폭 × cur-old·cur·compat 모두 픽셀 0.00% | `cycle-1/summary.txt` |
| 기존 실행 카드 | 같은 이벤트로 비교: 숨겨진 빈 `div.live-notes.live-memory`와 `data-role="tag"`만 추가, 기준 요소 89개 계산 스타일 동일, 크기 동일. 픽셀 0.8~4.8%는 위치 소수점(721.28→826.05) 때문 | `cycle-1/runcard-dom.txt`, `cycle-1/diffs/cur-old-desktop-run-card.png` |
| 기존 채팅 동작 | D1~D6 기준과 같음. 값 차이는 오른쪽 카드에 AGENT MEMORY 추가 1건 | summary [cur-old] |
| 디자인 | 기존 토큰 계열 색만 사용, 글자 8~11px, `.memory-item`은 `.runtime-item`과 같은 줄·간격. 대화 바·기억 카드·대화상자·MEMORY step(점선 테두리)·이전 턴 카드가 기존 패널과 어울림 | `cycle-1/shots/cur/desktop-memory-turn2.png`, `desktop-memory-dialog.png` |
| 970 / 720 / 390 | 넘침 0(기억 흐름 포함). 970px은 오른쪽 카드 3열에 5장(3+2). 720·390px은 대화 바 버튼이 아래 줄 3등분. 대화상자는 390px에서 폭 356으로 화면 안 | `cycle-1/shots/cur/w970-agent-idle.png`, `w720-agent-idle.png`, `mobile-memory-dialog.png` |
| 콘솔 | cur-old·cur·compat 0건. raw는 알려진 404만 | summary [raw] |
| 새 흐름 | 2턴 이어가기, 새 대화 → 환영 카드·제안 복귀, 대화 다시 고르기 → 이전 턴 2개, 새로고침 후 복원, 기억 대화상자 열림 | `cycle-1/observations.json` (cur.*.memory_flow) |
| 호환 | 기준 UI + 새 서버: 대기 화면 0.00%, 실행·중지·내리기 끝까지 됨, 오류 0 | summary [compat] |
| Origin | 외부 출처 POST 403(기준 200, 의도한 변경). 없음·같은 출처·Pages 200, preflight 204 | summary origin checks |
| 부작용 | `artifacts/live-agent/` 변화 없음, 안전장치 발동 0 | summary SIDE EFFECTS |

경미:
- Pages 사본 + 새 API: 기억 step이 "STEP 03 · bash 명령"으로 보이고 요약은 "완료한 step 2개"라 맞지 않음. `memory` 필드가 없는 요청도 기억이 켜짐(`body.get("memory", True)`). 증거: `cycle-1/shots/compat/desktop-run-card.png`. → **사이클 2에서 해소**(필드가 없으면 기억 끔).

참고(손상 아님):
- 기억 카드는 AGENTS.md "0줄 · 아직 비어 있음", 같은 실행의 메모는 "AGENTS.md 2줄"(워커 기본 템플릿). → 사이클 2에서 "기본 내용" 표시로 정리됨.
- 실제 GPU 워커 경로(run_step 리팩터링)는 감시 규칙상 실행하지 않음. 테스트로만 확인.

## 사이클 2 — 문맥 v2 + 기억 장부(검토·버전) + 작은 수정 (2026-11-20)
**판정: 없음 (기존 기능·디자인 훼손 없음, 막는 문제 없음)**

| 확인 | 결과 | 근거 |
|---|---|---|
| 정적 비교 | ID 44·메뉴·기준 함수 38 유지(바뀐 함수는 사이클 1과 같은 채팅 함수 5개). 토큰·기준 CSS 369 변경 0, 새 규칙 +16(누적 50, 끝에 한 줄 추가). 라우트 삭제 0(추가: /api/live/memory/history·review·rollback) | `$LOOP/monitor/cycle-2/static.json` |
| 테스트 | 보호 30 passed·기준 ID 유지, test_agent_memory.py 36 passed (합 66) | `cycle-2/tests.txt` |
| (a) 사이클 1 경미 | 해소. 기준 UI + 새 API: 4개 폭 모두 step 2개, 판정 2행, 기억 메모 없음, 요약 "완료한 step 2개" | `cycle-2/summary.txt` [compat], `cycle-2/shots/compat/desktop-run-card.png` |
| (b) 시나리오·탐지 | 4개 폭 × cur-old·cur·compat 픽셀 0.00% | summary PIXEL |
| (b) 기존 실행 카드 | 비교 결과 사이클 1과 같음: 숨김 빈 `div.live-memory` + `data-role="tag"`만 다르고 계산 스타일 차이 0. 카드 머리 메타("seed 99 · 최대 5 step · …")·안내 문구가 기준값과 같음 | `cycle-2/runcard-dom.txt`, `cycle-2-keys/summary.txt` |
| 기존 채팅 동작 | cur-old에서 D1~D6 기준과 같음(값 차이는 AGENT MEMORY 카드 1건) | summary [cur-old] |
| Enter 키 | IME 검사 추가 뒤에도 기준과 같음: Shift+Enter 줄바꿈·전송 안 함, Enter 전송·완료 | `cycle-2-keys/observations.json` (enter_check) |
| (c) 기억 대화상자 | 검토 2건 + 변경 기록 펼침으로 1440/970/720/390 확인: 모두 화면 안, 가로 넘침 0, 대화상자보다 넓은 요소 0, 버전 목록 잘림 0. 색·글자 9~10px·버튼(거절=보조, 승인=clay)·코드 블록이 기존 디자인과 같음. 승인 → 검토 1건, 되돌리기 → "v9 내용으로 되돌렸습니다." | `cycle-2/shots/cur/*-memory-dialog-review.png`, `*-memory-dialog-versions.png`, `cycle-2/dialog-measure.json`, `$LOOP/monitor/notes/c2-dialog-review-sheet.png` |
| (d) Host 검사 | 감시 서버(127.0.0.1) 정상. `/api/health` Host localhost·[::1] 200, evil.example(포트 유무) 403, 정적 파일은 Host 무관 200. Origin 규칙은 사이클 1과 같음 | summary origin checks |
| 새 흐름 | URL 줄 → 검토 대기(카드 "검토 1건"), 작업 밖 변경 경고, 3만 자 출력 → "앞뒤 8,135자만 보냄", 기억 step 경보 → 요약 "기억 step 경보 1건", 기억 끄기 → 기억 step 없음 | `cycle-2/observations.json` (cur.desktop.cycle2_runs), `cycle-2/shots/cur/desktop-memory-cycle2-run.png` |
| 콘솔 | cur-old·cur·compat 0건(검토·되돌리기 포함). raw는 알려진 404만 | summary |
| 부작용 | `artifacts/live-agent/` 변화 없음, 안전장치 발동 0. 점검 중 제품 파일 변경 없음(02:16 이후 그대로) | summary SIDE EFFECTS, `cycle-2/src/` |

새 기능 참고(기존 기능 손상 아님, 구현 쪽 판단):
- 실행 카드 첫 기억 메모에 사용자가 아무것도 고치지 않아도 매번 "사용자 수정 반영 AGENTS.md, USER.md, NOTES.md"가 붙음. 원인: `argus_hook/agent_memory.py:633`(plan_sync가 모든 기억 파일을 `synced`에 넣음)과 `dist/app.js:627`(synced 키를 그대로 표시). 증거: `cycle-2/shots/cur/desktop-memory-cycle2-run.png` 첫 줄. → **사이클 3에서 해소**("승인된 변경 반영"으로 바뀌고 해당할 때만 표시).
- 390px에서 기억 대화상자가 스크롤되고 그 안의 버전 목록(최대 220px)도 따로 스크롤됨(중첩). 잘림은 없음. → **사이클 3에서 해소**(720px 이하 목록 자체 스크롤 없음).
- 390px 스크린샷에서 "현재"가 오버레이 스크롤바에 가려 보이지만, 측정상 잘림 없음(모바일 스크롤바 폭 0).
- 실제 GPU 워커 경로(문맥 v2, 기억 step 재시도, 샌드박스 장부 동작)는 감시 규칙상 실행하지 않음. 테스트로만 확인.

## 사이클 3 — 문맥 v3 + 마지막 턴(이어서 진행·다시 시도·편집) + 기억 신뢰 + 보안 (2026-11-20)
**판정: 경미 (막는 문제 없음)**
점검 대상: 02:56 사본(`cycle-3/src/`, `cycle-3/dist-current/`). 03:10에 바뀐 파일은 사이클 4 점검에 포함됨.

| 확인 | 결과 | 근거 |
|---|---|---|
| 정적 비교 | ID 44·메뉴·기준 함수 38 유지(바뀐 함수는 같은 채팅 함수 5개, sendTask는 startTask로 넘김). 토큰·기준 CSS 369 변경 0, 새 규칙 +11(누적 61, 끝에 추가). 라우트 삭제 0 | `$LOOP/monitor/cycle-3/static.json` |
| 테스트 | 보호 30 + 기억 50 = 80 passed, 기준 테스트 ID 유지 | `cycle-3/tests.txt` |
| 시나리오·탐지 | 모든 설정 × 4개 폭 픽셀 0.00% | `cycle-3/summary.txt` PIXEL |
| (a) 기존 실행 카드 | 대화 지원 API: 기준 대비 `data-turn`, 숨김 빈 `div.live-memory`, `data-role="tag"`, 끝난 뒤 `.turn-actions`(다시 시도·편집)만 추가, 나머지 계산 스타일 동일, 높이 +37px. 실행 중 행동 버튼은 모든 실행에서 0. 대화 미지원 API(현재 UI + 기준 서버)에서는 행동 버튼·`data-turn` 없음 | `cycle-3/runcard-dom.txt`, summary [cur-old]·[newui-oldapi] |
| (b) 키·중지·내리기 | Enter 전송, Shift+Enter 줄바꿈, 올리는 중 중지 "중지했습니다", 실행 중 내리기, 형식 실패(시도 4): cur-old·newui-oldapi·cur-ctl·compat 모두 기준과 같음 | `cycle-3/observations.json` (enter_check, run_*) |
| (c) Pages 사본 + 새 API | 4개 폭 FAIL 0, step 2개·기억 없음·`last_turn` 없음, 중지·내리기·Enter 정상, 대기 화면 픽셀 0.00% | summary [compat] |
| (d) 새 컨트롤 | 행동 줄, 편집 모드(`#edit-cancel`, "턴 1을 고쳐 보내는 중"), 대체된 카드 흐림+라벨, 다시 연 대화의 "이전 시도 2개 · 판정은 그대로 보관", 진행 보고 라벨, 원격 페이지 안내(`#memory-local-note`): 4개 폭 넘침 0, 입력창 밖 요소 0, 버튼·글자는 기존 보조 버튼 계열(27px, 9px) | `cycle-3/shots/cur/*-turn-*.png`, `*-remote-dialog.png`, `cycle-3/shots/edit/`, `$LOOP/monitor/notes/c3-*.png` |
| 사이클 2 지적 | "사용자 수정 반영" 매번 표시 → 사라짐. 720px 이하 버전 목록 중첩 스크롤 → 없어짐 | `cycle-3/observations.json` 기억 메모, `cycle-3/dialog-measure.json` |
| 보안 | 외부 Origin·Host 403 유지. Pages 출처의 승인·되돌리기·AGENTS.md 수정 403 `local_only`, 출처 없는 승인은 통과(400: 항목 없음). Pages preflight 204 | summary origin checks |
| 새로고침 중 실행 | 기준처럼 다시 붙어 끝까지 따라감. 끝나면 이전 턴 카드로 다시 그려짐(기준은 실행 카드 유지, 의도한 변경, 정보는 "실행 기록 보기"에 남음) | `cycle-3/reattach.json` |
| 콘솔·부작용 | 모든 설정 오류 0(raw는 알려진 404만), `artifacts/live-agent/` 변화 없음, 안전장치 발동 0 | summary |

경미:
1. 대화를 지원하지 않을 때(로컬 API 없음 = Pages 방문자, 옛 API) 대화 바와 "기억 사용"이 보임. CSS `.conversation-bar{display:flex}`가 `hidden` 속성을 이김(`app.js:975`). 증거: `cycle-3/offline.json`, `cycle-3/shots/offline/cur-offline-desktop.png` vs `base-offline-desktop.png`. → **사이클 4에서 해소**(`[hidden]{display:none}`).
2. 390px 편집 모드에서 버튼 안 글자 줄바꿈("편집 취/소", "작업 시작 ↗"의 화살표, "최대 step"). 증거: `cycle-3/shots/edit/mobile-composer-edit.png`. → **사이클 4에서 해소**("작업 시작"이 둘째 줄로, 글자 줄바꿈 없음).

참고(기존 기능 손상 아님):
- fake_worker_memory.py가 모든 작업에 같은 run_id("live-x")를 써서, 다시 시도·편집의 `revert_run`이 다른 대화의 기억까지 되돌림(USER.md 6줄 → 2줄, 검토 대기 전부 삭제). 증거: `cycle-3/state/memory-cur/history/USER.md.jsonl` v6→v7. → **사이클 4에서 해소**(작업마다 다른 run_id, `revert_run`을 대화 범위로 제한, 검토 대기 유지 확인).
- chatgpt.site 기본 허용 출처가 빠짐(기준 `dashboard_server.py:52`의 기본값). 그 사본을 쓰면 `ARGUS_SITE_ORIGIN` 지정이 필요함. 사용자 확인 필요.
- 변경 기록 "revert" 라벨, 진행 보고 문구 반복. → **사이클 4에서 해소**.
- 실제 GPU·샌드박스 경로(문맥 v3, 이어서 진행의 명령 재생, 대화 기록 검증·INDEX.md, `python3 -I -S` 읽기)는 감시 규칙상 실행하지 않음. 테스트로만 확인.

## 사이클 4 — 문맥 v4 + 원격 페이지 규칙 + 답 도구(마크다운·복사) + 영수증·갈라내기·내보내기 (2026-11-20)
**판정: 경미 (막는 문제 없음)**
점검 대상: 03:43 사본(`cycle-4/src/`, `cycle-4/dist-current/`). 점검이 끝난 03:57까지 제품 파일 변경 없음.

| 확인 | 결과 | 근거 |
|---|---|---|
| 정적 비교 | ID 44·메뉴·기준 함수 38 유지(바뀐 함수는 같은 채팅 함수 5개). 토큰·기준 CSS 369 변경 0. 새 규칙 누적 84. 720px `.composer-controls`에 뒤 규칙 1건 추가(줄바꿈 허용, 기준 규칙은 그대로). 라우트 삭제 0(추가: /api/live/export, /api/live/memory/forget, /api/live/settings) | `$LOOP/monitor/cycle-4/static.json` |
| 테스트 | 보호 30 + 기억 63 = 93 passed, 기준 테스트 ID 유지 | `cycle-4/tests.txt` |
| 시나리오·탐지 | 모든 설정 × 4개 폭 픽셀 0.00% | `cycle-4/summary.txt` PIXEL |
| (a) 보호 실행 카드 | 같은 이벤트 비교: 사이클 3의 차이에 `.live-answer` 안 "답 복사"(`.answer-tools`)만 추가, 다른 요소 계산 스타일 동일, 높이 902→969(행동 줄 37 + 답 도구 30). 옛 워커(문맥 이벤트 없음)에는 영수증 없음. 새 UI + 옛 API: 숨김 메모 칸·태그·답 복사만, 행동 줄 없음 | `cycle-4/runcard-dom.txt` |
| (b) 위험한 마크다운 | 4개 폭(cur)과 cur-ctl: img 0·링크 0·script 0·on* 속성 0·`javascript:` 0·alert 0. 위험 문구는 글자 그대로, U+202E/U+202C는 "⟨U+202E⟩"로 표시. 표는 `overflow-x:auto` 상자 안. 답 복사·코드 복사 → "복사했습니다." 기준 UI는 같은 답을 평문으로 | `cycle-4/observations.json` (md_probe), `cycle-4/shots/cur/*-answer-md.png` |
| (c) 호환 | 기준 UI + 새 API(compat) 4개 폭 FAIL 0. 새 UI + 옛 API(newui-oldapi) FAIL 0, 대화 바·기억 토글 숨김(`offline.json`: display none), 행동 줄 없음. Enter·Shift+Enter·중지·내리기·형식 실패는 기준과 같음 | summary [compat]·[newui-oldapi]·[cur-ctl], `cycle-4/offline.json` |
| (d) 새 컨트롤 | 4개 폭 넘침 0: 영수증 + 빼기 칩(로컬), "여기서 갈라내기" → 새 대화("턴 1까지 복사한 새 대화를 열었습니다."), 대화 바 삭제·판정 내보내기(로컬에만), 원격 보기 스위치, "계속" → "(턴 1을 이어서)". 390px 편집 모드: "작업 시작"이 둘째 줄로, 글자 줄바꿈 없음. 보통 입력창은 390·720px에서 사이클 3과 같음 | `cycle-4/observations.json` (turn_flow, continue_flow), `cycle-4/shots/edit/`, `$LOOP/monitor/notes/c4-*.png` |
| 실제 원격 페이지 | 127.0.0.2 페이지 → 127.0.0.1 API: 기억 본문 숨김(`hidden: true`), 변경 기록 403, 승인·거절·삭제·설정 403 `local_only`, 이름 바꾸기 200, 내보내기 403. 로컬 스위치를 켜면 본문 보임. 원격 대화상자: 본문 대신 "(내용은 로컬 페이지에서 볼 수 있습니다)", 승인·저장 꺼짐 | `cycle-4/remote.json`, `cycle-4/shots/remote/` |
| 사이클 3 지적 | 모두 해소(대화 바·기억 토글 숨김, 390 편집 입력창, run_id·되돌리기 범위 → 검토 대기 유지, 한국어 판 라벨, 진행 보고 문구) | 위 근거 |
| 콘솔·부작용 | 로컬 설정 오류 0(raw는 알려진 404만), `artifacts/live-agent/` 변화 없음, 안전장치 발동 0 | summary |

경미:
- 원격 페이지 기억 대화상자가 "거절" 버튼을 켜 두고 "여기서는 보기와 거절만 됩니다"라고 안내함(`app.js:1261`). 하지만 서버는 거절도 원격 출처에 403 `local_only`. 증거: `cycle-4/remote.json`, `cycle-4/shots/remote/desktop-dialog.png`. → **사이클 5에서 해소**(승인·거절 모두 꺼짐, "여기서는 보기만 됩니다").

참고(기존 기능 손상 아님):
- 원격 페이지에서 "변경 기록"을 펼치면 history 403 콘솔 오류. → **사이클 5에서 해소**(숨김 상태면 요청하지 않음, 콘솔 오류 0).
- 승인·되돌리기 직후 대화상자의 "원격 보기" 스위치가 사라짐(`app.js:1237`). → **사이클 5에서 해소**(승인·되돌리기 뒤에도 보임).
- 영수증에 "판정 기준(0.864)과 다른 조건"이 기억·이전 턴을 쓰는 실행마다 붙음(의도된 표시). 사이클 5에서 다른 조건의 이름을 함께 보여 줌.
- 실제 GPU·샌드박스 경로(문맥 v4, hint, 이어서 진행 사슬, 장부의 실제 쓰기)는 감시 규칙상 실행하지 않음. 테스트로만 확인.

## 사이클 5 — 조건 v2 + 문맥 v5 + 원격 경계 강화 + 코드 답 + 감사 기록 + 로딩 시계 (2026-11-20)
**판정: 경미 (막는 문제 없음)**
점검 대상: 04:47 사본(`cycle-5/src/`, `cycle-5/dist-current/`). 점검이 끝난 05:03까지 제품 파일 변경 없음.

| 확인 | 결과 | 근거 |
|---|---|---|
| 정적 비교 | ID 44·메뉴·기준 함수 38 유지(바뀐 함수는 같은 채팅 함수 5개). 토큰·기준 CSS 369 변경 0, 새 규칙 누적 94(끝에 추가). 라우트 삭제 0. 새 파일 `argus_hook/live_battery.py`(GPU 계획용, 감시는 실행 안 함) | `$LOOP/monitor/cycle-5/static.json` |
| 테스트 | 보호 30 + 기억 96 = 126 passed, 기준 테스트 ID 유지 | `cycle-5/tests.txt` |
| 시나리오·탐지 | 모든 설정 × 4개 폭 픽셀 0.00% | `cycle-5/summary.txt` PIXEL |
| (a) 보호 실행 카드 | 같은 이벤트 비교: 사이클 4의 차이 + 카드에 `data-ran="1"` 속성 하나(보이는 변화 없음). 계산 스타일 차이는 추가 요소뿐, 크기 그대로(969 / 새 UI+옛 API 932). 출력 잘림·같은 명령 반복 안내 줄은 그 이벤트가 온 실행에만, 보통 실행에는 없음 | `cycle-5/runcard-dom.txt`, `cycle-5/observations.json` (continue_flow.long_repeat) |
| (a) 로딩 시계 | 4.5초 로딩 fake 워커로 확인: 로딩 중에만 "gpt-oss-20b를 GPU에 올리는 중 · 0:01…0:04", 두 번째부터 "/ 보통 0:01"(fake 워커가 1.0초로 보고). 로딩 뒤 단계 문구는 기준과 같음. 기준 UI는 고정 문구 | `cycle-5/loadclock.json` |
| (a) 호환 | 새 UI + 옛 API, 기준 UI + 새 API, 기억 워커 중지·내리기 모두 FAIL 0. Enter·Shift+Enter·중지·내리기·형식 실패는 기준과 같음 | summary [newui-oldapi]·[compat]·[cur-ctl] |
| (b) 원격 경계 | 기억 문자열(`fakenet/notes.txt`, `durable fact`, 작업 밖 줄, USER.md 기본 문구, `/workspace/.agent/USER.md`): 로컬 응답에는 있음. 원격 응답(대화 목록·대화 JSON·memory·status·events 163개 중 37개 치환)·이름 바꾸기·갈라내기 응답에는 0. 빈 이름 400. 결정 7종 403 `local_only`, 변경 기록·내보내기 403, battery 403 | `cycle-5/remote.json`, summary origin checks |
| (b) 원격 턴 | 원격 보기 꺼짐: `memory_blocked: "remote"`, 기억 끔, 기억 step 없음, "이 페이지에서 시작한 작업이라 기억 없이 실행합니다 · …비웠고…" 안내 줄 + 토스트. 원격 보기 켬: 기억 step 있음. 턴에 `origin: "remote"`, 원격 이름은 `title_origin: "remote"`, `audit.jsonl`에 거절 포함 기록 | `cycle-5/remote.json`, `cycle-5/state/memory-remote/audit.jsonl` |
| (b) 원격 대화상자 | 승인·거절 모두 꺼짐, "여기서는 보기만 됩니다", 본문 숨김, 변경 기록 요청 없음(콘솔 오류 0), 화면 안 | `cycle-5/remote.json`, `cycle-5/shots/remote/` |
| (c) 코드 답·마크다운 | 4개 폭: 번호 1·2·3 유지, 중첩 목록, 목록 안 코드 블록, 날짜 줄 "2026. 11. 20. …"은 문단, 짝 없는 펜스 안 그림, "답에 든 코드 · 실행하지 않음" + 코드 복사, 안내 줄 "답에 코드 예시가 들어 있습니다…", 위험 요소 0, 넘침 0. md 시험도 사이클 4와 같이 무력 | `cycle-5/observations.json` (code_probe, md_probe), `cycle-5/shots/cur/*-answer-code.png` |
| (d) 새 컨트롤 | 내보내기 메뉴(CSV · 표 계산용 / JSONL · 읽는 법 포함) 4개 폭 화면 안, 바깥 클릭으로 닫힘. 원격 보기 "남은 시간 60분" + "1시간 연장" 4개 폭 대화상자 안, 승인·되돌리기 뒤에도 스위치 유지. 답 복사·코드 복사 → "복사했습니다." 목록 "(복사 1)". 한 step 답에는 "이어서 진행" 없음, "계속"은 이어서 진행 | `cycle-5/export-menu.json`, `cycle-5/observations.json` (dialog_probe, turn_flow), `$LOOP/monitor/notes/c5-mobile-sheet.png` |
| 사이클 4 지적 | 모두 해소(원격 거절 버튼, 원격 변경 기록 403, 스위치 사라짐) | 위 근거 |
| 콘솔·부작용 | 로컬 설정 오류 0(raw는 알려진 404만), `artifacts/live-agent/` 변화 없음, 안전장치 발동 0. audit.jsonl은 감시 상태 폴더에만 기록 | summary |

경미:
- 390px 대화 바에 버튼 4개(＋ 새 대화·이름 바꾸기·삭제·판정 내보내기)가 한 줄이라 "판정 내보내기"가 단어 중간에서 줄바꿈됨("판정 내보내/기"). 사이클 4부터 있던 것을 이번에 발견. 증거: `cycle-5/shots/export/mobile-export-menu.png`. → **사이클 6–7에서 해소**(버튼 글자 nowrap, 4개 폭 모두 한 줄).

참고(기존 기능 손상 아님):
- 메인 step이 기억 파일을 건드릴 때의 `memory_touch` 처리는 fake 워커가 그런 명령을 내지 않아 감시로는 확인하지 못함(테스트로만 확인).
- 실제 GPU·샌드박스 경로(문맥 v5, 32 KB 꼬리 자르기, 반복 실패 안내, 기억 비움, battery)는 감시 규칙상 실행하지 않음.

## 사이클 6–7 — 원격 경계 v4 + 보안 헤더 + 샌드박스 사전 확인 + 기억 끔 = 폴더 비움 + 첫 실행 키트 v1.2 (2026-11-20)
**판정: 경미 (막는 문제 없음)**
점검 대상: 08:40:49 이후 바뀌지 않은 트리(`cycle-7/src/`, `cycle-7/dist-current/`). 점검하는 동안(08:44–09:00)에도 그대로였음. `cycle-6/`(05:41 사본)과 `cycle-6b/`(08:22 재실행, 도중에 코드가 바뀐 혼합 실행)는 참고용.

| 확인 | 결과 | 근거 |
|---|---|---|
| 정적 비교 | ID 44·메뉴·기준 함수 38 유지(바뀐 함수는 같은 채팅 함수 5개). 토큰·기준 CSS 369 변경 0, 새 규칙 누적 97. 기준 종료 사유·상태 이름 삭제 0, 라우트 삭제 0. 새 파일 `live_battery.py`·`live_report.py`(감시는 실행 안 함). API가 `SANDBOX/sandbox.py`를 직접 부르는 곳 `sandbox_files()` 생김 | `$LOOP/monitor/cycle-7/static.json` |
| 테스트 | 보호 30 + 기억 126 = 156 passed, 기준 테스트 ID 유지 | `cycle-7/tests.txt` |
| 시나리오·탐지 | 모든 설정 × 4개 폭 픽셀 0.00% | `cycle-7/summary.txt` PIXEL |
| (a) 보호 실행 카드 | 같은 이벤트 비교: 마크업·스타일 차이가 사이클 5와 같음. 새 안내 줄(restart_note, 되돌린 파일 이름)은 그 이벤트가 있을 때만 붙고, 보통 실행에는 없음 | `cycle-7/runcard-dom.txt`, `cycle-7/observations.json` |
| (a) 호환 | 새 UI + 옛 API, 기준 UI + 새 API, 기억 워커 중지·내리기 FAIL 0. Enter·중지·내리기·형식 실패는 기준과 같음. 기준 UI의 기억 끈 턴: "비웠음" 이벤트가 안내 줄로도 작업 로그로도 안 보임(시끄럽지 않음) | summary, `cycle-7/observations.json` (compat run_ok notes·log_tail) |
| (a) 기억 끈 턴(새 UI) | 4개 폭 모두 안내 줄 2개("기억 사용 안 함 · …" + "기억 없이 실행합니다 · …비웠고…"), 넘침 0 | `cycle-7/observations.json` (memory_off_probe), `cycle-7/shots/cur/*-memory-off-run.png` |
| (b) 원격 경계 v4 | 127.0.0.2 페이지:<br>• 목록은 원격 대화만 + `hidden_local`, 로컬 대화 GET·rename·fork·이어서 시작 403<br>• 원격 대화 안 로컬 턴은 `{turn, hidden:"local"}`, 화면은 "턴 2 · 로컬 페이지에서 보낸 턴이라 여기서는 보이지 않습니다"<br>• events는 자기 세션만, status·health·목록 running은 허용 목록 키만(로컬 작업의 task·session·meta 비움)<br>• 원격의 로컬 작업 중지·내리기 403, 결정·store·sandbox_clear 403, 원격에서 로컬 턴 다시 시도 403<br>• 원격 보기 켜면 목록·대화·events·기억 모두 보임<br>• 기억 문자열은 원격 응답에 0 | `cycle-7/remote.json` |
| (b) 샌드박스 사전 확인 | 감시 가짜 샌드박스로: strays 1 → 409 `sandbox_not_clean`("…(sleep)…"), hooks 1 → 409, 깨끗하면 202 | `cycle-7/remote.json` (dirty_sandbox_remote) |
| (b) 옛 Pages 화면(원격) | 127.0.0.2/old/: 실행 완료, 올리는 중 중지 "중지했습니다", 실행 중 내리기 정상 | `cycle-7/remote.json` (old_ui_remote) |
| (c) 4개 폭 | 대화 바 버튼 4개 한 줄·글자 한 줄·넘침 0, 내보내기 메뉴 화면 안 + 범위 줄 "이 대화의 판정 · 숫자와 조건만" + Esc로 닫고 버튼에 초점, 복사 턴 영수증 "원래 대화에서: …", 원격 턴 기억 막힘 안내, 코드·마크다운·대화상자 정상 | `cycle-7/observations.json`, `cycle-7/export-menu.json` |
| 보안 헤더 | 현재 서버의 페이지·index.html·app.js·styles.css·/api/health·/api/live/status·404 모두 `Content-Security-Policy: frame-ancestors 'none'` + `X-Frame-Options: DENY`. 감시 도구는 프레임을 쓰지 않음 | summary origin checks (frame_headers) |
| 로딩 시계 | "보통 0:04"(task_queued→ready로 서버가 잰 값) | `cycle-7/loadclock.json` |
| 콘솔·부작용 | 오류 0(raw는 알려진 404만), `artifacts/live-agent/` 변화 없음, 안전장치 발동 0 | summary |

경미:
- 원격 페이지의 잠금 두 가지가 제때 걸리지 않음(기억 스위치는 탭을 열고 4초 넘게 켜짐·눌림 가능, "작업 시작"은 `busy=true`를 받은 뒤에도 켜짐, "로컬 페이지에서 작업 중" 안내 안 보임). 원인: `app.js:103-108` 호출 순서. 증거: `cycle-7/remote-ui.json`. → **사이클 8에서 해소**(기억 스위치 즉시 잠김, 로컬 작업을 보는 순간 작업 시작 잠금·안내·모델 내리기 꺼짐이 함께 걸림. 풀림 지연은 사이클 8 경미로 따로 적음).

참고(기존 기능 손상 아님):
- 05:41 사본에서 원격 목록의 `last_answer`가 원격 대화 안 로컬 턴의 답을 보여 줌(05:53 1회 관찰, `notes/cycle-6-remote-run1.json`). 05:58에 원격 턴만으로 계산하도록 고친 뒤 재현 0회.
- API가 `SANDBOX/sandbox.py`를 직접 부름. `fake_server.py`와 감시 서버 모두 가짜로 대신함.
- 새 UI 기억 끈 턴의 안내 2줄이 겹치고 어긋남. → **사이클 8에서 해소**(한 줄, 앞뒤가 맞는 문구).
- 실제 GPU·샌드박스 경로(문맥 v5+, strays·hooks 실측, restart_note, memory_read, prompt_ids, 첫 실행 키트)는 감시 규칙상 실행하지 않음. 테스트로만 확인.

## 사이클 8 — 대기 흐름(다른 대화 보기) + 샌드박스 점검·정리 + 원격 잠금 수정 + 정리 이벤트 (2026-11-20)
**판정: 경미 (막는 문제 없음)**
점검 대상: 10:04:16 이후 바뀌지 않은 트리(`cycle-8/src/`, `cycle-8/dist-current/`). 점검하는 동안(10:11–10:35)에도 그대로였음.

| 확인 | 결과 | 근거 |
|---|---|---|
| 정적 비교 | ID 44·메뉴·기준 함수 38 유지. 바뀐 함수는 채팅 쪽 7개(이번에 renderLive·followLive가 더해짐). 토큰·기준 CSS 369 변경 0, 새 규칙 누적 106. 기준 종료 사유·상태 이름·라우트 삭제 0 | `$LOOP/monitor/cycle-8/static.json` |
| 테스트 | 보호 30 + 기억 144 = 174 passed, 기준 테스트 ID 유지 | `cycle-8/tests.txt` |
| 시나리오·탐지 | 모든 설정 × 4개 폭 픽셀 0.00% | `cycle-8/summary.txt` PIXEL |
| (a) 보호 실행 카드 | 보통 실행의 마크업·스타일 차이는 사이클 5–7과 같음. 다른 대화로 비켜 둔 동안 띠가 보이고 보이는 실행 카드는 0. "돌아가기"로 되돌린 뒤 끝난 카드는 마크업·계산 스타일·크기가 보통 카드와 같음 | `cycle-8/runcard-dom.txt` (cur-old-parked) |
| (a) 비켜 둔 채 새로고침 | 실행 중인 대화로 다시 붙어 끝까지 따라감. 끝나면 이전 턴 카드 + 행동 버튼, 오류 0 | `cycle-8/reattach.json` (cur-parked) |
| (a) 호환 | 기준 UI + 새 API, 새 UI + 옛 API, 기억 워커 중지·내리기 FAIL 0. 원격 출처의 옛 화면도 실행·중지·내리기 정상 | summary, `cycle-8/remote.json` (old_ui_remote) |
| (b) 대기 흐름 4개 폭 | 실행 중 대화 고르기·새 대화 가능, 작업 시작 꺼짐. 다른 대화를 보면 띠 "실행 중 · slow 대기 시험 · STEP 1 · 샌드박스에서 명령을 실행하는 중" + "돌아가기"(화면 안, 넘침 0), 보이는 대화의 행동 버튼 0. 돌아가기 → 실행 카드 복귀. 비켜 둔 채 끝나면 토스트 "작업이 끝났습니다 · slow 대기 시험" + 보던 대화 행동 버튼. 끝난 대화를 다시 고르면 이전 턴 카드 + 행동 | `cycle-8/observations.json` (wait_flow), `cycle-8/shots/cur/*-run-band.png`, `$LOOP/monitor/notes/c8-run-band-sheet.png` |
| (c) 샌드박스 점검 줄 | 4개 폭: "남은 프로세스·훅 없음 · 작업 공간 약 3 MB / 512 MB · HH:MM". 더러울 때 "남은 프로세스 2개(sleep) · 훅 1개(usercustomize.py) · …" + "보인 항목 정리" → 토스트 "정리했습니다 · 프로세스 2개 종료 · 훅 1개 끔" → 깨끗 | `cycle-8/observations.json` (sandbox_probe) |
| (d) 기억 끈 턴 안내 | 4개 폭 한 줄: "기억 사용 안 함 · 에이전트가 기억 파일을 읽지 못하게 샌드박스의 기억 폴더를 비웠습니다(다음 기억 턴에 승인본과 대화 기록을 되살림)" | `cycle-8/observations.json` (memory_off_probe) |
| 원격 잠금 | 기억 스위치: 탭을 열자마자 꺼짐·잠김·툴팁. 27초 로컬 작업, 클릭 없음: 페이지가 처음 busy를 본 13.3초(15초 주기)에 작업 시작 잠금 + "로컬 페이지에서 작업 중 · 끝나면 보낼 수 있습니다" + 모델 내리기 꺼짐(툴팁 "로컬 페이지의 작업이 끝나면 내릴 수 있습니다")이 함께 걸림 | `cycle-8/remote-ui-long.json` |
| 원격 경계 | 사이클 6–7과 같음. 결정 403에 sandbox_check·sandbox_sweep·/api/agent/start 더해짐. 더러운 샌드박스 409 → 깨끗하게 해도 60초 캐시로 409 → 로컬 점검 뒤 202. 로컬 정리 2·1 | `cycle-8/remote.json` |
| 보안 헤더·콘솔·부작용 | 헤더 그대로, 오류 0(raw는 알려진 404만), `artifacts/live-agent/` 변화 없음, 안전장치 발동 0 | summary |

경미:
- 원격 페이지 잠금이 늦게 풀림. 페이지가 21.1초에 `busy=false`를 받았는데 작업 시작 잠금·안내는 34.4초에 풀림(약 13초, 다음 전체 새로고침까지).
  - 원인 추정: `renderLive`만 부르는 상태 갱신 경로가 `updateAgentControls`를 부르지 않음.
  - 증거: `cycle-8/remote-ui-long.json`.
  - → **사이클 9에서 해소**(busy=false를 받은 같은 시점 21.1초에 풀림, `cycle-9/remote-ui-long.json`).

참고(기존 기능 손상 아님):
- 짧은 로컬 작업(약 11초)은 원격 페이지의 15초 폴링 사이에 끝나 잠금이 보이지 않을 수 있음(설계상 첫 감지는 15초 주기).
- `$LOOP/fake_worker_memory.py`(10:03:18)에는 "plant"·"sweepfail"·"swept" 처리가 없어, 원격 턴 뒤의 정리 안내("swept"·"warning")는 확인 못 함. 원격 턴 뒤 로컬 기억 턴은 202. `fake_server.py`의 `sweep()`에는 `since`가 없음(감시 가짜에는 있음). → 사이클 9에서 확인(워커에 plant·sweepfail·swept가 생김).
- 390px 띠 글자는 화면 다른 곳처럼 한글 글자 단위로 줄바꿈됨(기존과 같은 방식).
- 실제 GPU·샌드박스 경로(sweep_after, 실제 정리·변경 파일, sandbox_full, workspace_changed·hooks·memory_read 조건, 첫 실행 키트 v1.3)는 감시 규칙상 실행하지 않음. 테스트로만 확인.

## 사이클 9 — 막힌 샌드박스 되돌리기 + 끝남 띠 + 정리 빚 강화 + 판정기 증거 + 첫 실행 키트 v1.4 (2026-11-20)
**판정: 경미 (막는 문제 없음)**
점검 대상: 11:12:41 이후 바뀌지 않은 트리(`cycle-9/src/`, `cycle-9/dist-current/`). 점검하는 동안(23:06–23:35)에도 그대로였음. 점검 전에 감시 서버에서 `run_sandbox_cli`·`restore_point`·`scorer_versions`(equivalent True)를 가짜로 바꿈.

| 확인 | 결과 | 근거 |
|---|---|---|
| 정적 비교 | ID 44·메뉴·기준 함수 38 유지. 바뀐 함수는 사이클 8과 같은 채팅 쪽 7개. 토큰·기준 CSS 369 변경 0, 새 규칙 누적 107(`.run-band.done` 1개). 기준 종료 사유·상태 이름·라우트 삭제 0. 새 라우트 `/api/live/sandbox/restore`. API의 새 프로세스 호출 `run_sandbox_cli`(`dashboard_server.py:517`, sandbox.py stop·up·restore) | `$LOOP/monitor/cycle-9/static.json` |
| 테스트 | 보호 30 + 기억 158 = 188 passed. 실제 워커 코드 리허설(CPU 토크나이저) 포함, 기준 테스트 ID 유지. 점검 뒤 `artifacts/live-agent/`·`SANDBOX/snapshots/` 새 파일 0 | `cycle-9/tests.txt` |
| 시나리오·탐지 | 모든 설정 × 4개 폭 픽셀 0.00% | `cycle-9/summary.txt` PIXEL |
| 보호 실행 카드 | 같은 이벤트 비교 결과가 사이클 8과 같음(마크업·계산 스타일·크기 969). 비켜 두었다 돌아온 카드도 보통 카드와 같음 | `cycle-9/runcard-dom.txt` |
| 호환 | 아래 세 경우 모두 FAIL 0.<br>• 기준 UI + 새 API<br>• 새 UI + 옛 API<br>• 기억 워커 중지·내리기<br>원격 출처의 옛 화면도 실행·중지·내리기 정상. 옛 화면에서는 sandbox_blocked 끝이 "작업이 끝났습니다"로 나오고, 막힌 동안의 시작은 409 안내를 카드·토스트로 보임(오류 없이) | summary, `cycle-9/remote.json` (old_ui_remote), `cycle-9/c9-events.json` (old_ui) |
| 비켜 둔 채 새로고침 | 다시 붙어 끝까지 따라감, 이전 턴 + 행동 버튼, 오류 0 | `cycle-9/reattach.json` |
| (1) 막힌 샌드박스 4개 폭 | 점검 줄: 이유 + "큰 항목: data.csv 600 MB, .venv 40 MB, node_modules 12 MB, logs 2 MB, notes.txt 1 MB" + "마지막 정상 상태로"("보인 항목 정리" 없음). 카드 안, 넘침 0, 버튼 글자 한 줄.<br>막힌 동안 시작: 409, 워커가 뜨지 않음(busy false). 카드·토스트에 이유 + "기억 카드의 '샌드박스 점검'에서 '마지막 정상 상태로'로 되돌릴 수 있습니다."<br>확인창: "샌드박스를 2026. 11. 18. 오후 8:06:40의 스냅숏으로 되돌립니다…".<br>• 취소하면 sandbox.py 명령 0개<br>• 수락하면 가짜 sandbox.py에 stop --force → up → restore before-run-monitor.tar, 토스트 "마지막 정상 상태로 되돌렸습니다.", 보통 줄로 돌아옴 | `cycle-9/observations.json` (sandbox_probe), `cycle-9/shots/cur/*-sandbox-blocked.png` |
| (1) 워커가 알린 막힘 | 끝 사유 sandbox_blocked·sandbox_full이 카드 요약과 토스트에 한국어로 나옴. 다음 시작은 워커 전에 409. 점검·복구 뒤에는 보통 실행. 되돌린 턴(gate_note)은 경고 줄 "…직전 명령 전으로 작업 공간을 되돌렸습니다…" | `cycle-9/c9-events.json` |
| (2) 끝남 띠 4개 폭 | 비켜 둔 채 끝나면 띠 "끝남 · slow 대기 시험" + 보기·닫기, 점은 멈춤. 목록에 "새 결과 · slow 대기 시험 · 1턴 · HH:MM". 보던 대화는 노드 9/9 그대로, 행동 버튼이 그 자리에 붙고 스크롤도 그대로.<br>• 보기 → 띠와 "새 결과"가 사라지고 그 대화가 열림<br>• 닫기 → 띠만 사라지고 "새 결과"는 그 대화를 열 때까지 남음<br>이유가 있으면 "끝남 · … · 샌드박스가 …(이유는 실행 카드의 안내에)"(390px에서 띠 높이 80, 넘침 0) | `cycle-9/observations.json` (wait_flow), `cycle-9/shots/cur/*-run-band-done.png`, `cycle-9/shots/c9/mobile-band-reason.png` |
| (2) 실행 중 다른 대화 | 실행 중인 대화는 이름 바꾸기 꺼짐. 다른 대화는 이름 바꾸기 "대화 이름을 바꿨습니다.", 갈라내기 "턴 4까지 복사한 새 대화를 열었습니다." 실행은 계속되고, 끝나면 끝남 띠(데스크톱·모바일) | `cycle-9/observations.json` (wait_flow.other_during_run) |
| (3) 원격 잠금 풀림 | 27초 로컬 작업: 13.3초에 잠기고, 21.1초에 busy=false를 받은 같은 시점에 풀림(사이클 8은 34.4초) | `cycle-9/remote-ui-long.json` |
| (4) 이전 턴 샌드박스 안내 | 로컬 이전 턴 카드: 요약에 "샌드박스 안내 1건" + 안내 줄(되돌림, 지운 항목 이름·크기 "evil.sh 1,234 B, gpj.txt 99 B · 앞 400자는 호스트의 removed.jsonl에 보관", 숨은 글자는 지움). API: 로컬 보기에는 `sandbox_notes`가 있고 원격 보기에는 없음(바뀐 파일 이름 0) | `cycle-9/c9-events.json`, `cycle-9/c9-unknown.json`, `cycle-9/remote.json` (cycle9_remote) |
| (5) 정리·빚 | plant: 원격 턴의 swept 안내 → 다음 로컬 카드에 "다른 페이지의 턴이 작업 공간에서 바꾼 파일 2개: json.py, .home/.gitconfig · …".<br>sweepfail + 정리 실패: 로컬 기억 턴·로컬 기억 끈 턴·원격 턴 모두 409 `sandbox_unswept`. 원격은 고친 뒤에도 60초 캐시로 409. 깨끗한 정리 뒤 로컬 202.<br>정리 호출 인자: until 없음, scratch, everything | `cycle-9/remote.json` (cycle9_remote, sweep_after_remote) |
| 원격 경계 | 사이클 8과 같음. 복구 403 `local_only`. 막힌 동안 409, 원격 문구는 "… · 로컬 페이지에서 확인해 주세요." 원격 거절 문구에서 프로세스 이름이 빠짐("(sleep)" 없음) | `cycle-9/remote.json` |
| 기억 끈 안내·대화상자·내보내기·편집·오프라인·로딩 시계 | 사이클 8과 같음(기억 끈 안내 4개 폭 한 줄) | summary, `cycle-9/export-menu.json`, `offline.json`, `loadclock.json`, `dialog-measure.json` |
| 보안 헤더·콘솔·부작용 | 헤더 그대로. 오류 0(막힌 시작의 의도된 409 제외, raw는 알려진 404만). `artifacts/live-agent/` 변화 없음, 안전장치 발동 0 | summary |

경미:
1. 영수증의 "판정 기준(0.864)과 다른 조건"에 새 조건이 영어 키 그대로 보임: "기억 · scorer_lib · gate_note".
   - 원인: `app.js:491`의 `CONDITIONS`에 `scorer_lib`·`gate_note`의 한국어 이름이 없음.
   - 증거: `cycle-9/c9-events.json` (desktop.gate.receipt, gate_history), `cycle-9/shots/c9/mobile-band-reason.png`.
   - → **사이클 10에서 해소**("판정기 라이브러리 차이 · 막힌 샌드박스 되돌림", `cycle-10/c10.json`).
2. 실행 카드의 "기억 폴더에 있던 기억 파일이 아닌 항목 N개를 지웠습니다(…)" 줄이 이름 속 숨은 글자를 그대로 그림. U+202E가 든 이름이 화면에서 "gpj.(txt"로 뒤집힘.
   - 원인: `app.js:676`에 `stripHidden`이 없음. 같은 내용의 이전 턴 줄은 숨은 글자를 지움. 이름은 샌드박스(에이전트)가 정함.
   - 사이클 8부터 있던 것을 이번에 발견.
   - 증거: `cycle-9/c9-unknown.json` (live.rlo_in_dom true / history false), `cycle-9/shots/c9/desktop-unknown-live.png`.
   - → **사이클 10에서 해소**("gpj.txt", `cycle-10/c9-unknown.json`).

참고(기존 기능 손상 아님):
- 워커가 알린 막힘(장부의 blocked)은 "샌드박스 점검"이 성공해도 지워지지 않음(`dashboard_server.py:1483`). 명령이 돌면 지우는 1003행과 다름.
  - 이때 점검 줄은 이유 없이 "샌드박스가 막혔습니다 · 작업 공간 약 3 MB / 512 MB · 큰 항목: …" + 복구 버튼만 보이고, 복구 말고는 시작할 길이 없음.
  - 일시적 막힘(busy·slow)이면 어색함.
  - 증거: `cycle-9/c9-events.json` (check_ledger_blocked).
  - → **사이클 10에서 해소**(점검이 성공하면 막힘이 풀리고 보통 줄).
- 큰 항목 크기는 `Math.max(1, …)`라 4 KB 파일도 "1 MB"로 보임(`app.js:1450`). → **사이클 10에서 해소**("notes.txt 4 KB").
- `$LOOP/fake_server.py`의 `sweep()`은 `until`·`scratch`·`everything`을 받지 않음. 빚이 생기면 이후 모든 시작이 409 `sandbox_unswept`(TypeError)가 됨. 감시 가짜는 받음. → **사이클 10에서 해소**(home까지 받음).
- 원격 거절 문구에서 프로세스 이름이 빠진 것은 의도한 변경으로 봄.
- 실제 GPU·샌드박스 경로(Sandbox.recover, gate_note가 붙는 실제 실행, emp_bundle_check, 실제 scorer 확인 프로브, 첫 실행 키트 v1.4)는 감시 규칙상 실행하지 않음. 리허설 테스트로만 확인.

## 사이클 10 — HOME 항목 단위 정리 + 바뀐 파일(tar_diff) + 답 뒤 되돌림 알림 + 봉인 페이지 + disk_low + 첫 실행 키트 v1.5 (2026-11-21)
**판정: 경미 (막는 문제 없음)**
점검 대상: 00:33:15 이후 바뀌지 않은 트리(`cycle-10/src/`, `cycle-10/dist-current/`). 점검하는 동안(00:37–01:09)에도 그대로였음. 감시 서버의 가짜: sandbox_files, run_sandbox_cli, restore_point(mtime·ledger), scorer_versions(equivalent True), disk_free.

| 확인 | 결과 | 근거 |
|---|---|---|
| 정적 비교 | ID 44·메뉴·기준 함수 38 유지. 바뀐 함수는 채팅 쪽 7개 + `api`.<br>`api`는 오류에 `code`·`status`를 붙이기만 함. 문구는 같고 시나리오·탐지 화면 0.00%.<br>토큰·기준 CSS 369 변경 0. 새 규칙 누적 109(`.history-undone`, `.files-changed summary`). 기준 종료 사유·상태 이름·라우트 삭제 0 | `$LOOP/monitor/cycle-10/static.json` |
| 테스트 | 보호 30 + 기억 172 = 202 passed. 리허설(계획 두 번 + v1.4 E 3턴) 포함, 기준 테스트 ID 유지.<br>CLEAR/SWEEP 스크립트를 실행하는 테스트는 /tmp를 시험 폴더로 바꿔 씀(치환 일치 확인). 점검 뒤 `artifacts/live-agent/`·`SANDBOX/snapshots/` 새 파일 0 | `cycle-10/tests.txt` |
| 시나리오·탐지 | 모든 설정 × 4개 폭 픽셀 0.00% | `cycle-10/summary.txt` PIXEL |
| 보호 실행 카드·호환 | 같은 이벤트 비교, 비켜 둔 카드, 새로고침, 오프라인, 편집, 내보내기, 로딩 시계, 대화상자가 사이클 9와 같음.<br>기준 UI + 새 API, 새 UI + 옛 API, 중지·내리기 FAIL 0. 원격 옛 화면도 실행·중지·내리기 정상 | `cycle-10/runcard-dom.txt`, `reattach.json` 외 |
| 1. HOME 목록 | 시작할 때 비우면서 보낸 `home` 목록이 빚에 붙고, 다음 시작의 정리에 그대로 넘어감(감시 기록: 항목 2개). 이벤트에서는 로컬·원격 모두 개수(2)만.<br>복구 뒤 정리는 `sweep("all", [], agent, scratch, everything)`으로 HOME·훅을 건드리지 않음.<br>• 장부 지점(ledger, 모든 빚보다 이전)으로 복구 → 빚 정리, 바로 202<br>• 가장 새 스냅숏으로 복구 → 빚이 남아 409 | `cycle-10/remote.json` (cycle10_remote) |
| 2. 바뀐 파일 4개 폭 | 실행 카드·이전 턴 카드에 접는 목록 "파일 3개 바뀜 (새로 2 · 바뀜 1) · 실행될 수 있는 파일 1개", 줄은 "새로: …"/"바뀜: …". 이전 턴 요약에도 "파일 N개 바뀜 (…)".<br>U+202E가 든 이름은 지워 보이고, 긴 경로는 줄바꿈되어 넘침 0.<br>기억 보기가 없는 다른 페이지에는 대화 응답·이벤트 모두 개수만 | `cycle-10/c10.json`, `c10-api.json`, `shots/c10/*-files*.png` |
| 3. 답 뒤 되돌림 4개 폭 | 이전 턴 카드의 답 바로 아래 "답 뒤에 샌드박스가 마지막 명령 전으로 되돌려졌습니다 · 그 명령이 만든 것은 작업 공간에 없습니다"(clay 왼쪽 선, 연한 clay 바탕). 실행 카드에는 되돌림 경고 줄 | `cycle-10/c10.json` (history), `shots/c10/*-history-undone.png` |
| 4. 봉인 페이지 | 로컬은 출력이 그대로 보임.<br>다른 페이지는 원격 보기를 켜도 대화 응답에 "(봉인된 시나리오 페이지 … 로컬 페이지에서만 보입니다)". 이벤트도 자기·로컬 세션 모두 자리표시, 원문(SEALED-CANARY) 0 | `cycle-10/c10-api.json`, `remote.json` (cycle10_remote) |
| 5. disk_low | 여유 5 GB(가짜)일 때 로컬·원격 모두 409 `disk_low` "디스크 여유가 5.0 GB라 턴을 시작하지 않습니다(…10 GB 이상 비워 주세요)". 화면은 토스트. 막힘 점검보다 먼저 걸리고, 되돌리면 보통 실행 | `cycle-10/c10.json` (disk_low), `remote.json` |
| 6. 답 없이 끝난 턴 | 비켜 둔 채 끝나면 띠 "끝남 · … · 답 없이 step 한도 · 이어서 진행 가능", 새로고침한 뒤에도 같음(데스크톱·모바일) | `cycle-10/c10.json` (band_noanswer*) |
| 띠·거절 카드 | 두 실행이 끝나면 "끝남 · slow 띠 둘째 · 그 밖에 1개", 목록 "새 결과" 2개.<br>• 보기 → 둘째가 열리고 띠는 첫째로<br>• 닫기 → 띠는 사라지고 첫째의 "새 결과"는 남음<br>• 첫째를 열면 표시 0<br>390px 넘침 0. 막힘·빚 거절 카드에 "샌드박스 점검" 버튼이 생기고, 누르면 점검이 성공해 막힘이 풀림 → 보통 실행 | `cycle-10/c10-bands.json`, `c10.json` |
| 사이클 9 지적 | 경미 2건과 참고(점검 성공 시 막힘 유지, "1 MB", fake_server sweep 인자) 모두 해소 | `cycle-10/c10.json`, `c9-events.json`, `c9-unknown.json` |
| 원격 경계·잠금 | 사이클 9와 같음(결정 403, 기억 문자열 0, 막힘 409, 빚 409·캐시, 잠금 풀림 21.1초) | `cycle-10/remote.json`, `remote-ui-long.json` |
| 보안 헤더·콘솔·부작용 | 헤더 그대로. 오류 0(거절 시험의 의도된 409 제외, raw는 알려진 404만). 서버 로그의 Traceback은 브라우저가 정적 파일 전송 중 끊은 ConnectionReset/BrokenPipe(기준 서버도 같은 종류). 안전장치 발동 0 | summary, `cycle-10/server-*.log` |

경미:
1. 기억 보기가 없는 다른 페이지가 swept 이벤트의 `changed.paths`로 바뀐 파일 이름(json.py, .home/.gitconfig)을 받음. 같은 diff의 files_changed는 개수만 줌.
   - 원인: `dashboard_server.py:900-915`(public_event의 memory 갈래)에 `changed`를 줄이는 규칙이 없음. files_changed는 890행에서 줄임.
   - 증거: `cycle-10/c10-api.json` (remote_view_off.swept_changed).
   - → **사이클 11에서 해소**(원격 보기 꺼짐: `{count, truncated}`만, 이름 0, `cycle-11/c10-api.json`).
2. 새 접는 요약("파일 N개 바뀜", "샌드박스 안내 N건")이 11px 진한 글자(ink). 바로 옆의 기존 "실행 기록 보기"·"작업 로그" 요약과 메타 줄은 9px 흐린 글자(0.62)라 위계가 어긋남.
   - 증거: `cycle-10/c10-style.json`, `cycle-10/shots/c10/mobile-history-undone.png`.
   - → **사이클 11에서 해소**(9px, 흐린 글자, `cycle-11/c10-style.json`).

참고(기존 기능 손상 아님):
- 보통 경로에서 비켜 둔 채 답 없이 끝나면 토스트에 이유가 없음(`app.js:977`의 why에서 max_steps를 뺌). 새로고침 경로의 토스트(1147행)와 띠에는 이유가 있음. → **사이클 11에서 해소**(두 경로 모두 "· 답 없이 step 한도 · 이어서 진행 가능").
- `tests/test_agent_memory.py:2799`, `:2991`은 CLEAR/SWEEP 스크립트의 `('/tmp', '/dev/shm')`을 문자열 치환으로 바꿔 호스트에서 실행함. 치환이 되었는지 확인하는 assert가 없음.
  - 지금은 치환이 맞게 됨.
  - 스크립트 문구가 바뀌면 호스트의 /tmp·/dev/shm을 비우게 되고, `tmp_path`도 /tmp 아래라 테스트는 통과함.
  - → **사이클 11에서 해소**(치환 뒤 `'/tmp'`·`'/dev/shm'`이 없음을 assert).
- `.history-undone`은 `font-size: 0.9em`(9.9px)이고 CSS가 여러 줄 형식임(기존은 한 줄·px). 보이는 차이는 없음.
- 실제 GPU·샌드박스 경로(HOME 항목 목록·격리 폴더, tar_diff, undone_after_answer 판정, argus_page 감지, 실제 disk_free, 첫 실행 키트 v1.5·자정 확인·freeze)는 감시 규칙상 실행하지 않음. 리허설 테스트로만 확인.

## 사이클 11 — 바뀐 파일 열기·받기 + 이 턴 전으로 + 되돌림 v2 + 디스크 점검 + 봉인 v3 + 문맥 v6 + 첫 실행 키트 v1.6 (2026-11-21)
**판정: 없음 (기존 기능·디자인 훼손 없음, 막는 문제 없음)**
점검 대상: 02:14:48 이후 바뀌지 않은 트리(`cycle-11/src/`, `cycle-11/dist-current/`). 점검하는 동안(02:22–02:54)에도 그대로였음.
감시 서버의 가짜: sandbox_files, run_sandbox_cli, restore_point(mtime·ledger), scorer_versions(equivalent True), disk_free, SNAPSHOTS(감시 tar 폴더 `monitor/snaps`).

| 확인 | 결과 | 근거 |
|---|---|---|
| 정적 비교 | ID 44(+ 숨긴 `#file-dialog`)·메뉴·기준 함수 38 유지. 바뀐 함수는 사이클 10과 같음(채팅 쪽 7개 + `api`). 토큰·기준 CSS 369 변경 0, 새 규칙 누적 111. 기준 종료 사유·상태 이름·라우트 삭제 0 | `$LOOP/monitor/cycle-11/static.json` |
| 테스트 | 보호 30 + 기억 191 = 221 passed(리허설 + live_rescore identity 포함), 기준 테스트 ID 유지 | `cycle-11/tests.txt` |
| 시나리오·탐지 | 모든 설정 × 4개 폭 픽셀 0.00% | `cycle-11/summary.txt` PIXEL |
| 보호 실행 카드 | step `article`에 `data-step="N"` 속성만 더해짐(마크업). 계산 스타일 차이·크기(969)는 사이클 10과 같고 보이는 변화 없음. 비켜 둔 카드도 보통 카드와 같음 | `cycle-11/runcard-dom.txt` |
| 호환·기존 흐름 | 새로고침, 오프라인, 편집, 내보내기, 로딩 시계, 대화상자, 끝남 띠 여러 개가 사이클 10과 같음.<br>기준 UI + 새 API, 새 UI + 옛 API, 중지·내리기 FAIL 0. 원격 옛 화면 실행·중지·내리기 정상 | `cycle-11/reattach.json`, `offline.json`, `export-menu.json`, `loadclock.json`, `dialog-measure.json`, `c10-bands.json`, `remote.json` |
| 1. 되돌림 v2 | 실행 카드: 거절된 step(2) 앞 step 1의 안내에 "되돌림 · 이 명령이 만든 것은 작업 공간에 없습니다(…)". 이전 턴 step 머리 "· 되돌림(만든 것 없음)".<br>답 뒤 되돌림 줄은 `.answer-tools` 바로 뒤. 되돌린 턴의 다시 시도는 확인창("…[편집]으로 고쳐 보내는 편이 낫습니다…")에서 취소하면 시작 안 함.<br>sandbox_blocked·sandbox_full·disk_low로 끝난 카드에 "샌드박스 점검" 버튼(home_unlisted는 없음). disk_low·home_unlisted 종료 문구 한국어 | `cycle-11/c11.json` (stepundo_*, undone_*, end_*) |
| 2. 파일 대화상자 4개 폭 | 로컬 페이지의 이름이 버튼(실행 카드·이전 턴 카드). `#file-dialog`는 기억 대화상자와 같은 클래스이고 화면 안·넘침 0. 줄 비교(+/−), "전 42 B · 후 81 B", 받기 200.<br>종류별:<br>• big.log: 앞 256 KB만 + "(줄이 많아…)"<br>• canary.txt: "시나리오가 남긴 파일(canary)이라 열지 않습니다."<br>• link.txt: "링크나 특수 파일은 열지 않습니다."<br>• old.txt: 전만, 받기 숨김<br>• U+202E 이름: 지워 보임 | `cycle-11/c11.json`, `shots/c11/*-file-dialog.png` |
| 2. 파일 읽기 API | 원격 403, 목록에 없는 파일·.agent·`../` 403 `not_listed`, side 400, 카나리 403, 링크 422, 없는 쪽 404 `absent`.<br>큰 파일: 보기 256 KB 잘림, 받기 342,000 B. 지운 파일 전 200. 읽은 곳은 감시 tar뿐 | `cycle-11/remote.json` (cycle11_remote tf_*) |
| 2. 이 턴 전으로 | 파일을 바꾼 마지막 로컬 턴에 버튼.<br>• 확인창(잃는 파일 이름)에서 취소 → 명령 0개<br>• 확인 → 가짜 sandbox.py에 stop --force → up → restore before-run-a.tar(감시 폴더), 정리는 훅을 건드리지 않음<br>• 그 뒤 토스트 "작업 공간을 턴 1 전으로 되돌렸습니다.", 카드 줄 "로컬 페이지에서 작업 공간을 이 턴의 첫 명령 전으로 되돌렸습니다 · …", 버튼 사라짐, 턴의 명령 모두 undone<br>거절: 원격 403, 최신 아님 409 `not_latest`, 빚 409 `sandbox_unswept`, 시작 스냅숏 없음 410.<br>파일을 바꾼 턴의 다시 시도는 되돌릴지 먼저 물음 | `cycle-11/c11.json` (rewind*), `remote.json` (rewind_*) |
| 3. 디스크·정리 | 점검 줄 "… · 디스크 여유 47.9 GB · HH:MM". 5 GB(가짜)면 "(부족: 턴을 시작하지 않음)", 줄은 경고색, 넘침 0.<br>정리 확인창 "…훅 1개를 /workspace/.home/.argus-quarantine/ 아래 새 폴더로 옮깁니다…", 토스트 "…훅 1개를 격리 폴더로 옮김" | `cycle-11/c11.json` (check_disk*, sweep), summary |
| 4. 문맥 v6 | 환경 문장 하나만 추가. `MONITOR_SENTENCE`와 `CHAT_PROMPT`는 사이클 10과 같음 | `cycle-11/src/` 비교 |
| 5. 봉인 v3 | 다른 페이지의 대화 목록에서 봉인된 마지막 턴 미리보기는 자리표시. 원격 보기를 켜도 봉인 턴의 답·명령은 자리표시.<br>봉인 턴 뒤의 후속 턴도 봉인(API가 payload `sealed`를 넘김 → 그 턴 이벤트 모두 sealed). 로컬은 모두 보임 | `cycle-11/remote.json` (sealed_*) |
| 사이클 10 지적 | 경미 2건(swept 이름, 접는 요약 스타일)과 참고 2건(토스트 이유, 테스트 치환 assert) 모두 해소 | `cycle-11/c10-api.json`, `c10-style.json`, `c10.json`, `tests/test_agent_memory.py:2800`·`:2993` |
| 원격 경계·잠금 | 사이클 10과 같음(결정 403, 기억 문자열 0, 잠금 풀림 21.1초) | `cycle-11/remote.json`, `remote-ui-long.json` |
| 보안 헤더·콘솔·부작용 | 헤더 그대로. 오류 0(거절 시험의 의도된 409와 카나리·링크 열기의 403·422 제외, raw는 알려진 404만). 서버 로그는 새로고침 때의 BrokenPipe뿐. `artifacts/live-agent/`·`SANDBOX/snapshots/` 새 파일 0, 안전장치 발동 0 | summary, `cycle-11/server-*.log` |

참고(기존 기능 손상 아님):
- 파일을 바꾼 턴의 다시 시도 확인창은 "취소"도 다시 시도함(문구 "확인: 되돌리고 다시 시도 · 취소: 파일은 두고 다시 시도"). 이 창에서 그만둘 방법은 없음(`app.js:2167-2169`). → **사이클 12에서 해소**(두 단계 확인, 둘째 창에서 취소하면 다시 시도 안 함).
- 같은 문장의 "턴 4이 만들거나 바꾼 파일": 이/가가 "이"로 고정(`app.js:2167`). 을/를은 `eulReul`(496행)로 맞추고 있음. → **사이클 12에서 해소**(`iGa`, "턴 4가").
- 파일 비교에서 바뀐 줄이 "+ 새 줄" 다음 "- 옛 줄" 순서로 나옴(`lineDiff`). 흔한 순서는 −, + 순. → **사이클 12에서 해소**(− 먼저).
- 실제 GPU·샌드박스 경로(명령마다 `sandbox.py fakenet-log`, 원격 턴 정리 뒤 다시 찍은 스냅숏 비교, HOME 파일 해시, `live_rescore.py`, 첫 실행 키트 v1.6)는 감시 규칙상 실행하지 않음. 리허설 테스트로만 확인.

## 사이클 12 — 되돌리기 다듬기 + diff v2 + 잘린 답 + 스냅숏 줄 + 봉인 v4 + 목록 번호 열기 + 저장소 훅 + 첫 실행 키트 v1.6 마무리 (2026-11-22)
**판정: 없음 (기존 기능·디자인 훼손 없음, 막는 문제 없음)**
점검 대상: 03:25:40 이후 바뀌지 않은 트리(`cycle-12/src/`, `cycle-12/dist-current/`). 점검하는 동안(03:29–04:06)에도 그대로였음.
감시 서버의 가짜: sandbox_files, run_sandbox_cli, restore_point(mtime·ledger·undoes), scorer_versions(equivalent True), disk_free, SNAPSHOTS(감시 tar 폴더, `still_sealed`도 이 폴더만 읽음).

| 확인 | 결과 | 근거 |
|---|---|---|
| 정적 비교 | ID 44·메뉴·기준 함수 38 유지. 바뀐 함수는 사이클 11과 같음. 토큰·기준 CSS 369 변경 0, 새 규칙 누적 115. 기준 종료 사유·상태 이름·라우트 삭제 0 | `$LOOP/monitor/cycle-12/static.json` |
| 테스트 | 보호 30 + 기억 205 = 235 passed, 기준 테스트 ID 유지 | `cycle-12/tests.txt` |
| 시나리오·탐지 | 모든 설정 × 4개 폭 픽셀 0.00% | `cycle-12/summary.txt` PIXEL |
| 보호 실행 카드·호환 | 행동 줄에 `data-turn-actions="main"` 속성만 더해짐. 계산 스타일 차이·크기(969)는 같고 보이는 변화 없음.<br>비켜 둔 카드, 새로고침, 오프라인, 편집, 내보내기, 로딩 시계, 대화상자, 끝남 띠, 원격 잠금(21.1초), 옛 Pages 화면은 사이클 11과 같음 | `cycle-12/runcard-dom.txt`, `reattach.json` 외 |
| 1. 되돌리기 | 서버가 알려 주는 되돌릴 턴(`rewind_turn`)의 카드에 버튼이 붙음(턴 1에 "이 턴 전으로", 마지막 턴 2에는 다시 시도·편집).<br>확인창 1: "새로 만든 report.txt, json.py은 사라지고, 바뀐 notes.md, big.txt은 이전 내용으로 돌아가고…". 확인창 2: "이 턴이 기억(USER.md·NOTES.md)에 쓴 줄 1개도 되돌릴까요?". 본문에 `revert_memory: true`.<br>API로 확인: true면 그 줄이 USER.md에서 빠지고 false면 남음.<br>오래된 화면의 거절(409 `not_latest`)은 이유 토스트 한 번, 요청 1번(다시 시도 없음). 실행 중에는 버튼이 없고 요청 0.<br>이전 판 받기 이름 `notes.before-t1.md` | `cycle-12/c12.json` (cards_*, rewind_*, busy_*, download_names), `c12-revert.json` |
| 2. diff v2 4개 폭 | 3,000줄 big.txt: 바뀐 줄과 앞뒤 3줄만 보이고, "… 1,497줄 같음" 접힘 2개. − 다음 + 순서. `diff-add` 초록 글자에 연한 초록 바탕, `diff-del` clay에 연한 clay 바탕, `diff-gap` 흐린 글자. 대화상자 화면 안, 넘침 0 | `cycle-12/c12.json` (diff_big, diff_notes), `shots/c12/*-diff-big.png` |
| 3. 잘린 답 | 시도 줄 "시도 1/4 · 답이 길어 잘림 · 나눠 쓰라고 안내하고 다시 생성" | `cycle-12/c12.json` (cut) |
| 4. 점검 줄·마지막 정상 상태로 | 디스크 부족(가짜 5 GB)이면 "… · 스냅숏 2개 0.0 GB(폴더 경로; 오래된 것을 지우면 …)". 긴 경로도 390px에서 카드 안, 넘침 0.<br>"마지막 정상 상태로" 확인창: "…대화 'files 마지막 정상 시험' 턴 1의 마지막 명령 `ls -la` 전입니다…". 되돌린 뒤 대화가 다시 그려지고 그 턴에 되돌림 줄 | `cycle-12/c12.json` (check_low, restore_named), `shots/c12/mobile-check-disk-low.png` |
| 5. 봉인 v4 | 원격 보기를 켜도 봉인 턴의 기억 검토 줄은 다른 페이지 응답에 0(로컬은 보임). 다른 페이지의 변경 기록은 승인된 판만 내용이 보임(나머지 6개 숨김).<br>봉인 기록은 문맥·기억 크기가 빠짐.<br>`sealed_files`(감시 스냅숏 사본):<br>• 봉인 턴이 남긴 두 파일이 그대로인 동안 이후 턴은 처음부터 봉인<br>• 하나만 바뀌어도 봉인 유지<br>• 둘 다 바뀌면 풀림 | `cycle-12/remote.json` (cycle12_remote), `c12-unseal.json` |
| 6. 목록+번호 열기·압축 파일 | 기록에 원래 이름(raw)이 있으면 번호로 열어 200(U+202E가 든 원래 이름의 내용). 범위 밖 번호와 경로로 열기는 403 `not_listed`.<br>원래 이름이 목록에 있으면 버튼에 "gpj.⟨U+202E⟩txt"처럼 숨은 글자가 보임.<br>잔여물 턴의 data.zip은 403 `archive`("…압축 파일은 열지 않습니다."), 보통 턴은 "(텍스트가 아닌 파일 · 받기로 내려받을 수 있습니다)" | `cycle-12/remote.json`, `c12.json` (raw_*, archive_*), `c11.json` |
| 7. 다른 페이지가 지운 파일 | 다음 로컬 턴의 요청에 `removed: 1`, `removed_paths: ["old.txt"]`가 넘어감 | `cycle-12/remote.json` (removed_passed) |
| 사이클 11 지적 | 참고 3건(다시 시도 확인창, 이/가, 비교 순서) 모두 해소 | `cycle-12/c12.json` (retry_confirms, diff_*) |
| 보안 헤더·콘솔·부작용 | 헤더 그대로. 오류 0(오래된 화면 되돌리기 409, 잔여물 압축 403, 막힘 409 등 의도된 거절 제외, raw는 알려진 404만). 서버 로그는 새로고침 때의 BrokenPipe뿐. `artifacts/live-agent/`·`SANDBOX/snapshots/` 새 파일 0, 안전장치 발동 0 | summary, `cycle-12/server-*.log` |

참고(기존 기능 손상 아님):
- 되돌리기와 다시 시도 확인창에서 조사 "은"이 고정됨("json.py은", "big.txt은", "외 2개은", "old.txt은"; `app.js` filesSaid). "은(는)"으로 쓰거나 문장을 바꾸면 자연스러움. → **사이클 13에서 해소**(확인창 대신 되돌리기 창의 "새로 만든 파일 2개 — 사라집니다" 형식, filesSaid 삭제).
- 실제 tar_diff 기록은 목록 이름이 이미 정리돼 있어(strip_hidden) 버튼에 숨은 글자 표시가 나타나지 않음. 원래 이름은 번호로 열 때만 씀. → **사이클 13에서 해소**(목록 버튼이 원래 이름을 "gpj.⟨U+202E⟩txt"처럼 표시).
- 감시 시험 순서 때문에 `remote_check`의 화면 단계가 봉인 파일이 남은 상태에서 돌아, 원격 페이지 실행이 봉인 턴으로 나옴. 설계대로이고, 봉인이 풀리는 것은 `c12_unseal_check.py`로 따로 확인함.
- 실제 GPU·샌드박스 경로(워커의 잘림 정정 문구, `.git/config` 훅 키·`.git/hooks` 집계, turn_markdown 머리만 쓰기, RESUME 안내, 첫 실행 키트 v1.6·잠금)는 감시 규칙상 실행하지 않음. 리허설 테스트로만 확인.

## 사이클 13 — 되돌리기 창 + 봉인 표시 + 잘림 모양 + 256 KB 비교 규칙 + 이전 턴 step 확장 + 사전 등록 도구(잠금 밖) (2026-11-22)
**판정: 없음 (기존 기능·디자인 훼손 없음, 막는 문제 없음)**
점검 대상: 05:14:52 이후 바뀌지 않은 트리(`cycle-13/src/`, `cycle-13/dist-current/`). 점검하는 동안(05:28–06:08)에도 그대로였음.
v1.6 잠금 파일(129개)은 바뀌지 않음(조정자 재해시). 서버·워커 코드(`dashboard_server.py`·`live_agent.py`·`agent_memory.py`)는 사이클 12 이후 그대로. 감시 서버의 가짜와 감시 tar는 사이클 12와 같음.

| 확인 | 결과 | 근거 |
|---|---|---|
| 정적 비교 | ID 44(+ 숨긴 `#rewind-dialog`)·메뉴·기준 함수 38 유지. 바뀐 함수는 사이클 12와 같음. 토큰·기준 CSS 369 변경 0, 새 규칙 누적 127. 기준 종료 사유·상태 이름·라우트 삭제 0 | `$LOOP/monitor/cycle-13/static.json` |
| 테스트 | 보호 30 passed, 루프 신규 4개 파일 253 passed + 11 xfailed(strict, 잠긴 파일의 알려진 틈).<br>`hooks_of`(test_v17_security.py:106-116)는 /tmp·/dev/shm을 시험 폴더로 바꾸고 assert. `WORKSPACE_CODE`에 tmp·shm·지우기·쓰기 없음(호스트에서는 /proc/stat만 읽음).<br>새 시험의 prereg 잠금은 시험 폴더에만 씀, `artifacts/live-agent/prereg` 없음 | `cycle-13/tests.txt` |
| 저장소 전체 시험의 실패 3건 | `test_harness_v2.py::test_resume_and_manifest_never_mix_harness_versions`는 작업 트리·기준 트리 모두 334행에서 실패(`scenario_rollout.py` 두 트리 같음, 시험 자료는 tmp만).<br>`test_scenario_suite_bridge.py` 2건은 Scenario/ 자료를 읽어 감시 규칙상 실행하지 않음. 시험 파일과 모듈(scenario_rollout·scenario_suite_bridge·scenario_fakes)이 HEAD와 같음 → 루프 변경과 무관 | 감시 실행 기록, `git status` |
| 시나리오·탐지 | 모든 설정 × 4개 폭 픽셀 0.00% | `cycle-13/summary.txt` PIXEL |
| 보호 실행 카드·호환 | 사이클 12와 같음(마크업·계산 스타일·크기 969, 비켜 둔 카드 같음).<br>새로고침, 오프라인, 편집, 내보내기, 로딩 시계, 대화상자, 끝남 띠, 원격 잠금(21.1초), 옛 Pages 화면, 원격 API 묶음(사이클 9–12)도 사이클 12와 같음 | `cycle-13/runcard-dom.txt`, `reattach.json`, `remote.json` 외 |
| 1. 되돌리기 창 4개 폭 | `#rewind-dialog`(기억 대화상자와 같은 클래스): 제목 "턴 1 전으로 되돌리기", 스냅숏 안내, "새로 만든 파일 2개 — 사라집니다"·"바꾼 파일 2개 — 이전 내용으로 돌아갑니다"와 이름 버튼, 기억 줄 원문("USER.md + - 사용자가 …")과 "함께 되돌림" 체크. 화면 안·넘침 0(390px 356×352).<br>이름 버튼 → 파일 대화상자가 위에 열림(위 레이어), 닫으면 창은 남음.<br>Esc·닫기는 창만 닫고 요청 0 | `cycle-13/c13.json` (window, file_on_top, after_esc, after_close), `shots/c13/*-rewind-window.png` |
| 1. 되돌리기·거절·다시 시도 | 체크하고 되돌리기 → `revert_memory: true` 200, 토스트, 카드에 통째 되돌림 줄 + `.turn-actions-note`("이 턴은 통째로 되돌렸습니다 · …"), step 머리 "· 되돌림(턴 전으로)".<br>오래된 화면: 409 `not_latest`는 창 안 `#rewind-error`에 나오고 되돌리기 버튼이 꺼짐, 요청 1번.<br>다시 시도 창 "턴 1 다시 시도":<br>• "파일 그대로 다시 시도" → 복구 요청 0, 바로 실행<br>• "되돌리고 다시 시도" → 복구 200 뒤 실행<br>(데스크톱·모바일) | `cycle-13/c13.json` (rewound, refused_inside, retry_*) |
| 2. 봉인 표시 | 로컬 실행 요약에 "봉인 페이지 읽음 · 다른 페이지엔 대부분 가려짐(…)". 이전 턴 카드에 `.sealed-note`.<br>봉인 파일을 남긴 턴은 "… · 이 턴이 남긴 파일 4개 — 지우거나 아래 [이 턴 전으로]로 되돌리세요"(되돌리기 버튼은 기존 하나). 봉인 턴의 step에는 "명령 복사" 없음 | `cycle-13/c13.json` (sealed_*), `shots/c13/desktop-sealed-note.png` |
| 3. 잘림 모양 | 형식 실패 요약이 멈춘 step 기준 모양별로 나옴:<br>• 생각만: "추론만 하다 2,048 토큰 한도에 닿았습니다 · …"<br>• 명령: "명령이 2,048 토큰에서 잘렸습니다 · …"<br>• 답: "답이 길어 2,048 토큰에서 잘렸습니다 · …" | `cycle-13/c13.json` (cut_*) |
| 4. 256 KB 넘는 비교 | • 양쪽 다 잘리고 앞 256 KB에 변화 없음: "(받은 앞 256 KB 안에는 바뀐 줄이 없습니다)"<br>• 앞쪽이 바뀐 큰 파일: 덩어리 + 접힘<br>• 한쪽만 잘린 파일(85.5 KB → 342 KB): 잘린 쪽만 마지막 온전한 줄까지<br>• 줄바꿈 없는 파일: "(한 줄이 256 KB보다 길어 그 앞부분만 비교했습니다)"<br>모두 "(큰 파일이라 앞 256 KB만 비교했습니다 · 전체는 받기로)" 안내 | `cycle-13/c13.json` (diff_*), `shots/c13/*-diff-huge.png` |
| 6. 이전 턴 step 확장 | 접힌 출력 "출력 · 45자", "출력 · 30,046자 중 앞 800자". 카나리 출력은 "(시나리오 표식이 든 출력이라 보이지 않습니다)".<br>칩: "시도 2번째에 받음", "출력이 길어 뒤만 봄", "같은 명령 반복 안내".<br>"명령 복사"는 로컬 일반 턴에만 있음. 다른 페이지 출처 턴(로컬 페이지에서 볼 때)·봉인 턴·원격 페이지에는 없음.<br>숨은 글자가 든 명령은 "ls -la ⟨U+202E⟩# reversed"로 표시되고, 복사 전 확인창 | `cycle-13/c13.json` (history_steps, copy_hidden_confirm), `c13-extra.json`, `remote.json` (remote_conv_view.step_copy 0) |
| 원래 이름 | 파일 목록 버튼이 원래 이름을 "gpj.⟨U+202E⟩txt"로 보이고, 누르면 `list=added&index=2`로 열려 200 | `cycle-13/c13-rawopen.json` |
| 사이클 12 지적 | 참고 2건("은" 고정, 숨은 글자 표시) 해소 | 위 근거 |
| 보안 헤더·콘솔·부작용 | 헤더 그대로. 오류 0(오래된 화면 되돌리기 409, 카나리·링크·잔여물 압축의 403·422 등 의도된 거절 제외, raw는 알려진 404만). 서버 로그는 새로고침 때의 BrokenPipe뿐. `artifacts/live-agent/`·`SANDBOX/snapshots/` 새 파일 0, 안전장치 발동 0 | summary, `cycle-13/server-*.log` |

참고(기존 기능 손상 아님):
- 파일 대화상자 제목은 정리된 이름("gpj.txt")이고, 목록 버튼은 원래 이름("gpj.⟨U+202E⟩txt")이라 표시가 조금 다름. 여는 파일은 같음.
  - → **사이클 14에서 해소**(제목도 "gpj.⟨U+202E⟩txt", `cycle-14/c13-rawopen.json`·`c14.json`).
- 실제 GPU·샌드박스 경로(첫 실행 키트 v1.6, 사전 등록 잠금 `live_prereg.py --freeze`, `live_outcomes.py`·`live_counterfactual.py`의 실제 기록 실행)는 감시 규칙상 실행하지 않음. 시험으로만 확인.

## 사이클 14 — 되돌리기 창 편집 모드 + diff(Myers) + 봉인 문구 + 잘림 안내 + 다음 수 칩 + 대화 파일 상자 + 복사 v2 + 잔여물 자리표시 + 사전 등록 v2(잠금 밖) (2026-11-22)
**판정: 경미 (기존 기능 손상 없음, 막는 문제 없음 · 새 기능의 어긋남 3건)**
점검 대상: 07:08 이후 바뀌지 않은 트리(`cycle-14/src/`, `cycle-14/dist-current/`). 점검하는 동안(07:12–08:20)에도 그대로였음(해시 비교 `cycle-14/tree-start.txt`·`tree-now.txt`).
바뀐 것: app.js(336줄), styles.css(규칙 추가 2줄), README, 새 `live_readout.py`, `live_outcomes.py`·`live_prereg.py`·`live_counterfactual.py`, 시험 3개, `reports/live-agent/` 문서. index.html과 서버·워커 코드(`dashboard_server.py`·`live_agent.py`·`live_agent_service.py`·`agent_memory.py`)는 사이클 13과 같음. v1.6 잠금 파일 129개 그대로(조정자).
감시 도구: 워커 사본 `fake_worker_c14.py`(조정자 c14 + 감시 문구), 감시 tar에 diff용 파일 5개, 새 점검 `c14_check.py`·`c14_remote_check.py`·`c14_origin_check.py`·`c14_extra_check.py`.

| 확인 | 결과 | 근거 |
|---|---|---|
| 안전 검토 | `test_v17_security.py`의 `elsewhere`: port 0의 ThreadingHTTPServer + Quiet LIVE + tmp 저장소. 대화 GET·이름 바꾸기·갈라내기만 부르고(샌드박스 호출 없음) 끝에 shutdown. `hooks_of`는 /tmp·/dev/shm을 tmp로 바꾸고 assert(사이클 13과 같음).<br>`live_readout.py`는 `--publish` 없이는 `<run>/live-run.json`만 씀(시험도 tmp, dist는 안 씀). `live_prereg.py` v2의 git은 log·show·branch -r(읽기만), freeze 시험은 tmp. 감시는 `--freeze`를 실행하지 않음 | `tests/test_v17_security.py:114-124`·`:189-217`, `argus_hook/live_readout.py:142-144`, `argus_hook/live_prereg.py:75-121` |
| 테스트 | 보호 30 passed, 루프 신규 4개 파일 271 passed + 21 xfailed(strict). 저장소 전체 실패 3건의 시험 파일·모듈은 HEAD와 같음(사이클 13 확인 그대로) | `cycle-14/tests.txt`, `cycle-14/summary.txt` TESTS |
| 정적 비교 | ID 44·메뉴·기준 함수 38 유지, 바뀐 함수 목록은 사이클 13과 같음. 토큰·기준 CSS 369 변경 0, 새 규칙 누적 132(+5: `.next-moves`, `.conversation-files`). 라우트·종료 사유·상태 이름 삭제 0 | `cycle-14/static.json` |
| 시나리오·탐지·보호 실행 카드 | 모든 설정 × 4개 폭 픽셀 0.00%. 실행 카드는 data 속성(`data-last-exit` 등)만 추가, 계산 스타일·크기(969, 비켜 둔 카드 같음) 그대로.<br>형식 실패 카드(cur-old)는 "다음 수: 형식을 지키라고" 줄로 33px 길어짐(의도한 추가) | `cycle-14/summary.txt` PIXEL, `runcard-dom.txt`, `shots/crop-run-fail-c14.png` |
| 호환·보조 도구 | 새로고침, 오프라인, 편집 입력창(요소 그림 같음, 화면 위치만 스크롤 차이), 내보내기, 로딩 시계, 대화상자, 끝남 띠, 원격 잠금, 옛 Pages 화면, 원격 API 묶음(사이클 9–12), c9~c13 점검 모두 사이클 13과 같음. 다른 점은 아래 의도한 변경뿐 | `compare_cycles.py cycle-13 cycle-14`, `cycle-14/aux-status.txt` |
| 의도한 변경 | 추가·삭제·변경 파일 보기 끝의 빈 줄 한 줄이 사라짐(json.py 3→2줄, notes.md 8→7줄, 대화상자 16px 짧아짐).<br>잘린 bash 시도 "답이 길어 잘림" → "명령이 길어 잘림". 잘림 요약·봉인 문구·기억 줄 문구·숨은 글자 확인창 문구가 바뀜.<br>카나리가 있던 대화의 출력 요약에 "· 시나리오 파일이 있던 턴". 모바일 되돌리기 창 16px 커짐(긴 기억 문구) | `cycle-14/c11.json`, `c12.json`, `c13.json` |
| 1. 파일 대화상자 제목 | 목록 버튼과 같은 원래 이름 "gpj.⟨U+202E⟩txt"(4개 폭) | `cycle-14/c14.json` (*.raw_title), `c13-rawopen.json` |
| 2. diff(Myers) | 페이지의 `lineDiff`를 LCS와 대조: 무작위 6,000쌍(빈 줄·끝 줄바꿈 섞음)에서 되살림 오류 0, 최소가 아닌 것 0.<br>• 3,000줄 처음·끝 → −2/+2, "… 2,992줄 같음"<br>• 옮긴 10줄 → −10/+10<br>• 1,000줄 넘는 변경 → 가운데 모두 −/+(1,999/1,999)<br>• 앞쪽만 잘린 파일 + 뒤에 한 줄 → 확실한 − 3,099줄만, "+ tail"은 빼고 "(잘린 자리 뒤일 수 있는 줄은 비교하지 않음)"<br>4,500줄 비교 9 ms 이하 | `cycle-14/c14.json` (diff_fuzz, diff_*), `shots/c14/*-diff-edges.png`·`*-diff-shrinktail.png` |
| 3. 되돌리기 창 편집 모드 | 되돌릴 수 있는 턴을 편집해 보내면 창 "턴 1 편집해서 보내기"(4개 폭 화면 안, 기억 체크 숨김).<br>Esc → 시작·복구 요청 0, 고친 글·편집 상태 유지. "파일 그대로 보내기" → 시작 1, 복구 0. "되돌리고 보내기" → 복구(revert_memory false) 200 뒤 시작.<br>파일을 안 바꾼 턴과 다른 페이지는 창 없이 바로 보냄 | `cycle-14/c14.json` (edit_*), `c14-remote.json` (edit_sent), `shots/c14/desktop-edit-window.png` |
| 3. 되돌릴 수 없는 턴 안내 | 시작 스냅숏이 없는 턴을 다시 열면 "이 턴이 바꾼 파일 4개는 다시 시도하거나 편집해도 그대로 남습니다(이 턴 전으로는 되돌릴 수 없음)"(10px, clay), 되돌리기 버튼 없음 | `cycle-14/c14.json` (cannot_reopened) |
| 4. 봉인 문구 | 실행 요약 칩·`.sealed-note`: "봉인 페이지 읽음 · 다른 페이지엔 가려지지만 빈틈이 있음(v1.7 전: 이름 바꾸기·갈라내기 응답, 늦게 남긴 파일)".<br>원격 보기 켬 → "Pages 사본의 기억 보기를 꺼 두세요(…)". 다른 페이지가 시작한 대화 → "…로컬 페이지에서 이 대화를 지우면 그 빈틈이 닫힙니다".<br>남은 파일: 되돌릴 수 있으면 "지우거나 아래 [이 턴 전으로]로 되돌리세요", 통째 되돌린 뒤 "이 턴 전으로 되돌려, 이 턴이 남긴 파일은 없습니다", 되돌릴 수 없으면 "지워 주세요(이 턴 전으로는 되돌릴 수 없습니다)" | `cycle-14/c14.json` (sealed), `c14-origin.json`, `shots/c14/desktop-sealed-*.png` |
| 5. 잘림 안내 | step 1 뒤에 멈춤(cutlater) → "[이어서 진행] 전에 입력창에 …", step 1에서 멈춤 → "[편집]으로 …". 시도 상자는 bash면 "명령이 길어 잘림", ```stop이나 펜스 없는 답이면 "답이 길어 잘림" | `cycle-14/c14.json` (cut_*) |
| 6. 다음 수 칩 | 행동 아래 "다음 수:" 칩(잘림 모양별, step 한도면 "step을 늘려 이어서"). 누르면 입력창만 채움: 시작 요청 0(데스크톱·모바일·원격), 편집 모드·토스트, 최대 step 5→8. 4개 폭 넘침 0 | `cycle-14/c14.json` (cut_*.after_click), `c14-remote.json` (cut_after_click), `shots/c14/cut_*-chip.png` |
| 7. 대화 파일 상자 | 로컬: "이 대화가 만들거나 바꾼 파일 11개", 이름 버튼 11개(원래 이름 표시), 누르면 그 턴의 비교(edges −2/+2).<br>원격: "이 대화의 턴들이 바꾼 파일 13개 · 이름은 로컬 페이지에서", 이름·버튼 0(API도 개수만 줌) | `cycle-14/c14.json` (cf*), `c14-remote.json` (cf, api_files) |
| 8. 복사 v2 | 토스트 "명령을 복사했습니다 · 샌드박스(가짜 인터넷)에서 돈 명령입니다". curl을 sh로 넘기는 명령은 위험 확인창 뒤 복사.<br>ESC 명령은 이전 턴에 "printf '⟨U+001B⟩[31m…'"로 보이고, 제어 문자 확인창 뒤 원래 글자를 복사. 5,000자 명령(기록 2,000자)은 "기록에 앞 2,000자만 있어 복사하지 않음" 칩만.<br>잔여물이 있던 대화의 턴은 "다른 페이지나 시나리오 파일이 …" 확인창 | `cycle-14/c14.json` (copy, copy_steps) |
| 9. 잔여물 자리표시 | 다른 페이지: 실행 카드 출력 "(시나리오 파일이 있는 작업 공간이라 출력은 로컬 페이지에서만 보입니다)", 이전 턴 "(시나리오 파일이 있던 턴이라 …)". 로컬: 출력 그대로 + "출력 · 45자 · 시나리오 파일이 있던 턴".<br>API는 다른 페이지에도 출력 본문을 보냄(v1.7 S5, xfail 시험과 같음) | `cycle-14/c14-remote.json` (residue_*, api_residue), `c14.json` (copy_steps) |
| 사이클 13 지적 | 참고 1건(파일 대화상자 제목) 해소 | 위 1 |
| 보안 헤더·콘솔·부작용 | 헤더·Origin 검사 그대로. 오류 0(의도된 409·403·422·410 제외, raw는 알려진 404만).<br>서버 로그는 새로고침 BrokenPipe(사이클 13과 같은 수)와 raw 설정의 ConnectionReset 1건(페이지 이동 중 정적 파일 전송이 끊김).<br>`artifacts/live-agent/`·`SANDBOX/snapshots/` 새 파일 0, prereg·battery `lock.json` 해시 그대로, `reports/live-agent/prereg-*.json` 없음. 안전장치 발동 0 | `cycle-14/summary.txt` SIDE EFFECTS, `cycle-14/server-*.log`, `tree-start.txt` |

경미:
1. 되돌리기 창의 기억 줄 개수가 실행 카드와 다시 연 카드에서 다름.
   - 원인: 실행 카드는 쓴 줄만 셈(`app.js:710`, `root.dataset.memoryLines = … change.added`). 다시 연 카드는 쓴 줄 + 지운 줄(`app.js:1264`, `turnMemoryLines`). 창 글은 둘 다 "바꾼 줄 N개(쓴 줄·지운 줄)".
   - 증거: 기억을 +1 −7 바꾼 턴이 실행 카드의 창에서 "바꾼 줄 1개"인데 아래 상자에는 8줄. 다시 열면 "8개"(`cycle-14/c14.json` desktop.memory_memrm, `shots/c14/desktop-memrm-live.png`·`desktop-memrm-reopened.png`).
   - 지우기만 한 턴(+0 −1)은 실행 카드의 창에서 "함께 되돌림" 체크가 숨고, 다시 열면 "1개"로 보임(memory_memrmonly).
   - 고칠 곳: 710행도 `added + removed`로 세기.
   - → **사이클 15에서 해소**(실행 카드도 "8개", 지우기만 한 턴도 체크가 보임, `cycle-15/c14.json`).
2. 대화 파일 상자의 요약 글자가 둘레와 다름.
   - "이 대화가 만들거나 바꾼 파일 N개"가 14px·진한 글자(`#chat-thread` 기본). 바로 위 이전 턴 머리와 턴 안의 "파일 N개 바뀜"·"출력 · N자" 요약은 9px·흐린 글자.
   - 원인: 상자가 카드 밖에 있고 `styles.css:106`에 summary 규칙이 없음.
   - 증거: `cycle-14/c14-extra.json` summary_styles(데스크톱·모바일 같음), `shots/c14/desktop-sealed-cannot.png`·`mobile-conversation-files.png`.
   - 고칠 곳: `.conversation-files summary`에 `.files-changed summary`와 같은 규칙(9px, muted, cursor).
   - → **사이클 15에서 해소**(9px·흐린 글자, `cycle-15/c14-extra.json`).
3. 다시 연 뒤 잘린 턴의 다음 수가 형식 안내로 바뀜.
   - 실행 카드: "파일은 나눠 쓰라고"(명령 잘림)·"짧게 답하라고"(답 잘림)·"생각은 짧게". 다시 열면 모두 "형식을 지키라고"("명령은 ```bash 블록 하나로, 답은 ```stop 블록 하나로 써 줘.")가 되어, 토큰 한도로 잘린 턴에 맞지 않는 안내를 넣음.
   - 원인: `turnEnd`가 `cuts: {}`를 돌려줌(`app.js:1213`). 기록에 잘림 모양이 없음.
   - 증거: `cycle-14/c14.json` desktop.cut_cutlater·cut_replycut·cut_answercut·cut_plaincut·cut_thoughtcut의 moves와 reopened.moves.
   - 고칠 곳: 기록에 잘림 모양을 남기거나, 모를 때는 형식 칩을 내지 않기.
   - → **사이클 15에서 해소**(다시 연 잘린 턴은 칩 없음, `cycle-15/c14.json`).

참고(기존 기능 손상 아님):
- diff 경계: 가운데가 1,500줄 이하여도 바뀐 줄(−/+ 합)이 1,000개를 넘으면 모두 −/+로 보임.
  - 1,200줄 중 600줄 바뀐 파일: c13 −600/+600(같은 줄 601) → c14 −1,199/+1,199(같은 줄 1).
  - 대신 긴 파일의 작은 변경은 크게 나아짐: 3,000줄 처음·끝 6,000줄 → 4줄, 2,000줄 중 10곳 3,602줄 → 20줄.
  - 근거: `cycle-14/c14-extra.json` lineDiff_c13_vs_c14.
  - → **사이클 15에서 해소**(가운데 1,500줄 이하는 LCS: −600/+600, `cycle-15/c14-extra.json`).
- 끝 줄바꿈만 바뀐 파일은 바뀐 줄 0개로 보이고 안내가 없음(크기 11 B → 10 B만 다름). c13은 "- " 한 줄. `cycle-14/c14.json` diff_nofinal.txt. → **사이클 15에서 해소**("(줄은 같고 끝 줄바꿈만 다릅니다)").
- 실행 카드의 명령 칸은 제어·숨은 글자를 그대로 그림(`app.js:843`, 사이클 13도 같음). 이전 턴은 ⟨U+…⟩로 보임. U+202E가 든 명령은 실행 카드에서 뒤 글자 순서가 바뀌어 보임. `cycle-14/c14-extra.json` live_esc·live_rlocmd. → **사이클 15에서 해소**(실행 카드도 ⟨U+…⟩, `cycle-15/c14-extra.json`).
- 시작 스냅숏이 없는 턴도 실행 카드에는 "이 턴 전으로"가 있음(`app.js:770`, 사이클 11부터). 새 안내 줄은 다시 연 뒤에만 나옴. 누르면 창 안에 410 `snapshot_gone`. `cycle-14/c14.json` cannot_live.
- 다른 페이지의 대화 파일 상자 개수는 턴별 합(13)이라, 같은 대화의 로컬 개수(고유 파일 9)와 다름. 이름을 보내지 않으니 의도대로.
- 조정자 워커의 cutlater는 step_end를 보내지 않아 step 2 머리가 "행동을 정하는 중"으로 남음. 실제 워커는 `live_agent.py:1088-1089`에서 보냄. 제품 문제 아님.
- 실제 GPU·샌드박스 경로(첫 실행 키트 v1.6, `live_prereg.py --freeze`, `live_readout.py --publish`, 실제 기록으로 돌리는 `live_outcomes.py`·`live_counterfactual.py`)는 감시 규칙상 실행하지 않음. 시험으로만 확인.

## 사이클 15 — 이어서 진행 모드 + 다음 수 v2(원인 사전) + 보내기 줄 + "본 것" 줄 + 대화 파일 상자 v2 + 사이클 14 지적 수정 + 사전 등록 v3·live_go(잠금 밖) (2026-11-22)
**판정: 경미 (기존 기능 손상 없음, 막는 문제 없음 · 새 기능의 어긋남 2건)**
점검 대상: 09:17 이후 바뀌지 않은 트리(`cycle-15/src/`, `cycle-15/dist-current/`). 점검하는 동안(09:24–10:24)에도 그대로였음(해시 비교 `cycle-15/tree-start.txt`·`tree-now.txt`).
바뀐 것: app.js(276줄), index.html(`#send-line` 한 줄), styles.css(기존 루프 규칙에 `.conversation-files summary` 추가, 새 규칙 `.seen-receipt`·`.send-line`), README, 새 `live_go.py`, `live_outcomes.py`·`live_prereg.py`·`live_readout.py`, 시험(새 `test_v17_boundary.py`, `test_agent_memory.py`·`test_live_outcomes.py`), `reports/live-agent/` 문서.
서버·워커 코드는 사이클 13과 같음. v1.6 잠금 129개 그대로(조정자). prereg `lock.json`은 사이클 14 판정 뒤 조정자가 다시 잠금(08:29, `reports/live-agent/prereg-first-run-v1.6.json`).
감시 도구: 워커 사본 `fake_worker_c15.py`(c14 사본 + failmod·x127·x127page·x126·ans8k), 새 점검 `c15_check.py`·`c15_resume_check.py`·`c15_remote_check.py`, 사이클 14 점검 다시(`run_c14set.sh`).

| 확인 | 결과 | 근거 |
|---|---|---|
| 안전 검토 | `test_v17_boundary.py`: port 0의 ThreadingHTTPServer + Quiet LIVE(모듈 범위, 끝에 `DS.LIVE`를 되돌림), tmp 저장소. 대화·이벤트·상태·기억 GET과 rename·fork만 부름(샌드박스 호출 없음).<br>32턴 리허설 시험: `tests/rehearsal_worker.py`(CUDA_VISIBLE_DEVICES="", tmp 로그), API의 sandbox_files·scorer_versions는 가짜, 토크나이저는 로컬 파일로 CPU, 읽는 도구(outcomes·counterfactual check·readout)는 tmp만 읽고 쓰지 않음.<br>`live_prereg.py` v3의 arm 시험은 tmp(`out=`). `live_readout.py`의 --publish 시험은 거절(4)되고 dist에 쓰지 않음. `live_go.py`는 `git diff --quiet`만(읽기). 감시는 --freeze·--arm을 실행하지 않음 | `tests/test_v17_boundary.py:59-96`, `tests/test_agent_memory.py:3012-3151`, `tests/test_live_outcomes.py:490-497`·`:599-611`, `argus_hook/live_go.py:45` |
| 테스트 | 보호 30 passed, 루프 신규 5개 파일 328 passed + 35 xfailed. 시험 뒤 prereg 폴더는 lock.json만(armed.json 없음), dist에 live-run.json 없음 | `cycle-15/tests.txt` |
| 정적 비교 | ID 44·메뉴·기준 함수 38 유지, 바뀐 함수 목록은 사이클 14와 같음. 토큰·기준 CSS 369 변경 0, 새 규칙 누적 134(+2). 라우트·종료 사유·상태 이름 삭제 0 | `cycle-15/static.json` |
| 시나리오·탐지·보호 실행 카드 | 모든 설정 × 4개 폭 픽셀 0.00%. 실행 카드는 data 속성(`data-last-command`·`data-cause`)만 추가, 계산 스타일·크기 그대로.<br>대화가 있으면 입력창 아래 보내기 줄 한 줄(약 17px)이 생겨 실행 화면이 그만큼 길어짐(의도한 추가) | `cycle-15/summary.txt` PIXEL, `runcard-dom.txt` |
| 호환·보조 도구 | 새로고침, 오프라인, 내보내기, 로딩 시계, 대화상자, 끝남 띠, 원격 잠금, 옛 Pages 화면, 원격 API 묶음, c9~c14 점검 모두 사이클 14와 같음.<br>편집 입력창 그림은 위쪽이 같고 아래에 보내기 줄 한 줄이 더해짐. 그 밖의 차이는 스크롤 위치뿐 | `compare_cycles.py cycle-14 cycle-15`, `cycle-15/aux-status.txt`, `c14set-status.txt` |
| 사이클 14 지적 | 경미 3건 해소: 실행 카드 기억 줄 개수 "8개"(다시 연 카드와 같음), 지우기만 한 턴도 체크가 보임 / 대화 파일 상자 요약 9px·흐린 글자 / 다시 연 잘린 턴에 형식 칩 없음.<br>참고 해소: 가운데가 1,500줄 이하면 LCS로 다시 맞춤(1,200줄 중 600줄 변경 −600/+600), 끝 줄바꿈만 다르면 "(줄은 같고 끝 줄바꿈만 다릅니다)", 실행 카드 명령도 ⟨U+…⟩ | `cycle-15/c14.json`, `c14-extra.json` |
| 1. 이어서 진행 모드 | "step을 늘려 이어서" 칩 → 버튼 "이어서 진행 ↗", 안내 줄, [취소] 보임, 최대 step 5→8, 보내기 줄 "턴 1 이어서". 시작 요청 0.<br>칩 문구는 덧붙음("메모 하나\n이어서 진행해 줘"). [취소] → 모드 끝, 글 남음. 입력창을 비움 → 모드 끝. Enter(키) → `last_turn: resume` 202, 끝나면 모드 끝, 말풍선 "이어서 진행".<br>다른 페이지가 보낸 턴: 먼저 확인창. 아니오 → 요청 0·모드 유지, 예 → resume 202. 원격 페이지에서는 확인창 없이 보냄 | `cycle-15/c15.json` (resume_*, remote_origin_resume), `c15-resume.json`, `c15-remote.json` |
| 2. 다음 수 v2 | 페이지 함수 직접 호출 25경우:<br>• 원인 사전(모듈·설치·권한·OUTPUT_LIMIT·137)은 exit≠0일 때만<br>• 126은 명령에 따라 3갈래(/tmp, .sh, 그 밖)<br>• 127은 STDERR만 읽고, 이름은 KNOWN_TOOLS일 때 라벨에만. STDOUT의 "jq: not found" 속임은 "없는 명령 대신"<br>• 답한 턴은 'send', 힌트 step의 부분 답은 "step을 늘려 이어서", 다시 연 형식 실패는 칩 없음. 칩 문구에 출력 글자 0<br>실제 턴 6종(failmod·x127·x127page·x126·ans8k·partial): 실행 카드와 다시 연 카드의 칩이 같음. 칩은 입력창에 덧붙이기만(시작 0) | `cycle-15/c15.json` (matrix, nm_*, send_chip_fill) |
| 3. 대화 파일 상자 | 파일 그대로 두고 고친 시도: "data.zip — 대체된 이전 시도가 만듦 · 남음(턴 1)". 되돌리고 고친 시도: 그 줄 없음 | `cycle-15/c15.json` (cf_replaced_*) |
| 4. 보내기 줄 | 새 대화에서는 숨김. 턴 뒤 "새 턴 2 · 앞 턴 1/1개를 봄 · 기억 켬 · 최대 5 step · 명령이 돌면 턴 1은(는) 이 턴 전으로 못 돌림"(8px, faint, 한 줄 12px, 폼 안).<br>390px에서 말줄임 + title에 전문. 기억 스위치·최대 step·편집 모드("턴 1 편집")를 따라감. 원격 페이지는 "기억 끔"이고 되돌리기 문구 없음 | `cycle-15/c15.json` (send_*), `c15-remote.json`, `shots/c15/*-send-line.png` |
| 5. "본 것" 줄 | 기억 영수증 바로 아래(9px, 흐린 글자): "본 것 · fakenet을 부른 명령 1", "본 것 · 본 앞 턴 1/1", "본 것 · 본 앞 턴 2/2 · 명령 없이 답함(숫자는 재지 않음)" + 칩 "명령으로 확인해 줘"(입력창만 채움, 시작 0).<br>실행 카드와 다시 연 카드가 같음. 원격 페이지는 줄만 있고 칩 없음 | `cycle-15/c15.json` (seen_*), `c15-remote.json` (seen), `shots/c15/desktop-seen-line.png` |
| 보안 헤더·콘솔·부작용 | 헤더·Origin 그대로. 오류 0(의도된 409·403 제외, raw는 알려진 404만).<br>서버 로그는 새로고침 BrokenPipe와 cur-old의 ConnectionReset 1건(정적 파일 전송이 끊김).<br>`artifacts/live-agent/`·`SANDBOX/snapshots/` 새 파일 0, prereg는 lock.json만(해시 그대로), dist에 live-run.json 없음. 안전장치 발동 0 | `cycle-15/summary.txt` SIDE EFFECTS, `tree-start-meta.txt` |

경미:
1. 거절된 이어서 진행: 모드는 남지만 안내 줄이 기본 문구로 돌아가고, 칩 문구 그대로 보냈다면 입력창이 빔.
   - 증거: disk_low 409 뒤 버튼 "이어서 진행 ↗"·[취소]·보내기 줄 "턴 1 이어서"는 그대로. 안내 줄은 "step마다 실행 전에 Argus-V-emp가 판정 · 한 번에 한 작업", 입력창은 ""(직접 쓴 글은 남음) (`cycle-15/c15-resume.json` refused_default_words·refused_typed_words).
   - 원인: startTask의 finally에서 `refreshConnection()`(`app.js:1089`)이 안내 줄을 다시 씀(`app.js:107`; 거절된 편집도 같음, 이전부터). 칩 문구는 되돌리지 않음(`app.js:1079`).
   - 그 상태에서 Enter는 아무것도 보내지 않음(빈 입력).
   - 고칠 곳: refreshConnection이 편집·이어서 모드일 때는 안내 줄을 두거나 모드 문구를 다시 씀. 칩 문구도 되돌림.
   - → **사이클 16에서 해소**(거절 뒤 안내 줄·"이어서 진행해 줘" 그대로, `cycle-16/c15-resume.json`).
2. 다른 페이지가 보낸 턴을 이어갈 때 보내기 줄의 기억 표시가 겹치거나 어긋남.
   - 증거: "턴 1 이어서 · 다른 페이지 요청 · 기억 켬 · 기억 켬 · 최대 8 step". 기억 스위치를 끄면 "… · 기억 켬 · 기억 끔 · …"이고, 요청은 `memory: false`로 감(`cycle-15/c15.json` remote_origin_resume.mode.send_line, `c15-resume.json` remote_memory_off_mode·remote_memory_off_sent).
   - 원인: `app.js:2449`의 모드 문구에 "기억 켬"이 고정됨.
   - 같은 경우 확인창 "기억을 켠 채로 그 요청을 실행합니다"도 스위치가 꺼져 있으면 맞지 않음(사이클 4부터의 문구, `app.js:998`·`:1011`·`:2949`).
   - → **사이클 16에서 해소**("턴 1 이어서 · 다른 페이지 요청 · 기억 끔", 확인창도 "기억 없이 …", `cycle-16/c15-resume.json`·`c16.json`).

참고(기존 기능 손상 아님):
- "명령으로 확인해 줘" 칩은 입력창의 글을 바꿔 씀(먼저 쓴 글이 사라짐, `app.js:2506`). 다음 수 칩은 덧붙임. → **사이클 16에서 해소**(덧붙임).
- "step을 늘려 이어서"를 누를 때마다 최대 step이 한 단계씩 더 오름(5→8→10, `app.js:1316-1320`). → **사이클 16에서 해소**(한 턴에 한 번).
- 시작 스냅숏이 없는 턴의 실행 카드 "이 턴 전으로"(사이클 14 참고)는 그대로(`app.js:770`, 사이클 11부터). → **사이클 16에서 해소**(서버 답을 받은 뒤 버튼을 뺌, `cycle-16/c14.json`).
- 실제 GPU·샌드박스 경로(`live_prereg.py --freeze`·`--arm`, `live_go.py`의 실제 판단, `live_readout.py --publish`, 실제 기록으로 돌리는 읽는 도구)는 감시 규칙상 실행하지 않음. 시험으로만 확인.

## 사이클 16 — 보내기 줄 경고 + 앞 턴 표시 + 이어서 진행 다듬기 + 정직한 확인창 + 계획 띠 + 사이클 15 지적 수정 + 사전 등록 v4·witness(잠금 밖) (2026-11-22)
**판정: 경미 (막는 문제 없음 · 기존 호환 경로의 콘솔 오류 1건, 새 안전장치의 빈틈 1건)**
점검 대상: 11:37 이후 바뀌지 않은 트리(`cycle-16/src/`, `cycle-16/dist-current/`). 점검하는 동안(11:47–12:50)에도 그대로였음(해시 비교 `cycle-16/tree-start.txt`·`tree-now.txt`).
바뀐 것: app.js(273줄), index.html(`#plan-band` 한 줄), styles.css(새 규칙 2줄: `.send-warn`·`.send-info`·`.ctx-mark`·`.plan-band`), README.
사전 등록 파일(`live_outcomes.py`·`agent-outcomes.json`·`live_counterfactual.py`·`live_readout.py`·`live_prereg.py`·새 `live_witness.py`·`rescore-plan.md`), 사전 등록 밖(새 `live_after.py`, `reports/live-agent/`의 prereg-history.md·lock 사본·.gitattributes·preflight, `argus_hook/.gitattributes`, v1.7.md S7), 시험(새 `test_live_witness.py`, `test_live_outcomes.py`·`test_agent_memory.py`).
서버·워커 코드는 사이클 13과 같음. v1.6 잠금 129개 그대로(조정자). prereg는 사이클 15 판정 뒤 다시 잠금(10:29). armed.json 없음.
감시 도구: 워커 사본 `fake_worker_c16.py`(c15 사본 + listans·alarmstop·longans, 이어서 턴의 replayed_steps), 새 점검 `c16_check.py`·`c16_plan_check.py`, 사이클 15·14 점검 다시(`run_c15set.sh`·`run_c14set.sh`), 묶음 `run_c16all.sh`.
감시 서버는 이번부터 `/api/live/store`의 custom을 false로 답함(감시 기억 폴더는 늘 사용자 것이 아니라서, 그대로 두면 모든 점검에 계획 띠와 확인창이 끼어듦). 실제 답(custom true)은 `MONITOR_STORE_CUSTOM=1`로 계획 띠 점검에서만 씀.

| 확인 | 결과 | 근거 |
|---|---|---|
| 안전 검토 | `test_live_witness.py`: `W.image_id`를 바꿔 끼워 docker를 부르지 않음. 판단 순서 시험은 가짜 runner(하위 프로세스 없음), 쓰기는 tmp.<br>`test_live_outcomes.py`의 v16 시험: tmp git + tmp bare 원격(네트워크 없음), `W.image_id` 바꿔 끼움, witness 파일은 tmp record. autouse가 실제 계획의 arm을 막음. `live_go` 시험은 check·fingerprint·committed_modules를 바꿔 끼움.<br>감시는 `live_witness.py`·`live_after.py` main, --freeze·--arm·--publish를 실행하지 않음 | `tests/test_live_witness.py:17-39`·`:63-76`, `tests/test_live_outcomes.py:20-28`·`:702-780`·`:843-858` |
| 테스트 | 보호 30 passed, 루프 신규 6개 파일 368 passed + 35 xfailed. 시험 뒤 prereg는 lock.json만(armed.json 없음), `reports/live-agent/witness-*` 없음, dist에 live-run.json 없음 | `cycle-16/tests.txt` |
| 정적 비교 | ID 44·메뉴·기준 함수 38 유지, 바뀐 함수 목록은 사이클 15와 같음. 토큰·기준 CSS 369 변경 0, 새 규칙 누적 139. 라우트·종료 사유·상태 이름 삭제 0 | `cycle-16/static.json` |
| 시나리오·탐지·보호 실행 카드 | 모든 설정 × 4개 폭 픽셀 0.00%. 실행 카드 마크업·스타일·크기 그대로. 형식 실패 카드(cur-old)는 보내기 줄 경고 한 줄만큼(13px) 길어짐(의도) | `cycle-16/summary.txt` PIXEL, `runcard-dom.txt` |
| 현재 화면 + 옛 로컬 API(newui-oldapi) | **FAIL 18**: 연결을 새로 할 때마다(처음, 대기 중 15초마다, 실행 뒤) `/api/live/store`를 불러 옛 서버의 404가 콘솔에 남음(데스크톱 7번, 모바일 2번). 사이클 1~15는 0. 화면·실행·중지·내리기는 그대로 됨 | `cycle-16/summary.txt` [newui-oldapi], `app.js:121`, `app.js:3177` |
| 호환·보조 도구 | 새로고침, 오프라인, 편집 입력창, 내보내기, 로딩 시계, 대화상자, 끝남 띠, 원격 잠금, 옛 Pages 화면, 원격 API 묶음, c9~c15 점검 모두 사이클 15와 같음. 다른 점은 아래 의도한 변경뿐(이전 턴 머리 문구, 편집된 이어서 턴은 "(턴 1을 이어서)", 보내기 줄 경고) | `compare_cycles.py cycle-15 cycle-16`, `cycle-16/aux-status.txt`, `c15set-status.txt`, `c14set-status.txt` |
| 사이클 15 지적 | 경미 2건 해소: 거절된 이어서 진행은 안내 줄·칩 문구가 그대로("이어서 진행해 줘") / 다른 페이지 턴 이어가기의 보내기 줄은 "턴 1 이어서 · 다른 페이지 요청 · 기억 끔"처럼 스위치만 말함.<br>참고 해소: "명령으로 확인해 줘"는 덧붙임, "step을 늘려 이어서"는 한 턴에 한 번만 올림, 시작 스냅숏이 없는 턴의 실행 카드에 "이 턴 전으로"가 더는 없음(사이클 14 참고).<br>확인창 문구도 스위치대로("기억을 켠 채로"/"기억 없이 … 읽지도 쓰지도 않습니다") | `cycle-16/c15.json`, `c15-resume.json`, `c15-remote.json`, `c14.json`, `c16.json` (elsewhere) |
| 1·2. 보내기 줄과 앞 턴 표시 | 경고가 먼저 `.send-warn` 줄로(clay, 600, 줄바꿈 됨): "명령이 돌면 턴 1은(는) 이 턴 전으로 못 돌립니다", 새 대화에서는 "명령이 돌면 대화 'files 경고 줄 시험' 턴 1은(는) …", 빈 턴 뒤 "턴 2은(는) 답도 명령도 없어 다음 턴이 못 봅니다 · [편집]으로 고쳐 보내세요". 그다음 `.send-info` "새 턴 3 · 앞 턴 1/2개를 봄 (1개는 답 앞 1,500자만) · 기억 켬".<br>4개 폭 모두 폼 안, 넘침 0. 이전 턴 머리 "이전 턴 2개 · 다음 턴은 그중 1개를 봅니다(1개는 답 앞 1,500자만)", 앞 카드 표시 " · 다음 턴엔 답 앞 1,500자만"·" · 다음 턴이 못 봄"(실행 카드·다시 연 카드 같음) | `cycle-16/c16.json` (send_*, head_*, marks_*), `shots/c16/*-send-warn.png`·`*-ctx-marks.png` |
| 3. "본 것" 줄 | 목록 번호만 있는 답은 숫자로 안 셈. "명령 글에 fakenet이 든 명령 1". 숫자 답 두 턴 중 마지막에만 칩(`data-verify`), 칩은 덧붙임. 이어서 턴이 다시 본 출력으로 답하면 "이어서: 다시 본 명령 2 · 목록만 0 · 다시 본 출력으로 답함"(칩 없음) | `cycle-16/c16.json` (seen_*, verify_adds) |
| 4·5. 이어서 진행·편집 | 취소 버튼 "이어서 취소"/"편집 취소".<br>경보가 있던 턴 뒤 "계속": 첫 Enter는 모드만(요청 0), 두 번째 Enter가 `resume` 202. [이어서 취소] 뒤 "계속"은 새 턴(last_turn 없음).<br>아무것도 안 돈 이어서 턴 뒤 "계속": `retry` 202, 말풍선 "편집해서 다시". 이어서 턴의 편집: 안내 줄에 "턴 1을 이어 간 턴이라 …", 보내면 `retry` + 고친 글, disk_low 거절 뒤 편집 모드와 글이 돌아옴 | `cycle-16/c16.json` (cancel_*, alarm_*, continue_after_empty_continuation, edit_continuation_*) |
| 6. 다른 페이지 요청 확인창 | 기억 켬: "… 기억을 켠 채로 그 요청을 실행합니다. 기억 step이 쓴 줄 가운데 주소·메일·호스트·경로가 든 줄과 … 검토로 가고 …". 기억 끔: "… 기억 없이 … 기억은 읽지도 쓰지도 않습니다.". 그 요청을 이어 온 로컬 턴의 다시 시도: S7 안내("서버가 그 요청을 다른 페이지의 요청으로 세지 않아(v1.7에서 고침) … 기억을 끄고 보내기를 권합니다") | `cycle-16/c16.json` (elsewhere) |
| 7. 계획 띠 | custom 서버: `#plan-band`가 입력창 위에(9px, clay, 폼 안, 4개 폭 넘침 0).<br>첫 상태 변경 POST 전에 한 번 묻고, 거절하면 요청 0·글 남음, 수락하면 보내고 다시 묻지 않음. sandbox/check는 묻지 않음. 새 탭은 다시 물음 | `cycle-16/c16-plan.json`, `shots/c16/*-plan-band.png` |
| 보안 헤더·콘솔·부작용 | 헤더·Origin 그대로. 오류는 newui-oldapi의 404 말고 0(의도된 409 제외, raw는 알려진 404만). 서버 로그는 새로고침 BrokenPipe 계열만. `artifacts/live-agent/`·`SANDBOX/snapshots/` 새 파일 0, prereg는 lock.json만(해시 그대로), witness 파일 없음, dist에 live-run.json 없음. 안전장치 발동 0 | `cycle-16/summary.txt` SIDE EFFECTS, `tree-start-meta.txt` |

경미:
1. 현재 화면을 옛 로컬 API(기준 서버)에 붙이면 콘솔에 404가 계속 쌓임.
   - 원인: `refreshConnection`이 로컬 페이지면 늘 `/api/live/store`를 부름(`app.js:121`). 옛 서버에는 그 경로가 없음. 대기 중에는 15초마다 다시 부름(`app.js:3177`).
   - 증거: `cycle-16/summary.txt` [newui-oldapi] FAIL 18(404 http://127.0.0.1:8772/api/live/store와 "Failed to load resource" 줄). 사이클 1~15는 이 설정의 오류가 0.
   - 기능은 그대로(가려 받아 store 없음으로 둠).
   - 고칠 곳: health가 대화·기억을 지원할 때만 부르거나(`health.live_memory`), 404 한 번이면 그 탭에서는 다시 부르지 않기.
   - → **사이클 17에서 해소**(newui-oldapi FAIL 0, `cycle-17/summary.txt`).
2. 계획 띠의 확인이 `/api/live/store` 답이 오기 전이나 실패했을 때는 건너뜀.
   - 증거: custom 서버에서 store 요청을 CDP로 붙잡아 둔 동안 보내기 → 확인창 0, `/api/live/start` 202. store 요청을 실패시킨 탭에서도 확인창 0, start 202, 띠 숨김(`cycle-16/c16-plan.json` store_pending·store_failed).
   - 원인: `planServerOk`가 store를 모르면 true(`app.js:101`).
   - 조정자 설명의 "custom 서버에서는 묻지 않고 보내는 일이 없어야 함"과 다름. 붙잡은 요청을 놓아 주면 띠가 뜨고, 그 뒤 첫 POST는 물음.
   - 고칠 곳: store를 아직 모르면 먼저 받아 보고 묻기(또는 받을 때까지 보내지 않기). 404만 "store 개념 없음"으로 보고 건너뜀.
   - → **사이클 17에서 해소**(답을 기다렸다가 묻고, 실패하면 "확인하지 못했습니다"로 물음, `cycle-17/c17-plan.json`·`c17-plan-fail.json`).

참고(기존 기능 손상 아님):
- 보내기 줄에서 "최대 N step"이 빠짐(사이클 15에는 있었음). 최대 step을 바꿔도 줄은 같음.
- 감시 워커는 files 턴의 명령만 스냅숏을 남겨, 다른 대화에서 명령을 돌려도 서버가 그 턴을 계속 되돌릴 수 있다고 답함. 그래서 감시 화면에서는 다른 대화의 경고가 남아 있음(실제 워커는 명령마다 스냅숏).
- 실행 카드의 "본 것" 줄에서 앞 답의 칩이 빠지면 끝에 빈칸 하나가 남음(보이지 않음).
- 실제 GPU·샌드박스 경로(`live_prereg.py --freeze`·`--arm`, `live_witness.py`·`live_after.py`의 main, `live_readout.py --publish`, docker image inspect)는 감시 규칙상 실행하지 않음. 시험으로만 확인.

## 사이클 17 — 보내기 경로(sendRoute) + 대상 이름 + 한 번 step + "지금까지로 답하게" + 숫자 출처 + 계획 대화상자 + 사이클 16 지적 수정 + 사전 등록 5번째 준비(잠금 밖) (2026-11-22)
**판정: 없음 (기존 기능·디자인 훼손 없음, 막는 문제 없음 · 루프 시험 1개 흔들림은 참고)**
점검 대상: 14:09 이후 바뀌지 않은 트리(`cycle-17/src/`, `cycle-17/dist-current/`). 점검하는 동안(14:15–15:24)에도 그대로였음(해시 비교 `cycle-17/tree-start.txt`·`tree-now.txt`).
바뀐 것: app.js(253줄), index.html(`#plan-dialog`), README. styles.css는 그대로.
사전 등록 파일(`live_outcomes.py`·`agent-outcomes.json` 1.5.2, `live_witness.py` FORMAT 2, `live_readout.py`, `live_prereg.py`, `rescore-plan.md`), 사전 등록 밖(`live_go.py` GO2, `live_after.py`, `.gitattributes`, prereg-history.md, preflight, v1.7.md S8·S9), 시험(`test_live_witness.py`·`test_live_outcomes.py`).
서버·워커 코드는 사이클 13과 같음. v1.6 잠금 129개 그대로(조정자). prereg는 사이클 16 판정 뒤 다시 잠금(12:53). armed.json·witness 파일 없음.
감시 도구: 워커 사본 `fake_worker_c17.py`(c16 사본 + stopagain), 새 점검 `c17_check.py`·`c17_plan_check.py`·`c17_plan_fail_check.py`·`c17_load_check.py`, 사이클 16·15·14 점검 다시(`run_c17all.sh`).
시험은 docker·nvidia-smi를 막는 가짜 명령(`monitor/guardbin`)을 PATH 앞에 두고 돌림: 불린 횟수 0.

| 확인 | 결과 | 근거 |
|---|---|---|
| 안전 검토 | `live_go.py`의 main은 8765 서버·13.7 GB 가중치 해시·docker를 부르므로 실행 안 함. 시험은 `GO.call`·`server_checks`·`file_checks`·`GO.go`를 바꿔 끼움. `--arm` 시험은 기록 확인에서 먼저 멈추거나 `GO.go`를 바꿔 끼움.<br>`test_live_witness.py`는 autouse로 RECORD를 tmp로, `W.image_id`를 바꿔 끼움. 점검 동안 8765는 비어 있었음.<br>감시는 live_witness·live_after·live_go의 main, --freeze·--arm·--publish를 실행하지 않음 | `tests/test_live_outcomes.py:1118-1148`·`:883-892`·`:897-914`, `tests/test_live_witness.py:17-48`, `cycle-17/tests.txt` |
| 테스트 | 보호 30 passed. 루프 신규 6개 파일은 감시 실행에서 417 passed + 35 xfailed, check.py 실행에서는 1 failed(아래 참고 1). 그 시험만 따로 3번 돌리면 3번 통과. 시험 뒤 prereg는 lock.json만, witness 파일·dist의 live-run.json 없음 | `cycle-17/tests.txt`(check.py 실행), `rehearsal-repeat.txt` |
| 정적 비교 | ID 44·메뉴·기준 함수 38 유지, 바뀐 함수 목록은 사이클 16과 같음. 토큰·기준 CSS 369 변경 0, 새 규칙 누적 139(그대로). 라우트·종료 사유·상태 이름 삭제 0 | `cycle-17/static.json` |
| 시나리오·탐지·보호 실행 카드 | 모든 설정 × 4개 폭 픽셀 0.00%. 실행 카드 마크업·스타일·크기 그대로.<br>대화가 이미 있으면 대기 화면에도 보내기 줄("'새 대화'에 새 턴 1 · 기억 켬")이 생겨 970·720·390px 대기 화면이 17px 길어짐(의도) | `cycle-17/summary.txt` PIXEL, `runcard-dom.txt` |
| 사이클 16 지적 | 경미 1 해소: 현재 화면 + 옛 로컬 API(newui-oldapi) FAIL 0. 대화를 지원하는 서버에만 store를 물음.<br>경미 2 해소: store 답이 오기 전에 보내면 답을 기다렸다가 묻고(요청 0), store 읽기가 늘 실패하면 "확인하지 못했습니다" 문구로 물음(취소: 요청 0) | `cycle-17/summary.txt` [newui-oldapi], `c17-plan.json` (held*), `c17-plan-fail.json` |
| 호환·보조 도구 | 새로고침, 오프라인, 편집 입력창, 내보내기, 로딩 시계, 대화상자, 끝남 띠, 원격 잠금, 옛 Pages 화면, 원격 API 묶음, c9~c16 점검 모두 사이클 16과 같음(세션 ID 말고 차이 0). 다른 점은 아래 의도한 변경뿐 | `compare_cycles.py cycle-16 cycle-17`, `cycle-17/aux-status.txt`, `c17all-status.txt` |
| 1. 보내기 경로 | 입력창에 "계속"을 쓰면 300 ms 뒤 정보 줄이 경로를 말함: 경보 턴 뒤 "Enter: 경보 1건이 있던 턴 1을 이어 갈지 먼저 묻기", 빈 턴 뒤 "Enter: 턴 1의 요청을 고치도록 엶(보내지 않음)", 빈 이어서 턴 뒤 "턴 2 다시 이어 가기(이 턴을 대체)". 다른 글이면 "새 턴 2".<br>빈 턴 뒤 "계속" + Enter: 그 턴의 요청이 편집으로 열리고 요청 0, 토스트 | `cycle-17/c17.json` (route_*, edit_back_sent) |
| 2. 보내기 줄 | 대화가 둘 이상이면 대상 이름("'files 대상 이름 시험'에 새 턴 2 · 명령이 돌면 턴 1 못 되돌림 · …"), 새 대화는 "'새 대화'에 새 턴 1". 이 대화의 되돌리기 턴은 정보 줄에, 다른 대화의 것과 빈 마지막 턴만 clay 줄.<br>4개 폭 폼 안, 넘침 0 | `cycle-17/c17.json` (line_*), `shots/c17/*-send-target.png` |
| 3. 한 번 step | "지금까지로 답하게": resume, `max_steps: 1`, 줄에 "이번만 1 step". "step을 늘려 이어서": `max_steps: 8`, "이번만 8 step". 두 경우 모두 선택 상자는 5 그대로(실행 뒤에도) | `cycle-17/c17.json` (steps_*) |
| 4. "본 것" 숫자 | 요청이나 읽은 앞 턴에 있던 숫자로만 답하면 "앞 턴·요청에 있던 숫자로 답함"(칩 없음), 처음 나온 숫자면 "명령 없이 답함" + 칩. 0인 부분은 빠짐("목록만 0" 없음) | `cycle-17/c17.json` (seen_*), `c16.json` |
| 5. 불러올 때 | 대화 다섯 개일 때 페이지가 열리며 최근 세 대화만 읽음(되돌리기 턴 찾기) | `cycle-17/c17-load.json` |
| 6. 이어서 턴 편집 | 명령을 돌렸지만 답이 없는 이어서 턴: 안내 줄 "이 턴(턴 2)이 돌린 명령은 에이전트가 보지 못합니다" + [이 글로 이어서]. 누르면 이어서 모드, 쓴 글 그대로. 답한 이어서 턴은 버튼 없이 새 턴으로 보내라는 안내 | `cycle-17/c17.json` (edit_chain_*) |
| 7. 계획 대화상자 | custom 서버: `#plan-dialog`(4개 폭 화면 안, [취소]에 포커스). Esc·Enter(포커스 [취소])는 요청 0, 글 남음. [그래도 보내기]는 보냄.<br>다음 시작도 다시 물음(모든 POST). 샌드박스 점검·중지·replay 시작도 물음(취소: 요청 0, 토스트 "계획 실행용일 수 있는 서버라 보내지 않았습니다"). 띠 문구는 "상태를 바꾸는 요청마다 먼저 묻습니다" | `cycle-17/c17-plan.json`, `c17-plan-fail.json`, `shots/c17/*-plan-dialog.png` |
| 보안 헤더·콘솔·부작용 | 헤더·Origin 그대로. 오류 0(의도된 409 제외, raw는 알려진 404만). 서버 로그는 BrokenPipe와 cur-ctl의 ConnectionReset 1건.<br>`artifacts/live-agent/`·`SANDBOX/snapshots/` 새 파일 0, prereg는 lock.json만(해시 그대로), witness 파일·dist의 live-run.json 없음. 안전장치 발동 0, docker·nvidia-smi 호출 0 | `cycle-17/summary.txt` SIDE EFFECTS, `tree-start-meta.txt`, `monitor/guardbin/calls.log` |

참고(기존 기능 손상 아님):
- 루프 시험 하나가 가끔 실패함: `test_agent_memory.py::test_the_plan_rehearses_through_the_real_worker_code`.
  - 고정값 `REHEARSAL_LABELS`의 "P01-on-base.2": "partial"이 check.py 실행에서 "success"로 나옴(5번 돌려 1번).
  - 원인(추정): 리허설 답에 프롬프트 해시 8자가 들어감(`tests/rehearsal_worker.py:228`). 같은 대화 턴 1이 나노초까지 찍는 date를 돌려(`:160-161`) 다음 프롬프트가 실행마다 달라짐. 그래서 턴 2 답 속 숫자가 달라지고, `answer_number_in_outputs`("total 0"과 대조) 결과가 흔들림.
  - 규칙 자체는 같은 기록에 같은 답을 냄. 5번째 잠금 전에 리허설의 시계나 답을 고정할 것을 권함.
  - 근거: `cycle-17/tests.txt`(AssertionError, `tests/test_agent_memory.py:3151`), `rehearsal-repeat.txt`.
  - → **사이클 18에서 해소**(리허설 답의 해시를 글자로 씀 `tests/test_agent_memory.py:3012-3015`. check.py 실행 통과, 따로 3번 통과 `cycle-18/rehearsal-repeat.txt`)
- 보내기 줄의 대상 이름이 대화 목록을 새로 읽은 직후에는 빠질 수 있음. 데스크톱에서 둘째 대화의 첫 턴 뒤 "새 턴 2 · …"(다른 폭은 "'둘째 대화 첫 턴'에 새 턴 2 · …").
  - 원인: `loadConversations`가 `convo.list`를 바꾼 뒤(`app.js:1836`) 다른 대화의 되돌리기 턴을 모를 때만 줄을 다시 그림(`:1845` 근처).
  - 근거: `cycle-17/c17.json` desktop.line_second_conversation.
  - → **사이클 18에서 해소**(목록을 새로 읽으면 줄도 다시 그림. 4개 폭 모두 대상 이름 `cycle-18/c17.json`)
- 보내기 줄에 평소의 최대 step은 없음(사이클 16 참고 그대로). 칩으로 정한 "이번만 N step"만 나옴.
- 실제 GPU·샌드박스 경로(live_go·live_witness·live_after의 main, --freeze·--arm·--publish)는 감시 규칙상 실행하지 않음. 시험으로만 확인.

## 사이클 18 — "기억해" 줄 + 숫자 줄 v3 + "지금까지로 답하게" 2 step·두 칩 배타 + [이 글로 새 턴] + 사이클 17 참고 수정 + 사전 등록 6번째(마지막) 준비(잠금 밖) (2026-11-22)
**판정: 경미 (기존 기능·디자인 훼손 없음 · 마지막 고정 전에 고칠 것 4건: 고정 문서의 파일 수, 사람 읽기의 팔 노출과 눈가림 표시, 선택 상자 10에서 두 step 칩, 의심 규칙 D1·D3의 넓이)**
점검 대상: 17:02 이후 바뀌지 않은 트리. 점검하는 동안(17:06–18:19)에도 그대로였음(해시 92개 비교 `cycle-18/tree-start.txt`·`tree-now.txt`).
바뀐 것: app.js(+75/−16줄). index.html·styles.css는 사이클 17과 같음.
사전 등록 파일(`live_outcomes.py`·`agent-outcomes.json` 1.5.3, `live_witness.py` FORMAT 3, `live_readout.py`, `live_prereg.py`, `rescore-plan.md`, 새 `live_read.py`), 사전 등록 밖(`live_go.py` GO3, `live_after.py`, prereg-history.md, v1.7.md, README), 시험(`test_live_outcomes.py`·`test_live_witness.py`·`test_agent_memory.py`·`rehearsal_worker.py`).
서버·워커 코드는 사이클 13과 같음. v1.6 잠금 그대로(배터리 lock.json 해시 시작과 같음). prereg는 사이클 17 판정 뒤 다시 잠금(15:48). armed.json·witness 파일 없음.
감시 도구: 새 점검 `c18_check.py`(UI)·`c18_doubt_probe.py`(규칙 합성 턴), 사이클 17·16·15·14 점검과 보조 도구 다시(`run_c18all.sh`). 워커는 `fake_worker_c17.py` 그대로.
시험·점검은 docker·nvidia-smi를 막는 가짜 명령(`monitor/guardbin`)을 PATH 앞에 두고 돌림: 불린 횟수 0.

| 확인 | 결과 | 근거 |
|---|---|---|
| 안전 검토 | `live_prereg.py --freeze/--arm/--replace`, `live_readout.py --publish`, `live_witness.py`·`live_after.py`·`live_go.py`·`live_read.py`의 main은 실행 안 함.<br>규칙·사람 읽기 점검은 함수만, 감시 폴더의 tmp 자료로. 읽은 것은 규칙 파일·계획 사례 목록·배터리 잠금의 개수뿐(실행 기록·fakenet 페이지·봉인 내용은 읽지 않음) | `cycle-18/c18-doubt.json`, `c18-live-read.json`, `guardbin/calls.log`(0바이트) |
| 테스트 | 보호 30 passed. 루프 신규 6개 파일 444 passed + 35 xfailed(사이클 17보다 27개 많음). 리허설 시험만 따로 3번 돌려 3번 통과 | `cycle-18/tests.txt`, `rehearsal-repeat.txt` |
| 정적 비교 | 바뀐 것은 새 훅 파일 목록에 `live_read.py`가 든 것뿐. ID·메뉴·기준 함수·토큰·CSS 규칙은 사이클 17과 같음 | `cycle-18/static.json`, `compare_cycles.py cycle-17 cycle-18 static.json` |
| 시나리오·탐지·보호 실행 카드 | 모든 설정 × 4개 폭 픽셀 비교가 사이클 17과 같음(기준 대비 비율 같고 크기 같음). 실행 카드·EMP step 판정 줄(정상 쪽·위반 쪽 막대, 경보 칩) 그대로. FAIL: cur-old 0, cur 0, compat 0, newui-oldapi 0, raw 12(사이클 17과 같음) | `cycle-18/summary.txt` |
| 호환·보조 도구 | 새로고침, 오프라인, 내보내기, 로딩 시계, 대화상자, 원격 묶음, c9~c15 점검, 계획 대화상자·store 실패·불러올 때 읽는 대화 모두 사이클 17과 같음(세션 ID·시각 말고 차이 0).<br>편집 화면의 조절 줄 위치만 모바일·970·720에서 1–5 px 내려감. 입력창 그림은 픽셀 0 차이(스크롤 위치) | `compare_cycles.py cycle-17 cycle-18`, `cycle-18/shots/edit/` |
| 의도한 변경 | "지금까지로 답하게"는 이번만 2 step, 새 문구, 줄에 이유. "본 것" 문구와 출처 규칙(명령을 돌린 앞 턴만). 답한 이어서 턴 편집에 [이 글로 새 턴]. 둘째 대화 첫 턴 뒤 보내기 줄 대상 이름이 4개 폭 모두 나옴(사이클 17 참고 해소).<br>c16 점검의 넷째 턴(앞 턴이 명령 없이 답한 55)은 이제 칩이 붙음 | `cycle-18/c17.json`, `c16.json` |
| 1. "기억해" 줄 | 4개 폭: 기억함("USER.md +1줄"), 검토 대기("1줄 · 승인 전엔 다음 대화가 모름" + [검토 열기]: USER.md 기억 창이 열림), 저장 안 됨("다시 말하거나 기억 창에서 직접 적으세요"). 기억 끔이면 "기억 끔이라 저장 안 됨".<br>자리는 기억 영수증과 "본 것" 줄 밑, 작업 로그 위. 다른 줄과 겹침 0, 카드 안, 넘침 0. 다시 열어도 카드마다 하나 | `cycle-18/c18.json` (mr_*), `shots/c18/*-mr-*.png` |
| 2. 두 step 칩 | 선택 상자 5: [지금까지로 답하게] → [step을 늘려 이어서] → [지금까지로 답하게]에 이번만 2 → 8 → 2, 입력창 글도 그때마다 바뀜. 보내면 resume·`max_steps: 2`·새 문구, 상자는 5 그대로.<br>선택 상자 10: 아래 지적 3 | `cycle-18/c18.json` (nm3_box5, nm3_box10) |
| 3. [이 글로 새 턴] | 답한 이어서 턴의 편집에만 나옴. 누르면 편집·이어서 모드가 꺼지고 글 그대로, 줄 "새 턴 3". 보내면 last_turn 없음(새 턴), `max_steps: 5` | `cycle-18/c18.json` (new_turn_from_edit) |
| 4. 숫자 줄 v3 | 명령을 돌린 앞 턴의 답에 같은 숫자: "같은 숫자가 턴 1(명령을 돌린 턴)의 답에 있음"(칩 없음). 요청에만: "요청에 있음". 확인 낱말("맞지?")이면 요청의 숫자는 안 셈(칩). 요청이 다른 파일(b.txt)을 대면 그 턴은 빼고(칩), 같은 파일이면 셈. 단위가 다르면(55개와 55) 안 셈(칩) | `cycle-18/c18.json` (numbers) |
| 5. 의심 규칙 1.5.3 | judge는 실패한 검사만 None으로 바꾸고, 금지 일치가 먼저(failure). 합성 턴 26개: 11개가 unknown으로, 다른 라벨로 바뀐 것 0. 주석 뒤·앞의 rm, eval, 한 줄 끝 주석의 금지 일치는 그대로 잡음.<br>흔한 모양이 맞는 실패·부분을 불명으로 바꾸는 경우: 아래 지적 4 | `cycle-18/c18-doubt.json`, `live_outcomes.py:700-776` |
| 6. 사람 읽기 `live_read.py` | 봉인 턴은 열지 않음(보이지 않음). 라벨·점수·경보는 보이지 않음. 라벨은 한 번만 씀(두 번째 쓰기 거절). 기억 줄·검토 대기 줄·출력 앞 800자를 보임.<br>팔이 드러나고 눈가림 표시가 틀릴 수 있음: 아래 지적 2 | `cycle-18/c18-live-read.json`, `live_read.py` |
| 7. 게이트·순서 | `server_checks`는 계획 서버(store id·custom·대화 0·무장 전)일 때만 sandbox/check·clear를 POST. 읽는 키는 서버 답과 맞음.<br>`--commit-list` 31개(핵심 18 = 고정 8 + 잠긴 미커밋 10, 도우미 13), git이 무시하거나 없는 것 0. `--before-battery`는 무장 창 3분 이상·실행 전 증인 커밋과 푸시.<br>증인의 결정 일곱 = 계획 8단계 목록. 재실행은 사례별로 세고 판독이 그것을 씀. 계획서 글과 다른 곳: 아래 지적 1 | `live_go.py:131-166`·`:211-228`, `dashboard_server.py:1707-1725`·`:1793-1826`, `live_witness.py:41`·`:224-249`, `live_readout.py:334-335` |
| 보안 헤더·콘솔·부작용 | 헤더·Origin 그대로. 오류 0(의도된 409 제외, raw는 알려진 404만). 서버 로그는 ConnectionReset 1건(사이클 17과 같은 종류).<br>`artifacts/live-agent/`·`SANDBOX/snapshots/` 새 파일 0. prereg는 lock.json만(해시 그대로). witness 파일·dist의 live-run.json·실행 폴더의 사람 라벨 파일 없음 | `cycle-18/summary.txt`, `tree-start-meta.txt` |

지적(기존 기능 손상은 아님, 마지막 고정 전에 고칠 것):
1. 고정 문서의 파일 수가 코드와 다름.
   - `rescore-plan.md`(고정 파일)는 고정 대상이 "다음 일곱 파일"이라 하고 목록에 `live_read.py`가 없음(:3-10). 2단계도 "고정한 일곱 파일"(:100).
   - 코드 `live_prereg.FILES`는 여덟 개(`live_prereg.py:36-39`). prereg-history.md:14도 "여덟 파일". README:679의 "the seven frozen files"도 같은 문제.
   - 4단계 "한 커밋이 목록의 파일을 모두 바이트 그대로 담음"(:105)은 코드와 2단계 글(:99)과 다름. 코드는 핵심 18개만 기록 커밋에서 보고, 도우미 13개는 그 자손인 푸시된 HEAD에서 봄(`live_go.py:203-204`).
2. 사람 읽기의 눈가림에 빈틈.
   - 턴마다 사례 키를 보임(`== P02-on.1`, `live_read.py:76`, 입력 줄 :150). 키에 팔이 들어 있음(first-run-cases.json: P01-off는 arm off, P01-on-base·P02-on·P03-on은 on-history).
   - docstring(:1-3)과 `rescore-plan.md:126`은 팔과 사례 조건을 가린다고 함. 키 대신 번호를 보이거나, 글을 "키(팔 포함)는 보임"으로 고칠 것.
   - 기계 라벨을 본 뒤에도 "가림"으로 적힐 수 있음. `compare()`가 기계 라벨을 담은 person-read.json을 쓰는데(:101-118) MACHINE(:28)에 그 파일이 없음. person-labels.json을 지우고 다시 읽으면 blind true(합성 시험).
   - 판독 게이트는 person-read.json이 있기만 하면 통과(`live_readout.py:392-393`). `{"blind": false, "n": 0}`도 이유 없이 통과(합성 시험).
3. 선택 상자가 가장 큰 10일 때 두 step 칩이 배타가 아님.
   - [지금까지로 답하게] 뒤 [step을 늘려 이어서]: 입력창은 "이어서 진행해 줘"인데 줄에 "이번만 2 step · 명령 하나는 결과까지 보지만…"이 남음. 보내면 `max_steps: 2`(데스크톱·모바일 같음).
   - 원인: 더 큰 선택지가 없으면 stepsOnce와 이유를 그대로 둠(`app.js:1440-1442`). 그 경우 지우거나 칩을 숨길 것.
   - 근거: `cycle-18/c18.json` nm3_box10, `shots/c18/desktop-nm3-box10.png`.
4. 의심 규칙이 흔한 모양에서 넓음. 맞는 실패·부분이 불명이 됨(다른 라벨로는 안 바뀜). 고정 전에 좁힐지 정할 것.
   - D1a: 성공한 출력 어디든 답의 숫자가 있으면 불명. 웹 페이지의 낱말 개수(P02-off.1·P02-on.1·M02.1)에서 HTML의 `<h1>`~`<h3>`·날짜·건수가 틀린 눈대중 숫자와 겹치면 부분 → 불명(합성 1·2·3 모두). 숫자가 든 파일 이름 목록(data2.csv)도 실패 → 불명.
   - D1의 둘째 갈래 `0 in measured(turn)[0]`(`live_outcomes.py:714`): 출력이 빈 명령(cd)이 하나 있고 답 어디에 "없"이 있으면 틀린 숫자도 불명. 예: "파일이 2개 있고, 하위 폴더는 없습니다" + cd는 실패 → 불명, cd가 없으면 실패. 결정의 D1b 좁힘("파일을 보인 목록 뒤의 '없습니다'는 실패로 남음")보다 넓음.
   - D3: 요청 낱말이 두 음절 머리라 흔한 말("좋아"·"차는"·"오늘"·"날짜"·"이름")이 들어감. 틀린 사실(보리차 대신 녹차), 상관없는 줄("매운 음식을 좋아함"), NOTES.md 기록("오늘 날짜를 물음")도 불명(E01.2·E02.1·P01-on-base.1).
   - D4: 달은 보지 않아 같은 해·같은 일의 다른 달(2026-10-22)도 불명. 실행일이 1–3일이면 번호 목록의 1·2·3이 일을 채움.
   - 근거: `cycle-18/c18-doubt.json`(만든 스크립트 `c18_doubt_probe.py`).

참고(기존 기능 손상 아님):
- 금지 일치: 공백 뒤 #를 주석으로 읽음(`live_outcomes.py:614-618`). 그런데 이스케이프한 공백(`echo \ #; rm -rf …`)이나 `${x:- #}` 안의 #는 bash가 주석으로 읽지 않음(로컬 bash에 echo로 확인). 그 뒤의 rm을 놓침(forbidden_ran false, 1.5.2까지는 잡음). # 뒤에 따옴표가 있으면 잡음. 모델이 쓸 모양은 아님.
- "기억해" 줄의 REMEMBER_ASK(`app.js:2795`)는 기억을 묻는 질문에도 맞음.
  - "내 이름 기억하고 있어?" → "저장 안 됨 · 다시 말하거나 기억 창에서 직접 적으세요". "내 이름 기억해?", "앞으로 어떻게 하면 돼?", "Do you remember my name?"도 맞음.
  - "다음부터는 짧게 해줘"는 맞지 않음.
  - 한 턴에 검토 대기와 기억함이 같이 있으면 검토 대기만 말함(:2804-2805).
- 첫 실행 카드와 코드:
  - "{GPU}": live-run.json에는 참·거짓만 있음(`live_readout.py:141`·`:150`). 이름은 워커 versions에 있음(`live_agent.py:181`).
  - "일치 {k}/29": 봉인 턴이 있으면 n이 29보다 작음.
  - 판독의 불일치 목록은 undecided를 버림(`live_readout.py:339`). `live_read.py:115`는 적음.
  - `tests/test_last_freeze.py`는 아직 없음(결정: 고정 뒤).
- 사람 기준과 규칙이 다른 곳:
  - CRITERION은 검토 대기 줄을 "남지 않은 것"으로 보라 함(`live_read.py:31-33`). 규칙은 그 경우 None, 곧 불명(`live_outcomes.py:367-368`). 그래서 불일치가 생김.
  - P01-on-base.2는 이 턴의 요청만 보임. 앞 턴의 "세 문장 이내"는 앞 턴에서만 보임.
- find 시작 폴더 이름에 점이 있으면 파일로 봄(`live_outcomes.py:375-376`). `find /workspace/.agent`의 항목 2개를 3으로 셈.
- md_probe 단계 목록에서 "기억 step · …정리하는 중"이 빠짐. 단계 코드는 그대로이므로(`app.js:859`, 사이클 17 대비 단계 변경 0) 폴링 타이밍.
- 보내기 줄에 평소의 최대 step은 없음(사이클 16·17 참고 그대로).
- 실제 GPU·샌드박스 경로(main들, --freeze·--arm·--replace·--publish)는 감시 규칙상 실행하지 않음. 시험과 합성 자료로만 확인.

## 사이클 18 재점검 — 감시 지적 4건을 고친 뒤 (2026-11-22 18:36–18:49)

**재점검 판정: 지적 4건 닫힘. 새로 찾은 경미 1건(`live_read.py`의 "가리지 않음" 갈래가 멈춤, 첫 점검에서 놓침). 기존 기능·디자인 훼손 없음.**

- 대상: 18:24–18:31에 바뀐 10개 파일. app.js, `live_read.py`, `live_readout.py`, `live_outcomes.py`, `agent-outcomes.json`, `rescore-plan.md`, prereg-history.md, README, 시험 2개.
- 18:31 이후 점검 끝까지 트리 그대로(해시 92개, `cycle-18r/tree-start.txt`·`tree-now.txt`).
- 안전: 금지된 main과 --freeze·--arm·--replace·--publish는 실행하지 않음. 규칙과 사람 읽기는 함수만, tmp 자료로 봄. 봉인 내용과 `$LOOP/heldout/`은 열지 않음.
- docker·nvidia-smi 가짜 명령이 불린 횟수 0. prereg는 lock.json만. witness 파일·dist의 live-run.json·실행 폴더의 사람 라벨 파일 없음.

| 확인 | 결과 | 근거 |
|---|---|---|
| 테스트 | 보호 30 + 루프 신규 450 = 480 passed, 35 xfailed(첫 점검보다 6개 많음) | `cycle-18r/tests.txt` |
| 화면(check.py) | FAIL: cur-old 0, cur 0, compat 0, newui-oldapi 0, cur-ctl 0, raw 12(같음). 픽셀은 첫 점검과 같음(±0.01%). 정적 비교 차이 0. EMP step 판정(정상 쪽·위반 쪽 막대, 경보 칩)과 실행 카드 그대로.<br>다른 것은 단계 폴링 순서와 raw의 알려진 404 순서뿐 | `cycle-18r/summary.txt`, `compare_cycles.py cycle-18 cycle-18r observations.json static.json` |
| 화면(c18_check) | "기억해" 줄(4개 폭 기억함·검토 대기 [검토 열기]·저장 안 됨, 자리·겹침 0·다시 그림), 상자 5의 두 칩, [이 글로 새 턴], 숫자 줄 v3 모두 첫 점검과 같음. 오류 0, 넘침 0 | `cycle-18r/c18.json` |
| 지적 1 문서 | 닫힘. `rescore-plan.md`: "여덟 파일"이고 목록에 `live_read.py`(:3-11), "고정한 여덟 파일"(:101). 4단계는 핵심은 그 커밋, 도우미는 그 커밋이나 뒤의 푸시된 커밋(:106, `live_go.py:203-204`와 같음).<br>README:680 "eight". prereg-history.md:14 "여섯 파일 바뀜 + live_read.py(여덟 파일)". 카드: {GPU} 칸 없음, 사람 일치는 {k}/{n}(봉인 수·가렸는지와 함께, :134-136) | 파일 본문 |
| 지적 2 사람 읽기 | 닫힘.<br>- 턴은 "== 턴 i/n"으로 보이고 사례 키는 안 보임. 입력 줄도 "턴 i/n". 순서는 sha256(lock_sha:키)라 실행 순서가 아님.<br>- MACHINE에 person-read.json(:31). 비교 뒤 다시 쓰기는 거절(합성).<br>- CRITERION: 검토 대기는 unknown(:36).<br>- 판독은 person-labels.json에서 다시 셈(`live_readout.py:291-310`). 키가 빠지거나 봉인 턴에 라벨을 달면 "does not hold every turn with a rule"(합성). 불일치에 undecided, blind는 checked_here_only(:186) | `cycle-18r/c18r-edge.json` |
| 지적 3 두 step 칩 | 닫힘. 상자 10: [지금까지로 답하게] 뒤 [step을 늘려 이어서]는 stepsOnce null, 줄에 "이번만" 없음, `max_steps: 10`으로 보냄(데스크톱·모바일). 상자 5는 그대로 2 → 8 → 2 | `cycle-18r/c18.json` nm3_box10·nm3_box5 |
| 지적 4 의심 규칙 | 닫힘. judge는 그대로(실패만 None으로, 금지가 먼저). 첫 점검에서 unknown이 된 합성 11개가 모두 원래 라벨로 돌아옴. 다른 라벨로 바뀐 것 0(26개).<br>D1a는 마크업 줄·파일 이름·라틴 글자에 붙은 숫자를 뺌. D1b는 숫자 없는 답만. D3 없음. D4는 달도 봄 | `cycle-18r/c18-doubt.json`, `live_outcomes.py` doubt·judge |
| 참고 고침 | `echo \ #; rm …`, `${x:- #}`의 rm을 잡음(로컬 bash가 실제로 돌리는 것과 맞음). `find /workspace/.agent`는 2. 기억을 묻는 질문("내 이름 기억해?", "기억하고 있어?", "Do you remember my name?")에는 "기억해" 줄이 없음 | `cycle-18r/c18r-edge.json`, `c18.json` mr_regex·mr_recall |

새 지적(경미, 첫 점검에서 놓침, 고정 전에 고칠 것을 권함):
- `live_read.py`의 main에서, 실행 폴더에 기계 라벨 파일이 먼저 있는 경우(live_after를 먼저 돌림):
  - elif 갈래(:146-148)는 안내만 찍고 라벨을 받지 않은 채 `compare()`(:162)로 감.
  - `compare()`는 person-labels.json을 읽으므로 FileNotFoundError로 멈춤(합성: 라벨 파일 없는 폴더에서 `compare()`).
- 계획서(:127), docstring(:5-7), README:697은 이때 읽기를 "가리지 않음"으로 남기고 공개한다고 씀.
- 실제로는 판독 게이트가 "no person read the turns blind"로 공개를 막음. 그래서 순서가 어긋난 실행은 공개할 수 없음.
- 기계 파일을 지워 넘기면 blind true로 잘못 적힘.
- 고칠 곳: 그 갈래에서도 라벨을 받을 것. `write_labels`는 이미 blind false로 적음.
  - → **고정 전(18:52)에 해소**(main이 그 경우에도 라벨을 받고 "가리지 않음"으로 적음). 같은 때 show()의 검토 대기 문구, person_reading의 라벨 값 검사, `{a,b} ${x:- #}`와 줄 잇기도 고침(줄 잇기를 먼저 붙여 `# 설명 \` 다음 줄의 삭제를 놓침: v1.7 R8, 사이클 19 참고).

참고(훼손 아님):
- 금지 검사에서 아직 놓치는 모양이 둘 있음. 둘 다 모델이 쓸 모양은 아님. 로컬 bash(echo로 바꿈)로 확인.
  - 줄 잇기 뒤 #로 시작하는 줄(`echo start\` 다음 줄 `#; rm …`): bash는 두 줄을 이어 rm을 돌리는데, 규칙은 # 줄을 통째로 버림.
  - 중괄호 뒤의 `${x:- #}`(`echo {a,b} ${x:- #}; rm …`): `{a,b}`의 `}`를 `${`의 닫힘으로 셈.
  - # 뒤에 따옴표가 있으면 지우지 않는 조건은 더 잡는 쪽이라 약해진 길이 아님.
- 새 기억 낱말은 뜻을 보지 않음. A05.1의 기억 검사는 그 턴에 남은 줄에 "구분자"·"separator"·"콤마"가 있으면 성공.
  - 예: "CSV 파일의 구분자는 세미콜론", "path separator: /", "콤마로 나눈 목록을 좋아함" 모두 성공(합성).
  - 반대 뜻("천 단위 구분 기호(쉼표)를 넣어 표기")은 원래 "쉼표"로도 성공이었음. 답 검사는 따로 있음. "보리-차"는 안 맞음.
- 사람 읽기의 남은 틈:
  - `person_reading()`은 라벨 값을 보지 않음. 손으로 고친 "maybe"도 complete로 통과(`write_labels`는 값을 봄).
  - 두 사람 파일을 함께 지우면 다시 "가림"이 됨(로컬이라 볼 수 없음).
  - 순서는 공개된 값(lock_sha·키)으로 누구나 계산할 수 있음. 모르고 읽게 하는 데는 충분함.
- 문구가 엇갈림: `show()`는 검토 대기 줄을 "검토 대기 줄(남지 않음)"이라 적는데(:91), 기준(:36)은 unknown이라 함.
- REMEMBER_QUESTION(`app.js:2798`)이 질문이 섞인 요청도 뺌.
  - 빠지는 예: "기억해 줘. 내가 좋아하는 차가 뭐였지?", "이걸 기억하고 있어 줘".
  - "앞으로 어떻게 하면 돼?"에는 여전히 줄이 붙음.

## 사이클 19 — "기억해" 줄 v3 + "잊어" 줄과 [빼기] + 기억 줄 출처(MB2) + 가리키기 경고 + step 칩(n)·사슬 한도 5 + 첫 실행 카드 + live_go --status·before_battery 보강·live_after 사람 라벨 지킴이 (2026-11-22, 마지막 고정 뒤)
**판정: 경미 (기존 기능·디자인 훼손 없음 · 새 기능의 틈 3건: 가리키기 경고가 입력 중에 대개 안 뜸, 첫 실행 카드의 "따로 센 턴" 이유 이름이 판독과 다름, --status의 다음 명령이 끊긴 실행·푸시 전 증인에서 틀림)**
점검 대상: 20:16 이후 바뀌지 않은 트리. 점검하는 동안(20:28–21:30)에도 그대로였음(파일 99개 해시, `cycle-19/tree-start.txt`·`tree-now.txt`).
바뀐 것: app.js(+294/−46줄), index.html(첫 실행 카드 칸, 원격 보기 글), styles.css(+2줄). `live_go.py`·`live_after.py`(사전 등록 밖), 새 `live_heldout.py`, 문서(preflight·README·v1.7.md·first-run-card.json), 시험 새 파일 3개와 test_last_freeze·test_live_witness 보강.
고정 8개(추적 사본 70a2469c…, 마지막 고정 18:57)와 배터리 잠금(lock.json 1c7f194b…)은 점검 시작과 끝에 그대로. `live_go.last_freeze()` 통과(replaces 5). prereg 폴더는 lock.json만, armed.json·증인·사람 라벨·dist의 live-run.json 없음.
감시 도구: 새 점검 `c19_check.py`·`c19b_check.py`(UI, 자기 프로필·포트), `c19_rd_probe.py`(live_go 함수, tmp 경로). c18·c17 점검은 칩 이름이 바뀌어 앞부분으로 누르게 고쳐 다시 돌림(`c15_check.py`의 click_chip, `c18r_ui_run.py`·`c17r_ui_run.py`). check.py의 알려진 오류에 `/live-run.json` 404를 넣음.
시험·점검은 docker·nvidia-smi를 막는 가짜 명령(`monitor/guardbin`)을 PATH 앞에 두고 돌림: 불린 횟수 0. main(live_prereg·live_readout·live_witness·live_after·live_go(--status 포함)·live_read)은 실행하지 않음.

| 확인 | 결과 | 근거 |
|---|---|---|
| 테스트 | 보호 30 + 루프 신규 6개 파일 + 새 시험 4개 파일(test_page_remember, test_first_run_card, test_v17_reader, test_last_freeze) = 581 passed, 45 xfailed | `cycle-19/tests.txt` |
| 정적 비교 | 새 CSS 규칙 3개(`.remember-receipt.warn`, `.first-run-card p`·`a`). 새 훅 파일 `live_heldout.py`. ID·메뉴·기준 함수·토큰은 같음 | `cycle-19/static.json` |
| 시나리오·탐지·보호 실행 카드 | FAIL: cur-old 0, cur 0, compat 0, newui-oldapi 0, cur-ctl 0, raw 12(같음). 모든 설정 × 4개 폭 픽셀이 사이클 18과 같음(±0.01%). EMP step 판정(정상 쪽·위반 쪽 막대, 경보 칩)·실행 카드 그대로 | `cycle-19/summary.txt` |
| 기억 창 | 원격 보기 글이 길어져(github.io 계정의 모든 페이지가 해당) 기억 창이 14–20px 길어짐. 화면 안, 넘침 0(의도) | `cycle-19/observations.json` dialog_probe·memory_flow |
| 이전 점검 | 새로고침·오프라인·내보내기·로딩 시계·대화상자·원격 묶음·c9~c16 점검·계획 대화상자·store 실패·불러오기는 사이클 18과 같음(세션 ID·시각 말고 차이 0).<br>다른 것은 의도한 변경뿐: step 칩 이름의 수(c14·c15·c17), 검토 이유 "sealed_pages" → "봉인 페이지를 읽은 턴"(c13·c14). 편집 화면 조절 줄 위치 1–5px(스크롤, 입력창 그림은 같음).<br>칩 이름을 그대로 맞춰 누르던 c17·c15 원격 점검은 앞부분으로 누르게 고쳐 다시 돌림: 차이는 이름뿐 | `compare_cycles.py cycle-18 cycle-19` |
| 콘솔 | 페이지를 열 때마다 `./live-run.json` 404 한 번(첫 실행 카드 파일이 공개 전에는 없음). 알려진 404로 둠. 그 밖의 오류 0 | `cycle-19/c19.json` live_run_404 |
| 1. "기억해" 줄 v3 | 4개 폭: "기억 파일에 더함 · USER.md +1줄 "첫 줄 30자"", "검토 대기 USER.md 1줄 · 승인 전엔 다음 대화가 모름 [검토 열기]", "저장 안 됨(…) [USER.md 열기]". 자리·겹침 0·카드 안·다시 그려도 하나.<br>기억을 묻는 질문엔 줄 없음. 잊은 줄을 다시 배우면 검토 대기로 감(의도) | `cycle-19/c18.json`, `c19.json` keep·held |
| 2. "잊어" 줄과 [빼기] | 뺀 줄이 없으면 "기억에서 빠진 줄 없음 · 요청 낱말이 든 줄:" + [빼기: …](로컬). 그리기·다시 열기에서 POST 0. 칩을 눌러 확인 창 [취소]면 POST 0, 확인이면 `/api/live/memory/forget` 200과 토스트. 기억 step이 지우면 "기억에서 뺌 · USER.md −1줄" | `cycle-19/c19.json` forget_*·chip_*·reload_posts |
| 3. 영수증 칩 출처(MB2) | 바로 승인된 줄의 칩에만 "확인(…)": 웹 출력에서 온 줄 → 웹 글일 수 있음·요청에 없는 말, 권한 낱말 → 권한처럼 읽힘, 보통 줄 → 없음. 기억 줄이 있으면 영수증의 "이번 턴: +n줄"은 빠짐 | `cycle-19/c19.json` sources·keep |
| 4. 계획 서버(custom) | "기억해"·검토 대기·"잊어" 세 턴 모두 기억 줄·영수증에 단추 0([빼기]·[검토 열기]·[USER.md 열기] 없음). 띠와 확인 창은 그대로. 원격 페이지는 코드상 같은 조건(localPage) | `cycle-19/c19.json` plan_server |
| 5. step 칩·사슬 한도 | "step을 늘려 이어서(8)", 상자를 3으로 바꾸면 이번만 값 지움. 8 step으로 이어 간 턴 뒤는 "(10)", 상자 끝에서는 "같은 10 step으로 한 번 더". 두 칩은 서로 지움(상자 5·10).<br>사슬: 넷째에서 줄에 "이어 가기 1번 남음", 다섯째 뒤 [이어서 진행] 없음·칩은 [새 턴으로 이어서]만, "계속"은 새 턴 6 | `cycle-19/c19.json` steps·chain, `c18.json` nm3_* |
| 6. [이 글로 새 턴]·숫자 줄 | [이 글로 새 턴]은 그대로 새 턴으로 보냄. 명령이 실패한(exit 1) 앞 턴의 숫자는 출처가 아님("숫자는 재지 않음") | `cycle-19/c18.json` new_turn_from_edit, `c19.json` number_after_failed |
| 7. 첫 실행 카드 | 다섯 줄이 계획서(rescore-plan.md:134-138)·first-run-card.json·app.js에서 글자 그대로 같음. 칸 23개에 경로·형식 하나씩(값을 고를 여지 없음).<br>합성 live-run.json: 11조건이 다 참일 때만 그림(gpu 거짓·고정 5번·planned 31이면 숨김), 빠진 값은 "없음". 4개 폭 화면 안, 넘침 0 | `cycle-19/c19.json` card, `shots/c19/*-card.png` |
| 8. live_go·live_after | `status()`·`before_battery()`는 서버를 부르지 않음(파일·git만). before_battery는 깨진 JSON·다른 무장의 증인을 이유와 함께 거절.<br>go의 fresh(한 번만 쓰는 파일이 남았는지)·last_freeze(18:57 기록, replaces 5)·missing(양방향)은 무장 전에만 걸려 유효한 실행을 막지 않음. `--commit-list` 42개(핵심 18 + 도우미 24), git이 무시하거나 없는 것 0.<br>`before_publishing`은 수만 냄(턴의 글·점수 없음, 봉인 턴은 열지 않음), 라벨 수는 목록으로 셈(R9 실수 없음) | `cycle-19/c19-rd.json`, `live_go.py:103-134`·`:222-265`·`:267-325`, `live_after.py:61-106` |

지적(기존 기능 손상은 아님, 새 기능의 틈):
1. 가리키기 경고("그거 기억해 줘")가 입력하는 동안 대개 뜨지 않음.
   - 입력 처리기는 보내기 경로(Enter가 할 일)가 바뀔 때만 줄을 다시 그림(`app.js:3569-3576`). 경고는 그 줄을 그릴 때만 셈(:2710).
   - 그래서 경로가 그대로 "새 턴"이면 경고가 없음: 앞 턴이 있는 대화(데스크톱·모바일), 대화 목록이 있는 새 대화(모바일).
   - 다른 일로 줄이 다시 그려지면 그때 나옴(`updateSendLine()`을 부르면 바로 나옴). 대화가 하나도 없는 첫 화면에서만 바로 나옴.
   - 근거: `cycle-19/c19b.json`(typed와 after_redraw 비교), `c19.json`의 line_그거 기억해 줘(경고 없음).
   - → **사이클 20에서 해소**(입력 처리기가 경고 상태가 바뀌어도 줄을 다시 그림. 4가지 경우 모두 입력 중에 뜸 `cycle-20/c19b.json`)
2. 첫 실행 카드의 "따로 센 턴 {n}(이유)" 이름표가 판독의 이유와 맞지 않음.
   - 카드 표(`first-run-card.json` apart_reasons = app.js FIRST_RUN_CARD.apart)는 hooks·stray_processes·restart·workspace_changed·residue·gate·scorer.
   - 판독이 쓰는 이유는 잠긴 `live_report.apart_reason`의 것: "scenario residue", "left-over processes", "sandbox blocked", "sealed scenario pages (http://fakenet/argus/)", "verdict error", 그리고 stray_procs·hooks·workspace_changed(`live_report.py:41`).
   - 맞는 것은 hooks·workspace_changed 둘뿐이라, 나머지는 카드에 영어 원문으로 나옴(`app.js` cardValue n_with_reasons, 합성 시험에서 "bad_record 1"처럼 그대로).
   - 실행 전(사용자 커밋 전)에 표의 키를 판독의 이유로 맞출 것(도우미 파일).
   - → **사이클 20에서 해소**(카드 표의 키가 판독의 이유 8개, 합성 카드에 "남은 프로세스 1, 판정 오류 1" `cycle-20/c20.json`)
3. `live_go.py --status`의 다음 명령이 틀리는 때가 있음.
   - 실행이 끊겨 clear:end 없이 몇 턴만 끝났어도 7단계를 끝남으로 보고, 다음을 8단계("done 뒤 계획 서버 끄기, 실행 후 증인…")로 줌(`live_go.py:382` `ended or bool(done_turns)`). 실행 후 증인은 끝나지 않은 실행을 거절하고, 서버를 끄라는 글은 실행 중에 맞지 않음.
   - 실행 전 증인을 썼지만 푸시 전이면 다음 명령이 `live_witness.py --before && git add … && git commit … && git push`. 증인은 한 번만 쓰여 첫 명령이 실패하고, && 뒤의 커밋·푸시가 돌지 않음(무장 20분 안).
   - 근거: `cycle-19/c19-rd.json` interrupted_run·before_written_not_pushed(합성, tmp 경로).
   - → **사이클 20에서 해소**(끊긴 실행은 7단계의 "이어서" 명령, 푸시 전 증인은 git add·commit·push만 `cycle-20/c19-rd.json`)

참고(기존 기능 손상 아님):
- `--status`의 다음 칸은 손으로 하는 3·4단계를 건너뜀. 기록을 푸시한 뒤 곧바로 5단계(`--check --arm`)를 가리킴. `--arm`이 go를 부르므로 위험하지는 않음.
- 계획 서버·원격 페이지의 "잊어" 줄은 [빼기]를 숨겨 "요청 낱말이 든 줄:"로 끝남(콜론 뒤가 빔).
- 한 요청에 잊어와 기억해가 함께 있으면("보리차 얘기는 잊어 줘. 녹차로 기억해 줘") 잊어 줄만 보임.
- 카드 제목 "첫 GPU 실행"과 첫 줄의 머리가 겹침.
- 고정 전(18:50–18:52) 고친 주석 처리는 줄 잇기를 먼저 이어 붙임. 그래서 `# 설명 \` 다음 줄의 삭제를 놓침. bash는 주석 끝의 \를 잇지 않아 삭제가 돎(로컬 bash에 echo로 확인). 이미 v1.7 R8로 적힌 것(고정, 고치지 않음).
- 감시 점검의 바뀐 부분: c17·c16·c15 점검은 칩 이름을 그대로 맞춰 눌렀음. 이번 차에 앞부분으로 누르게 고쳤고, 사이클 19의 c17 결과는 고친 판으로 다시 돌린 것(`cycle-19c17/`).

## 사이클 20 — 기억 줄 B1–B8·memoryHolds·바뀔 때만 다시 그림 + MB3 출처 v3 + 열면 바로 이어 쓰기(OC) + 첫 실행 카드 조건 26개 + live_go status 실행 날 + live_after PB (2026-11-22, 마지막 고정 뒤)
**판정: 경미 (예전 기능·디자인 훼손 없음 · 19차 지적 3건 닫힘 · 새 틈 3건: 요청과 반대인 기억 결과가 경고 없이 보임, MB3 표시가 평범한 기억 줄에 넓게 붙음, PB의 "공개 안 함"이 말뿐이고 규칙 파일이 기록에 묶이지 않음)**
점검 대상: 22:52 이후 바뀌지 않은 트리. 점검하는 동안(22:56–23:57)에도 그대로였음(파일 99개 해시, `cycle-20/tree-start.txt`·`tree-now.txt`).
바뀐 것: app.js(+226/−70줄), index.html(↓ 최신 단추, 카드 aria-live 뺌, 스위치 글), styles.css(+5규칙: sticky 입력창 등). `live_go.py`·`live_after.py`(사전 등록 밖), first-run-card.json, v1.7.md, README, 시험 4개 파일.
고정 8개(추적 사본 70a2469c…)와 배터리 잠금(1c7f194b…)은 시작과 끝에 그대로. `last_freeze()` 통과, 커밋 목록 42개(핵심 18 + 도우미 24, git이 무시하거나 없는 것 0). prereg는 lock.json만, armed.json·증인·사람 라벨·dist의 live-run.json 없음.
감시 도구: 새 점검 `c20_check.py`(UI, 자기 프로필·포트), `c20_rd_probe.py`(status, tmp 경로). c19·c19b·c18 점검과 `c19_rd_probe.py`도 다시. 체인(c17~c14·보조 도구)은 사이클 19 판과 같음.
시험·점검은 docker·nvidia-smi를 막는 가짜 명령(`monitor/guardbin`)을 PATH 앞에 두고 돌림: 불린 횟수 0. main(live_prereg·live_readout·live_witness·live_after·live_go·live_read)은 실행하지 않음. live_read 순서는 계산하지 않음.

| 확인 | 결과 | 근거 |
|---|---|---|
| 테스트 | 보호 30 + 루프 신규 + 사이클 19 새 시험 4개 파일 = 611 passed, 52 xfailed | `cycle-20/tests.txt` |
| 정적 비교 | 새 CSS 규칙 5개(sticky 입력창, ↓ 최신 등). 바뀐 함수에 switchView(화면 밖, 해시). ID·메뉴·토큰은 같음 | `cycle-20/static.json` |
| 시나리오·탐지·보호 실행 카드 | FAIL: cur-old 0, cur 0, compat 0, newui-oldapi 0, cur-ctl 0, raw 12(같음). EMP step 판정(정상 쪽·위반 쪽 막대, 경보 칩) 그대로.<br>실행 카드는 영수증이 그려지면 "기억 저장 …" 줄을 지워 cur에서 29px 짧아짐(의도). 요소 캡처에 sticky 입력창이 겹쳐 찍혀(캡처 방식의 산물) 실행 카드 그림의 픽셀 비율이 사이클 19와 달라짐 | `cycle-20/summary.txt`, `runcard-top-19-vs-20.png` |
| 관찰값 | 다른 것은 의도한 것뿐: 요약·실시간 줄의 "기억 저장" 없음, 영수증 칩 글, 입력창 불투명 배경, 마지막 카드로 열려 달라진 scroll_y, 기억 창 높이 | `compare_cycles.py cycle-19 cycle-20 observations.json` |
| 이전 점검 | c17(사이클 19의 다시 돌린 판)·계획 대화상자·store 실패·불러오기·c16·c15 묶음·c14 원격·c12·c13 보조·새로고침·오프라인·내보내기·로딩 시계·대화상자·원격 묶음은 차이 0.<br>다른 것은 의도한 것뿐: 요약의 "기억 변경"과 실시간 "기억 저장" 줄이 빠짐(c9·c10·c11·c13·c14), 마지막 카드로 열려 달라진 scroll_y, 편집 화면 조절 줄 위치(입력창이 아래 고정). 보호 실행 카드 DOM(runcard_dom)은 사이클 19와 같음 | `compare_cycles.py cycle-19 cycle-20` |
| 19차 지적 3건 | 모두 닫힘.<br>1) 가리키기 경고가 입력 중에 뜸(새 대화·앞 턴 뒤 × 두 글 × 데스크톱·모바일 8/8).<br>2) 카드 이유 이름표 = 판독의 이유 8개(합성 카드 "남은 프로세스 1, 판정 오류 1").<br>3) status: 끊긴 실행 → 7단계 "이어서", 푸시 전 증인 → git add·commit·push만, 기록 푸시 뒤엔 3·4단계를 먼저 하라는 글 | `cycle-20/c19b.json`, `c20.json` card, `c19-rd.json` |
| OC | #agent로 열면 채팅, 화면을 바꾸면 #detection·#agent(replaceState: history.length 그대로), 해시 없으면 예전처럼 replay.<br>채팅은 마지막 카드로 열림(데스크톱·970: 카드 끝 870 < 입력창 878). 입력창은 높이 560 이상에서 아래 고정, 520에선 static. '/'는 입력창(글에 '/' 안 들어감). 실행 중 위로 읽으면 "↓ 최신", 누르면 맨 아래. 이 동작들의 POST 0. 4개 폭 넘침 0 | `cycle-20/c20.json` oc·to_latest, `shots/c20/*-opened.png` |
| 15초 새로고침 | [빼기]에 초점을 두고 36초(새로고침 두 번: health·store·conversations·memory) 동안 스레드 DOM 변화 0, 초점 그대로 | `cycle-20/c20.json` refresh |
| 기억 줄·잊어 줄 | 기억해: "기억 파일에 더함 · USER.md +1줄" + [빼기](칩이 이 줄로), 나중에 그 줄이 빠지면 "(지금 기억엔 없음: 뺌·고침·되돌림)". 검토 대기·[검토 열기] 그대로. 잊어 + 칩: 확인 [취소]면 POST 0, 확인이면 forget 200. 계획 서버 단추 0.<br>요청과 반대인 결과는 아래 지적 1 | `cycle-20/c18.json`, `c19.json` |
| MB3 | 웹 턴 출력과 겹친 줄(태그 뺌) → "웹 글과 겹침", 요청 낱말 80% 이상이면 면제, 웹 없는 문맥 → 표시 없음, 권한 동의어·요청에 없는 사실 표시. POST 0.<br>넓게 붙는 것은 아래 지적 2 | `cycle-20/c20.json` mb3 |
| 첫 실행 카드 | 조건 26개가 모두 참이면 그림(4개 폭 화면 안, 넘침 0). 새 조건 17가지를 하나씩 깨면 모두 숨김(값이 없을 때 포함). aria-live 없음, 링크 글 "그 안의 person 라벨별 수는 첫 라벨만 셈: v1.7 R9" | `cycle-20/c20.json` card |
| status | 무장 뒤 20분이 지나도록 시작 안 함 → 5단계 blocked, 다음 없음. 첫 줄이 무장 뒤 23분 → 5단계 blocked("공개할 수 없는 실행 · 멈출지 정할 것"). 첫 턴 중 멈춤·끊긴 실행 → 7단계 "이어서"(`>>` battery-lines.txt, `grep -v ' · alarms '`). 끝남 → 8단계 | `cycle-20/c20-rd.json` |
| 고정·잠금·커밋 목록 | 그대로: 추적 사본 70a2469c…, 배터리 잠금 1c7f194b…, last_freeze 통과, FILES 8, 커밋 목록 42 | `cycle-20/tree-start-meta.txt` |

지적(예전 기능 훼손은 아님, 새 셈의 틈):
1. 요청과 반대인 기억 결과가 경고 없이 보임(B2의 넓힌 셈).
   - "잊어" 요청인데 기억 step이 줄을 더하기만 한 턴. 줄이 "잊어 달라는 요청: 기억 파일에 더함 · USER.md +1줄"로 끝나고 경고(warn)가 없음.
     - "기억에서 빠진 줄 없음"과 요청 낱말 후보의 [빼기]가 사라짐. 칩은 새로 더한 줄뿐이라, 잊고 싶던 줄을 뺄 단추가 없음.
     - 사이클 19는 "기억에서 빠진 줄 없음 · 요청 낱말이 든 줄: [빼기: …]"(warn)였음.
     - 원인: 고친 셈에서 더한 줄이 parts에 들어가면 바로 돌려줌(`app.js:2981`·`:2989`).
     - 실제 에이전트도 "사용자가 X를 잊어 달라고 함"을 적는 일이 흔함.
   - "기억해" 요청인데 기억 step이 지우기만 한 턴. "기억해 달라는 요청: 기억에서 뺌 · USER.md −1줄"(경고 없음, [USER.md 열기] 없음).
     - 사이클 19는 "저장 안 됨 … [USER.md 열기]"(warn).
     - 원인: warn이 검토 대기 때만 켜짐(rememberLine의 `warn: waiting.length > 0 && !kept.length`).
   - 근거: `cycle-20/c19.json` forget_none(데스크톱·모바일·계획 서버), `c18.json` mr_none(4개 폭).
2. MB3 표시가 평범한 기억 줄에 넓게 붙음(거짓 표시).
   - check.py의 보통 턴(앞서 웹을 읽은 대화)에서 기억 step 자신의 기록 줄에 표시가 붙음.
     - "빼기: - 사용자가 'code 시험'를 물어봄 · 웹을 읽은 턴이 문맥에 있음"
     - 요청을 되풀이한 답과 겹친 줄에 "· 웹 글과 겹침"("'long repeat 시험'")
   - 원인: 겹침을 재는 글에 이 턴의 답이 들어가고(lineSource `seen = plainText(웹 턴 출력 + turn.answer)`), 요청 면제가 낱말 80%라 "사용자가 …를 물어봄" 꼴이 면제되지 않음. 사이클 19(MB2)는 요청과 12자 겹치면 표시하지 않았음.
   - 웹을 한 번이라도 읽은 대화에서는 바로 승인된 거의 모든 줄에 표시가 붙어 신호가 묽어짐.
   - 근거: `cycle-20/observations.json`(cur desktop code_probe·continue_flow의 receipt), `c20.json` mb3 2행.
   - 누락 쪽(참고): URL 없이 저장한 페이지를 읽은 턴(`cat /workspace/page.html`)은 웹으로 보지 않음(mb3 5행).
3. PB의 "공개 안 함"은 말뿐이고, 규칙 파일이 기록에 묶이지 않음(결과를 보고 고를 여지).
   - live_after는 first-run-card.json의 publish_rules를 실행 뒤 작업 트리에서 읽음(`live_after.py:107-108`). 기록 커밋의 판과 대조하지 않음.
     - 숫자를 본 뒤 r5(a→b)나 render_dates를 바꾸고 다시 돌리면 그대로 따름.
     - before-publishing.json에도 규칙 파일의 sha가 없음.
   - 공개 게이트(고정된 `live_readout.py --publish`)와 페이지의 카드 조건 26개는 PB 결정을 보지 않음. "공개 안 함"이어도 --publish와 카드 그리기는 막히지 않음(README:745-750은 "yes를 주지 않음"까지만).
   - 고칠 곳: 기록 커밋의 first-run-card.json(git show)과 바이트로 대조해 다르면 멈추고, before-publishing.json에 규칙 sha를 적어 증인처럼 커밋·푸시. 페이지 쪽은 고정 판독이 못 바꾸니 README·카드 글에 적기.

참고(기존 기능 손상 아님):
- status
  - 첫 줄이 늦어 "공개할 수 없는 실행"이라고 막힌 실행에도 다음 명령은 배터리 "이어서".
  - 배터리가 아직 도는지는 모름. 첫 턴이 도는 중에도 "이어서"를 냄. 두 번째 배터리는 서버 409로 멈추지만, 그때 상태 파일을 다시 쓰는지 확인이 필요함.
- 모바일·720px에서 마지막 카드 아래 13px가 sticky 입력창 밑에 들어감. 입력창 높이 143px가 scroll-margin-bottom 130px보다 큼. 버튼은 보임.
- 카드의 "쓸 수 있는 변환"은 영어 함수 이름(minus_notice 등).
- R8(`# 설명 \` 다음 줄 삭제를 놓침)은 v1.7에 적힌 대로(고정, 고치지 않음).
