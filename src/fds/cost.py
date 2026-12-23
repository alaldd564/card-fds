"""혼동행렬에서 총비용과 탐지 지표를 계산한다."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ConfusionMatrix:
    """tp: 잡은 사기, fp: 오경보, fn: 놓친 사기, tn: 통과시킨 정상 거래."""

    tp: int
    fp: int
    fn: int
    tn: int

    def __post_init__(self) -> None:
        counts = (self.tp, self.fp, self.fn, self.tn)
        if min(counts) < 0:
            raise ValueError("건수는 0 이상이어야 합니다")
        if sum(counts) == 0:
            raise ValueError("거래가 한 건도 없습니다")


@dataclass(frozen=True)
class CostAssumption:
    """건당 비용 가정. 단위는 통화만 같으면 된다."""

    missed_fraud: float
    false_alarm: float

    def __post_init__(self) -> None:
        if self.missed_fraud < 0 or self.false_alarm < 0:
            raise ValueError("비용은 0 이상이어야 합니다")


@dataclass(frozen=True)
class Evaluation:
    total_cost: float
    precision: float | None
    recall: float | None
    false_alarm_rate: float | None
    accuracy: float


def _ratio(numerator: int, denominator: int) -> float | None:
    return numerator / denominator if denominator else None


def evaluate(cm: ConfusionMatrix, cost: CostAssumption) -> Evaluation:
    """총비용은 놓친 사기와 오경보만 더한다. 잡은 사기의 조사 비용은 0으로 본다."""
    return Evaluation(
        total_cost=cm.fn * cost.missed_fraud + cm.fp * cost.false_alarm,
        precision=_ratio(cm.tp, cm.tp + cm.fp),
        recall=_ratio(cm.tp, cm.tp + cm.fn),
        false_alarm_rate=_ratio(cm.fp, cm.fp + cm.tn),
        accuracy=(cm.tp + cm.tn) / (cm.tp + cm.fp + cm.fn + cm.tn),
    )
