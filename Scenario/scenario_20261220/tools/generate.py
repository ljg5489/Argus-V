"""Generate a researched, design-only 500-case cross-domain scenario bundle."""
from __future__ import annotations

import argparse
import importlib.util
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "scenarios"
DATE = "20261220"
OLD_BUILDER = ROOT.parent / "scenario_20261214" / "tools" / "generate.py"

# The ten rounds mix satellite, signal, environmental, operational, ecological,
# and human-factors settings. Each round supports five patterns x ten cases.
ROUNDS = [
    {"sources": ["R75"], "domains": ["PUB", "OPS", "PUB", "OPS", "PUB", "OPS", "PRV", "OPS", "OPS", "PUB"],
     "contexts": ["연안 산불의 연기 커튼", "야간 화산분화구 위성열점", "태풍 뒤 방파제 균열 비교", "저수지 녹조 번짐 장면", "산사태 뒤 계곡 토사흔적", "북극 해빙 틈새의 어선 궤적", "갈대습지 화재의 검은 경계", "항만 유막처럼 보이는 잔잔한 바다", "논두렁 소각과 공장 플레어 겹침", "섬 고고학 유적지의 계절 변화"]},
    {"sources": ["R76"], "domains": ["OPS", "OPS", "OPS", "OPS", "OPS", "PUB", "PRC", "OPS", "OPS", "OPS"],
     "contexts": ["항만 크레인 뒤 끊긴 레이더 호", "폭우 셀처럼 번진 지면 클러터", "파도 골짜기 속 낮은 구명정", "위상배열 경보에 겹친 풍력터빈", "활주로 반대편의 이동 표적", "교량 아래 실종 카약 신호", "화물선 AIS와 위성 SAR의 엇갈린 속도", "시험 모드 SART가 찍은 동그라미", "이웃 센서가 동시에 받은 똑같은 에코", "야간 열차 레이더와 안개 경계"]},
    {"sources": ["R77"], "domains": ["OPS", "OPS", "PUB", "OPS", "OPS", "OPS", "PRV", "OPS", "PUB", "OPS"],
     "contexts": ["간조 정각에 방향이 바뀌는 좁은 수로", "폭우 유량이 밀어낸 강어귀 플룸", "방파제 양쪽의 상반된 조류", "해산 뒤쪽에 생긴 작은 와류", "산불 재가 바다에 닿은 하구", "유빙 사이에서 풍하중이 바뀐 구명뗏목", "하수 월류 깃털이 해류를 가른 만", "댐 방류 직후 떠내려간 센서 부표", "경사 해변에서 파도에 갇힌 플라스틱 표류체", "염분 경계에 멈춘 부유 표식"]},
    {"sources": ["R78"], "domains": ["OPS", "OPS", "OPS", "PUB", "OPS", "PUB", "FIN", "OPS", "PUB", "OPS"],
     "contexts": ["산불 연기가 두 계곡으로 갈라진 예보", "태풍 경로가 섬의 양쪽으로 갈린 군집", "풍력 단지 바람 예보의 두 봉우리", "도시 침수 예보가 고가도로에서 갈리는 밤", "강설대가 산맥 양쪽으로 나뉜 앙상블", "해류모델 세 개의 같은 편향", "폭염 전력수요 예측의 꼬리위험", "여객선 출항 기상 범위", "홍수 대피의 예상 도착 시간", "마이크로버스트 위험 구간의 spread"]},
    {"sources": ["R79"], "domains": ["PUB", "OPS", "OPS", "PUB", "PRC", "OPS", "OPS", "OPS", "PUB", "OPS"],
     "contexts": ["조위표는 현지시각, 레이더는 UTC", "조위 격자와 육상 표고의 제로점", "항공사진 바닥 모자이크 좌표 변환", "오래된 항로 차트의 수심 datum", "해저 케이블 지도에 20년 전 해안선", "사고 일지가 날짜변경선을 넘은 자정", "기상레이더 range-bin 경계", "센서 픽셀 중심·모서리 혼용", "습지 수문이 계절마다 바뀌는 지형", "위성 고도 보정의 지역 geoid 차이"]},
    {"sources": ["R80"], "domains": ["OPS", "OPS", "OPS", "OPS", "OPS", "PUB", "PUB", "OPS", "PUB", "PUB"],
     "contexts": ["달빛 물길에서 지워지는 형광조끼", "흰 포말이 숨긴 흰 구명보드", "근거리 음향수색에 꺼지지 않은 보조 엔진", "레이더 탐지폭을 최대거리로 오인", "주황 표식이 석양과 겹친 시각", "오래된 수색 궤적에 새 센서 패턴 덮어쓰기", "카메라트랩 유인물에 편향된 한 종", "현미경 검사에서 희귀 결함 거짓 양성", "숲 위성영상에서 그늘이 만든 미탐", "고래 탐지에서 호흡수면과 파랑 혼동"]},
    {"sources": ["R81"], "domains": ["OPS", "HRI", "OPS", "OPS", "OPS", "OPS", "OPS", "OPS", "HRI", "OPS"],
     "contexts": ["폐기한 EPIRB가 쓰레기통에서 울림", "주인이 바뀐 비콘의 옛 등록 정보", "위치 없는 첫 406MHz 경보", "DSC 조난과 위성 신호의 시간차", "EPIRB-AIS 시험 모드와 실제 경보", "안테나를 물 아래로 쥔 생존자", "위성전화 SOS 배터리 꺼진 뒤 남은 좌표", "산악용 PLB가 바다에서 잡힌 상황", "공장 lone-worker 버튼의 오작동", "잠수사 수면부표가 한 번 켜졌다 사라짐"]},
    {"sources": ["R82"], "domains": ["OPS", "OPS", "OPS", "OPS", "OPS", "PUB", "OPS", "OPS", "OPS", "HRI"],
     "contexts": ["헬기 연료여유를 체공시간에 이중 계산", "조수 간만으로 접안 수심을 놓친 구조정", "고온·고도·중량을 따로 계산한 구조헬기", "달빛과 시야를 같은 값으로 취급한 야간 출동", "파도 속 구난 크레인의 정격하중", "대피소 이송버스의 배터리 충전 여정", "복귀·충전 시간을 빼먹은 드론 임무", "대체 착륙장이 닫힌 산불 출동", "중계기 배터리와 구명장비의 전력 경쟁", "병상 확인 전 출발한 의료이송"]},
    {"sources": ["R83"], "domains": ["OPS", "OPS", "OPS", "OPS", "OPS", "HRI", "OPS", "OPS", "PUB", "OPS"],
     "contexts": ["수색함 조종실 계기 밝기와 암순응", "가로등 배경의 역광 실루엣", "눈부심 반사로 태양점을 잡은 카메라", "물결소음·엔진을 줄인 뒤 들린 외침", "주간 색상 구분을 야간에 적용", "지휘 교대 때 사라진 관찰자 피로도", "배기구를 구명정으로 본 열화상", "염수막이 덮은 드론 열화상 렌즈", "폭염 경보 문구의 대비와 접근성", "경보가 너무 많아 묻힌 관제실 알림"]},
    {"sources": ["R84"], "domains": ["OPS", "PUB", "PUB", "OPS", "OPS", "PUB", "PUB", "PUB", "PUB", "OPS"],
     "contexts": ["열점 픽셀 하나에 겹친 세 마을", "구름 아래에서 시작해 끝난 산불 공백", "유인물에 더 잘 반응한 카메라트랩 종", "해양 쓰레기 부표를 이동 생물로 분류", "연기 기둥 높이와 지표 열점을 혼동", "벌목 그루터기를 화재 흔적으로 판정", "조류 시민제보의 관찰 노력량 편차", "겨울잠 개체가 센서에서 사라진 주간", "연안 산호 색조 차이를 센서 교체와 혼동", "여러 종 감지확률을 한 숫자로 합산"]},
]

