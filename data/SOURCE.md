# Dataset source

- `flight_dataset.csv`: [Flight Price Prediction, Vivek Sharma, Kaggle](https://www.kaggle.com/datasets/viveksharmar/flight-price-data), version 1, published 2024-06-01.
- License listed by [Kaggle dataset metadata](https://www.kaggle.com/api/v1/datasets/view/viveksharmar/flight-price-data): MIT. The archive contains only the CSV and gives no separate copyright or license file.
- Bundled CSV is unchanged. SHA-256: `03c3fe4d3c4b027f960b34ccc3db6920787ef3581002f2d82bd2dad5cfb81ca1`.
- `model.py` reads `Airline`, `Source`, `Destination`, `Total_Stops`, `Duration_hours`, `Duration_min` and `Price`. The city spellings are kept as published, including `Banglore` and the distinct labels `Delhi` and `New Delhi`.
- Kaggle's metadata for this CSV does not specify a currency. The lab uses INR, following the documented unit of the [matching historical Indian flight-fare training dataset](https://www.kaggle.com/datasets/sakshiidewangan/flight-price-dataset); example rows and prices can be cross-checked in this [Kaggle analysis of the historical dataset](https://www.kaggle.com/code/mragpavank/flight-price-prediction).
