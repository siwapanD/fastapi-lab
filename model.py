"""A median regressor: learn one typical price per airline and stop count."""
import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

DATA = Path(__file__).with_name('fares.csv')


def fit(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row['Airline'], int(row['Total_Stops'])].append(int(row['Price']))
    return {key: (median(prices), len(prices)) for key, prices in groups.items()}


with DATA.open(encoding='utf-8', newline='') as f:
    rows = list(csv.DictReader(f))

# Keep June entirely out of training. Do not give the model Price at prediction time.
model = fit(r for r in rows if int(r['Month']) < 6)

if __name__ == '__main__':
    test = [r for r in rows if int(r['Month']) == 6]
    errors = [abs(int(r['Price']) - model[r['Airline'], int(r['Total_Stops'])][0]) for r in test]
    print(f'Train: {len(rows)-len(test)} | June test: {len(test)} | MAE: {mean(errors):,.2f} price units')
    print(model)
