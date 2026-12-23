---
phase: 05-model
plan: 01
requirements-completed: [MODL-01, MODL-02]
completed: 2026-12-23
status: complete
---

# Phase 5 Summary

**같은 조건에서 baseline보다 나은지, 수치가 믿을 만한지 확인한다**

## 한 일
- LightGBM 학습 구현
- 라벨 섞기와 피처 하나씩 제거로 누수 점검
- 성능이 높은 이유를 생성기 규칙과 연결

## 확인
- scripts/compare_model.py 실행 결과가 문서 표와 같음
- 평균 예측값과 실제 사기 비율이 가까움

## 남긴 판단과 한계
- 라벨 섞기는 한 번만 했음
- 합성 데이터의 쉬움이 수치를 높였으므로 실제 성능으로 말하지 않음
