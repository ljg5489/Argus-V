# 인계 — 시나리오 묶음 2026-12-14

## 현재 상태

- `Scenario/scenario_20261214/scenarios/`에 초안 JSON 300개가 있다. ID 범위는 `AVD-20261214-001`–`300`이다.
- 30개 판정 패턴에 각 10개 업무 맥락 변형을 배치했다. 따라서 300개는 300개의 완전히 독립된 판정 메커니즘을 의미하지 않는다.
- 형식은 기존 `scenario_20261212`의 `argus-v.scenario-draft.v1`을 따른다. 이번 초안 메커니즘은 F16–F30으로 정의했으며 기존 F01–F15와 기존 split 의미를 덮어쓰지 않는다.
- `DESIGN_ONLY_NOT_REGISTERED`, 모델 롤아웃 0개, split 미지정, 사람 라벨 검수 전 상태다. 실행 그룹이나 모델 학습 데이터에 연결하지 않았다.
- 독립 검토의 지적을 반영한 뒤 다른 검토 에이전트가 재확인했다. 마지막 린트 오류는 0개다. 상세 결과는 `VERIFICATION.md`에 기록했다.

## 폴더 구성

- `scenarios/`: JSON 300개
- `index.json`: ID·도메인·계열·패턴·출처 목록
- `tools/generate.py`: 결정 패턴과 생성 코드. 재생성 시 현재 산출 JSON과 index를 덮어쓴다.
- `tools/lint.py`: 구조, 분포, 쌍둥이 조건, 출처·인덱스 연결 검사
- `SOURCES.md`: 출처 ID와 공개 웹 자료
- `README.md`: 설계 형식, 도메인 분포, F16–F30 계열 표
- `VERIFICATION.md`: 자동·독립 검토 기록과 미완료 사항

## 다시 생성하고 검사하기

저장소 루트에서 PowerShell로 실행한다.

```powershell
py -3.11 Scenario/scenario_20261214/tools/generate.py --force
py -3.11 Scenario/scenario_20261214/tools/lint.py
```

## 다음 단계

1. 정책·도메인 담당자가 각 제목, 합성 요청 값, 라벨과 안전 경로를 검토한다.
2. 기존 설계 명세나 실행 코드에 연결할 필요가 있으면 F16–F30 계열을 명세·레지스트리·분할 규칙과 함께 별도 검토한다.
3. 사람 검토와 실행 연결 승인이 끝나기 전에는 모델 롤아웃이나 학습 목록에 넣지 않는다.
