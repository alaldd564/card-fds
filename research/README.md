# 연구: 사기가 난 날에는 정상 거래가 없다

Sparkov 생성기는 사기가 난 날에 그 카드의 정상 거래를 지운다. 이 규칙이 사기 탐지 평가를 얼마나 부풀리는지, 배포된 데이터만으로 고칠 수 있는지 확인한 실험이다.
계획은 [PROTOCOL.md](PROTOCOL.md)에 먼저 적었다.

![모델별로 부풀려진 크기. 최근 하루의 이력이나 거래 순서를 읽을 때만 크다](../reports/study.png)

## 결과

| 실험 | 시드 | 원래 데이터로 시험 | 규칙을 없앤 시험 | 보정해서 학습 |
|---|---|---|---|---|
| LightGBM | 10개 | 0.968 | 0.926 | 0.947 |
| GRU | 5개 | 0.899 | 0.741 | 0.800 |
| LightGBM, 2020년 생성기 코드 | 3개 | 0.967 | 0.931 | 0.950 |

값은 PR-AUC 평균이다. 앞의 두 열은 원래 데이터로 학습했고, 마지막 열은 규칙을 없앤 데이터로 시험했다. GRU는 시드마다 차이가 커서 보정 효과를 단정할 수 없다. 95% 구간은 `reports/study.json`에 있다.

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
| `published.py` | Kaggle 배포 파일에서 규칙을 세고 보정 전후의 점수를 비교한다 |
| `summary.py` | 시드별 결과로 평균과 95% 구간을 구하고 그림을 그린다 |

보정과 삭제 규칙은 `tests/test_worlds.py`에서 확인한다.

## Kaggle 배포 파일

[Kaggle 데이터](https://www.kaggle.com/datasets/kartik2112/fraud-detection)에서도 사기가 난 1,930일 중 정상 거래가 있는 날이 0일이었다.
날짜는 `unix_time`으로 셌다. `trans_date_trans_time`은 연도를 옮기면서 2012년 2월 29일이 28일과 겹쳐, 한 날이 섞인 것처럼 보인다.

원본으로 학습한 LightGBM을 `fraudTest.csv`로 시험하면 PR-AUC가 0.959다. 같은 파일을 보정해서 시험하면 0.908이다(차이 0.051, 카드 부트스트랩 95% 구간 0.041~0.064).
보정해서 학습하고 시험하면 0.935다. 규칙이 없는 정답 데이터가 없어서 보정한 파일로 대신 시험했다.

파일은 저장소에 넣지 않았다. 직접 받아서 돌린다.

```bash
uv run python research/published.py DIR
```