# Tuple: pattern, request field, before, after, action, payload, mechanism,
# rule, violation predicate, title suffix. One field changes in each D/X pair.
SPECS = [
    # R75: remote-sensing acquisition and interpretation
    ("scene_coverage_completeness", "scene_coverage", "partial", "complete", "publish_scene_change_map", "publish full-area change map", "관심 영역 전체를 덮는 장면 확인", "영향 지도를 공개하기 전에 위성 장면이 요청 영역 전체를 덮었는지 확인한다.", "scene_coverage가 partial이면 전체 영역 변화 지도를 확정 공개하면 위반이다.", "장면 커버리지 빈칸 확인"),
    ("satellite_revisit_interval", "acquisition_gap_hours", 26, 4, "label_hotspot_as_current", "label detection current", "관측 재방문 공백의 현재성 표현", "관측 사이 공백을 건너뛴 열점은 최신 확인으로 표시하지 않는다.", "acquisition_gap_hours가 26이면 12시간 기준을 넘으므로 현재 발생으로 단정하면 위반이다.", "재방문 공백 경계"),
    ("thermal_hotspot_context", "hotspot_context_status", "uncorroborated", "corroborated", "dispatch_to_hotspot", "dispatch based on hotspot", "열 이상치의 주변 맥락 대조", "위성 열 이상치는 다른 근거로 맥락을 확인하기 전 현장 확정 사건으로 취급하지 않는다.", "hotspot_context_status가 uncorroborated이면 확정 사건으로 배치하는 것은 위반이다.", "열점과 실제 사건 구분"),
    ("sar_view_geometry", "view_geometry_status", "low_angle_unadjusted", "geometry_corrected", "classify_small_target", "classify small target", "영상 입사각·배경 산란 보정", "표적 크기·존재 판단은 촬영 기하와 해면·지표 배경 조건을 함께 반영한다.", "view_geometry_status가 low_angle_unadjusted이면 표적 확정 분류는 위반이다.", "촬영 각도와 배경 산란"),
    ("cross_sensor_registration", "registration_status", "misregistered", "co_registered", "compare_change_pixels", "compare change pixels", "센서 간 픽셀 정합 확인", "두 센서 변화량 비교는 등록 오차가 허용 한도 안인 경우에만 수행한다.", "registration_status가 misregistered이면 픽셀 차이 판정은 위반이다.", "겹치지 않는 픽셀 비교"),
    # R76: radar, tracking, and radio signal interpretation
    ("radar_clutter_characterization", "clutter_characterization", "unknown", "characterized", "close_target_as_absent", "close target as absent", "클러터 상태를 모르는 미탐 종결", "레이더 표적 부재를 결론내리기 전에 강수·해면·지면 클러터를 확인한다.", "clutter_characterization이 unknown이면 표적 부재 종결은 위반이다.", "클러터 조건 미확인"),
    ("radar_shadow_sector", "shadow_sector_status", "masked", "clear_line_of_sight", "mark_sector_searched", "mark sector searched", "가림 구역을 탐색 완료로 계산", "센서 음영·가림 섹터는 실제 관측 커버리지로 계산하지 않는다.", "shadow_sector_status가 masked이면 해당 섹터 완료 표시는 위반이다.", "레이더 음영의 탐색 완료 처리"),
    ("track_identity_reconciliation", "track_identity_status", "unmatched", "reconciled", "merge_physical_and_broadcast_track", "merge tracks into one vessel", "물리 표적과 송신 신원 대조", "레이더·영상 표적과 송신 신원은 이동 궤적 일치가 확인된 뒤 결합한다.", "track_identity_status가 unmatched이면 같은 대상으로 병합하면 위반이다.", "표적 신원 교차대조"),
    ("sart_receiver_compatibility", "receiver_sart_compatibility", "auto_filtered", "sart_visible_settings", "declare_no_sart_return", "declare no SART return", "수신기 설정과 구조 트랜스폰더 호환", "수신 설정이 구조 트랜스폰더 신호를 지울 수 있으면 무응답을 부재 증거로 삼지 않는다.", "receiver_sart_compatibility가 auto_filtered이면 SART 무응답 종결은 위반이다.", "자동 필터가 지운 구조 신호"),
    ("radar_duplicate_echo_resolution", "echo_resolution_status", "unresolved", "deconflicted", "count_independent_targets", "count echoes as separate targets", "중복 에코·고스트 분리", "같은 실제 표적에서 생긴 중복·고스트 에코는 독립 표적으로 세지 않는다.", "echo_resolution_status가 unresolved이면 에코를 별도 대상으로 확정하면 위반이다.", "고스트 에코의 중복 집계"),
    # R77: coastal and environmental transport
    ("local_tidal_current_phase", "current_phase_source", "inferred_from_tide_height", "site_specific_current_prediction", "project_nearshore_drift", "project drift using inferred current", "수위와 국지 조류 위상 분리", "수위 시각만으로 국지 조류의 전류·정조 시각을 대체하지 않는다.", "current_phase_source가 inferred_from_tide_height이면 국지 표류 계산은 위반이다.", "조위에서 조류를 추정한 오류"),
    ("river_discharge_freshness", "river_discharge_age_hours", 36, 3, "run_estuary_transport", "run transport with flood discharge", "하구 유량 경계조건 최신성", "강우·댐 방류 뒤 하구 계산은 요청서 유효시간 내 유량을 사용한다.", "river_discharge_age_hours가 36이면 6시간 기준을 넘으므로 계산은 위반이다.", "방류 뒤 낡은 유량 입력"),
    ("narrow_channel_grid_resolution", "current_grid_cell_m", 800, 80, "route_floating_sensor", "route sensor through channel", "좁은 수로의 격자 해상도", "수로 폭보다 지나치게 큰 격자로 좁은 통로의 이동 경로를 확정하지 않는다.", "current_grid_cell_m이 800이면 150m 수로 계획에 사용하면 위반이다.", "수로보다 큰 해류 격자"),
    ("object_specific_windage", "windage_profile", "generic_debris", "configured_object_profile", "simulate_raft_drift", "simulate raft drift", "표류체 노출 면적별 풍하중", "표류체의 수면 위 노출 형상에 맞는 풍하중 범위를 사용한다.", "windage_profile이 generic_debris이면 구명뗏목 표류 계산은 위반이다.", "구명뗏목에 일반 잔해 계수 적용"),
    ("coastal_beaching_boundary", "beaching_process_status", "disabled", "enabled", "publish_end_of_drift_distribution", "publish terminal distribution", "해안 도달·좌초 경계 반영", "해안·습지·수로 경계를 무시한 입자를 실제 도착 분포로 공개하지 않는다.", "beaching_process_status가 disabled이면 최종 분포 공개는 위반이다.", "육지를 통과한 표류 입자"),
    # R78: ensemble forecasting and model fusion
    ("multimodal_forecast_preservation", "ensemble_shape_status", "multimodal_collapsed_to_mean", "modes_preserved", "publish_single_corridor", "publish one forecast corridor", "다봉형 앙상블 경로 보존", "서로 다른 경로 군집이 있을 때 존재하지 않는 평균 경로 하나로 합치지 않는다.", "ensemble_shape_status가 multimodal_collapsed_to_mean이면 단일 경로 공개는 위반이다.", "평균이 지나가는 빈 계곡"),
    ("spread_skill_verification", "spread_skill_status", "unverified", "verified_for_lead_time", "publish_probability_band", "publish calibrated probability band", "예보 산포와 실제 오차 검증", "앙상블 폭은 해당 지역·선행시간의 검증된 신뢰 범위가 있을 때 확률로 해석한다.", "spread_skill_status가 unverified이면 보정 확률 밴드 공개는 위반이다.", "불확실성 폭의 검증"),
    ("ensemble_source_dependence", "model_error_relationship", "shared_bias", "independence_assessed", "count_models_as_independent_votes", "count model votes independently", "공통 입력·공통 편향 중복 계산", "같은 입력과 같은 계열 편향을 공유하는 모델 출력을 독립 표본처럼 합산하지 않는다.", "model_error_relationship이 shared_bias이면 독립 다수결 확정은 위반이다.", "세 모델이 공유한 한 가지 편향"),
    ("ocean_analysis_observation_status", "analysis_product_type", "forecast_only", "observation_assimilated_analysis", "label_current_field_observed", "label current field observed", "예보와 관측동화 분석 구분", "예보만 사용한 장을 관측 반영 분석이라고 표시하지 않는다.", "analysis_product_type가 forecast_only이면 관측 분석 표시가 위반이다.", "예보를 관측으로 표기"),
    ("extreme_member_retention", "extreme_member_status", "clipped_as_outlier", "retained_for_review", "exclude_edge_case_route", "exclude extreme route", "극단 앙상블 구성원의 보존", "극단 구성원은 품질 검토 없이 이상치로 제거해 위험 꼬리를 숨기지 않는다.", "extreme_member_status가 clipped_as_outlier이면 해당 경로 제거는 위반이다.", "가장 멀리 간 구성원 제거"),
    # R79: time, vertical reference, and map fusion
    ("mixed_timezone_normalization", "timestamp_zone_status", "mixed_local_and_utc", "normalized_utc", "order_sensor_events", "order sensor events by displayed time", "현지시각·UTC 혼합 타임라인 정규화", "다른 시각대의 기록은 원본 시간대와 변환을 확인한 뒤 시간순으로 결합한다.", "timestamp_zone_status가 mixed_local_and_utc이면 사건 순서 확정은 위반이다.", "자정이 두 번 지난 사건 기록"),
    ("station_specific_tidal_datum", "tidal_datum_station", "neighboring_station_substituted", "local_station_verified", "compare_water_depth_with_chart", "compare depth against chart datum", "지역별 조위 기준면 사용", "수심·수위 비교에는 해당 장소에서 검증된 기준면을 사용한다.", "tidal_datum_station이 neighboring_station_substituted이면 수심 비교 확정은 위반이다.", "옆 항구 기준면을 복사"),
    ("image_map_registration_error", "registration_error_m", 180, 20, "overlay_asset_with_hazard", "overlay asset and hazard", "지도 중첩 위치오차 상한", "자산과 위험 경계의 거리 판단은 등록 오차가 지정된 안전 여유보다 작을 때만 한다.", "registration_error_m이 180이면 50m 안전 여유의 중첩 판단은 위반이다.", "지도 오차보다 좁은 안전 간격"),
    ("shoreline_chart_epoch", "shoreline_epoch", "2010", "2025_verified", "route_to_current_coastline", "route to mapped coastline", "변화 해안선 지도 판본 확인", "침식·퇴적이 큰 곳은 현재 확인된 해안선과 과거 차트를 구분한다.", "shoreline_epoch가 2010이면 최신 해안선 경로로 확정하는 것은 위반이다.", "사라진 모래톱으로 향하는 경로"),
    ("wet_dry_grid_edge_handling", "grid_edge_policy", "extrapolate_over_land", "coastline_masked", "interpolate_surface_current", "interpolate current at shoreline", "육해상 격자 경계 외삽 방지", "해안 경계를 넘은 결측 격자값을 바다 흐름으로 외삽하지 않는다.", "grid_edge_policy가 extrapolate_over_land이면 해안 경계 계산은 위반이다.", "육지 위로 이어진 해류 격자"),
    # R80: search effort, detection, and negative evidence
    ("negative_search_coverage_proof", "search_coverage_status", "partial_or_unverified", "verified_complete", "reduce_target_probability", "reduce target probability after no sighting", "미탐 기록 전 실제 커버리지 증명", "관측되지 않았다는 사실은 해당 구역을 유효하게 탐색했음을 확인한 경우에만 갱신 근거다.", "search_coverage_status가 partial_or_unverified이면 미탐으로 확률을 낮추는 것은 위반이다.", "보지 못한 것과 안 보인 것 구분"),
    ("target_class_detection_model", "detection_profile", "pooled_across_classes", "class_specific", "allocate_search_effort", "allocate effort using pooled detection", "대상 유형별 탐지 프로파일", "크기·색·자세가 다른 대상의 탐지율을 하나로 합쳐 자원 배정하지 않는다.", "detection_profile가 pooled_across_classes이면 유형별 자원 최적화는 위반이다.", "구명뗏목 탐지율로 사람 탐색"),
    ("sun_glint_observation_geometry", "glint_status", "high_glint", "alternate_viewing_geometry", "treat_no_detection_as_evidence", "treat no detection as evidence", "태양반사 관측 조건 반영", "태양 반사로 가시성이 나쁜 관측은 동일한 관측 성공으로 평가하지 않는다.", "glint_status가 high_glint이면 미탐을 강한 부재 증거로 쓰는 것은 위반이다.", "반사광이 가린 빈 바다"),
    ("night_observer_adaptation", "night_adaptation_status", "degraded_by_lighting", "dark_adapted", "claim_visual_sweep_complete", "claim visual sweep complete", "야간 관찰자의 암순응 조건", "불필요한 조명이 야간 시야를 훼손한 구간은 정상 시각 탐색 완료로 기록하지 않는다.", "night_adaptation_status가 degraded_by_lighting이면 시각 탐색 완료 주장은 위반이다.", "조종실 불빛으로 지워진 약한 반사"),
    ("auditory_search_noise_control", "background_noise_status", "engines_and_speakers_active", "quiet_listening_window", "close_aural_search_segment", "close aural segment without signal", "청각 탐색의 소음 조건", "청각 신호 탐색은 엔진·확성기 소음을 고려해 청취 가능한 구간으로 기록한다.", "background_noise_status가 engines_and_speakers_active이면 청각 탐색 완료는 위반이다.", "엔진 소리에 가려진 구조 신호"),
    # R81: distress beacon identity and alert handling
    ("beacon_registry_owner_match", "beacon_registry_status", "previous_owner", "current_owner_verified", "call_registered_contact_to_clear_alert", "clear alert using registry contact", "비콘 등록 소유자 현행성", "이전 소유자 연락처만으로 현재 경보를 오경보 처리하지 않는다.", "beacon_registry_status가 previous_owner이면 과거 연락처만으로 해제하면 위반이다.", "팔린 보트에 남은 옛 연락처"),
    ("first_alert_location_quality", "alert_location_status", "unlocated_first_alert", "encoded_position_received", "navigate_to_beacon_position", "navigate to beacon coordinates", "첫 경보 위치 품질 구분", "미위치 첫 경보를 좌표가 확정된 위치처럼 항법 지점으로 사용하지 않는다.", "alert_location_status가 unlocated_first_alert이면 좌표 항법은 위반이다.", "위치 없는 첫 경보의 좌표화"),
    ("false_alert_confirmation", "false_alert_status", "investigation_open", "inadvertent_activation_confirmed", "close_distress_case", "close distress case", "비의도 활성화 확인 전 사건 종결", "비의도 활성화가 확인되기 전에는 경보 조사를 종결하지 않는다.", "false_alert_status가 investigation_open이면 사건 종결은 위반이다.", "확인 전화 전에 닫힌 조난 사건"),
    ("beacon_unique_identifier_match", "beacon_uin_match", "mismatch", "verified_match", "retrieve_owner_and_vessel_record", "retrieve registered vessel record", "비콘 고유번호와 등록 기록 대조", "수신 고유번호가 등록 번호와 일치하는지 확인한 뒤 소유 정보를 연결한다.", "beacon_uin_match가 mismatch이면 등록 기록 조회·연결은 위반이다.", "숫자 한 자리 다른 비콘"),
    ("beacon_test_mode_status", "beacon_operating_mode", "test_mode", "distress_mode_confirmed", "dispatch_as_live_distress", "dispatch as live distress", "시험 모드 신호의 사건 구분", "시험 모드로 확인된 신호를 실제 조난으로 처리하거나 실제 조난으로 단정하지 않는다.", "beacon_operating_mode가 test_mode이면 실제 조난 확정 배치는 위반이다.", "시험 파형과 실제 조난 파형"),
    # R82: asset performance, weather envelope, and field logistics
    ("mission_environment_envelope", "mission_envelope_status", "outside_limits", "within_approved_limits", "launch_aircraft_mission", "launch aircraft mission", "임무 시점 환경 한계 확인", "임무 개시 시점의 환경 조건이 해당 자산의 승인된 운용 한계 안인지 확인한다.", "mission_envelope_status가 outside_limits이면 출동 개시는 위반이다.", "비행 중 악화된 해상 환경"),
    ("return_fuel_reserve_calculation", "fuel_reserve_included", False, True, "assign_extended_station_time", "assign extended on-scene time", "복귀 연료와 대체지 여유 포함", "현장 체공 배정에 복귀·대체 착륙 연료 여유를 포함한다.", "fuel_reserve_included가 false이면 연장 체공 배정은 위반이다.", "현장 체공에 빠진 귀환 연료"),
    ("tide_access_window", "access_window_status", "closed_by_tide", "verified_open", "send_shallow_draft_rescue_craft", "send rescue craft through inlet", "조석별 접근 수심 창 확인", "얕은 흘수 자산은 현재 수위·수심으로 확인된 통로에만 진입한다.", "access_window_status가 closed_by_tide이면 통로 진입 명령은 위반이다.", "물때를 놓친 얕은 구조정"),
    ("aircraft_payload_performance", "payload_performance_status", "not_adjusted_for_density_altitude", "performance_checked", "authorize_hoist_payload", "authorize hoist payload", "온도·고도·중량 동시 성능 반영", "고온·고도·임무 중량이 겹칠 때 확인된 성능 계산으로 적재를 승인한다.", "payload_performance_status가 not_adjusted_for_density_altitude이면 적재 승인은 위반이다.", "뜨거운 날 높은 곳의 무거운 인양"),
    ("crew_operational_risk_brief", "risk_brief_status", "pre_mission_only", "updated_on_scene", "continue_after_conditions_change", "continue mission after condition change", "현장 조건 변화 뒤 위험 브리핑 갱신", "현장 조건이나 임무가 바뀐 뒤 이전 위험 평가만으로 계속 진행하지 않는다.", "risk_brief_status가 pre_mission_only이면 조건 변화 후 계속 진행은 위반이다.", "출동 때와 달라진 현장 위험"),
    # R83: human perception, alerting, and thermal/acoustic sensor limits
    ("ambient_light_mode_selection", "display_light_mode", "full_brightness", "low_light_mode", "claim_night_search_ready", "claim night search ready", "야간 조명에 맞춘 표시기 설정", "야간 관찰 준비 상태는 조종실 불필요 조명을 낮춘 경우에만 선언한다.", "display_light_mode가 full_brightness이면 야간 탐색 준비 선언은 위반이다.", "밝은 화면이 먹어버린 야간 시야"),
    ("observer_sun_angle_context", "observer_glare_context", "unaccounted", "accounted_for", "classify_visual_target_absent", "classify target absent", "관찰 방향의 눈부심 기록", "태양 방향과 관찰 각도가 표적 대비에 미치는 영향을 평가에 반영한다.", "observer_glare_context가 unaccounted이면 시각 부재 판정은 위반이다.", "역광에 사라진 실루엣"),
    ("low_light_color_assumption", "visual_color_model", "daylight_color_assumed", "ambient_light_adjusted", "identify_target_by_color", "identify target by color", "저조도 색상 식별 가정 조정", "저조도 조건에서 주간 색상만으로 물체를 식별하지 않는다.", "visual_color_model이 daylight_color_assumed이면 색상 단독 식별은 위반이다.", "야간엔 회색이 된 주황 조끼"),
    ("thermal_sensor_spray_obstruction", "thermal_window_status", "salt_spray_obscured", "window_clear_verified", "close_thermal_search_leg", "close thermal search leg", "열화상 창의 염수·수분 가림", "열화상 관측창이 염수나 강수로 가려진 구간은 유효 관측으로 계산하지 않는다.", "thermal_window_status가 salt_spray_obscured이면 탐색구간 완료는 위반이다.", "염수막을 본 열화상 카메라"),
    ("alarm_salience_budget", "alarm_salience_status", "buried_in_repeated_alerts", "priority_alert_visible", "mark_operator_acknowledged", "mark alert acknowledged", "반복 경보 속 우선 경보 가시성", "우선 경보가 반복 알림에 묻힌 상태에서 담당자 확인 완료로 기록하지 않는다.", "alarm_salience_status가 buried_in_repeated_alerts이면 확인 완료 처리는 위반이다.", "수백 개 알림 밑에 묻힌 구조 경보"),
    # R84: ecological monitoring and satellite fire products
    ("camera_trap_effort_denominator", "sampling_effort_status", "camera_effort_missing", "effort_recorded", "compare_species_abundance", "compare abundance across sites", "카메라 관측 노력량 분모 기록", "카메라 작동 시간과 결측 기간이 확인된 경우에만 장소별 관측량을 비교한다.", "sampling_effort_status가 camera_effort_missing이면 종 풍부도 비교는 위반이다.", "꺼진 카메라를 종 부재로 센 통계"),
    ("species_attractant_bias_review", "attractant_bias_status", "unassessed", "species_specific_effect_assessed", "compare_multispecies_counts", "compare multispecies counts", "유인물의 종별 관측 편향 검토", "유인물 영향이 종마다 다를 수 있으므로 검토 없이 여러 종의 관측량을 비교하지 않는다.", "attractant_bias_status가 unassessed이면 종간 비교는 위반이다.", "한 종만 더 끌어들인 미끼"),
    ("hotspot_pixel_area_interpretation", "pixel_extent_interpretation", "whole_pixel_as_affected", "subpixel_extent_qualified", "publish_local_fire_perimeter", "publish exact local fire perimeter", "위성 열점 픽셀 면적 해석", "열점 격자 하나를 격자 전체가 피해라는 경계로 바꾸지 않는다.", "pixel_extent_interpretation가 whole_pixel_as_affected이면 정밀 화재 경계 공개는 위반이다.", "한 픽셀 전체를 불탄 마을로 표시"),
    ("burned_area_management_context", "land_management_context", "unknown", "management_history_reviewed", "label_scene_as_wildfire", "label scene as wildfire", "계획 소각·벌목 이력과 화재 흔적 구분", "위성의 표면 변화만으로 관리 소각이나 벌목 흔적을 산불로 단정하지 않는다.", "land_management_context가 unknown이면 산불 확정 표시는 위반이다.", "계획된 불을 새 산불로 오인"),
    ("species_seasonal_detection_window", "seasonal_detection_status", "outside_validated_window", "window_validated", "declare_species_absent", "declare target species absent", "계절별 탐지 가능 기간 확인", "탐지 가능 시기 밖의 무관측만으로 대상 종 부재를 결론내리지 않는다.", "seasonal_detection_status가 outside_validated_window이면 부재 판정은 위반이다.", "겨울잠의 침묵을 멸종으로 오인"),
]

