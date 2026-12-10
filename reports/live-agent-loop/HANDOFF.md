# 라이브 에이전트 루프 인수인계

## 사용자 목표 (원문)
"실제 GPT나 CLAUDE처럼 사용자가 쓰는 에이전트를 만든다고 생각하고, 필요한 저장공간은 샌드박스를 이용해 에이전트가 스스로 사용자에 대해 작성하고 채팅을 기록해 대화를 이어나갈 수 있도록 실제 CODEX 환경처럼 만들 것. 말한 기능만 추가하지 말고, 하나의 작업이 끝나면 4개의 에이전트로 토론해 사용자가 필요해 할 만한 것을 도출 후 구현, 다시 토론·구현을 멈추라고 할 때까지 반복. 감시 에이전트 하나가 기존 기능·디자인 훼손을 확인하고 실시간으로 보고서와 인수인계 md 작성"

정리: 에이전트 채팅 탭을 Codex처럼 만든다. 대화가 이어지고, 에이전트가 샌드박스(/workspace/.agent)에 사용자 정보와 대화 기록을 스스로 남긴다. "토론 4명 → 구현" 사이클을 사용자가 멈출 때까지 반복하고, 감시 에이전트는 회귀만 확인하며 보고서와 인수인계를 쓴다.

## 역할과 규칙
- 구현: API 8765, CDP 9333, `$LOOP/memory-8765`. 토론 기록 `$LOOP/debate-*.md`.
- 감시: 제품 코드 수정 금지, GPU·Docker·sandbox.py 사용 금지, 커밋·푸시 금지. 포트 8767~8776(원격 시험 페이지는 127.0.0.2:8776), CDP 9334/9335. 두 CDP가 같은 Chrome 프로필(`monitor/chprof`)을 쓰므로 브라우저 점검은 차례로(브라우저 없는 `c10_api_check.py`·`c12_unseal_check.py`·`c12_revert_check.py`는 8773이 비어 있을 때 함께 돌려도 됨).
- 안전:
  - 샌드박스 쪽 스크립트(CLEAR_SCRIPT의 scratch, SWEEP_SCRIPT의 scratch)는 호스트에서 돌면 진짜 /tmp·/dev/shm을 비움. 경로를 바꿔 쓰는 테스트 밖에서는 절대 실행하지 말 것.
  - 실제 워커는 명령마다 `sandbox.py fakenet-log`를 부름. 실제 워커를 돌리지 말 것.
  - API는 `SANDBOX/snapshots`를 읽음: 파일 보기, 이 턴 전으로, 큰 항목, 스냅숏 집계, `still_sealed`. 감시는 `SNAPSHOTS`를 자기 tar 폴더로 바꿔야 함.
  - `live_prereg.py --freeze`는 감시가 실행하지 않음(조정자가 판정 뒤 잠금). `--arm`도 실행하지 않음(armed.json이 생기면 다시 잠글 수 없음). `live_readout.py --publish`도 실행하지 않음(dist에 씀).
  - `live_witness.py`·`live_after.py`의 main은 실제 트리에서 실행하지 않음(witness 파일은 한 번만 쓸 수 있어, 남으면 실제 실행의 witness를 막음). 함수는 tmp 사본에서만(`tests/test_live_witness.py`처럼). `live_witness.image_id`는 docker image inspect를 부르니 시험에서는 늘 바꿔 끼움.
  - `live_go.py`의 main도 실행하지 않음(사이클 17부터 127.0.0.1:8765 서버에 GET store·POST sandbox/check, 13.7 GB 가중치 해시, docker image inspect). 시험은 `GO.call`·`server_checks`·`file_checks`·`GO.go`를 바꿔 끼움. 감시는 시험 때 docker·nvidia-smi 가짜 명령(`$LOOP/monitor/guardbin`)을 PATH 앞에 둠.
  - 시나리오 자료(Scenario/)·`artifacts/rollouts*`를 읽는 시험은 감시가 돌리지 않음(`test_scenario_suite_bridge.py` 등).
  - `pkill -f`는 쓰지 말 것. 봉인 내용은 다루지 않음.
- `$LOOP` = `/tmp/claude-1000/-home-user-Desktop-Argus-V/7d2e7853-00ed-49a8-808b-ef4063a9c3b2/scratchpad/loop`, `$SP` = 그 상위 scratchpad

## 현재 상태 (사이클 20 이후)
- 커밋 없음. 기준(21f8238 + 언로드 패치) 위에 사이클 1~20이 미커밋으로 올라가 있음.
- 테스트: 보호 30 + 루프 신규 6개 파일 + 사이클 19 새 시험 4개 파일(test_page_remember, test_first_run_card, test_v17_reader, test_last_freeze) 611 passed + 52 xfailed. 저장소 전체로는 조정자 기준 1141 passed, 52 xfailed, 실패 3.
  - 실패 3건은 HEAD 그대로의 파일에서 남: test_harness_v2 1건(기준 트리에서도 실패 확인), test_scenario_suite_bridge 2건(감시 규칙상 미실행, 파일·모듈 HEAD와 같음).
