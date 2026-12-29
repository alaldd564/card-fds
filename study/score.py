import numpy as np
from sklearn.metrics import average_precision_score

MISS_COST = 300_000
ALARM_COST = 5_000

def report(name, answer, score, threshold):
    answer = np.asarray(answer) == 1
    alarm = np.asarray(score) >= threshold
    caught = (alarm & answer).sum()
    false_alarm = (alarm & ~answer).sum()
    missed = (~alarm & answer).sum()
    cost = missed * MISS_COST + false_alarm * ALARM_COST
    print(f"{name}: PR-AUC {average_precision_score(answer, score):.3f}, "
          f"재현율 {caught / answer.sum():.1%}, 정밀도 {caught / max(alarm.sum(), 1):.1%}, "
          f"놓침 {missed}, 오경보 {false_alarm:,}, 비용 {cost / 10_000:,.0f}만 원")
    return cost

def best_threshold(answer, score):
    order = np.argsort(-np.asarray(score), kind="stable")
    answer, score = np.asarray(answer)[order], np.asarray(score)[order]
    caught = np.cumsum(answer)
    false_alarm = np.cumsum(1 - answer)
    cost = (answer.sum() - caught) * MISS_COST + false_alarm * ALARM_COST
    last = np.append(score[1:] != score[:-1], True)
    cost = np.where(last, cost, np.inf)
    return score[np.argmin(cost)]
