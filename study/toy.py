import csv
import random

random.seed(42)
rows = []

for card in range(1, 51):
    usual = random.uniform(10, 60)
    for day in range(1, 91):
        for _ in range(random.randint(0, 3)):
            hour = random.randint(8, 22)
            amount = round(random.gauss(usual, usual * 0.3), 2)
            rows.append([card, day, hour, max(amount, 1), 0])
    if random.random() < 0.4:
        day = random.randint(1, 90)
        for _ in range(3):
            hour = random.choice([22, 23, 0, 1, 2, 3])
            rows.append([card, day, hour, round(random.gauss(900, 80), 2), 1])

with open("toy.csv", "w", newline="") as file:
    writer = csv.writer(file)
    writer.writerow(["card", "day", "hour", "amount", "is_fraud"])
    writer.writerows(rows)

print(len(rows), "건,", "사기", sum(row[4] for row in rows), "건")
