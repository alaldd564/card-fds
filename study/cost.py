miss_cost = 300000
alarm_cost = 5000

def total_cost(miss, alarm):
    return miss * miss_cost + alarm * alarm_cost

print(total_cost(20, 999))
print(total_cost(10, 2997))
