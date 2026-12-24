# 카드 이상거래탐지

카드 거래가 사기일 확률과 의심 사유를 알려 주는 API와, 심사 담당자가 경보를 확인하는 화면이다.
경보 기준은 정확도가 아니라 **놓친 사기와 오경보의 비용**으로 정했다.

![심사 화면. 왼쪽은 경보 목록, 오른쪽은 고른 거래의 확률, 카드의 한 달 거래, 의심 사유](docs/images/review-desktop.png)

[휴대폰 화면](docs/images/review-mobile.png)

## 결과

합성 데이터의 마지막 3개월(261,635건, 사기 1,336건)을 테스트로 썼다.

| 지표 | 테스트 결과 |
|---|---|
| 재현율(사기 중 잡은 비율) | 97.7% |
| 정밀도(경보 중 진짜 사기) | 43.7% |
| PR-AUC | 0.955 |

같은 검증 구간에서 비교한 총비용은 단순 규칙 1억 4,128만 원, 로지스틱 회귀 9,041만 원, LightGBM 1,288만 원이다.
비용은 놓친 사기 30만 원, 오경보 5천 원이라는 **연습용 가정**으로 계산했다.

**공개된 Sparkov 데이터의 결함은 이 수치에 들어 있지 않다.** 공개 데이터는 사기가 난 날의 정상 거래를 지워서 점수를 부풀린다. 여기서는 그 규칙을 없앤 데이터로 학습하고 평가했다.
주인이 같은 날 먼저 카드를 쓴 사기도 검증 구간에서 98.1%를 잡는다. 그렇지 않은 사기는 98.2%다. [확인 과정](docs/models.md)

**이 수치를 실제 카드사 성능으로 읽으면 안 된다.** 합성 데이터는 사기 유형이 단순해서 맞히기 쉽다. 이유와 점검 과정은 [모델 문서](docs/models.md)에 있다.

## 실행

Docker만 있으면 된다. 학습된 모델과 데모 데이터가 저장소에 들어 있다.

```bash
docker compose up --build
```

- 화면: http://localhost:3000
- API 문서: http://localhost:8000/docs

### Docker 없이

[uv](https://docs.astral.sh/uv/)와 Node.js 22가 필요하다. 터미널 두 개를 쓴다.

```bash
uv sync
uv run uvicorn fds.api:app --port 8000
```

```bash
cd frontend
npm ci
npm run dev
```

### 데이터부터 다시 만들기

```bash
uv run python scripts/generate_data.py
uv run python -m fds.load
uv run python scripts/compare_baselines.py
uv run python scripts/compare_model.py
uv run python scripts/train_final.py
uv run python scripts/analyze_errors.py
uv run python scripts/monitor.py
uv run python scripts/build_demo.py
```

### 검사

```bash
uv run ruff check . && uv run pytest
cd frontend && npm run lint && npm run typecheck && npm test
```

화면과 API를 띄워 두고 `cd frontend && npm run e2e`를 실행하면 Chrome으로 화면 동작을 확인한다. GitHub Actions에서도 Docker로 띄운 화면에 같은 검사를 한다.

## 어떻게 동작하나

```mermaid
flowchart LR
  A[합성 거래 생성] --> B[DuckDB SQL 피처]
  B --> C[LightGBM 학습]
  C --> D[비용으로 경보 기준 결정]
  D --> E[FastAPI 점수 API]
  B --> E
  E --> F[Next.js 심사 화면]
```

- **시간 순서로 나눴다.** 과거로 학습하고 미래로 시험한다. 이력 피처는 거래 1초 전까지만 본다.
- **학습과 API가 같은 SQL을 쓴다.** 두 곳의 계산이 어긋나는 사고를 막는다.
- **좋은 수치를 의심했다.** 그 과정에서 생성기 버그 두 개와 모델이 외운 비현실적인 규칙 하나를 찾아 고쳤다. [과정](docs/data.md)

## 이어서 한 연구

생성기의 비현실적인 규칙 하나가 평가 점수를 얼마나 부풀리는지 시드 10개로 실험했다.
위 결과의 최종 모델과는 별개의 실험이다. 원래 데이터로 평가한 PR-AUC 0.968은 규칙을 없앤 시험에서 0.926으로 떨어졌다. 생성기를 다시 돌리지 않고 데이터를 보정하는 방법도 확인했다.
Kaggle에 배포된 파일에도 같은 규칙이 있었고, 보정한 시험에서 PR-AUC가 0.959에서 0.908로 떨어졌다. 다른 공개 데이터 7종도 점검했지만 같은 결함은 나오지 않았다(PaySim은 점검할 수 없었다).
기존 논문의 공개 코드로 모델 순위도 다시 매겼다. 원본에서 LightGBM과 비슷하던 LSTM이 보정한 시험에서는 0.974에서 0.775로 떨어져 랜덤 포레스트보다 낮아졌다. [실험](research/README.md)

## 한계

- 합성 데이터다. 실제 거래에서 검증하지 않았다.
- 데이터 문제를 고친 뒤 테스트를 한 번 더 평가했다. 모델 설정과 피처는 바꾸지 않았다.
- 거래가 늘어난 12월에는 정밀도가 27.2%로 떨어졌다. [월별 모니터링](reports/monitoring.md)이 입력 변화와 정밀도 하락을 잡아내지만, 저장된 데이터로 돌리는 리포트이고 자동 알림은 없다.
- 사기 한 건의 손실을 거래 금액과 상관없이 30만 원으로 고정했다.
- 로그인, 실시간 처리, LLM 설명은 1차 범위에 없다.

## 문서

| 문서 | 내용 |
|---|---|
| [문제 정의](docs/problem-definition.md) | 비용 가정, 지표, 금융사 책임 |
| [데이터](docs/data.md) | 출처, 라이선스, 찾아서 고친 문제 |
| [분할과 피처](docs/split-and-features.md) | 시간 분할, 누수 방지 |
| [모델과 경보 기준](docs/models.md) | 비교, 기준값, 오류 분석, 테스트 |
| [API](docs/api.md) | 주소와 예시 |
| [심사 화면](docs/screen.md) | 디자인 방향과 이유 |
| [공부 질문](docs/study-guide.md) | 단계별로 스스로 설명해 볼 질문 |
| [포트폴리오 카드](docs/portfolio-card.md) | 다섯 항목 요약 |

## 데이터 출처와 개발 방식

[Sparkov Data Generation](https://github.com/namebrandon/Sparkov_Data_Generation)(MIT, Brandon Harris)으로 만든 합성 데이터다. 실제 고객 정보는 없다.

1차 구현은 AI 코딩 도구 Claude Code로 했다.