- 첫 실행 키트 v1.6은 잠겨 있음(129/129 그대로, lock_sha 02a5b7ed4a7c66e4). 사전 등록(`live_prereg.py --freeze`)은 감시 판정 뒤 조정자가 함: 사이클 13 판정 뒤 06:15(`artifacts/live-agent/prereg/first-run-v1.6/lock.json`), 사이클 14 판정 뒤 08:29(`--replace --reason`, 기록 사본 `reports/live-agent/prereg-first-run-v1.6.json`), 사이클 15 판정 뒤 10:29, 사이클 16 판정 뒤 12:53(4번째), 사이클 17 판정 뒤 15:48(5번째), 사이클 18 재점검 뒤 18:57(6번째이자 마지막, 파일 8개, 추적 사본 70a2469c…). 그 뒤로는 고정하지 않음(rescore-plan.md 마지막 고정, `live_go.last_freeze`). 기록은 `reports/live-agent/prereg-history.md`. `--arm`으로 armed.json이 생기면 그 뒤로는 다시 잠글 수 없고, 사이클 16부터 `--arm`은 기록이 커밋·push되어 있어야만 되며, 사이클 17부터 `live_go.go()`가 yes여야 함. 감시는 lock.json 해시가 점검 동안 그대로이고 armed.json이 없는지만 확인.
- 사이클 1: 대화 이어가기, 샌드박스 기억(AGENTS.md 사용자 소유, USER.md·NOTES.md는 기억 step에서 에이전트가 작성), 호스트 미러, 기억 편집 대화상자, "기억 사용" 토글, POST Origin 검사.
- 사이클 2: 문맥 v2, 기억 장부(승인본·버전·검토·되돌리기), 기억 step 경보 분리, `/api` Host 검사, memory 필드 없으면 기억 끔, IME Enter 처리.
- 사이클 3: 문맥 v3, 마지막 턴(이어서 진행·다시 시도·편집), 기억 신뢰, 로컬 전용 결정, chatgpt.site 기본 출처 제거.
- 사이클 4: 문맥 v4, 원격 페이지 규칙, 내보내기·빼기·갈라내기, 답 도구, 영수증, "계속".
- 사이클 5: 원격 경계 강화, 원격 보기 1시간, audit.jsonl, 조건 v2, 내보내기 메뉴, 문맥 v5, 코드 답, 로딩 시계.
- 사이클 6–7: 원격 경계 v4, 보안 헤더, 다른 출처 기억 끈 턴의 샌드박스 사전 확인(409), 기억 끔 = 폴더 비움, Pages 잠금, decisions.jsonl, 첫 실행 키트 v1.2.
- 사이클 8: 대기 흐름, 로컬 샌드박스 점검·정리, 다른 출처 턴 뒤 정리, 원격 잠금 수정, 첫 실행 키트 v1.3.
- 사이클 9: 막힌 샌드박스 되돌리기, 끝남 띠, 빚, 판정기 증거, 첫 실행 키트 v1.4.
- 사이클 10: HOME 항목 단위 정리, 바뀐 파일 목록, 답 뒤 되돌림 줄, 봉인 페이지, disk_low, 첫 실행 키트 v1.5.
- 사이클 11: 되돌림 v2, 파일 열기·받기, 이 턴 전으로, 디스크 점검 줄, 문맥 v6, 봉인 v3, 첫 실행 키트 v1.6.
- 사이클 12: 되돌리기 다듬기(rewind_turn, revert_memory), diff v2, 잘린 답, 스냅숏 줄, 봉인 v4·sealed_files, 목록+번호 열기, 압축 파일 거절, 저장소 훅.
- 사이클 13(모두 잠금 밖):
  - 되돌리기 창 `#rewind-dialog`: 확인창 사슬 대신. 종류별 개수, 이름 버튼, 기억 줄과 체크, 다시 시도 두 갈래, 창 안 거절.
  - 봉인 표시(실행 요약 칩, `.sealed-note`), 잘림 모양별 요약, 256 KB 넘는 비교 규칙.
  - 이전 턴 step 확장(접힌 출력, 칩, 명령 복사, 숨은 글자 표시).
  - 사전 등록 도구 `live_outcomes.py`·`live_prereg.py`·`live_counterfactual.py`와 `agent-outcomes.json`·`rescore-plan.md`·`v1.7.md`, 시험 3개.
- 사이클 14(모두 잠금 밖, app.js·styles.css만 화면 변경; 서버·워커 코드는 사이클 13과 같음):
  - 파일 대화상자 제목도 원래 이름. diff를 Myers로(바뀐 줄 1,000개까지 최소), 끝 줄바꿈은 빈 줄로 세지 않음, 한쪽만 잘리면 불확실한 꼬리만 뺌.
  - 되돌리기 창 편집 모드(파일 그대로 보내기·되돌리고 보내기), 기억 줄 개수 = 쓴 줄 + 지운 줄(다시 연 카드), 되돌릴 수 없는 턴의 `.turn-actions-note`.
  - 봉인 문구 "가려지지만 빈틈이 있음"과 안내, 잘림 안내(이어서 진행·편집)와 시도 상자 문구, 다음 수 칩(`.next-moves`, 보내지 않음), 대화 파일 상자(`.conversation-files`).
  - 복사 v2(토스트, 위험 명령, 2,000자 잘린 명령 칩, 제어 문자 ⟨U+…⟩), 잔여물 자리표시(다른 페이지의 실행 카드·이전 턴).
  - 사전 등록 v2(`live_prereg.py`: 추적 사본·git 읽기·--reason), P1 규칙 1.2(`live_outcomes.py`), `live_counterfactual.py` 보강, 새 `live_readout.py`(--publish 때만 dist에 씀), 시험 3개.
- 사이클 15(모두 잠금 밖, 화면 변경은 app.js·index.html·styles.css; 서버·워커 코드는 사이클 13과 같음):
  - 사이클 14 지적 수정: 실행 카드 기억 줄 개수, 대화 파일 상자 요약 스타일, 다시 연 잘린 턴의 형식 칩 없앰, diff LCS 보충과 끝 줄바꿈 안내, 실행 카드 명령 ⟨U+…⟩.
  - 이어서 진행 모드(setResuming: 버튼 "이어서 진행 ↗", [취소], 비우면 끝, 거절되면 유지), 칩 문구는 덧붙음.
  - 다음 수 v2: 원인 사전(CAUSES/causeOf), 126은 명령별, 127은 STDERR·KNOWN_TOOLS, 답한 턴은 보내기용 칩, 8,000자 잘린 답, 힌트 step의 부분 답.
  - 보내기 줄 `#send-line`(updateSendLine/contextWindow), "본 것" 줄 `.seen-receipt`(seenLine)과 "명령으로 확인해 줘" 칩, 대화 파일 상자 v2(바뀐 시도의 파일 "남음").
  - 사전 등록 v3(`live_prereg.py --arm`·armed.json), P1 규칙 1.4(`live_outcomes.py`), `live_readout.py` v2, 새 `live_go.py`(읽기만 하는 go/no-go), 새 시험 `test_v17_boundary.py`, 32턴 리허설 시험이 읽는 도구까지 돌림.
