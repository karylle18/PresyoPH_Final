import pandas as pd

prices = pd.read_csv("data/raw/wfp_food_prices_phl.csv")
markets = pd.read_csv("data/raw/wfp_markets_phl.csv")
print("Prices rows:", len(prices), "| Markets rows:", len(markets))

assert markets["market_id"].is_unique, "market_id is duplicated in the markets file"

unmatched = set(prices["market_id"]) - set(markets["market_id"])
assert not unmatched, f"Prices use market_ids missing from the markets file: {unmatched}"

assert prices["currency"].nunique() == 1, "More than one currency found"

before = len(prices)
prices = prices.drop_duplicates()
print("Duplicate rows removed:", before - len(prices))

prices = prices.drop(columns=["market", "admin1", "admin2", "latitude", "longitude",
                              "commodity_id", "usdprice"])
market_info = markets[["market_id", "market", "admin1", "admin2", "latitude", "longitude"]]

joined = prices.merge(market_info, on="market_id", how="left", validate="many_to_one")
assert joined["market"].notna().all(), "Some price rows did not match a market"
assert joined["latitude"].notna().all(), "Some markets have no coordinates"

columns = ["date", "market_id", "market", "admin1", "admin2", "latitude", "longitude",
           "category", "commodity", "unit", "pricetype", "priceflag", "currency", "price"]
joined = joined[columns].sort_values(["date", "market", "commodity", "pricetype"])

joined.to_csv("data/prices.csv", index=False)
markets.to_csv("data/markets.csv", index=False)

print("Saved data/prices.csv:", joined.shape)
print("Saved data/markets.csv:", markets.shape)
print("Dates:", joined["date"].min(), "to", joined["date"].max())
print("Markets with prices:", joined["market_id"].nunique(), "of", len(markets))
