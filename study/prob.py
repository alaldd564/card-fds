from statistics import mean, median

amounts = [12, 15, 11, 14, 900]
print("평균", mean(amounts))
print("중앙값", median(amounts))

for p in [0.01, 0.02, 0.05]:
    skip = p * 300000
    call = (1 - p) * 5000
    print(p, "넘어가면", round(skip), "전화하면", round(call))
