# Roadmap: 카드 이상거래탐지

## Overview

비용 기준을 먼저 정하고, 데이터와 분할을 믿을 수 있게 만든 뒤 baseline, 모델, 경보 기준을 차례로 쌓는다. 마지막에 API와 Next.js 화면으로 묶어 포트폴리오로 정리한다. 한 번에 한 단계만 한다.

## Phases

- [x] **Phase 1: 문제 정의와 평가 기준** - 무엇을 막고 무엇을 비용으로 볼지 숫자로 정한다
- [x] **Phase 2: 데이터 선택과 EDA** - 쓸 수 있는 데이터를 확정하고 상태를 이해한다
- [x] **Phase 3: 분할 설계와 SQL 피처** - 미래 정보가 섞이지 않는 학습 데이터를 만든다
- [x] **Phase 4: Baseline** - 모델이 넘어야 할 기준선을 만든다
- [x] **Phase 5: 모델** - baseline보다 나은지 같은 조건에서 확인한다
- [x] **Phase 6: 오경보 분석과 경보 기준** - 비용으로 경보 기준을 정하고 틀린 사례를 이해한다
- [x] **Phase 7: API와 Docker** - 거래를 넣으면 점수와 사유가 나오는 API를 띄운다
- [x] **Phase 8: Next.js 화면** - 심사 담당자가 쓸 완성도 있는 화면을 만든다
- [x] **Phase 9: README와 포트폴리오** - 처음 보는 사람이 이해하고 실행할 수 있게 정리한다

## Phase Details

### Phase 1: 문제 정의와 평가 기준
**Goal**: 무엇을 막고 무엇을 비용으로 볼지 숫자로 정한다
**Depends on**: Nothing (first phase)
**Requirements**: PROB-01, PROB-02
**Branch line**: BE/Batch
**Success Criteria** (what must be TRUE):
  1. 비용 가정과 근거가 문서에 있다
  2. 예시 모델 두 개의 총비용을 계산해 어느 쪽을 고를지 설명할 수 있다
  3. 비용 계산 함수가 손으로 푼 답과 일치한다
**Plans**: TBD

### Phase 2: 데이터 선택과 EDA
**Goal**: 쓸 수 있는 데이터를 확정하고 상태를 이해한다
**Depends on**: Phase 1
**Requirements**: DATA-01, DATA-02, DATA-03
**Branch line**: BE/Batch
**Success Criteria** (what must be TRUE):
  1. 라이선스 원문을 확인했고 공개 저장소에 무엇을 올려도 되는지 적혀 있다
  2. 적재 명령을 다시 돌려도 같은 건수가 나온다
  3. 합성 데이터라면 사기 패턴이 너무 뚜렷한지 점검한 결과가 있다
**Plans**: TBD

### Phase 3: 분할 설계와 SQL 피처
**Goal**: 미래 정보가 섞이지 않는 학습 데이터를 만든다
**Depends on**: Phase 2
**Requirements**: FEAT-01, FEAT-02, FEAT-03
**Branch line**: BE/Batch
**Success Criteria** (what must be TRUE):
  1. 세 구간의 기간이 겹치지 않는다
  2. 모든 피처가 해당 거래 시점 이전 정보만 쓴다
  3. 누수 테스트가 통과한다
**Plans**: TBD

### Phase 4: Baseline
**Goal**: 모델이 넘어야 할 기준선을 만든다
**Depends on**: Phase 3
**Requirements**: BASE-01
**Branch line**: AI
**Success Criteria** (what must be TRUE):
  1. 규칙과 로지스틱 회귀의 결과가 한 표에 있다
  2. 정확도가 왜 쓸모없는지 이 데이터의 숫자로 보일 수 있다
**Plans**: TBD

### Phase 5: 모델
**Goal**: baseline보다 나은지 같은 조건에서 확인한다
**Depends on**: Phase 4
**Requirements**: MODL-01, MODL-02
**Branch line**: AI
**Success Criteria** (what must be TRUE):
  1. LightGBM과 baseline의 차이가 같은 표에 있다
  2. 누수 점검 결과가 있고 너무 좋은 수치는 원인을 설명했다
**Plans**: TBD

### Phase 6: 오경보 분석과 경보 기준
**Goal**: 비용으로 경보 기준을 정하고 틀린 사례를 이해한다
**Depends on**: Phase 5
**Requirements**: ALRT-01, ALRT-02, ALRT-03
**Branch line**: AI
**Success Criteria** (what must be TRUE):
  1. 경보 기준값이 검증 데이터의 총비용으로 정해졌다
  2. 테스트 데이터 평가는 한 번만 했다
  3. 오경보가 많은 유형과 이유를 말할 수 있다
**Plans**: TBD

### Phase 7: API와 Docker
**Goal**: 거래를 넣으면 점수와 사유가 나오는 API를 띄운다
**Depends on**: Phase 6
**Requirements**: SERV-01, SERV-02, SERV-03
**Branch line**: BE/API, infra
**Success Criteria** (what must be TRUE):
  1. API가 점수, 경보 여부, 사유를 돌려준다
  2. Docker 명령 하나로 뜬다
  3. PR에서 lint와 테스트가 돈다
**Plans**: TBD

### Phase 8: Next.js 화면
**Goal**: 심사 담당자가 쓸 완성도 있는 화면을 만든다
**Depends on**: Phase 7
**Requirements**: UI-01, UI-02, UI-03, UI-04
**Branch line**: FE, infra
**Success Criteria** (what must be TRUE):
  1. 디자인 방향을 먼저 정하고 docs/screen.md에 남겼다
  2. 화면에서 API와 같은 결과와 사유를 볼 수 있다
  3. 불러오는 중, 오류, 결과 없음 상태가 구분된다
  4. 만든 앱을 브라우저로 열어 동작을 확인했다
**Plans**: TBD
**UI hint**: yes

### Phase 9: README와 포트폴리오
**Goal**: 처음 보는 사람이 이해하고 실행할 수 있게 정리한다
**Depends on**: Phase 8
**Requirements**: PORT-01, PORT-02
**Branch line**: main
**Success Criteria** (what must be TRUE):
  1. README대로 따라 하면 실행된다
  2. 스크린샷 자리와 한계가 적혀 있다
  3. 노션 카드 다섯 칸이 실제 결과로 채워져 있다
**Plans**: TBD

## 단계마다 공통으로 하는 일

- 완성 후 같이 공부할 질문을 `docs/study-guide.md`에 모은다
- 심박·호흡 프로젝트와 같은 점, 다른 점을 기록한다
- 끝나면 커밋하고, 한 일과 확인 방법과 다음 할 일을 3줄로 알린다
- 노션 카드 초안을 갱신한다

## Progress

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. 문제 정의와 평가 기준 | 1/1 | Complete | 2026-12-23 |
| 2. 데이터 선택과 EDA | 1/1 | Complete | 2026-12-23 |
| 3. 분할 설계와 SQL 피처 | 1/1 | Complete | 2026-12-23 |
| 4. Baseline | 1/1 | Complete | 2026-12-23 |
| 5. 모델 | 1/1 | Complete | 2026-12-23 |
| 6. 오경보 분석과 경보 기준 | 1/1 | Complete | 2026-12-23 |
| 7. API와 Docker | 1/1 | Complete | 2026-12-23 |
| 8. Next.js 화면 | 1/1 | Complete | 2026-12-23 |
| 9. README와 포트폴리오 | 1/1 | Complete | 2026-12-23 |