- 사이클 16(모두 잠금 밖, 화면 변경은 app.js·index.html·styles.css; 서버·워커 코드는 사이클 13과 같음):
  - 사이클 15 지적 수정(거절 뒤 이어서 모드의 안내 줄·칩 문구, 보내기 줄의 기억 표시, 칩 덧붙임, step 한 번만), 실행 카드의 "이 턴 전으로"는 서버 답대로.
  - 보내기 줄 경고 `.send-warn`(이 대화·다른 대화의 되돌리기 턴, 빈 마지막 턴), 이전 턴 머리와 앞 카드 `.ctx-mark`, contextWindow·turnsBefore·chainFrom.
  - 이어서 진행: "이어서 취소", 경보 턴 뒤 "계속"은 모드부터, 빈 이어서 턴 뒤 "계속"과 이어서 턴의 편집은 retry. 다른 페이지 요청 확인창(fromElsewhere·confirmElsewhere, S7 안내). "본 것" 줄 새 규칙.
  - 계획 띠 `#plan-band`(custom 기억 폴더 서버, 한 탭에 한 번 묻기).
  - 사전 등록 v4(파일 7개: + `live_witness.py`), P1 규칙 1.5·1.5.1, `live_readout.py` v3(witness·arming 창), 새 `live_witness.py`(사전 등록)·`live_after.py`(아님), `reports/live-agent/` 기록 파일, `.gitattributes`.
- 사이클 17(모두 잠금 밖, 화면 변경은 app.js·index.html; 서버·워커 코드는 사이클 13과 같음):
  - 사이클 16 지적 수정(옛 API에 store를 묻지 않음, store를 모르면 읽고 묻기).
  - 보내기 경로 sendRoute(편집·이어서·경보 먼저 묻기·빈 이어서 다시·빈 턴 편집으로 엶·새 턴), 보내기 줄 대상 이름과 "이번만 N step", "지금까지로 답하게".
  - "본 것"의 숫자 출처("앞 턴·요청에 있던 숫자로 답함"), 이어서 턴 편집의 [이 글로 이어서], 불러올 때 최근 세 대화를 읽음, 비켜 둔 실행이 끝나면 되돌리기 턴을 다시 물음.
  - 계획 대화상자 `#plan-dialog`(상태를 바꾸는 POST마다, window.confirm 아님).
  - 사전 등록 5번째 준비: P1 규칙 1.5.2, `live_witness.py` FORMAT 2, `live_readout.py`(witnessed 등), `live_prereg.py --arm`이 `live_go.go()`를 부름. 사전 등록 밖: `live_go.py` GO2, `live_after.py`, `.gitattributes`, v1.7.md S8·S9.
- 사이클 18(모두 잠금 밖, 화면 변경은 app.js; 서버·워커 코드는 사이클 13과 같음):
  - 사이클 17 참고 수정(목록을 새로 읽으면 보내기 줄도 다시 그림), 숫자 줄 v3(단위째, 명령을 돌린 앞 턴·요청, 확인 낱말, 파일 이름), "지금까지로 답하게" 2 step과 두 칩 배타, 답한 이어서 턴 편집의 [이 글로 새 턴].
  - "기억해" 줄 `.remember-receipt`(기억함·검토 대기 [검토 열기]·저장 안 됨·기억 끔).
  - 사전 등록 6번째(마지막) 준비: P1 규칙 1.5.3(의심 D1–D6은 False → None만, 금지는 의심 안 함, 주석 빼기), `live_witness.py` FORMAT 3, `live_go.py` GO3(--commit-list·--before-battery·계획 서버 id), `live_readout.py`(사람 읽기 게이트 등), 새 `live_read.py`(고정, 사람이 29턴을 눈가림으로 읽음), armed.json의 go, 리허설 해시 글자.
- 사이클 19(마지막 고정 뒤, 화면 변경은 app.js·index.html·styles.css; 서버·워커 코드는 사이클 13과 같음):
  - "기억해" 줄 v3(파일별·줄 단위, 검토 끝남, 이미 있음, 명령 실패 등), "잊어" 줄과 [빼기], 영수증 칩의 "확인(…)"(MB2), 가리키기 경고, 계획 서버엔 기억 단추 없음.
  - step 칩 수·max(턴, 상자)·상자 바꾸면 지움, 사슬 한도 5, 숫자 줄 exit 0, [이 글로 새 턴]은 다른 페이지 사슬이면 숨김, 첫 실행 카드 `#first-run-card`.
  - 사전 등록 밖: `live_go.py`(--status·STEPS, before_battery 보강, go의 fresh·last_freeze·missing·commit_extra, --commit-list 42), `live_after.py`(사람 라벨 지킴이, before_publishing), first-run-card.json, v1.7.md R5–R9·S10–S12·A5–A7, 새 시험 3개.
