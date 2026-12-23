<!-- GSD:project-start source:PROJECT.md -->

## Project

**카드 이상거래탐지 (card-fraud-detection)**

카드 거래 한 건을 넣으면 위험 점수와 의심 사유를 돌려주는 API와, 심사 담당자가 그 결과를 보고 판단하는 화면 한 장이다.
금융 데이터를 직접 다뤄봤다는 증거로 쓰는 개인 포트폴리오 프로젝트다.

**Core Value:** 점수가 왜 그렇게 나왔고 경보 기준을 왜 그 값으로 정했는지, 만든 사람이 비용과 데이터로 설명할 수 있다.

### Constraints

- **진행 방식**: 단계마다 작게 끝내고 범위가 커지면 멈춰서 2차로 미룰지 묻는다 — 끝까지 완성하는 것이 목표
- **승인**: 스택 변경, 구조 변경, 삭제는 실행 전에 승인받는다
- **비밀값**: `.env.local`에만 두고 커밋하지 않는다
- **데이터**: 원본 데이터는 커밋하지 않고 출처와 받는 방법만 적는다 — 라이선스와 용량
- **학습**: 기본 구현은 Claude가 한다. 직접 쓸 부분은 단계마다 대화로 정한다 — 면접에서 스스로 설명할 수 있어야 한다
- **검증**: 수치가 너무 좋으면 누수부터 의심한다

<!-- GSD:project-end -->

<!-- GSD:stack-start source:STACK.md -->

## Technology Stack

Technology stack not yet documented. Will populate after codebase mapping or first phase.
<!-- GSD:stack-end -->

<!-- GSD:conventions-start source:CONVENTIONS.md -->

## Conventions

Conventions not yet established. Will populate as patterns emerge during development.
<!-- GSD:conventions-end -->

<!-- GSD:architecture-start source:ARCHITECTURE.md -->

## Architecture

Architecture not yet mapped. Follow existing patterns found in the codebase.
<!-- GSD:architecture-end -->

<!-- GSD:skills-start source:skills/ -->

## Project Skills

No project skills found. Add skills to any of: `.claude/skills/`, `.agents/skills/`, `.cursor/skills/`, `.github/skills/`, or `.codex/skills/` with a `SKILL.md` index file.
<!-- GSD:skills-end -->

<!-- GSD:workflow-start source:GSD defaults -->

## GSD Workflow Enforcement

Before using Edit, Write, or other file-changing tools, start work through a GSD command so planning artifacts and execution context stay in sync.

Use these entry points:

- `/gsd-quick` for small fixes, doc updates, and ad-hoc tasks
- `/gsd-debug` for investigation and bug fixing
- `/gsd-execute-phase` for planned phase work

Do not make direct repo edits outside a GSD workflow unless the user explicitly asks to bypass it.
<!-- GSD:workflow-end -->

<!-- GSD:profile-start -->

## Developer Profile

> Profile not yet configured. Run `/gsd-profile-user` to generate your developer profile.
> This section is managed by `generate-claude-profile` -- do not edit manually.
<!-- GSD:profile-end -->
