---
phase: 03-split-features
plan: 01
requirements-completed: [FEAT-01, FEAT-02, FEAT-03]
completed: 2026-12-23
status: complete
---

# Phase 3 Summary

**미래 정보가 섞이지 않는 학습 데이터를 만든다**

## 한 일
- DuckDB 윈도 함수로 카드 이력 피처 작성
- 학습, 검증, 테스트를 시간 순서로 분리
- 누수 테스트 작성

## 확인
- pytest 20개 통과
- 실제 데이터에서 구간별 시작과 끝이 겹치지 않음

## 남긴 판단과 한계
- 과거 사기 여부는 피처로 쓰지 않음
- 거리 피처는 정상과 사기의 평균이 거의 같음
