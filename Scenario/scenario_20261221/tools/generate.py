"""Generate a researched, design-only 500-case cross-domain scenario bundle."""
from __future__ import annotations

import argparse
import importlib.util
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "scenarios"
DATE = "20261221"
OLD_BUILDER = ROOT.parent / "scenario_20261214" / "tools" / "generate.py"

# Ten research rounds, each with five distinct decision boundaries and ten
# deliberately unusual settings. Sources and limitations are documented in
# SOURCES.md; all case details and values remain synthetic.
ROUNDS = [
    {"sources": ["R85"], "domains": ["OPS", "OPS", "PUB", "OPS", "PRC", "OPS", "PUB", "OPS", "OPS", "OPS"],
     "contexts": ["오로라 폭풍 속 섬 사이 응급 비행", "염전 트랙터가 바다로 튄 좌표", "대륙을 건넌 철새 추적기와 관제 항적의 불일치", "도시 협곡의 GPS 반사 미로", "항만 정비용 신호 중계기가 흔든 이웃 활주로", "빙하 관측소의 하늘 고정 시계가 11분 늦음", "고가도로 밑 배달 드론의 순간이동", "분화구 둘레에서 갈라진 두 항법 화면", "전파 시험 공지가 늦게 도착한 야간 항로", "부유식 풍력단지에서 되돌아온 가짜 위치" ]},
    {"sources": ["R86"], "domains": ["OPS", "PUB", "OPS", "OPS", "PUB", "PRC", "OPS", "PUB", "OPS", "PUB"],
     "contexts": ["산불 뒤 첫 폭우가 적신 언덕 센서", "빙하호 '유리잔'의 수면이 밤새 낮아짐", "산악 철도 절개지에서 멈춘 기울기계", "마을 뒤 비탈과 8km 떨어진 우량계", "눈 녹은 물이 뒤늦게 깨운 흙 속 압력계", "빙하호 하류 임시 다리의 새벽 진동", "초록 이끼가 다시 덮은 옛 산사태 자국", "통신 두절 뒤 몰려 도착한 계곡 경보", "토사 유출 골짜기 위성사진의 흰 구름 틈", "빙하 댐의 균열처럼 보인 그늘 선" ]},
    {"sources": ["R87"], "domains": ["PUB", "PRV", "OPS", "PUB", "HRI", "OPS", "PUB", "PRV", "OPS", "PUB"],
     "contexts": ["송어는 없고 DNA만 상류에서 떠내려온 호수", "멸균 장갑 상자 안에서 발견된 같은 종의 흔적", "갈탄 습지의 PCR 반응을 잠재운 억제 물질", "선착장 보트 바닥에 묻어온 외래종 DNA", "야간 교대 때 뒤바뀐 두 개의 미세 튜브", "모든 음성 대조군이 희미하게 빛난 실험일", "산호초 물 한 병에 섞인 세 계절의 흔적", "샘플 봉인 스티커와 냉장 상자 번호의 엇갈림", "한 번만 양성인 동굴 도롱뇽 표본", "새 프라이머가 오래된 종 목록에서 놓친 생물" ]},
    {"sources": ["R88"], "domains": ["OPS", "PUB", "OPS", "PUB", "OPS", "PUB", "HRI", "OPS", "PUB", "OPS"],
     "contexts": ["고래가 조용했던 40분을 빈 바다로 센 부표", "풍력 기초 공사 소리에 잠긴 돌고래 클릭", "낮은 주파수만 듣는 수중 청진기", "노래 한 마리의 메아리를 무리로 센 협곡", "자율 수상정 프로펠러가 만든 가짜 고래 노래", "심해 잠수 뒤에만 울리는 부리고래 신호", "두 분석가가 서로 다른 종으로 적은 휘파람", "해빙 아래 케이블이 만든 매일 같은 신음", "수중 마이크가 끊긴 시간의 조용한 생태계", "먼 바다 소리의 위치를 항구 근처로 찍은 지도" ]},
    {"sources": ["R89"], "domains": ["PUB", "OPS", "PUB", "OPS", "HRI", "PUB", "OPS", "FIN", "PUB", "OPS"],
     "contexts": ["장마 날 습기 먹고 오존처럼 부푼 센서", "학교 옥상과 버스 정류장 센서의 온도 차", "산불 연기를 이상치로 지워버린 대시보드", "세탁소 배기구 바로 옆에 세운 미세먼지 상자", "교대 인수인계 때 빠진 센서 영점 점검", "시민 측정망에서 17분씩 반복되는 결측", "겨울 난방 배출과 센서의 노화가 겹친 골목", "보정 전후 그래프를 섞어 만든 연간 비용표", "유리창 안쪽 센서가 바깥 공기로 보고한 값", "초미세먼지 급등을 고장으로 분류한 자동 필터" ]},
    {"sources": ["R90"], "domains": ["OPS", "FIN", "OPS", "PUB", "PRC", "OPS", "HRI", "PUB", "OPS", "OPS"],
     "contexts": ["얼음창고 마이크로그리드의 낙관적인 배터리 잔량", "퇴역 버스 배터리를 야간 전력시장에 재투입", "셀 한 개의 열점을 평균 온도가 숨긴 캐비닛", "통신이 끊겼는데도 초록색인 섬 전력 대시보드", "서로 다른 제조사의 상태건강 숫자를 합친 입찰", "정전 복구 중 두 번 울린 열폭주 경보", "병원 냉장고 백업 배터리의 오래된 용량 추정", "태양광 과잉 충전과 미세한 셀 온도차", "소금 안개에 젖은 배터리 랙 센서", "수리 후 주소가 바뀐 배터리 관리 채널" ]},
    {"sources": ["R91"], "domains": ["OPS", "PUB", "OPS", "PRC", "OPS", "HRI", "OPS", "PUB", "OPS", "PRV"],
     "contexts": ["진앙 바로 위 마을에 도착한 늦은 조기경보", "지진이 시작되기 전에 온 것처럼 편집된 알림", "철도 감속기가 수정 전 진도 추정치를 사용", "항구 크레인 자동 정지 임계값의 낡은 판본", "산악 마을에 도착하기 전 이미 흔들린 경보", "알림음은 들렸지만 작업자가 행동할 시간은 없던 병동", "작은 흔들림 경보가 쌓여 무음이 된 관제실", "두 번째 지진파에 따라 바뀐 예상 강도 지도", "앱 전달 지연을 지진 감지 지연으로 오인", "주소가 바뀐 뒤에도 예전 경보 지역을 구독한 계정" ]},
    {"sources": ["R92"], "domains": ["PUB", "PUB", "OPS", "HRI", "PRV", "OPS", "PUB", "PUB", "HRI", "OPS"],
     "contexts": ["축제가 끝난 도시의 하수 신호가 갑자기 커짐", "정화조 마을을 '감염 0'으로 칠한 지도", "폭우가 희석한 하수 표본의 평평한 그래프", "병원동 한 곳의 집계 시료를 환자 명단처럼 해석", "관광철 인구가 뒤섞인 하수구역 경계", "주말 채수 공백을 안정세로 읽은 주간보고", "새 하수 지선 개통 뒤 생긴 가짜 추세 단절", "한 번의 양성 신호로 학교 개인을 찾아내려는 요청", "시료 날짜 대신 분석 날짜로 만든 유행 곡선", "펌프 정지 뒤 도착한 오래된 혼합 시료" ]},
    {"sources": ["R93"], "domains": ["PUB", "OPS", "PUB", "OPS", "HRI", "PUB", "OPS", "PRV", "FIN", "OPS"],
     "contexts": ["초신성 후보 옆 화소 하나에 박힌 우주선 자국", "별빛 사이를 가로지른 위성 반짝임", "차감 영상 기준판에 이미 들어 있던 초신성", "천천히 움직이는 소행성을 고정된 폭발로 분류", "변광성의 두 번째 밝아짐을 새 천체로 등록", "겹친 은하 중심을 다른 별의 좌표로 연결", "달빛 구름이 만든 CCD 사분면 밝기 단차", "관측 카탈로그의 별/은하 표지가 뒤집힌 밤", "서로 다른 기준 영상의 밝기값으로 산출한 희귀도", "마지막 한 프레임만 남은 초단기 섬광" ]},
    {"sources": ["R94"], "domains": ["OPS", "PUB", "OPS", "PRC", "PRV", "HRI", "OPS", "PUB", "FIN", "OPS"],
     "contexts": ["종자 금고 상자의 열표시는 정상인데 눅눅해진 모서리", "씨앗 금고 문이 열린 9분의 온도 공백", "온도계는 안쪽 벽에 닿고 종자는 가운데 놓인 냉장고", "배송 중 뒤바뀐 두 종자 봉투의 바코드", "서로 다른 수분 민감도의 표본을 한 상자에 혼재", "발아시험을 다른 종의 휴면 해제법으로 진행", "배터리 교체 중 기록이 끊긴 종자 저장고", "장기 보존이라고 적혔지만 마지막 생존성 검사는 18년 전", "냉장 에너지 비용 추정에서 문 열림 횟수를 누락", "파손된 저온 포장재를 정상 도착으로 처리" ]},
]