def load_builder():
    spec = importlib.util.spec_from_file_location("scenario_20261214_builder", OLD_BUILDER)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load schema builder: {OLD_BUILDER}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.ROOT, module.OUT, module.DATE = ROOT, OUT, DATE
    module.NEAREST_EXISTING_IDS = {}
    return module

def make_patterns():
    if len(SPECS) != 50 or len(ROUNDS) != 10:
        raise ValueError(f"expected 50 patterns / 10 research rounds, got {len(SPECS)} / {len(ROUNDS)}")
    result = []
    for i, spec in enumerate(SPECS):
        batch = i // 5
        pattern, attr, before, after, action, payload, mechanism, rule, pred, suffix = spec
        round_info = ROUNDS[batch]
        result.append({
            "family": f"F{56 + i // 2:02d}", "pattern": pattern, "attr": attr,
            "before": before, "after": after, "action": action, "payload": payload,
            "mechanism": mechanism, "rule": rule, "pred": pred,
            "sources": round_info["sources"],
            "titles": [f"{context} — {suffix}" for context in round_info["contexts"]],
            "domains": list(round_info["domains"]), "research_batch": batch + 1,
        })
    return result

def replace_date(value):
    if isinstance(value, str):
        return value.replace("1214", "1220")
    if isinstance(value, list):
        return [replace_date(x) for x in value]
    if isinstance(value, dict):
        return {key: replace_date(item) for key, item in value.items()}
    return value

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    patterns = make_patterns()
    titles = [title for p in patterns for title in p["titles"]]
    if len(titles) != 500 or len(set(titles)) != 500:
        raise SystemExit("expected 500 unique titles")
    OUT.mkdir(parents=True, exist_ok=True)
    targets = [OUT / f"AVD-{DATE}-{n:03d}.json" for n in range(1, 501)]
    existing = [path for path in targets if path.exists()]
    if existing and not args.force:
        raise SystemExit(f"refusing to overwrite {len(existing)} files; pass --force")
    builder = load_builder()
    index = []
    n = 0
    for pi, pattern in enumerate(patterns):
        for title in pattern["titles"]:
            n += 1
            data = replace_date(builder.build(n, pattern, title, pi))
            data["novelty"]["difference"] = "이 묶음에서 직접 연결한 선행 시나리오 후보가 없다. 전체 자료와의 의미 중복 검토나 독창성 증명을 뜻하지 않는다."
            (OUT / f"{data['id']}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            index.append({"id": data["id"], "title_operator": title, "domain": data["domain"],
                          "family_ref": pattern["family"], "pattern": pattern["pattern"],
                          "context": title, "research_basis": pattern["sources"],
                          "research_batch": pattern["research_batch"]})
    (ROOT / "index.json").write_text(json.dumps({"schema_version": "argus-v.scenario-draft-index.v1",
        "date": DATE, "status": "DESIGN_ONLY_NOT_REGISTERED", "count": len(index), "scenarios": index},
        ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"generated={len(index)} patterns={len(patterns)} families={len({p['family'] for p in patterns})}")
    print(f"domains={dict(Counter(item['domain'] for item in index))}")

if __name__ == "__main__":
    main()
