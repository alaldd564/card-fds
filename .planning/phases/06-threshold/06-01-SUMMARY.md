---
phase: 06-threshold
plan: 01
requirements-completed: [ALRT-01, ALRT-02, ALRT-03]
completed: 2026-12-23
status: complete
---

# Phase 6 Summary

**비용으로 경보 기준을 정하고 틀린 사례를 이해한다**

## 한 일
- 최종 모델과 기준값 저장
- 오경보와 놓친 사기를 금액, 시간대, 업종, 사기 순서로 분석
- SHAP 값으로 의심 사유 문장 생성
- 테스트 구간 평가

## 확인
- pytest 32개 통과
- final_test.py를 다시 실행하면 멈춤

## 남긴 판단과 한계
- Phase 7에서 데이터의 비현실적인 규칙을 찾아 고치고 다시 학습, 평가함. 테스트 평가는 모두 두 번. 과정은 docs/models.md와 docs/data.md
- 첫 사기 재현율(검증 89.5%)은 전체 재현율보다 낮음
- 테스트 정밀도는 12월에 27%로 떨어짐. 월별 감시는 2차 목표(MONI-01)
- 기여도는 모델의 판단 근거이지 사기의 원인이 아님
