# Phase 1: 문제 정의와 평가 기준 - Context

**Gathered:** 2026-12-23
**Status:** Ready for planning

<domain>
## Phase Boundary

비용 가정과 평가 지표를 정하고 계산하는 함수를 만든다. 데이터와 모델은 다루지 않는다.
</domain>

<decisions>
## Implementation Decisions

- **D-01:** 건당 비용은 사기를 놓치는 쪽이 더 크다고 본다. 금융사가 책임지기 때문이다 (사용자 판단)
- **D-02:** 놓친 사기 300,000원, 오경보 5,000원을 연습용 가정으로 쓴다
- **D-03:** 개발을 먼저 끝내고 개념은 완성 후 함께 공부한다. 모델 A와 B의 비용 비교는 그때 다시 푼다 (사용자 결정, 2026-12-23)

### Claude's Discretion
- 함수 구조와 테스트. 사용자가 구현을 맡겼고 직접 쓸 범위는 진행하며 정한다
</decisions>

<canonical_refs>
## Canonical References

- `docs/problem-definition.md` — 비용 가정, 책임 근거, 지표
</canonical_refs>

<deferred>
## Deferred Ideas

- 거래 금액을 놓친 사기의 비용으로 쓰기 — Phase 6
</deferred>