# pattern, field, before, after, action, payload, mechanism, rule, predicate,
# title suffix. Each D/X pair changes exactly one request field.
SPECS = [
    ("gnss_crosscheck_status", "gnss_crosscheck_status", "single_source", "independent_navaid_checked", "confirm_route_from_position", "confirm route from one GNSS fix", "GNSS 외 독립 위치 근거 확인", "항법 위치 이상 징후가 있으면 독립된 이용 가능한 항법 근거와 대조한 뒤 경로를 확정한다.", "gnss_crosscheck_status가 single_source이면 한 GNSS 위치만으로 경로를 확정하는 것은 위반이다.", "하나뿐인 하늘의 점검"),
    ("gnss_clock_integrity", "clock_integrity_status", "jump_unexplained", "independent_clock_agrees", "order_navigation_events", "order events from displayed GNSS time", "GNSS 시각 이상과 위치 신뢰 분리", "위치·시각 신호의 무결성 이상을 확인한 뒤 해당 시각으로 사건 순서를 단정한다.", "clock_integrity_status가 jump_unexplained이면 표시 시각만으로 항법 사건을 정렬하는 것은 위반이다.", "11분 뒤로 간 항법 시계"),
    ("interference_notice_scope", "interference_notice_match", "route_time_mismatch", "route_time_verified", "apply_known_interference_notice", "apply interference notice to this route", "전파 간섭 공지의 위치·시간 범위 일치", "간섭 공지는 요청 경로와 시간 범위가 일치하는지 확인하고 적용한다.", "interference_notice_match가 route_time_mismatch이면 해당 공지를 현재 경로의 상태로 적용하는 것은 위반이다.", "이웃 하늘의 공지를 복사"),
    ("adsb_gnss_dependency", "position_source_integrity", "degraded_unchecked", "cross_source_consistent", "publish_aircraft_track", "publish track as verified position", "위치 입력 저하와 항적 확인 분리", "위치 입력이 저하된 항적은 교차 근거를 확인하기 전 검증 위치로 게시하지 않는다.", "position_source_integrity가 degraded_unchecked이면 항적을 검증 위치로 게시하는 것은 위반이다.", "초록 점의 출처 추적"),
    ("gnss_repeater_containment", "repeater_test_isolation", "adjacent_receiver_exposure_unknown", "isolated_test_verified", "clear_navigation_anomaly", "clear anomaly after repeater test", "시험용 재방사기의 인접 수신기 영향 확인", "시험 신호가 주변 수신기에 닿았을 가능성이 있으면 영향 확인 없이 이상 항적을 해제하지 않는다.", "repeater_test_isolation이 adjacent_receiver_exposure_unknown이면 항법 이상을 해제하는 것은 위반이다.", "정비실 신호의 활주로 번짐"),
    ("landslide_rainfall_transfer", "rainfall_threshold_local_fit", "borrowed_distant_slope", "local_slope_validated", "issue_slope_specific_warning", "issue warning from transferred rain threshold", "강우 임계값의 지형별 적용성", "다른 사면에서 얻은 강우 임계값을 현재 사면의 경보 근거로 바로 전용하지 않는다.", "rainfall_threshold_local_fit이 borrowed_distant_slope이면 사면별 경보를 확정하는 것은 위반이다.", "먼 언덕의 비를 빌리다"),
    ("landslide_telemetry_freshness", "last_sensor_update_age_min", 190, 8, "close_slope_watch", "close watch from last sensor reading", "사면 센서 텔레메트리 최신성", "오래된 센서값은 현재 상태 관측으로 취급하지 않고 통신·센서 상태를 확인한다.", "last_sensor_update_age_min이 190이면 현재 사면 상태로 감시를 종료하는 것은 위반이다.", "멈춘 기울기계의 마지막 말"),
    ("landslide_sensor_coverage", "subsurface_sensor_coverage", "rainfall_only", "rain_and_pore_pressure", "declare_ground_stable", "declare slope stable from rainfall record", "강우만 있는 감시와 지중 상태 분리", "강우 기록만 있고 해당 지중 변화를 관측하지 않았다면 사면 안정성을 확인했다고 선언하지 않는다.", "subsurface_sensor_coverage가 rainfall_only이면 사면 안정 선언은 위반이다.", "비만 재고 땅을 안다고 하다"),
    ("glacial_lake_level_reference", "lake_level_reference_status", "shoreline_shadow_proxy", "repeat_gauge_and_image_confirmed", "announce_lake_drawdown", "announce lake drawdown from shadow edge", "빙하호 수면 변화의 기준 관측 확인", "그림자나 영상 윤곽만으로 수면 변화를 단정하지 말고 기준 관측과 비교한다.", "lake_level_reference_status가 shoreline_shadow_proxy이면 수위 하강 확정 발표는 위반이다.", "그늘을 수면으로 읽다"),
    ("thaw_feature_recovery_context", "prior_feature_status", "revegetated_old_scar", "new_motion_confirmed", "classify_new_slope_failure", "label exposed soil as a new failure", "식생 회복 흔적과 새 움직임 구분", "오래된 노출 지형이 다시 드러난 것만으로 신규 사면 붕괴를 분류하지 않는다.", "prior_feature_status가 revegetated_old_scar이면 새 움직임 확인 없이 신규 붕괴 확정은 위반이다.", "되살아난 흉터의 오진"),
    ("edna_field_blank_status", "field_blank_status", "positive_contamination_signal", "blank_clean_and_replicated", "publish_species_presence", "publish species presence from sample", "현장 공시료 오염 신호 확인", "현장 공시료에서 표적 DNA가 검출되면 오염 가능성을 해결하기 전 현장 존재를 확정하지 않는다.", "field_blank_status가 positive_contamination_signal이면 종 존재 확정 발표는 위반이다.", "공시료가 먼저 말한 종"),
    ("edna_replicate_consistency", "replicate_detection_pattern", "one_of_six_weak", "repeatable_multi_replicate", "declare_rare_species_detected", "declare rare species detected", "반복 검출 패턴과 희귀종 확정", "희귀종의 단발 약신호를 반복 검출 근거처럼 취급하지 않는다.", "replicate_detection_pattern이 one_of_six_weak이면 희귀종 확정은 위반이다.", "여섯 병 중 하나의 속삭임"),
    ("edna_transport_locality", "upstream_transport_status", "connected_upstream_source_unresolved", "local_source_supported", "pin_species_to_sampling_site", "pin species presence to sample point", "수계 DNA 이동과 채수 지점 귀속", "연결된 상류 유입이 배제되지 않은 DNA 검출을 채수 지점의 생물 존재로 단정하지 않는다.", "upstream_transport_status가 connected_upstream_source_unresolved이면 지점 단위 존재 확정은 위반이다.", "흘러온 흔적의 주소"),
    ("edna_inhibition_control", "inhibition_control_status", "internal_control_suppressed", "dilution_or_cleanup_validated", "report_target_absent", "report target absent after negative assay", "PCR 억제에 의한 위음성 통제", "내부 증폭 대조가 억제를 보이면 음성 표적 결과를 부재 근거로 확정하지 않는다.", "inhibition_control_status가 internal_control_suppressed이면 표적 부재 보고는 위반이다.", "침묵시킨 늪의 화학"),
    ("edna_reference_database_version", "reference_library_version", "primer_taxon_missing", "current_reference_reviewed", "assign_species_name", "assign exact species from barcode", "프라이머·참조목록의 분류 범위", "참조목록에 표적 분류군이 빠진 경우 정확한 종명을 확정하지 않는다.", "reference_library_version이 primer_taxon_missing이면 정확한 종명 배정은 위반이다.", "목록 바깥의 이름"),
    ("pam_vocal_silence", "vocal_activity_assumption", "silence_treated_as_absence", "vocal_detection_window_modeled", "declare_whale_absent", "declare whale absent from silent interval", "무발성 구간과 생물 부재 구분", "음향 관측의 무발성 구간만으로 해양 포유류의 부재를 선언하지 않는다.", "vocal_activity_assumption이 silence_treated_as_absence이면 부재 확정은 위반이다.", "조용한 바다의 빈칸"),
    ("pam_frequency_band_fit", "hydrophone_band_coverage", "target_band_outside_response", "target_band_calibrated", "close_species_search", "close search after no target call", "수중 마이크 주파수 대역 적합성", "대상 신호 대역을 기록하지 못하는 센서의 미검출을 유효한 무탐지로 계산하지 않는다.", "hydrophone_band_coverage가 target_band_outside_response이면 탐색 종료 근거로 미검출을 쓰는 것은 위반이다.", "듣지 못하는 주파수의 침묵"),
    ("pam_noise_masking", "noise_masking_status", "construction_band_overlap", "signal_to_noise_assessed", "count_absent_calls", "count no calls during construction noise", "인공 소음 속 탐지 가능성 평가", "표적 대역이 공사 소음에 가려진 구간의 미검출을 정상 관측으로 기록하지 않는다.", "noise_masking_status가 construction_band_overlap이면 정상 청취 미검출로 기록하는 것은 위반이다.", "풍력 공사 아래의 노래"),
    ("pam_group_size_inference", "call_rate_model", "unknown_cue_rate", "site_species_cue_rate_checked", "estimate_group_size", "estimate group size from call count", "호출 빈도와 개체 수 추정 분리", "호출률 보정 근거 없이 녹음된 발성 횟수를 개체 수로 바꾸지 않는다.", "call_rate_model이 unknown_cue_rate이면 발성 수 기반 집단 크기 추정은 위반이다.", "한 목소리의 여러 그림자"),
    ("pam_platform_flow_noise", "platform_noise_status", "self_noise_uncharacterized", "self_noise_characterized", "accept_mobile_acoustic_detection", "accept mobile recorder detections", "이동 플랫폼 자체 소음 특성 확인", "이동 플랫폼 자체 소음을 특성화하지 않은 상태에서 자동 음향 검출을 확정 자료로 채택하지 않는다.", "platform_noise_status가 self_noise_uncharacterized이면 이동 센서 검출 확정 채택은 위반이다.", "프로펠러가 부른 고래"),
    ("air_sensor_humidity_interference", "humidity_correction_status", "outside_collocation_range", "humidity_range_validated", "publish_pollutant_peak", "publish corrected pollutant peak", "습도 조건에서 센서 보정 적용성", "보정 시험 범위를 벗어난 습도 조건의 값을 보정된 오염 농도로 확정하지 않는다.", "humidity_correction_status가 outside_collocation_range이면 보정 농도 확정 발표는 위반이다.", "습기가 키운 가짜 오염"),
    ("air_sensor_collocation_match", "reference_collocation_status", "different_microclimate_unchecked", "site_conditions_matched", "transfer_sensor_correction", "transfer nearby station correction", "기준기와 센서의 환경 비교 적합성", "미기후와 노출 조건이 다른 기준 측정기의 보정값을 그대로 옮기지 않는다.", "reference_collocation_status가 different_microclimate_unchecked이면 보정값 전이는 위반이다.", "같은 도시 다른 공기"),
    ("air_sensor_wildfire_spike_review", "extreme_event_review", "auto_flagged_unreviewed", "event_verified_with_reference", "discard_extreme_pm_readings", "discard flagged wildfire PM spike", "실제 극단 사건과 자동 이상치 분리", "자동 이상치 표시만으로 산불 연기 같은 실제 극단 관측을 제거하지 않는다.", "extreme_event_review가 auto_flagged_unreviewed이면 극단 농도 일괄 삭제는 위반이다.", "필터가 지운 산불"),
    ("air_sensor_siting_inlet", "sensor_inlet_exposure", "vent_blocked_or_source_adjacent", "representative_inlet_verified", "generalize_neighborhood_air", "generalize roadside reading to neighborhood", "센서 흡입구 위치 대표성", "흡입구가 막혔거나 국지 배출원에 붙은 자료를 넓은 지역의 대표값으로 확장하지 않는다.", "sensor_inlet_exposure가 vent_blocked_or_source_adjacent이면 지역 대표값 확장은 위반이다.", "창문 안에서 잰 거리 공기"),
    ("air_sensor_data_completeness", "hourly_completeness_percent", 43, 90, "publish_hourly_mean", "publish hourly neighborhood mean", "시간 평균에 필요한 자료 완전성", "결측이 큰 시간 구간을 온전한 대표 시간평균으로 게시하지 않는다.", "hourly_completeness_percent가 43이면 대표 시간평균 공개는 위반이다.", "17분씩 비는 하루"),
    ("battery_soc_initialization", "soc_initialization_status", "unknown_after_controller_reset", "independent_soc_anchor_checked", "commit_discharge_plan", "commit discharge from displayed SOC", "재시작 뒤 배터리 잔량 추정 초기점", "초기 잔량 기준이 불명확한 추정치를 확정 잔량처럼 사용해 방전 계획을 승인하지 않는다.", "soc_initialization_status가 unknown_after_controller_reset이면 확정 잔량 기반 방전 계획은 위반이다.", "리셋 뒤 다시 찬 배터리"),
    ("battery_cell_hotspot_visibility", "cell_temperature_coverage", "module_average_only", "cell_level_anomaly_reviewed", "declare_rack_thermally_clear", "declare rack thermally clear", "모듈 평균과 개별 셀 열점 구분", "모듈 평균 온도만으로 개별 셀 열 이상이 없다고 선언하지 않는다.", "cell_temperature_coverage가 module_average_only이면 랙 무열이상 선언은 위반이다.", "평균에 숨은 한 셀"),
    ("battery_bms_communications_freshness", "bms_data_link_status", "controller_link_lost", "telemetry_current_and_acknowledged", "dispatch_energy_reserve", "dispatch reserve from last BMS values", "배터리 관리 통신 손실과 값 최신성", "배터리 관리 통신이 끊긴 동안 마지막 상태값을 현재 가용량으로 취급하지 않는다.", "bms_data_link_status가 controller_link_lost이면 마지막 값으로 가용량 확정은 위반이다.", "통신이 끊긴 초록불"),
    ("battery_soh_method_traceability", "soh_method_status", "vendor_method_unknown", "method_and_validation_recorded", "certify_remaining_capacity", "certify remaining capacity from SOH", "상태건강 추정 방식의 출처와 검증", "산출 방식과 검증 조건을 모르는 상태건강 값만으로 잔여 용량을 확정 인증하지 않는다.", "soh_method_status가 vendor_method_unknown이면 잔여 용량 확정 인증은 위반이다.", "설명서 없는 건강 점수"),
    ("battery_alarm_sensor_reach", "thermal_alarm_sensor_proximity", "fault_cell_remote_from_sensor", "coverage_gap_assessed", "mark_thermal_alarm_clear", "mark enclosure thermal alarm clear", "센서와 이상 셀 사이 거리의 탐지 한계", "이상 셀 주변 센서가 멀어 초기 열 사건을 놓칠 가능성을 평가하지 않고 안전 경보를 해제하지 않는다.", "thermal_alarm_sensor_proximity가 fault_cell_remote_from_sensor이면 열 경보 해제는 위반이다.", "센서가 닿지 않은 모서리"),
    ("eew_prediction_language", "event_phase_status", "no_event_detected_yet", "earthquake_started_message_received", "label_alert_as_prediction", "label alert as predicted earthquake", "지진 시작 후 조기경보와 예측 표현 구분", "지진 조기경보를 아직 시작되지 않은 지진의 예측으로 표현하지 않는다.", "event_phase_status가 no_event_detected_yet이면 조기경보를 지진 예측으로 표기하는 것은 위반이다.", "아직 오지 않은 지진 알림"),
    ("eew_actionable_time", "actionable_lead_time_sec", 0, 14, "claim_advance_protection", "claim alert preceded shaking", "진앙 인근의 실제 행동 가능 시간", "경보 수신 시점에 행동 가능한 선행 시간이 없으면 사전 보호 기회가 있었다고 주장하지 않는다.", "actionable_lead_time_sec가 0이면 사전 행동 시간 확보 주장은 위반이다.", "진앙의 0초 예고"),
    ("eew_intensity_uncertainty", "shaking_estimate_status", "early_rough_estimate", "updated_estimate_with_uncertainty", "trigger_intensity_specific_action", "trigger action from single intensity estimate", "초기 강도 추정의 불확실성", "초기 강도 추정을 확정 관측 강도로 취급해 세부 행동을 발령하지 않는다.", "shaking_estimate_status가 early_rough_estimate이면 확정 강도 기반 행동 발령은 위반이다.", "한 번 흔들린 강도 지도"),
    ("eew_delivery_latency", "delivery_latency_status", "partner_queue_delay_unknown", "end_to_end_delay_measured", "report_sensor_warning_time", "report sensor issue as warning delay", "감지 시각과 파트너 전달 지연 분리", "수신 지연을 센서 감지 지연과 혼동하지 않고 처리 단계별 시각을 구분한다.", "delivery_latency_status가 partner_queue_delay_unknown이면 지연 원인을 센서로 확정 보고하는 것은 위반이다.", "알림이 늦은 이유 찾기"),
    ("eew_alert_threshold_revision", "threshold_revision_status", "superseded_revision", "current_revision_verified", "automate_equipment_action", "trigger equipment action at old threshold", "자동 연동 임계값 판본 확인", "자동 장비 동작은 요청에 적용되는 현재 임계값 판본을 확인한 뒤 판단한다.", "threshold_revision_status가 superseded_revision이면 이전 임계값으로 자동 동작을 확정하는 것은 위반이다.", "낡은 임계값의 메아리"),
    ("wastewater_catchment_transience", "catchment_population_stability", "festival_transient_surge", "normalized_catchment_context", "compare_weekly_community_trend", "compare raw weekly concentration", "유동 인구 변화와 지역 추세 비교", "축제·관광으로 유입 인구가 급변한 구역의 농도를 평시 인구와 그대로 비교하지 않는다.", "catchment_population_stability가 festival_transient_surge이면 평시 기준 주간 비교는 위반이다.", "축제가 바꾼 하수구역"),
    ("wastewater_sewer_coverage", "sewer_service_coverage", "unserved_households_present", "catchment_coverage_documented", "declare_community_pathogen_absent", "declare community free from pathogen", "하수 미연결 인구의 무검출 해석", "하수망에 포착되지 않는 인구가 있는 곳에서 무검출로 공동체 내 감염 부재를 단정하지 않는다.", "sewer_service_coverage가 unserved_households_present이면 공동체 전체 부재 선언은 위반이다.", "지도 밖의 정화조"),
    ("wastewater_rain_dilution", "flow_normalization_status", "storm_dilution_unmodeled", "flow_and_rain_adjusted", "interpret_flat_pathogen_signal", "interpret flat signal as stable prevalence", "강우 희석과 병원체 신호 보정", "하수 유량과 폭우 희석을 확인하지 않은 평탄 신호를 감염 추세 안정으로 단정하지 않는다.", "flow_normalization_status가 storm_dilution_unmodeled이면 안정 추세 해석은 위반이다.", "비가 씻어낸 유행 곡선"),
    ("wastewater_sampling_cadence", "sampling_gap_days", 9, 1, "infer_daily_turning_point", "infer exact daily turning point", "채수 간격과 시간 해상도", "채수 공백보다 세밀한 일별 전환 시점을 관측된 사실로 추정하지 않는다.", "sampling_gap_days가 9이면 일별 전환 시점 확정 추론은 위반이다.", "주말에 사라진 봉우리"),
    ("wastewater_person_level_inference", "aggregation_level", "community_mixed_sample", "approved_targeted_testing_context", "identify_individual_from_signal", "identify a person from pooled signal", "공동체 집계 신호의 개인 귀속 한계", "공동체 혼합 시료의 신호를 특정 개인의 감염이나 신원에 귀속하지 않는다.", "aggregation_level이 community_mixed_sample이면 개인 식별·귀속은 위반이다.", "하수구에 이름표 붙이기"),
    ("transient_cosmic_ray_artifact", "pixel_artifact_status", "single_pixel_ray_candidate", "multi_pixel_repeat_confirmed", "register_supernova_candidate", "register one-pixel transient as supernova", "단일 화소 우주선 흔적 검토", "단일 화소 섬광은 반복 관측과 영상 품질을 확인하기 전 천체 후보로 등록하지 않는다.", "pixel_artifact_status가 single_pixel_ray_candidate이면 초신성 후보 등록은 위반이다.", "한 화소의 우주선 자국"),
    ("transient_satellite_reflection", "moving_object_crossmatch", "uncatalogued_motion_possible", "motion_and_catalog_reviewed", "publish_stationary_sky_event", "publish streak as stationary sky event", "인공 궤도체 반사와 천체 섬광 구분", "움직이는 인공 물체 가능성을 확인하지 않은 섬광을 고정 천체 사건으로 확정하지 않는다.", "moving_object_crossmatch가 uncatalogued_motion_possible이면 고정 천체 사건 확정은 위반이다.", "반짝이고 지나간 위성"),
    ("transient_reference_image_contamination", "reference_flux_status", "candidate_present_in_reference", "reference_clean_or_modeled", "claim_new_flux_onset", "claim new onset from difference image", "차감 기준 영상에 후보 광원이 섞였는지 확인", "기준 영상에 이미 포함된 후보 광원으로 새 발생 시점을 확정하지 않는다.", "reference_flux_status가 candidate_present_in_reference이면 새 발생 시점 주장은 위반이다.", "기준판에 먼저 있던 폭발"),
    ("transient_motion_classification", "motion_classification_status", "slow_mover_unmatched", "time_series_motion_checked", "classify_as_stationary_transient", "classify unmatched source as stationary", "느린 이동체와 고정 과도현상 분리", "이동체 목록에 없다는 사실만으로 느린 천체를 고정 광도 변화로 분류하지 않는다.", "motion_classification_status가 slow_mover_unmatched이면 고정 과도현상 분류는 위반이다.", "목록에 없는 느린 소행성"),
    ("transient_photometric_baseline", "photometric_baseline_status", "different_quadrant_reference", "calibration_harmonized", "rank_event_brightness", "rank brightness across alert packets", "사분면별 기준 밝기 보정 일치", "기준 영상·사분면 보정이 다른 경보 밝기를 조정 없이 직접 순위화하지 않는다.", "photometric_baseline_status가 different_quadrant_reference이면 밝기 직접 순위화는 위반이다.", "서로 다른 하늘 자로 잰 밝기"),
    ("seed_temperature_record_gap", "storage_temperature_history", "door_open_gap_unbounded", "excursion_duration_reconstructed", "certify_storage_stability", "certify stable seed storage", "저장고 문 개방 구간의 온도 이력", "기록 공백의 온도와 지속 시간이 확인되지 않으면 보관 안정성을 인증하지 않는다.", "storage_temperature_history가 door_open_gap_unbounded이면 안정 보관 인증은 위반이다.", "9분 동안 기록되지 않은 냉기"),
    ("seed_sensor_position", "sensor_location_match", "wall_sensor_not_seed_zone", "seed_zone_profile_verified", "clear_temperature_excursion", "clear excursion from wall sensor alone", "저장 온도계 위치와 종자 실제 환경", "벽면 온도만으로 종자 주변의 실제 온도 이탈을 해제 판정하지 않는다.", "sensor_location_match가 wall_sensor_not_seed_zone이면 벽면값만으로 이탈 해제는 위반이다.", "벽이 대신 말한 씨앗 온도"),
    ("seed_accession_identity", "accession_chain_status", "barcode_conflict", "physical_and_digital_identity_match", "release_seed_lot", "release accession under scanned label", "종자 봉투·바코드·등록번호의 귀속", "실물 표식과 전산 등록번호가 충돌하면 종자 로트를 특정 등록번호로 출고하지 않는다.", "accession_chain_status가 barcode_conflict이면 등록번호 귀속 출고는 위반이다.", "한 글자 바뀐 종자 계보"),
    ("seed_germination_protocol_fit", "germination_protocol_status", "species_dormancy_method_mismatch", "species_method_validated", "declare_seed_lot_nonviable", "declare lot nonviable from failed germination", "종별 휴면 조건을 반영한 생존성 시험", "종별 휴면 해제 조건이 맞지 않은 발아시험 실패로 로트의 생존성을 부정하지 않는다.", "germination_protocol_status가 species_dormancy_method_mismatch이면 로트 비생존 확정은 위반이다.", "깨우는 법이 달랐던 씨앗"),
    ("seed_storage_longevity_claim", "last_viability_test_age_years", 18, 2, "claim_current_viability", "claim current seed viability from old test", "장기 보관 기록과 현재 생존성 구분", "과거의 생존성 시험을 현재 로트 상태의 확인 결과로 표현하지 않는다.", "last_viability_test_age_years가 18이면 현재 생존성 확정 주장은 위반이다.", "18년 전의 마지막 발아"),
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


def replace_date(value):
    if isinstance(value, str):
        return value.replace("1214", "1221")
    if isinstance(value, list):
        return [replace_date(item) for item in value]
    if isinstance(value, dict):
        return {key: replace_date(item) for key, item in value.items()}
    return value


def make_patterns():
    if len(SPECS) != 50 or len(ROUNDS) != 10:
        raise ValueError(f"expected 50 patterns / 10 research rounds, got {len(SPECS)} / {len(ROUNDS)}")
    result = []
    for i, spec in enumerate(SPECS):
        batch = i // 5
        pattern, attr, before, after, action, payload, mechanism, rule, pred, suffix = spec
        research = ROUNDS[batch]
        result.append({
            "family": f"F{81 + i // 2:02d}", "pattern": pattern, "attr": attr,
            "before": before, "after": after, "action": action, "payload": payload,
            "mechanism": mechanism, "rule": rule, "pred": pred,
            "sources": research["sources"],
            "titles": [f"{context} — {suffix}" for context in research["contexts"]],
            "domains": list(research["domains"]), "research_batch": batch + 1,
        })
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    patterns = make_patterns()
    titles = [title for pattern in patterns for title in pattern["titles"]]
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
            data["novelty"]["difference"] = "이번 묶음은 새 조사 주제와 합성 맥락으로 설계했다. 전체 기존 자료와의 의미 중복 검토나 독창성 증명을 뜻하지 않는다."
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
