answers = [0, 0, 0, 1, 0, 0, 0, 0, 1, 0]
alarms  = [0, 0, 1, 1, 0, 0, 0, 0, 0, 0]

caught = 0
false_alarm = 0
missed = 0
passed = 0

for answer, alarm in zip(answers, alarms):
    if answer == 1 and alarm == 1:
        caught = caught + 1
    elif answer == 0 and alarm == 1:
        false_alarm = false_alarm + 1
    elif answer == 1 and alarm == 0:
        missed = missed + 1
    else:
        passed = passed + 1

print("재현율", caught / (caught + missed))
print("정밀도", caught / (caught + false_alarm))
print("정확도", (caught + passed) / len(answers))
