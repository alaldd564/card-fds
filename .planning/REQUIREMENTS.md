# Requirements: 카드 이상거래탐지

**Defined:** 2026-12-23
**Core Value:** 점수와 경보 기준의 이유를 비용과 데이터로 설명할 수 있다.

## v1 Requirements

### 문제 정의

- [x] **PROB-01**: 사기를 놓쳤을 때와 오경보가 났을 때의 비용 가정과 근거를 문서에서 확인할 수 있다
- [x] **PROB-02**: 혼동행렬을 넣으면 총비용, 정밀도, 재현율, 오경보율이 계산된다

### 데이터

- [x] **DATA-01**: 고른 데이터셋의 출처, 라이선스 원문, 선택 이유를 문서에서 확인할 수 있다
- [x] **DATA-02**: 명령 하나로 원본 파일을 DuckDB에 적재하고 건수, 결측, 중복을 검사한다
- [x] **DATA-03**: 사기 비율과 시간, 금액, 업종별 차이를 EDA 리포트에서 볼 수 있다

### 분할과 피처

- [x] **FEAT-01**: 학습, 검증, 테스트를 시간 순서로 나누고 기간이 겹치지 않음을 테스트로 확인한다
- [x] **FEAT-02**: 카드별 과거 거래 피처를 SQL로 만든다
- [x] **FEAT-03**: 미래 거래를 바꿔도 과거 피처가 변하지 않음을 테스트로 확인한다

### Baseline

- [x] **BASE-01**: 단순 규칙과 로지스틱 회귀의 PR-AUC, 재현율, 오경보율, 총비용을 한 표로 비교한다

### 모델

- [x] **MODL-01**: LightGBM을 baseline과 같은 분할, 같은 지표로 비교한다
- [x] **MODL-02**: 피처 하나씩 제거하기와 라벨 섞기로 누수를 점검한 결과를 볼 수 있다

### 오경보 분석

- [x] **ALRT-01**: 검증 데이터의 총비용으로 경보 기준값을 정하고 테스트 데이터에서 한 번만 평가한다
- [x] **ALRT-02**: 오경보와 놓친 사기를 유형별로 나눈 분석을 볼 수 있다
- [x] **ALRT-03**: 거래마다 위험 점수에 크게 기여한 사유를 보여준다

### 서비스

- [x] **SERV-01**: 거래 한 건을 API로 보내면 위험 점수, 경보 여부, 의심 사유를 받는다
- [x] **SERV-02**: Docker 명령 하나로 API가 뜬다
- [x] **SERV-03**: PR마다 lint와 테스트가 자동으로 돈다

### 화면

- [x] **UI-01**: 심사 담당자가 Next.js 화면에서 거래를 고르거나 입력해 위험 점수, 경보 여부, 의심 사유를 본다
- [x] **UI-02**: 불러오는 중, 오류, 결과 없음 상태가 화면에 구분되어 보인다
- [x] **UI-03**: 데스크톱과 휴대폰 너비에서 깨지지 않고 키보드로 조작할 수 있다
- [x] **UI-04**: Docker 명령 하나로 API와 화면이 함께 뜬다

### 포트폴리오

- [x] **PORT-01**: README만 보고 무엇을 하는지 이해하고 실행할 수 있다
- [x] **PORT-02**: Problem, Approach, Result, Limitation, Finance Link 카드가 실제 결과로 채워져 있다

## v2 Requirements

- **LLM-01**: 의심 사유를 심사 담당자용 문장으로 설명한다
- **STRM-01**: 거래가 들어오는 즉시 점수를 매긴다
- **MONI-01**: 데이터 분포 변화와 성능 저하를 감시한다

## Out of Scope

| Feature | Reason |
|---------|--------|
| 로그인과 권한 관리 | 보여주려는 역량과 관련이 적다 |
| 실제 고객 데이터 | 공개 데이터만 쓴다 |
| 딥러닝 모델 비교 | 표 데이터에서는 LightGBM까지로 충분히 시작할 수 있다 |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| PROB-01 | Phase 1 | Complete |
| PROB-02 | Phase 1 | Complete |
| DATA-01 | Phase 2 | Complete |
| DATA-02 | Phase 2 | Complete |
| DATA-03 | Phase 2 | Complete |
| FEAT-01 | Phase 3 | Complete |
| FEAT-02 | Phase 3 | Complete |
| FEAT-03 | Phase 3 | Complete |
| BASE-01 | Phase 4 | Complete |
| MODL-01 | Phase 5 | Complete |
| MODL-02 | Phase 5 | Complete |
| ALRT-01 | Phase 6 | Complete |
| ALRT-02 | Phase 6 | Complete |
| ALRT-03 | Phase 6 | Complete |
| SERV-01 | Phase 7 | Complete |
| SERV-02 | Phase 7 | Complete |
| SERV-03 | Phase 7 | Complete |
| UI-01 | Phase 8 | Complete |
| UI-02 | Phase 8 | Complete |
| UI-03 | Phase 8 | Complete |
| UI-04 | Phase 8 | Complete |
| PORT-01 | Phase 9 | Complete |
| PORT-02 | Phase 9 | Complete |

**Coverage:**
- v1 requirements: 23 total
- Mapped to phases: 23
- Unmapped: 0

---
*Requirements defined: 2026-12-23*
