# 연구: 사기가 난 날에는 정상 거래가 없다

Sparkov 생성기는 사기가 난 날에 그 카드의 정상 거래를 지운다. 이 규칙이 사기 탐지 평가를 얼마나 부풀리는지, 배포된 데이터만으로 고칠 수 있는지 확인한 실험이다.
계획은 [PROTOCOL.md](PROTOCOL.md)에 먼저 적었다.

![모델별로 부풀려진 크기. 최근 하루의 이력이나 거래 순서를 읽을 때만 크다](../reports/study.png)

## 다시 돌리기

```bash
export PYTHONPATH=research
uv run python research/matrix.py 201 202 203 204 205 206 207 208 209 210
uv run python research/summary.py
```

시드 하나에 원본 데이터 생성과 모델 18개 학습이 들어간다. 결과는 `reports/study.json`에 모인다.

## 파일

| 파일 | 하는 일 |
|---|---|
| `worlds.py` | 규칙이 있는 데이터, 없는 데이터, 보정한 데이터를 만든다 |
| `matrix.py` | 피처 3단계와 모델 2개를 세 데이터에서 학습하고 시험한다 |
| `sequence.py` | 직전 거래 10건을 읽는 GRU. PyTorch를 따로 설치해야 한다 |
| `legacy.py` | Kaggle 데이터를 올린 사람이 2020년에 고친 생성기로 데이터를 만든다 |
| `summary.py` | 시드별 결과로 평균과 95% 구간을 구하고 그림을 그린다 |

보정과 삭제 규칙은 `tests/test_worlds.py`에서 확인한다.

## 아직 확인하지 못한 것

Kaggle에 배포된 CSV 파일 자체에서는 이 규칙을 세어 보지 않았다. 같은 규칙이 든 생성기 코드로만 확인했다.
