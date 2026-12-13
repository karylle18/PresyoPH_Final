import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd

from tools.price_tools import (analyze_price_trend, compare_market_prices, estimate_grocery_cost,
                               get_food_price, get_market_information, prices)

passed = failed = 0


def check(name, condition):
    global passed, failed
    if condition:
        passed += 1
        print("PASS", name)
    else:
        failed += 1
        print("FAIL", name)


def raw_price(commodity, market, month):
    row = prices[(prices.commodity == commodity) & (prices.market == market) & (prices.month == month)
                 & (prices.pricetype == "Retail")]
    return float(row.price.iloc[0])


# 1 Basic price retrieval (compared with the raw CSV)
r = get_food_price("rice", "Bukidnon")
check("1 price lookup is ok", r["status"] == "ok")
check("1 price matches the CSV", r["results"][0]["price_php"] == round(raw_price("Rice (regular, milled)", "Bukidnon", "2026-10"), 2))
check("1 unit and date are reported", r["unit"] == "KG" and r["results"][0]["date"] == "2026-10-15")

# 2 Market information
r = get_market_information("Malaybalay")
check("2 market with no price data is flagged", r["markets"][0]["has_price_data"] is False)
check("2 market with data is flagged", get_market_information("Davao City")["markets"][0]["has_price_data"] is True)

# 3 Comparison between markets
r = compare_market_prices("rice", ["Bukidnon", "Misamis Oriental"])
low, high = raw_price("Rice (regular, milled)", "Bukidnon", "2026-10"), raw_price("Rice (regular, milled)", "Misamis Oriental", "2026-10")
check("3 same month used", r["month_compared"] == "2026-10")
check("3 difference calculated", r["difference_php"] == round(high - low, 2))
check("3 percent difference calculated", r["difference_percent_of_cheapest"] == round((high - low) / low * 100, 1))
r = compare_market_prices("onions", [])
check("3 ranking of all markets", r["n_markets"] > 12 and "lowest_5" in r)

# 4 + 5 Trend and percentage change
r = analyze_price_trend("rice", "Davao City", "2020", "2026")
start, end = raw_price("Rice (regular, milled)", "Davao City", "2020-01"), raw_price("Rice (regular, milled)", "Davao City", "2026-10")
check("4 trend direction", r["direction"] == "increased")
check("5 percent change correct", r["change_percent"] == round((end - start) / start * 100, 1))
check("5 absolute change correct", r["change_php"] == round(end - start, 2))
check("5 min <= average <= max", r["lowest"]["price_php"] <= r["average_php"] <= r["highest"]["price_php"])

# 6 Grocery basket
r = estimate_grocery_cost(["rice", "chicken", "tomatoes"], [5, 2, 1], "Davao City")
expected = 5 * raw_price("Rice (regular, milled)", "Davao City", "2026-10") + 2 * raw_price("Meat (chicken, whole)", "Davao City", "2026-10") + raw_price("Tomatoes", "Davao City", "2026-10")
check("6 basket total correct", abs(r["estimated_total_php"] - round(expected, 2)) < 0.02)
check("6 basket says it is an estimate", "ESTIMATE" in r["note"])

# 10 Missing / unavailable data
r = estimate_grocery_cost(["rice", "eggs", "caviar"], [1, 1, 1], "Davao City")
check("10 eggs (per unit) not converted to kg", any(u["item"] == "Eggs" for u in r["unavailable"]))
check("10 unknown food not invented", any(u["item"] == "caviar" for u in r["unavailable"]))
check("10 partial total is warned", "does NOT include" in r["warning"])
check("10 unknown place", get_food_price("rice", "Atlantis")["status"] == "not_found")
check("10 unknown commodity", get_food_price("caviar")["status"] == "not_found")
check("10 basket needs a place", estimate_grocery_cost(["rice"], [1], "")["status"] == "need_location")
check("10 ambiguous place", estimate_grocery_cost(["rice"], [1], "Davao")["status"] == "choose_market")
check("10 corn missing in one place", compare_market_prices("corn", ["Bukidnon", "Misamis Oriental"])["status"] == "no_data")
check("10 wholesale after 2020 not available", get_food_price("rice", "Davao City", "2024-01", "Wholesale")["status"] == "no_data")

# 11 Dates outside coverage
check("11 date before dataset", get_food_price("rice", "Davao City", "1999-05")["status"] == "no_data")
check("11 date after dataset", get_food_price("rice", "Davao City", "2030")["status"] == "no_data")
check("11 trend after dataset", analyze_price_trend("rice", "Davao City", "2030", "2031")["status"] == "no_data")
check("11 bad date text", get_food_price("rice", "Davao City", "last year")["status"] == "error")

# Result size limit used by the workflow
check("tool results stay under 4000 characters", all(len(str(x)) < 4000 for x in [
    get_food_price("rice"), get_food_price(""), compare_market_prices("rice", []),
    analyze_price_trend("rice", "Metro Manila")]))

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
