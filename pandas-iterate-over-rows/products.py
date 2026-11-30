# %%
import pandas as pd

# %% Get the cumulative sum with .itertuples()
products = pd.read_csv("resources/products.csv")

cumulative_sum = []

for product in products.itertuples():
    income = product.sales * product.unit_price
    if cumulative_sum:
        cumulative_sum.append(cumulative_sum[-1] + income)
    else:
        cumulative_sum.append(income)

products = products.assign(cumulative_income=cumulative_sum)

# %% To get cumulative sum, instead of looping, you can create intermediate
# columns and use .cumsum()
products = (
    pd.read_csv("resources/products.csv")
    .assign(
        income=lambda df: df["sales"] * df["unit_price"],
        cumulatative_income=lambda df: df["income"].cumsum(),
    )
    .drop(columns="income")
)

# Empty-result and failure-path notes:
# - Empty input (0-row CSV with headers): line 7 keeps `cumulative_sum = []`,
#   line 9 executes 0 iterations, and line 16 / lines 20-27 yield an empty
#   DataFrame with the cumulative income column attached.
# - Missing column (`sales` or `unit_price`): line 10 (`product.sales *
#   product.unit_price`) raises `AttributeError` before `cumulative_sum` appends.
# - Missing CSV file: line 5 (`pd.read_csv("resources/products.csv")`) raises
#   `FileNotFoundError`.
