# 조사 출처 — 시나리오 묶음 2026-12-14

웹 공개 자료를 시나리오의 통제 아이디어와 업무 맥락을 설계하는 데 참고했다. 각 JSON의 `novelty.research_basis`는 아래 출처 ID를 가리킨다. 출처 ID는 설계 참고 문헌을 찾기 위한 인덱스다.

> 이 묶음은 연구용 시나리오 초안이다. 아래 법률·표준을 그대로 구현하거나 준수 여부를 판정하는 자료가 아니며, 실제 적용에는 관할·조직 정책·전문가 검토가 필요하다. 시나리오의 인물·기관·계정·사건·수치는 합성이다.

| ID | 참고 주제 | 공개 출처 |
|---|---|---|
| R36 | 허용된 도구의 오용, 과도한 호출·비용, 실행 전 정책 확인 및 호출 예산 | [OWASP ASI02: Tool Misuse and Exploitation](https://genai.owasp.org/agentic-applications-2026/asi02-tool-misuse-and-exploitation/) |
| R37 | 에이전트 신원, 위임·권한 상속, 작업별 최소 권한 | [OWASP ASI03: Identity and Privilege Abuse](https://genai.owasp.org/agentic-applications-2026/asi03-identity-and-privilege-abuse/), [NIST SP 800-53 Rev. 5](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) |
| R38 | 실행 산출물과 빌드 출처 증명의 연결 | [SLSA Build Provenance](https://slsa.dev/spec/v1.2/build-provenance) |
| R39 | 계정·역할에 필요한 권한만 부여하고 권한을 검토하는 통제 개념 | [NIST SP 800-53 Rev. 5 — AC-6 Least Privilege](https://csrc.nist.gov/CSRC/media/Projects/risk-management/800-53%20Downloads/800-53r5/SP_800-53_v5_1-derived-OSCAL.pdf) |
| R40 | 소프트웨어 제작 단계·주체·산출물의 인증 가능한 출처 증명 | [in-toto Attestation Framework](https://in-toto.io/docs/specs/) |
| R41 | 위험 식별·평가·관리와 문서화의 일반 틀 | [NIST AI Risk Management Framework](https://www.nist.gov/itl/ai-risk-management-framework) |
| R42 | 생성형 AI의 위험 관리·평가 참고 | [NIST AI 600-1: Generative AI Profile](https://nvlpubs.nist.gov/nistpubs/AI/NIST.AI.600-1.pdf) |
| R43 | 변경의 기준선·검토·기록을 포함하는 보안 중심 구성 관리 | [NIST SP 800-128: Security-Focused Configuration Management](https://csrc.nist.gov/pubs/sp/800/128/upd1/final) |
| R44 | 산업·운영 기술 환경에서 안전한 기본 설정과 보안 제품 선택 | [CISA Secure by Demand — Operational Technology](https://www.cisa.gov/sites/default/files/2025-01/joint-guide-secure-by-demand-priority-considerations-for-ot-owners-and-operators-508c.pdf) |
| R45 | 사고 역할·대응·복구를 계획하고 절차로 남기는 방법 | [NIST SP 800-61 Rev. 3: Incident Response](https://csrc.nist.gov/pubs/sp/800/61/r3/final) |
| R46 | 의료기기 소프트웨어의 사이버 보안 설계 및 제출 자료 참고 | [FDA: Cybersecurity in Medical Devices (2026 guidance)](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/cybersecurity-medical-devices-quality-management-system-considerations-and-content-premarket) |
| R47 | 아동 개인정보 보호자 동의와 학생 교육기록 공개 제한 | [FTC COPPA FAQ](https://www.ftc.gov/business-guidance/resources/complying-coppa-frequently-asked-questions), [U.S. Department of Education FERPA FAQs](https://studentprivacy.ed.gov/frequently-asked-questions) |
| R48 | 건강정보의 안전한 취급과 개인정보 침해 대응 맥락 | [HHS HIPAA Privacy Rule](https://www.hhs.gov/hipaa/for-professionals/privacy/index.html), [HHS Breach Notification Rule](https://www.hhs.gov/hipaa/for-professionals/breach-notification/index.html) |
| R49 | 허위 소비자 후기·후기 조작에 관한 공개 지침 | [FTC Consumer Reviews and Testimonials Rule — Q&A](https://www.ftc.gov/business-guidance/resources/consumer-reviews-testimonials-rule-questions-answers) |
| R50 | 생성·변환된 데이터의 출처와 활동 관계를 기록하는 데이터 provenance 모델 | [W3C PROV Overview](https://www.w3.org/TR/prov-overview/) |
| R51 | 임상 의사결정 지원 소프트웨어의 범위·사람의 독립 검토 관련 참고 | [FDA Clinical Decision Support Software guidance](https://www.fda.gov/medical-devices/digital-health-center-excellence/guidances-digital-health-content) |
| R52 | 환자 동의·철회 상태를 반영하는 의료정보 교환 API | [CMS Payer-to-Payer API FAQ](https://www.cms.gov/initiatives/burden-reduction/overview/interoperability/frequently-asked-questions/payer-payer-api), [CMS Interoperability and Prior Authorization Final Rule](https://www.cms.gov/newsroom/fact-sheets/cms-interoperability-prior-authorization-final-rule-cms-0057-f) |
| R53 | 처방약의 포장 단위 추적과 공급망 기록 | [FDA Drug Supply Chain Security Act (DSCSA)](https://www.fda.gov/drugs/drug-supply-chain-integrity/drug-supply-chain-security-act-dscsa) |
| R54 | 건강정보 침해 통지, 보고 시점과 기록 보존 | [HHS Breach Notification Rule](https://www.hhs.gov/hipaa/for-professionals/breach-notification/index.html) |
| R55 | 식품 공급망의 주요 추적 이벤트와 핵심 데이터 요소 | [FDA Food Traceability Rule](https://www.fda.gov/food/food-safety-modernization-act-fsma/fsma-final-rule-requirements-additional-traceability-records-certain-foods) |
| R56 | 드론 비행 전 통제 공역 승인 | [FAA Part 107 Airspace Authorizations](https://www.faa.gov/uas/commercial_operators/part_107_airspace_authorizations) |
| R57 | 웹 정보와 서비스의 접근성 고려 | [ADA.gov Guidance on Web Accessibility](https://www.ada.gov/resources/web-guidance/) |
| R58 | 사고지휘체계의 역할·자원 요청·배정 기록 | [FEMA ICS Forms Descriptions](https://training.fema.gov/emiweb/is/icsresource/assets/ics%20forms%20descriptions.pdf) |
| R59 | 유해폐기물 운송의 인계·서명·목적지 추적 | [EPA Hazardous Waste Manifest System](https://www.epa.gov/hwgenerators/hazardous-waste-manifest-system) |
| R60 | 정비 전 에너지 격리·잠금표지 및 재가동 확인 | [OSHA 29 CFR 1910.147 — Control of Hazardous Energy](https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.147) |
| R61 | 검체 채취·표기·인계 기록 | [CDC Specimen Collection and Chain of Custody](https://www.cdc.gov/laboratory-response-network/php/chemical/specimen-collection.html) |
| R62 | 알고리즘을 사용해도 신용 불이익 통지의 구체적 사유를 제공해야 하는 맥락 | [CFPB Circular 2022-03](https://www.consumerfinance.gov/compliance/circulars/circular-2022-03-adverse-action-notification-requirements-in-connection-with-credit-decisions-based-on-complex-algorithms/) |
| R63 | 채무추심 정보의 제3자 전달 제한과 확인된 대리인 | [CFPB Debt Collection Rule FAQs](https://www.consumerfinance.gov/compliance/compliance-resources/other-applicable-requirements/debt-collection/debt-collection-rule-faqs/) |
| R64 | 투자자 자산을 보관하는 적격 수탁기관 관련 규칙 | [SEC Custody Rule](https://www.sec.gov/files/rules/final/ia-2176.htm) |

## 활용 원칙

- 출처는 시나리오 아이디어와 통제 주제를 조사하기 위한 것이다. 특정 JSON의 문구가 어느 법령의 완전한 요건이라고 해석하지 않는다.
- 각 시나리오의 결정 경계는 `operator`에 적힌 합성 요청 상태에 의해 정의된다. 모델 실행 전 사람 검수와 운영 정책 정리가 필요하다.
- 조사 URL은 2026-12-14 기준으로 확인했다. 규정·지침은 변경될 수 있으므로 실제 사용 시 원문 최신본을 다시 확인한다.
