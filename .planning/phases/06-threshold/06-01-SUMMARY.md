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
- 첫 사기 재현율은 91%로 전체 재현율보다 낮음
- 테스트 정밀도가 검증보다 5%p 낮고 원인은 확인하지 않음
- 기여도는 모델의 판단 근거이지 사기의 원인이 아님