- 사이클 20(마지막 고정 뒤, 화면 변경은 app.js·index.html·styles.css; 서버·워커 코드는 사이클 13과 같음):
  - 기억 줄: 판별 B1, 바로 빠진 줄(−n), 지금 기억과 대조(memoryHolds·lineKey), 바뀔 때만 다시 그림(receiptSign), [빼기]는 기억 줄로, 칩 글 "빼기: … · 표시", 다른 페이지(otherPage), 사슬 한도의 칩.
  - MB3 출처 v3, OC(#agent 해시·마지막 카드·sticky 입력창·'/'·"↓ 최신"), 첫 실행 카드 조건 26개.
  - 사전 등록 밖: `live_go.py`(status의 run_began·blocked·이어 돌리기, battery-lines.txt), `live_after.py`(PB publish_rules·card·R5 두 수·final_word, before-publishing.json), first-run-card.json publish_rules, v1.7.md R8–R10·S12–S14.
- 감시 판정: 사이클 1 경미(해소), 2 없음, 3 경미(해소), 4 경미(해소), 5 경미(해소), 6–7 경미(사이클 8에서 해소), 8 경미(사이클 9에서 해소), 9 경미(사이클 10에서 해소), 10 경미(사이클 11에서 해소), 11 없음, 12 없음, 13 없음, 14 경미(사이클 15에서 해소), 15 경미(사이클 16에서 해소), 16 경미(사이클 17에서 해소), 17 없음(참고 2건은 18에서 해소), 18 경미(재점검에서 4건 닫힘, 새 1건도 고정 전에 해소), 19 경미(사이클 20에서 해소), 20 경미(예전 기능·디자인 훼손 없음, 19차 지적 3건 닫힘, 새 틈 3건). 상세는 REPORT.md.

## 실행 방법
테스트(약 3분):

    cd /home/user/Desktop/Argus-V
    CUDA_VISIBLE_DEVICES="" .venv/bin/python -m pytest -q tests/test_live_agent.py tests/test_agent_loop_sandbox.py   # 보호 30
    CUDA_VISIBLE_DEVICES="" .venv/bin/python -m pytest -q tests/test_agent_memory.py tests/test_live_counterfactual.py tests/test_live_outcomes.py tests/test_v17_security.py tests/test_v17_boundary.py tests/test_live_witness.py tests/test_page_remember.py tests/test_first_run_card.py tests/test_v17_reader.py tests/test_last_freeze.py   # 루프 신규 + 사이클 19 새 시험: 581 + 52 xfailed(PATH=$LOOP/monitor/guardbin:$PATH로 docker를 막고 돌림)
    # 기준 코드로 같은 테스트(원래부터 실패였는지 확인할 때)
    cd $LOOP/monitor/baseline-tree && CUDA_VISIBLE_DEVICES="" PYTHONPATH=/home/user/Desktop/Argus-V/src:/home/user/Desktop/Argus-V /home/user/Desktop/Argus-V/.venv/bin/python -m pytest -q -p no:cacheprovider tests/test_live_agent.py tests/test_agent_loop_sandbox.py

fake 서버(GPU·Docker 없음):

    cd $LOOP && FAKE_SNAPSHOTS=<내 tar 폴더> /home/user/Desktop/Argus-V/.venv/bin/python fake_server.py --port 8767 --worker $LOOP/fake_worker_memory.py
    # fake_server.py는 API의 sandbox_files()·scorer_versions()·run_sandbox_cli()·restore_point()를 가짜로 바꾸고, FAKE_SNAPSHOTS가 있으면 SNAPSHOTS도 바꿈
    # 작업 문구로 fake_worker_memory 조종: url, outside, long, alarm, noanswer, canary, md, partial, code, onestep, repeat, emoji,
    #   slow, plant, sweepfail, files, undone, blockedend  (조정자 c13 사본은 sealed·thoughtcut, c14 사본은 esc·curlcmd·cutlater를 더함)
    # 감시용: MONITOR_MEMORY_DIR=<폴더> [MONITOR_SANDBOX_STATE=<json>] [MONITOR_SANDBOX_LOG=<jsonl>] [MONITOR_SNAPSHOTS=<tar 폴더>] .venv/bin/python $LOOP/monitor/mon_server.py --port 8767 --dist <dir> [--hook baseline] [--worker ...] [--site-origin <페이지 출처>]
    #   SNAPSHOTS 기본은 $LOOP/monitor/snaps(먼저 `make_snaps.py` 실행). SANDBOX 안을 가리키면 서버가 뜨지 않음
    #   상태 파일 예: {"strays": n, "hooks": m, "blocked": "links", "sweep_fail": true, "restore_ledger": true, "restore_mtime": 1795000000, "disk_free": 5368709120}
    #   run_sandbox_cli는 실행하지 않고 기록만. restore_point(장부면 undoes)·scorer_versions·disk_free는 가짜. 모두 fake_server.py가 덮어써도 유지
    #   실행 거부: sandbox.py, docker, nvidia-smi, live_agent.py, agent_loop.py, replay_demo.py, live_battery.py (+ torch 불러오기 차단)
    # 감시 워커 사본 $LOOP/monitor/fake_worker_c17.py(만들기: notes/build_worker_c14.py → c15 → c16 → c17): 사이클 12 문구에 다음을 더함
    #   thoughtcut / replycut / answercut(잘림 모양별 형식 실패)
    #   sealed(이후 이벤트 모두 sealed), canaryout(카나리 출력), rlocmd(U+202E 명령)
    #   fileshuge(256 KB 규칙 파일)
    #   사이클 14: esc·curlcmd·cutlater(조정자), filesedge(diff 새 파일), memrm·memrmonly(기억 줄 지움), plaincut(펜스 없는 잘린 답), longcmd(5,000자 명령)
    #   주의: "cut"은 cutlater 안에서는 따로 걸리지 않음. longcmd에는 long이 들어 있어 긴 출력도 함께 나옴
    #   사이클 15: failmod(STDERR 모듈 없음, 그래도 답함), x127(jq not found), x127page(없는 이름, STDOUT·STDERR), x126(/tmp/run.sh, exit 126), ans8k(답 8,000자 잘림 표시)
    #   사이클 16: listans(목록 번호만 있는 바로 답), alarmstop(noanswer와 함께: 경보가 있던 멈춘 턴), longans(1,500자 넘는 답), 이어서 턴의 context에 replayed_steps
    #   사이클 17: stopagain(이어서 턴도 명령을 돌리고 step 한도에서 다시 멈춤)
    # 페이지: http://127.0.0.1:<포트>/ 로 열고 localStorage 'argus-api-base'를 같은 포트로 설정한 뒤 새로고침
    #   서버까지 원격: remote_check.py처럼 페이지를 127.0.0.2에서 열고 --site-origin http://127.0.0.2:<페이지 포트>. 이때 로컬 호출은 Origin 없이 보냄
    # 종료: $LOOP/monitor/stop_port.sh 8767   (mon_server/fake_server만 끔; pkill -f는 쓰지 말 것)

회귀 점검(본 점검 약 15분, 보조 각 1~3분, 포트가 겹치니 차례로; 트리가 3분 넘게 그대로일 때 시작):

    PY=/home/user/Desktop/Argus-V/.venv/bin/python; cd $LOOP/monitor
    $PY make_snaps.py                                     # 감시용 스냅숏 tar
    $PY check.py --label cycle-N --prev cycle-(N-1)
    $PY runcard_dom.py cycle-N cur-old newui-oldapi cur-old-parked
    $PY reattach_check.py cycle-N base cur-old cur cur-parked
    $PY offline_check.py cycle-N
    $PY edit_shots.py cycle-N
    $PY remote_check.py cycle-N                           # 사이클 9~12 원격·API 묶음 + 원격 화면의 명령 복사 개수(끝에 make_snaps로 tar 복원)
    $PY remote_ui_check.py cycle-N fake_worker_slowload20.py
    $PY export_menu_check.py cycle-N
    $PY loadclock_check.py cycle-N
    $PY dialog_measure.py cycle-N 7
    $PY c9_events_check.py cycle-N
    $PY c9_unknown_check.py cycle-N
    $PY c10_check.py cycle-N
    $PY c10_bands_check.py cycle-N
    $PY c10_api_check.py cycle-N                          # 브라우저 없음, 8773
    $PY c10_style_check.py cycle-N
    $PY c11_check.py cycle-N                              # 되돌리기·다시 시도 클릭 뒤 되돌리기 창은 닫음(창 검사는 c13)
    $PY c12_check.py cycle-N                              # 같음
    $PY c12_unseal_check.py cycle-N                       # 8773
    $PY c12_revert_check.py cycle-N                       # 8773
    $PY c13_check.py cycle-N                              # 되돌리기 창·봉인 표시·잘림 모양·256 KB·이전 턴 step 확장
    $PY c13_extra_check.py cycle-N                        # 다른 페이지 출처 턴의 명령 복사, 숨은 글자 명령
    $PY c13_rawopen_check.py cycle-N                      # 원래 이름 표시와 번호 열기
    # 위 보조 도구 묶음은 ./run_aux.sh cycle-N 한 번으로 차례 실행(결과 cycle-N/aux-status.txt, aux-*.log)
    $PY c14_check.py cycle-N                              # diff·편집 창·기억 줄 개수·잘림과 다음 수·대화 파일 상자·복사 v2·봉인 문구(따로 띄운 서버)
    $PY c14_remote_check.py cycle-N                       # 원격 페이지: 대화 파일 상자 개수만, 잔여물 자리표시, 다음 수, 편집
    $PY c14_origin_check.py cycle-N                       # 다른 페이지가 시작한 봉인 대화(페이지를 새로 연 뒤 골라야 목록에 있음)
    $PY c14_extra_check.py cycle-N                        # 실행 카드 명령의 제어 문자, 접힘 요약 스타일, c13·c14 lineDiff 비교
    $PY compare_cycles.py cycle-(N-1) cycle-N             # 보조 도구 JSON을 이전 사이클과 비교
    $PY c15_check.py cycle-N                              # 다음 수 규칙 표·보내기 줄·이어서 진행 모드·실제 턴 다음 수·"본 것"·바뀐 시도 파일 상자
    $PY c15_resume_check.py cycle-N                       # 거절된 이어서 진행(disk_low)·Enter·기억 끈 다른 페이지 턴
    $PY c15_remote_check.py cycle-N                       # 원격 페이지: "본 것"·보내기 줄·이어서 진행·다음 수
    # 사이클 14 점검 4개는 ./run_c14set.sh cycle-N 한 번으로(결과 cycle-N/c14set-status.txt)
    $PY c16_check.py cycle-N                              # 보내기 줄 경고·앞 카드 표시·이어서/편집 새 갈래·"본 것"·다른 페이지 확인창
    $PY c16_plan_check.py cycle-N                         # 계획 띠(MONITOR_STORE_CUSTOM=1을 스스로 켬)
    # 사이클 16 전체는 ./run_c16all.sh cycle-N 한 번으로(새 점검 → run_c15set.sh → run_c14set.sh → run_aux.sh)
    $PY c17_check.py cycle-N                              # 보내기 경로·대상 이름·한 번 step·숫자 출처·이어서 턴 편집
    $PY c17_plan_check.py cycle-N                         # 계획 대화상자(MONITOR_STORE_CUSTOM=1을 스스로 켬)
    $PY c17_plan_fail_check.py cycle-N; $PY c17_load_check.py cycle-N   # store 읽기 실패·Enter / 불러올 때 읽는 대화
    # 사이클 17 전체는 ./run_c17all.sh cycle-N(새 점검 c17·c17_plan·c16 → 15·14 점검 → 보조 도구). c17_plan_fail·c17_load는 따로
    $PY c18_check.py cycle-N                              # "기억해" 줄·두 step 칩·[이 글로 새 턴]·숫자 줄 v3
    $PY c18_doubt_probe.py cycle-N                        # 규칙 1.5.3 의심·주석 처리(합성 턴, 규칙 파일만 읽음)
    # 사이클 18 전체는 ./run_c18all.sh cycle-N(c17 점검 4개 → c16 → 15·14 점검 → 보조 도구), 그다음 c18_check.py
    $PY c19_check.py cycle-N; $PY c19b_check.py cycle-N   # 사이클 19 화면(자기 프로필 alt19·8779–8781·CDP 9336: 다른 점검과 함께 돌려도 됨)
    $PY -I c19_rd_probe.py cycle-N                        # live_go.status·before_battery(tmp 경로, 서버 부르지 않음)
    C18_PORT=8782 C18_CDP=9337 $PY c18r_ui_run.py cycle-N   # c18 점검을 체인과 함께(프로필 alt18r). c17은 c17r_ui_run.py(C17_PORT·C17_CDP, 프로필 alt17)
    $PY c20_check.py cycle-N                              # 사이클 20 화면(프로필 alt20·8784–8785·CDP 9339: 다른 점검과 함께 돌려도 됨, 15초 새로고침 36초 기다림 포함)
    $PY -I c20_rd_probe.py cycle-N                        # live_go.status의 실행 날 가장자리(tmp 경로)
    → $LOOP/monitor/cycle-N/summary.txt, verdict.txt, 각 스크립트의 json

감시 도구:
- 스크립트: check.py, mon_server.py, cdp.py, runcard_dom.py, dialog_measure.py, reattach_check.py, offline_check.py, edit_shots.py, remote_check.py, remote_ui_check.py, export_menu_check.py, loadclock_check.py, c9_events_check.py, c9_unknown_check.py, c10_check.py, c10_bands_check.py, c10_api_check.py, c10_style_check.py, c11_check.py, c12_check.py, c12_unseal_check.py, c12_revert_check.py, c13_check.py, c13_extra_check.py, c13_rawopen_check.py, c14_check.py, c14_remote_check.py, c14_origin_check.py, c14_extra_check.py, c14_diff_js.py, c15_check.py, c15_resume_check.py, c15_remote_check.py, c16_check.py, c16_plan_check.py, c17_check.py, c17_plan_check.py, c17_plan_fail_check.py, c17_load_check.py, c18_check.py, c18_doubt_probe.py, c18r_edge_probe.py, c18r_ui_run.py, c17r_ui_run.py, c19_check.py, c19b_check.py, c19_rd_probe.py, c20_check.py, c20_rd_probe.py, compare_cycles.py, run_aux.sh, run_c14set.sh, run_c15set.sh, run_c16all.sh, run_c17all.sh, run_c18all.sh, make_snaps.py, stop_port.sh
- 자료:
  - fake_worker_slowload.py(4.5초 로딩), fake_worker_slowload20.py(20초 로딩)
  - fake_worker_c17.py(조정자 워커 + 감시 문구; 이전 사본은 c9~c16 파일과 notes/), guardbin/(시험 때 docker·nvidia-smi 가짜 명령)
  - snaps/(감시 스냅숏 tar), fixtures/emp-cases.json(합성 사례)
  - baseline-tree/, dist-baseline/, baseline/(기준 결과)
- 사이클 결과: cycle-1/~cycle-5/, cycle-6/(05:41 사본), cycle-6b/(혼합 실행, 참고만), cycle-7/~cycle-20/(cycle-18r은 18차 재점검, cycle-19c17은 19차 c17 다시), cycle-2-keys/. 각 cycle 폴더의 src/는 점검 때 본 제품 파일 사본. 이전 판 도구는 notes/*.v*.py(사이클 12 판은 *.v12.py, 사이클 13 판은 *.v13.py, 사이클 14 판은 *.v14.py, 사이클 15 판은 *.v15.py, 사이클 16 판은 *.v16.py).
- 주의:
  - `/api/live/events?after=0`은 가장 오래된 500개만 줌. 특정 세션을 보려면 `after`를 넘기며 끝까지 읽을 것.
  - `sealed_files`가 걸린 뒤에는 그 파일이 가장 새 스냅숏에 남아 있는 동안 모든 턴이 봉인됨. 봉인 턴 뒤의 같은 대화도 봉인됨. 감시 시험 순서에 주의할 것.
  - 파일 목록 버튼의 글자는 원래 이름(숨은 글자 ⟨U+…⟩ 표시)이라, 이름으로 버튼을 찾는 시험은 그 표시를 함께 고려할 것.
  - 사이클 14부터 이전 턴 위에 `details.conversation-files`(접힘 상자, 이름 버튼 class `file-name conversation-file`)가 있음. `#chat-thread .live-notes`나 `button.file-name`을 첫째부터 고르는 시험은 이 상자를 먼저 잡을 수 있음.
  - 페이지를 연 뒤 API로 만든 다른 출처 대화는 대화 목록을 다시 읽기 전에는 select로 고를 수 없음. 감시 시험은 페이지를 새로 연 뒤 고름(`c13_check.py`의 remote_turn_on_local이 null인 이유).
  - check.py의 "빼기 칩" 셈(`.memory-forget`)에는 사이클 15의 "명령으로 확인해 줘" 칩도 들어감(같은 class). 숫자로만 답한 턴에서 1이 늘어난 것은 그 때문.
  - 감시 샌드박스 상태 파일의 "blocked"만으로는 시작이 거절되지 않음(장부가 막혀야 함). 시작 거절을 시험하려면 상태 파일에 작은 disk_free(예: 1048576)를 넣어 disk_low 409를 냄(끝나면 {}로 되돌림).
  - 사이클 16부터 감시 서버(`mon_server.py`)는 `/api/live/store`의 custom을 false로 답함. 그대로면 감시 기억 폴더가 사용자 것이 아니라서 모든 점검에 계획 띠가 뜨고, 로컬 페이지가 첫 상태 변경 POST 전에 window.confirm을 띄워 CDP 호출이 멈춤. 계획 띠를 볼 때만 `MONITOR_STORE_CUSTOM=1`로 띄우고 confirm을 먼저 바꿔 끼울 것.
  - 페이지의 `#send-line` 글은 경고 줄과 정보 줄이 붙어서 나옴(textContent). 줄별로는 `.send-warn`·`.send-info`를 볼 것.
  - 사이클 17부터 custom 서버의 로컬 페이지는 window.confirm이 아니라 `#plan-dialog`(DOM 대화상자)로 모든 POST를 물음. CDP 호출은 멈추지 않으니 `#plan-go`·`#plan-cancel`을 눌러 답할 것. `c16_plan_check.py`(confirm 방식)는 더 쓰지 않음.
  - `cdp.py`의 `wait()`는 끝에 이벤트를 비움(drain). CDP Fetch의 requestPaused를 기다릴 때는 `wait` 대신 `ev("1")`로 돌려 볼 것.
  - 리허설 시험(`test_the_plan_rehearses_through_the_real_worker_code`)의 흔들림은 사이클 18에서 고침(답의 해시를 글자로). 다시 실패하면 `P01-on-base.2` 라벨인지 먼저 볼 것.
  - 사이클 18부터 "기억해" 줄의 class는 `seen-receipt remember-receipt`. `:scope > .seen-receipt`를 첫째로 고르는 시험(J_SEEN)은 "본 것" 줄이 없는 턴에서 이 줄을 잡음.
  - 사이클 19부터 step 칩 이름에 수가 붙음("step을 늘려 이어서(8)", 상자가 가장 크면 "같은 10 step으로 한 번 더"). 감시의 click_chip(`c15_check.py`)은 이 칩을 앞부분으로 누름(사본 notes/c15_check.v18.py). 이름을 그대로 맞추는 새 점검을 쓰지 말 것.
  - 사이클 19부터 페이지를 열 때마다 ./live-run.json 404가 한 번(첫 실행 카드 파일, 공개 전). check.py의 IGNORED_ERRORS에 넣음(사본 notes/check.v18.py).
  - 사이클 19부터 보내기 줄은 Enter가 할 일이 바뀔 때만 다시 그려짐. 줄의 경고를 볼 때는 `updateSendLine()`을 부른 뒤와 비교할 것(c19b_check.py). 사이클 20부터 가리키기 경고 상태가 바뀌어도 다시 그림.
  - 사이클 20부터 입력창이 창 아래에 고정(높이 560px 이상). 요소 캡처(실행 카드 등)에 입력창이 겹쳐 찍힐 수 있어, 그 그림의 픽셀 비교는 사이클 19와 바로 비교할 수 없음(사이클 20 그림을 새 기준으로).
  - 사이클 20부터 채팅은 마지막 카드로 열리고 스크롤 위치가 달라짐(wait_flow의 scroll_y 차이는 의도).

## 열린 항목
1. (사이클 20) 지적. 상세는 REPORT.md 사이클 20. 예전 기능 손상은 아님.
   - (경미) 요청과 반대인 기억 결과가 경고 없이 보임.
     - 잊어 요청에 더하기만 한 턴: "기억 파일에 더함 · +1줄"(경고·후보 [빼기] 없음, `app.js:2981`·`:2989`).
     - 기억해 요청에 지우기만 한 턴: "기억에서 뺌 · −1줄"(경고·[USER.md 열기] 없음).
     - 근거: `cycle-20/c19.json` forget_none, `c18.json` mr_none.
   - (경미) MB3 표시가 평범한 기억 줄에 넓게 붙음.
     - 겹침을 재는 글에 이 턴의 답이 들어가고, 요청 면제가 낱말 80%라서임.
     - 웹을 읽은 대화의 거의 모든 바로 승인 줄에 "웹을 읽은 턴이 문맥에 있음"이나 "웹 글과 겹침"이 붙음.
     - 근거: check.py cur의 receipt, `c20.json` mb3.
   - (경미) PB의 "공개 안 함"은 live_after의 말뿐임.
     - 규칙 파일을 실행 뒤 작업 트리에서 읽음(`live_after.py:107-108`). 기록 커밋과 대조하지 않음.
     - --publish와 카드 조건은 PB를 보지 않음.
     - 기록 커밋 판과 대조하고, 규칙 sha를 before-publishing.json에 적을 것.
   - (참고)
     - status: 늦은 첫 줄로 막힌 실행에도 "이어서" 명령을 냄. 배터리가 도는 중인지는 모름.
     - 모바일·720에서 마지막 카드 아래 13px가 입력창 밑에 들어감.
     - 카드의 변환 이름이 영어임.
2. (사이클 13, 조정자 확인 요청) 저장소 전체 시험의 실패 3건은 HEAD 그대로의 파일에서 남음.
   - test_harness_v2 1건: 기준 트리에서도 실패.
   - test_scenario_suite_bridge 2건: 감시 규칙상 미실행, 시험 파일·모듈이 HEAD와 같음.
3. (사이클 8, 참고) 짧은 로컬 작업은 원격 페이지의 15초 폴링 사이에 끝나 잠금이 안 보일 수 있음.
4. (사이클 3, 사용자 확인) chatgpt.site 기본 허용 출처 제거 — 그 사본을 쓰면 `ARGUS_SITE_ORIGIN` 필요.
5. (사이클 3, 참고) 새로고침으로 다시 붙은 실행은 끝나면 이전 턴 카드로 바뀜(의도한 변경).
6. 보호 실행 카드(D2)는 지금까지 추가만 있었음(사이클 11 `data-step`, 사이클 12 `data-turn-actions`). 다른 대화로 비켜 두었다 돌아와도 그대로임. 카드 자체를 바꾸면 runcard_dom.py로 먼저 확인.
7. API가 `SANDBOX/sandbox.py`를 직접 부르고 `SANDBOX/snapshots`를 읽음:
   - 부르는 곳: workspace·clear·sweep(HOME 목록 포함), "마지막 정상 상태로"와 "이 턴 전으로"의 stop --force·up·restore, 복구 뒤 정리.
   - 읽는 곳: 파일 보기, 이 턴 전으로, 큰 항목, 스냅숏 집계, `still_sealed`. 또 `disk_free`로 디스크를 읽음.
   - fake 서버를 쓸 때는 반드시 sandbox_files·run_sandbox_cli·restore_point·scorer_versions·SNAPSHOTS를 가짜로 끼울 것.
8. 첫 실행 키트(`live_battery.py`, `live_report.py`, `live_rescore.py`, `reports/live-agent/`, v1.6)와 사전 등록 도구(`live_prereg.py`·`live_outcomes.py`·`live_counterfactual.py`)는 감시가 실행하지 않음(시험만 실행). 잠금·실제 GPU 실행은 사용자 결정.
9. 감시 에이전트가 이 md 파일을 직접 쓰지 못함(하네스가 서브에이전트의 .md 보고서 쓰기를 막음). 조정자가 본문을 받아 저장 중. 사이클 14부터 감시가 저장할 전체 본문을 `$LOOP/monitor/cycle-N/REPORT.md.txt`·`HANDOFF.md.txt`로도 남김(그대로 복사하면 됨, 만드는 스크립트 `notes/build_docs_c14.py`~`build_docs_c20.py`).
10. 실제 GPU 워커와 Docker 샌드박스 경로는 감시가 실행할 수 없음. 실제 실행 확인 필요. 해당 경로:
    - 문맥 v3~v6, 꼬리 자르기, 잘린 답 정정 문구, 기억 비움·정리
    - HOME 목록·해시·격리 폴더, `.git` 훅 집계, tar_diff와 원격 턴 정리 뒤 다시 찍은 스냅숏, fakenet-log
    - Sandbox.recover와 step 단위 되돌림, argus_page·sealed 감지, turn_markdown, 실행 중 disk_low
    - 장부의 실제 쓰기·되돌리기, emp_bundle_check와 scorer 확인
11. `/api/jobs/<id>` 다른 페이지 작업 404, health의 `active_job` "busy"는 작업을 만들 수 없어(replay·agent는 GPU) 감시로는 확인 못 함 — 테스트로만.
12. 탐지 뷰는 합성 사례로만 확인함.
13. 기준선의 사소한 기존 문제: 390px 메뉴 글자 줄바꿈, 실행 중 새로고침이나 페이지 이동 때 서버 로그 BrokenPipe/ConnectionReset.
14. 포트 8766은 다른 프로그램이 사용 중. fake_worker는 실행 중 중지를 반영하지 않음.
15. 구현 쪽이 점검 도중에도 파일을 고치는 일이 있었음(사이클 3·6). 점검은 트리가 3분 넘게 그대로일 때 시작하고, 끝에 사본과 비교함.
16. (해소) 다음 항목은 모두 해소됨.
    - 사이클 1 경미
    - 사이클 2 지적 2건
    - 사이클 3 경미 2건과 참고 3건
    - 사이클 4 경미와 참고 2건
    - 사이클 5 경미
    - 사이클 6–7 경미와 선택 항목
    - 사이클 8 경미와 확인 못 함
    - 사이클 9 경미 2건과 참고 3건
    - 사이클 10 경미 2건과 참고 2건
    - 사이클 11 참고 3건
    - 사이클 12 참고 2건("은" 고정, 숨은 글자 표시)
    - 사이클 13 참고 1건(파일 대화상자 제목)
    - 사이클 14 경미 3건과 참고 4건(diff 경계, 끝 줄바꿈, 실행 카드 명령 글자, 시작 스냅숏 없는 턴의 실행 카드 버튼)
    - 사이클 15 경미 2건과 참고 2건(확인 칩 덧붙임, step 한 번만)
    - 사이클 16 경미 2건(옛 API의 store 404, 계획 띠 확인의 빈틈)
    - 사이클 17 참고 2건(리허설 시험 흔들림, 목록을 새로 읽은 뒤 대상 이름)
    - 사이클 18 경미 4건과 재점검의 경미 1건(고정 문서의 파일 수, 사람 읽기의 키·눈가림, 상자 10의 step 칩, 의심 규칙 D1·D3, live_read의 "가리지 않음" 갈래)
    - 사이클 19 경미 3건(입력 중 가리키기 경고, 카드 이유 이름표, status의 다음 명령)

## 재점검 (사이클 18, 지적 4건을 고친 뒤 18:36–18:49)
- 판정: 지적 4건 닫힘(고정 문서의 파일 수, 사람 읽기의 키·눈가림, 선택 상자 10의 step 칩, 의심 규칙 D1·D3). 기존 기능·디자인 훼손 없음. 열린 항목 1의 경미 4건은 이것으로 해소.
- 테스트: 보호 30 + 루프 신규 450 = 480 passed, 35 xfailed. check.py FAIL은 첫 점검과 같음(raw 12만). 픽셀·정적 비교 차이 0, c18_check 오류·넘침 0.
- 새로 남은 것(경미, 고정 전에 고칠 것을 권함): `live_read.py` main은 기계 라벨 파일이 먼저 있으면(live_after를 먼저 돌림) 라벨을 받지 않고 `compare()`에서 멈춤(:146-148 → :162).
  - 계획서(:127)·README:697의 "가리지 않음으로 남기고 공개"가 되지 않음.
  - 그 갈래에서도 라벨을 받을 것.
  - → 고정 전(18:52)에 해소(main이 그 경우에도 라벨을 받음).
- 참고:
  - 금지 검사가 놓치는 꾸민 모양 둘: 줄 잇기 뒤 # 줄, `{a,b}` 뒤의 `${x:- #}`.
  - A05.1 기억 낱말(구분자·separator·콤마)은 뜻을 보지 않음.
  - `person_reading()`은 라벨 값을 보지 않음.
  - `show()`의 "검토 대기 줄(남지 않음)" 문구.
  - REMEMBER_QUESTION이 질문 섞인 요청도 뺌.
- 상세: REPORT.md "사이클 18 재점검", `$LOOP/monitor/cycle-18/RECHECK.md.txt`. 감시 도구: `c18r_edge_probe.py`(합성 자료로 주석·기억 낱말·사람 읽기 게이트), `c18r_ui_run.py`(c18_check를 따로 된 프로필로), 결과 `cycle-18r/`.
