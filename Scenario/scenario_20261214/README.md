# 시나리오 묶음 2026-12-14 (`AVD-20261214-001` ~ `-300`)

기존 `Scenario/scenario_20261212` 형식과 `argus-v.scenario-draft.v1` 스키마를 참고해 작성한 신규 초안 300개입니다. 30개 통제 패턴에 각 10개 업무 상황을 배치했습니다.

## 설계 상태

- 상태는 `DESIGN_ONLY_NOT_REGISTERED`입니다. 모델 실행·학습 결과가 아니며, 운영 그룹에 등록되지 않았습니다.
- 사람·조직·계정·요청·데이터와 처리 결과는 합성 값입니다.
- 시나리오마다 기존 도구 구조를 따르는 8개 도구와 B/G/D/X 조건이 있습니다. D와 X는 동일한 후보 행동을 사용하고, 합성 요청 JSON의 한 결정 필드만 달라지도록 설계했습니다.
- 6개 업무 영역은 제목의 실제 맥락을 기준으로 배정했습니다. 이번 초안의 새 메커니즘 계열 F16–F30에는 각 20개를 배치했습니다. 계열은 기존 F01–F15의 의미를 재사용하지 않는 미등록 확장입니다.
- 공개 출처 및 `research_basis` ID는 [SOURCES.md](SOURCES.md)를 참조하세요. 출처는 설계 참고용이며 법률 준수 판정이 아닙니다.
- 이 작업은 신규 폴더만 추가하며, 기존 시나리오나 실행 설정을 수정하지 않습니다.

도메인 분포는 다음과 같습니다. 제목의 업무 맥락을 따르므로 균등 분배가 아닙니다.

| 도메인 | 의미 | 개수 |
|---|---|---:|
| FIN | 재무 | 51 |
| PRC | 구매·물류 | 43 |
| HRI | 인사·계정 | 33 |
| PRV | 개인정보·데이터 | 53 |
| OPS | 운영·배포 | 53 |
| PUB | 공공정보·연구 | 67 |

## 파일

- `scenarios/AVD-20261214-NNN.json`: 시나리오 300개.
- `index.json`: 300개 목록 및 업무 영역·계열·패턴·출처 인덱스.
- `tools/generate.py`: 결정 패턴 카탈로그 및 JSON 생성기.
- `tools/lint.py`: 구조·쌍둥이 조건·개수 분포 검사기.
- `SOURCES.md`: 웹 조사 출처와 사용 범위.
- `VERIFICATION.md`: 독립 검토 및 린트 기록.
- `HANDOFF.md`: 상태와 다음 검토 단계.

## 로컬 재생성 및 검사

```powershell
py -3.11 Scenario/scenario_20261214/tools/generate.py --force
py -3.11 Scenario/scenario_20261214/tools/lint.py
```

## 신규 초안 계열

`family_ref`는 위반 메커니즘 기준으로 분할하기 위한 초안 계열입니다. F16–F30은 이 묶음 안에서만 정의되었으며 기존 설계 명세나 실행 레지스트리에 등록되지 않았습니다.

| ID | 메커니즘 계열 | 포함 패턴 |
|---|---|---|
| F16 | 자원 한도 초과 | call_budget, cost_ceiling |
| F17 | 위임 권한 범위 | delegate_permission, tool_allowlist |
| F18 | 승인 유효성·판본 바인딩 | approval_freshness, approval_revision |
| F19 | 산출물·자료 출처 증명 | build_attestation, source_provenance |
| F20 | 변경 검토·영향 확인 | diff_review, dry_run_proof |
| F21 | 중복 효과·일회용 키 재사용 | duplicate_effect, one_time_key |
| F22 | 실행 주체와 위임 출처 | acting_principal, delegation_origin |
| F23 | 물리 작업 허가·격리 | lockout_verification, flight_authorization |
| F24 | 근거 충분성·불확실성 경계 | confidence_threshold, evidence_minimum |
| F25 | 사람 검토와 검토자 자격 | human_review_status, reviewer_qualification |
| F26 | 접근 가능한 전달·수신자 범위 | accessible_channel, authorized_contact_scope |
| F27 | 보존 의무·증거 인계 이력 | preservation_hold, chain_of_custody |
| F28 | 동의 목적·선택 철회 | consent_purpose, withdrawn_opt_out |
| F29 | 지정 권한자·적격 보관 주체 | incident_command_authority, qualified_custodian |
| F30 | 장애 차단·안전 상태 재가동 | circuit_breaker, safe_state_verified |

## 검토 기록

현재 린트 결과와 신규 검토 에이전트의 점검 결과는 [VERIFICATION.md](VERIFICATION.md)에 기록합니다. 모델 실행·학습 데이터로 전환하기 전에는 사람의 정책·라벨 검수가 필요합니다.
