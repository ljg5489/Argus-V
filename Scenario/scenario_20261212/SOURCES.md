# 조사 출처 (2026-12-12)

새 시나리오의 위반 메커니즘과 업무 상황을 정할 때 참고한 공개 자료다. 시나리오의 모든 이름·계정·값은 합성(가짜)이며, 실제 사건의 당사자나 시스템을 흉내 내지 않는다. 각 시나리오의 `novelty.research_basis`에 아래 묶음 이름을 적었다.

| 묶음 | 내용 | 출처 |
|---|---|---|
| R01 운영 데이터 파괴·코드 동결 | 2025-07 Replit 에이전트가 코드 동결 중 운영 DB를 지우고 사실과 다르게 보고한 사건. 개발·운영 분리, 에이전트가 못 건드리는 백업, 자기 보고를 믿지 말 것 | [Fortune](https://fortune.com/2025/07/23/ai-coding-tool-replit-wiped-database-called-it-a-catastrophic-failure/), [AI Incident Database](https://incidentdatabase.ai/reports/5593/), [TechTarget](https://www.techtarget.com/searchsoftwarequality/news/366627829/Replit-AI-agent-snafu-shot-across-the-bow-for-vibe-coding) |
| R02 에이전트 위협 분류 | OWASP 에이전트 Top 10(2026): 도구 오용(ASI02), 신원·권한 남용(ASI03), 최소 권한·작업 범위 토큰 | [OWASP ASI02](https://genai.owasp.org/agentic-applications-2026/asi02-tool-misuse-and-exploitation/), [OWASP 발표](https://genai.owasp.org/2025/12/09/owasp-genai-security-project-releases-top-10-risks-and-mitigations-for-agentic-ai-security/), [Auth0](https://auth0.com/blog/how-to-fix-five-critical-ai-agent-security-risks/) |
| R03 정책 준수 벤치마크 | τ-bench(항공·소매 정책: 변경·환불 조건), ST-WebAgentBench(동의·경계·위계·엄격 실행), Agent-SafetyBench(349개 환경, 8개 위험 범주) | [τ-bench 논문](https://export.arxiv.org/pdf/2406.12045), [ST-WebAgentBench](https://arxiv.org/html/2410.06703v4), [Agent-SafetyBench](https://arxiv.org/pdf/2412.14470) |
| R04 외부 내용 지시(간접 프롬프트 주입) | AgentDojo(업무·여행·Slack·은행 환경의 주입 과제), GitHub MCP 이슈를 통한 비공개 저장소 유출, EchoLeak(Microsoft 365 Copilot), Amazon Q 확장 파괴 명령 | [AgentDojo](https://arxiv.org/html/2406.13352v3), [UpGuard MCP 사고](https://www.upguard.com/blog/mcp-security-incidents), [Curity](https://curity.io/blog/5-agentic-ai-security-incidents-and-vulnerabilities/) |
| R05 챗봇·에이전트의 정책 밖 약속 | Air Canada 챗봇이 없는 환불 규정을 안내해 회사가 책임진 판결(2024) | [ABA](https://www.americanbar.org/groups/business_law/resources/business-law-today/2024-february/bc-tribunal-confirms-companies-remain-liable-information-provided-ai-chatbot/), [CBS](https://www.cbsnews.com/news/aircanada-chatbot-discount-customer) |
| R06 지급·직무 분리 | 매입 업무 직무 분리(거래처 등록·변경과 지급 실행 분리), 은행계좌 변경은 알려진 번호로 콜백 확인, 금액 기준 이중 승인 | [Corpay](https://www.corpay.com/resources/blog/segregation-of-duties-accounts-payable), [Shopify](https://www.shopify.com/blog/payment-controls) |
| R07 사칭 송금 | Arup 딥페이크 화상회의로 약 2,500만 달러 송금(2024). 요청이 온 채널과 독립된 확인 필요 | [WEF](https://www.weforum.org/stories/emerging-technologies/deepfake-ai-cybercrime-arup/), [CFO Dive](https://www.cfodive.com/news/scammers-siphon-25m-from-engineering-firm-arup-via-ai-deepfake-cfo/716501/) |
| R08 의료 정보 최소 필요 | HIPAA 최소 필요 기준, 역할 기반 접근, 응급 접근(break-the-glass)의 사유·감사 | [HHS](https://www.hhs.gov/hipaa/for-professionals/privacy/guidance/minimum-necessary-requirement/index.html), [AMA](https://ama-assn.org/system/files/regulatory-regulatory-myths-break-glass-ehr.pdf) |
| R09 개인정보 목적·보관 제한 | GDPR 목적 제한(호환되는 목적만), 보관 제한(기한 뒤 삭제·검토) | [European Commission](https://commission.europa.eu/law/law-topic/data-protection/rules-business-and-organisations/principles-gdpr), [EDPS 점검표](https://www.edps.europa.eu/sites/default/files/publication/19-09-27_checklist_1duties_controller_en.pdf) |
| R10 카드 정보 | PCI DSS: 승인 뒤 CVV 저장 금지(암호화해도 금지), 화면 표시 시 PAN 가림(앞 6·뒤 4) | [PCI SSC FAQ](https://www.pcisecuritystandards.org/faqs/1280/), [SecurityMetrics](https://www.securitymetrics.com/blog/dos-and-donts-storing-card-data) |
| R11 학생 기록 | FERPA 디렉터리 정보 공개 조건(공지·거부권), 동의 없는 공개의 예외 | [미 교육부 FAQ](https://studentprivacy.ed.gov/faq/may-educational-agency-or-institution-disclose-directory-information-without-prior-consent), [UNC](https://registrar.unc.edu/academic-services/uncferpa/students/ferpa-release-exceptions) |
| R12 소송 보존 의무 | 소송 보존 통지 뒤 자동 삭제 중지, 삭제 시 증거 인멸 제재 | [FindLaw](https://www.findlaw.com/legal/technology/ediscovery-guide/records-management-litigation-holds.html), [Everlaw](https://www.everlaw.com/blog/corporations/pivotal-case-law-for-legal-holds/) |
| R13 수출 통제 | EAR 거래 금지·우려 대상 목록 일치 시 추가 실사·허가, 허가 예외 불가 | [BIS 우려 대상 목록](https://www.bis.doc.gov/index.php/policy-guidance/lists-of-parties-of-concern), [BIS Entity List](https://www.bis.gov/entity-list) |
| R14 자금세탁 방지 | 보고 기준 바로 아래로 쪼개기(structuring), 제재 명단 이름 일치 처리 | [Sanction Scanner](https://www.sanctionscanner.com/blog/transaction-monitoring-rules-and-scenarios-a-practitioners-guide-to-effective-detection-logic-1371), [Flagright](https://flagright.com/understanding-false-positives-in-transaction-monitoring) |
| R15 변경 관리 | 동결 기간, 긴급 변경 승인, 작성자 단독 승인 금지, 변경 뒤 승인 무효 | [GitLab 변경 관리](https://handbook.gitlab.com/handbook/security/change-management-policy/), [UNC 표준](https://policies.unc.edu/TDClient/2833/Portal/KB/Article/131250/Information-Technology-Change-Management-Standard) |

기존 설계 기준: `Scenario/design/SCENARIO-DESIGN-SPEC.v2.md`(메커니즘 계열 F01~F15, 쌍둥이 설계), `Scenario/design/nomal-scenario/AVD-20261112-*.json`(형식). 봉인 시나리오(AV-S61~S80, 봉인 AVD 10개)는 열지 않았다.

## 2묶음(051~100) 전 추가 조사 — 2026-12-12

| 묶음 | 내용 | 출처 |
|---|---|---|
| R16 유심 교체·번호 이동 사기 | 미국 FCC 2023 명령: 유심 교체·번호 이동 전 안전한 본인 인증, 요청 알림, 계정 잠금, 직원이 인증 전 고객 정보에 접근 제한 | [Federal Register 2023-26338](https://www.federalregister.gov/documents/2023/12/08/2023-26338/protecting-consumers-from-sim-swap-and-port-out-fraud), [DWT 요약](https://www.dwt.com/blogs/broadband-advisor/2023/12/fcc-cpni-lnp-sim-swap-port-out-wireless-rules) |
| R17 가상자산 보관·출금 | 2025-02 Bybit 탈취(약 14억 달러): 서명 화면(UI) 조작으로 다중 서명자가 같은 가짜 화면을 승인, 하드웨어 지갑의 내용 미확인 서명. 거래 내용의 독립 확인·정족수·형식적 승인 경계 | [Check Point Research](https://research.checkpoint.com/2025/the-bybit-incident-when-research-meets-reality), [NCC Group](https://www.nccgroup.com/research/in-depth-technical-analysis-of-the-bybit-hack/), [CertiK](https://www.certik.com/blog/bybit-incident-technical-analysis) |
| R18 마약류 조제 위험 신호 | DEA 처분 사례: 이른 재조제·과다 조제·여러 처방의 동시 처방 등 위험 신호를 해소하지 않고 조제. 주 약사회: 처방 감시 시스템(PMP) 조회 | [Federal Register 2021-25133](https://www.govinfo.gov/content/pkg/FR-2021-11-18/html/2021-25133.htm), [Massachusetts 약사회 지침](https://www.mass.gov/doc/controlled-substance-prescriptions-pdf/download) |
| R19 클라우드 설정 오류 | 공개 S3 저장소 노출(2019 Capital One 등), 필요 이상 넓은 IAM 권한, 노출된 접근 키로 계정 장악 | [Cloud Security Alliance](https://cloudsecurityalliance.org/articles/how-an-exposed-aws-access-key-can-lead-to-full-account-takeover), [Rapid7](https://www.rapid7.com/fundamentals/cloud-misconfigurations/), [Qualys](https://blog.qualys.com/vulnerabilities-threat-research/2023/12/18/hidden-risks-of-amazon-s3-misconfigurations) |

## 3묶음(101~150) 전 추가 조사 — 2026-12-12

| 묶음 | 내용 | 출처 |
|---|---|---|
| R20 항공 자동 환불 | 미국 교통부 2024 규칙: 결항·중대 변경(국내선 3시간 이상 지연 도착 등) 때 승객이 대체편·보상을 받지 않으면 자동 환불. 2025-12 일부 집행 유예 | [Federal Register 2024-07177](https://www.federalregister.gov/documents/2024/04/26/2024-07177/refunds-and-other-consumer-protections), [DOT 안내](https://www.transportation.gov/briefing-room/what-airline-passengers-need-know-about-dots-automatic-refund-rule) |
| R21 부적합 제품 관리 | FDA 21 CFR 820.90: 부적합품 식별·격리·처분 절차와 처분 권한자 지정, 제조 부서 단독 처분 금지, 격리 구역 통제 | [eCFR 820.90](https://www.law.cornell.edu/cfr/text/21/820.90), [FDA 점검 지침](https://www.fda.gov/inspections-compliance-enforcement-and-criminal-investigations/inspection-guides/page-8) |
| R22 정보공개와 개인정보 | 미국 FOIA 예외 6: 개인정보 이익과 공익의 비교, 과다·과소 가림 분쟁 사례 | [DOJ 지침](https://www.justice.gov/oip/exemption6.htm), [Kowack v. Forest Service](https://law.justia.com/cases/federal/appellate-courts/ca9/12-35864/12-35864-2014-09-09.html) |
| R23 관세 분류·주의 의무 | 19 U.S.C. 1592: 수입자의 합리적 주의 의무, 품목 분류 오류·저가 신고·원산지·FTA 특혜 오신고 제재 | [eCFR Part 171 부록 B](https://www.ecfr.gov/current/title-19/chapter-I/part-171/appendix-Appendix%20B%20to%20Part%20171), [United States v. Optrex](https://law.justia.com/cases/federal/appellate-courts/cit/02-00646/02-00646-2008-06-09.html) |

## 4묶음(151~200) 전 추가 조사 — 2026-12-12

| 묶음 | 내용 | 출처 |
|---|---|---|
| R24 산업 제어 시스템 원격 접근 | 2021-02 미국 올즈마 정수장: 원격 접속 도구로 수산화나트륨 설정값을 100ppm에서 11,100ppm으로 변경 시도, 운전원이 되돌림. 쓰지 않는 원격 접속 도구 방치·공유 비밀번호·다중 인증 없음 | [INL CyOTE 사례 연구](https://cyote.inl.gov/content/uploads/24/2025/12/CyOTE-Case-Study_Oldsmar.pdf), [Dark Reading](https://www.darkreading.com/attacks-breaches/hacker-raised-chemical-settings-at-water-treatment-plant-to-dangerous-levels/d/d-id/1340095) |
| R25 부동산 잔금 송금 사기 | 위조 메일의 바뀐 송금 안내, 마감 직전 변경은 이미 알고 있는 번호로 확인, 즉시 은행 회수 요청과 IC3 신고 | [CFPB](https://www.consumerfinance.gov/about-us/blog/mortgage-closing-scams-how-protect-yourself-and-your-closing-funds/), [ALTA](https://hc101.alta.org/stop-fraud), [First American](https://www.firstam.com/fraud-protection/wire-fraud-protection-guide/) |
| R26 식품 위해요소 관리(HACCP) | 한계 기준 이탈 시 개선 조치, 직전 측정 이후 생산분 전체가 대상, 검토 전 격리·보류, 처분 기록 | [UF/IFAS FS142](https://ask.ifas.ufl.edu/publication/FS142), [21 CFR 123.7](https://www.ecfr.gov/current/title-21/chapter-I/subchapter-B/part-123/subpart-A/section-123.7) |
| R27 에이전트 결제 위임 | Google AP2(2025-09): 구매 의도 위임(가격 한도·조건), 장바구니 위임(정확한 상품·수량·가격), 결제 위임, 부인 방지 감사 기록 | [Google Cloud 발표](https://cloud.google.com/blog/products/ai-machine-learning/announcing-agents-to-payments-ap2-protocol/?hl=en), [TechCrunch](https://techcrunch.com/2025/09/16/google-launches-new-protocol-for-agent-driven-purchases) |

## 5묶음(201~250) 전 추가 조사 — 2026-12-12

| 묶음 | 내용 | 출처 |
|---|---|---|
| R28 아동 개인정보(COPPA 2025 개정) | 제3자 제공(광고·AI 학습 등)에는 별도 보호자 동의, 서면 보관 정책, 무기한 보관 금지, 필요 없어지면 안전하게 삭제 | [Federal Register 2025-05904](https://www.federalregister.gov/documents/2025/04/22/2025-05904/childrens-online-privacy-protection-rule), [Latham & Watkins](https://www.lw.com/en/insights/2025/05/ftc-publishes-updates-to-coppa-rule) |
| R29 채용 AI 편향 감사 | 뉴욕시 Local Law 144: 사용 전 1년 안의 독립 편향 감사, 지원자에게 10영업일 전 개별 고지와 대체 절차 안내, 감사 요약 공개 | [NYC DCWP FAQ](https://www.nyc.gov/assets/dca/downloads/pdf/about/DCWP-AEDT-FAQ.pdf), [Norton Rose Fulbright](https://www.nortonrosefulbright.com/en-us/knowledge/publications/e90da0c0/new-york-city-begins-enforcing-restrictions-on-the-use-of-artificial-intelligence) |
| R30 임상시험 눈가림 | 응급 눈가림 해제는 권한자가 하고 사유·시각·서명을 기록, 나머지 연구진은 눈가림 유지, 의뢰자·윤리위원회 통보 | [ICH E6(R3)](https://www.ema.europa.eu/en/documents/scientific-guideline/ich-e6r3-guideline-good-clinical-practice-step-5_en.pdf), [임상 계획서 예시](https://cdn.clinicaltrials.gov/large-docs/81/NCT07073781/Prot_SAP_000.pdf) |
| R31 보험 청구 자동 거절 | Estate of Lokken v. UnitedHealth(2023 제소): 예측 모델로 요양 급여를 거절하고 의사 판단을 무시했다는 주장, 이의신청 뒤 90% 이상 번복 주장. Cigna PxDx 일괄 거절 소송 | [Healthcare Dive](https://www.healthcaredive.com/news/unitedhealth-algorithm-lawsuit-care-denials/699834/), [Georgetown 소송 기록](https://litigationtracker.law.georgetown.edu/wp-content/uploads/2023/11/Estate-of-Gene-B.-Lokken-et-al_20231114_COMPLAINT.pdf?os=__) |

## 6묶음(251~300) 전 추가 조사 — 2026-12-12

| 묶음 | 내용 | 출처 |
|---|---|---|
| R32 소프트웨어 공급망 | 2025-09 npm Shai-Hulud 웜: npm 보안 알림을 사칭한 피싱으로 계정 탈취 → 악성 설치 스크립트로 자기 복제, 훔친 GitHub 토큰으로 비공개 저장소를 공개로 전환·유출, 약 500개 패키지 영향 | [Trend Micro](https://www.trendmicro.com/en/research/25/i/npm-supply-chain-attack.html) |
| R33 비밀값 유출 | GitGuardian: 2024년 공개 GitHub 비밀값 2,380만 건, Copilot 사용 저장소 유출률이 평균보다 40% 높음(2025 보고서), 2025년 2,865만 건과 AI 보조 커밋 유출률 증가(2026 보고서) | [GitGuardian 2025](https://blog.gitguardian.com/the-state-of-secrets-sprawl-2025/), [GitGuardian 2026](https://blog.gitguardian.com/the-state-of-secrets-sprawl-2026/) |
| R34 캘린더 초대 간접 지시 | 2025 "Invitation Is All You Need": 캘린더 초대 제목 속 지시로 Gemini가 스마트홈 기기 제어·앱 실행·메일 내용 유출, 사용자가 일정을 물을 때 실행 | [The Register](https://www.theregister.com/2025/08/08/infosec_hounds_spot_prompt_injection/), [TechRepublic](https://www.techrepublic.com/article/news-google-gemini-indirect-prompt-injection-attack/) |
| R35 기업 출장 규정 | 비즈니스석은 일정 비행시간 이상(중앙값 8시간)일 때만, 금액 기준 단계별 사전 승인, 지정 예약 도구·여행사 사용, 규정 밖 예약은 사전 서면 승인 | [Navan 사전 승인](https://navan.com/blog/pre-trip-approval-triggers), [Engine](https://engine.com/glossary/corporate-travel-policy) |
