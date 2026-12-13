"""The five dataset tools. Each one reads data/prices.csv or data/markets.csv and
returns a small dictionary (the model turns it into a friendly answer).

Every tool calculates from the real data. If something is missing, the tool says so
instead of guessing.
"""

import re
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data"
prices = pd.read_csv(DATA / "prices.csv", parse_dates=["date"])
markets = pd.read_csv(DATA / "markets.csv")
prices["month"] = prices["date"].dt.strftime("%Y-%m")  # e.g. "2026-10", easy to compare

FIRST_MONTH = prices["month"].min()
LAST_MONTH = prices["month"].max()
COVERAGE = f"{FIRST_MONTH} to {LAST_MONTH}"
NOTE = (f"Recorded historical prices (WFP/PSA data covering {COVERAGE}), not live prices. "
        "Only an estimate of what shoppers paid in that month.")
MAX_ROWS = 12  # keep results small

# Everyday words -> the exact commodity name used in the dataset.
COMMODITY_WORDS = {
    "rice": "Rice (regular, milled)",
    "regular rice": "Rice (regular, milled)",
    "well milled rice": "Rice (well milled)",
    "special rice": "Rice (special)",
    "chicken": "Meat (chicken, whole)",
    "pork": "Meat (pork)",
    "beef": "Meat (beef)",
    "corn": "Maize (yellow)",
    "maize": "Maize (yellow)",
    "onion": "Onions (red)",
    "onions": "Onions (red)",
    "tomato": "Tomatoes",
    "egg": "Eggs",
    "potato": "Potatoes (Irish)",
    "potatoes": "Potatoes (Irish)",
    "carrot": "Carrots",
    "eggplant": "Eggplants",
    "bangus": "Fish (milkfish)",
    "milkfish": "Fish (milkfish)",
    "tilapia": "Fish (tilapia)",
    "galunggong": "Fish (roundscad)",
}

# Region names people use -> the region names used in the dataset.
REGION_WORDS = {
    "ncr": "National Capital region",
    "national capital region": "National Capital region",
    "ilocos region": "Region I",
    "cagayan valley": "Region II",
    "central luzon": "Region III",
    "calabarzon": "Region IV-A",
    "mimaropa": "Region IV-B",
    "bicol": "Region V",
    "bicol region": "Region V",
    "western visayas": "Region VI",
    "central visayas": "Region VII",
    "eastern visayas": "Region VIII",
    "zamboanga peninsula": "Region IX",
    "northern mindanao": "Region X",
    "davao region": "Region XI",
    "soccsksargen": "Region XII",
    "caraga": "Region XIII",
    "barmm": "Autonomous region in Muslim Mindanao",
    "armm": "Autonomous region in Muslim Mindanao",
    "car": "Cordillera Administrative region",
    "cordillera": "Cordillera Administrative region",
}


# ---------- small helpers ----------

def find_commodity(text):
    """Return (exact_name, None) or (None, problem_dictionary)."""
    word = text.strip().lower()
    if word in COMMODITY_WORDS:
        return COMMODITY_WORDS[word], None
    names = sorted(prices["commodity"].unique())
    for name in names:
        if name.lower() == word:
            return name, None
    matches = [name for name in names if word in name.lower()]
    if len(matches) == 1:
        return matches[0], None
    if len(matches) > 1:
        return None, {"status": "ambiguous", "detail": f"'{text}' matches several commodities. Ask the user which one.",
                      "options": matches[:12]}
    return None, {"status": "not_found", "detail": f"'{text}' is not in the dataset. Use get_food_price with an empty commodity to list what is available."}


def find_markets(place):
    """Return the rows of markets.csv that match a market, province or region name."""
    word = place.strip().lower()
    if not word:
        return markets.iloc[0:0]
    for column in ["market", "admin2", "admin1"]:      # exact matches first
        hit = markets[markets[column].str.lower() == word]
        if len(hit):
            return hit
    if word in REGION_WORDS:
        return markets[markets["admin1"] == REGION_WORDS[word]]
    for column in ["market", "admin2", "admin1"]:      # then partial matches
        hit = markets[markets[column].str.lower().str.contains(word, regex=False)]
        if len(hit):
            return hit
    return markets.iloc[0:0]


def to_month(text, end=False):
    """'2024' or '2024-05' -> '2024-05'. A bare year means January (or December if end=True)."""
    text = text.strip()
    if not re.fullmatch(r"\d{4}(-\d{2})?", text):
        raise ValueError(f"'{text}' is not a valid date. Use YYYY or YYYY-MM, for example 2024 or 2024-05.")
    if len(text) == 4:
        text += "-12" if end else "-01"
    if not "01" <= text[5:7] <= "12":
        raise ValueError(f"'{text}' is not a valid month.")
    return text


def outside_coverage(month):
    return month < FIRST_MONTH or month > LAST_MONTH


def coverage_message(month):
    return {"status": "no_data",
            "detail": f"No data for {month}. The dataset only covers {COVERAGE}.",
            "dataset_coverage": COVERAGE}


def row_info(r):
    return {"market": r.market, "province": r.admin2, "region": r.admin1,
            "date": f"{r.date:%Y-%m-%d}", "price_php": round(float(r.price), 2)}


def summarize(rows):
    """Turn many rows into a short summary (all rows if there are only a few)."""
    rows = rows.sort_values("price")
    info = [row_info(r) for r in rows.itertuples()]
    if len(info) <= MAX_ROWS:
        return {"results": info}
    return {"n_markets": len(info), "lowest_5": info[:5], "highest_5": info[-5:],
            "average_price_php": round(float(rows["price"].mean()), 2)}


def pick_rows(name, pricetype):
    return prices[(prices["commodity"] == name) & (prices["pricetype"] == pricetype)]


def one_market(location):
    """Return (market_row, None) if the place is exactly one market, else (None, problem)."""
    if not location.strip():
        return None, {"status": "need_location", "detail": "Ask the user which market, province or city to use."}
    found = find_markets(location)
    if found.empty:
        return None, {"status": "not_found", "detail": f"No market, province or region matches '{location}'."}
    if len(found) > 1:
        return None, {"status": "choose_market", "detail": f"'{location}' matches several markets. Ask the user to pick one.",
                      "options": found["market"].tolist()[:12]}
    return found.iloc[0], None


# ---------- tool 1 ----------

def get_food_price(commodity="", location="", date="", pricetype="Retail"):
    """Recorded price(s) of one commodity, optionally for a place and a month."""
    try:
        month = to_month(date) if date.strip() else None
        if month and outside_coverage(month):
            return coverage_message(month)
        if not commodity.strip():  # no commodity: list what exists
            found = prices[prices["month"] >= "2026-01"]
            if location.strip():
                ids = find_markets(location)["market_id"]
                found = found[found["market_id"].isin(ids)]
            names = found.groupby("commodity")["unit"].first()
            return {"status": "ok", "detail": "Commodities with records in 2026 (name and unit).",
                    "commodities": [f"{n} ({u})" for n, u in names.items()]}
        name, problem = find_commodity(commodity)
        if problem:
            return problem

        rows = pick_rows(name, pricetype)
        if location.strip():
            found = find_markets(location)
            if found.empty:
                return {"status": "not_found", "detail": f"No market, province or region matches '{location}'."}
            rows = rows[rows["market_id"].isin(found["market_id"])]
        if month:
            rows = rows[rows["month"] == month]
        elif len(rows):
            rows = rows[rows["date"] == rows["date"].max()]  # newest month for this selection
        if rows.empty:
            others = sorted(prices[prices["commodity"] == name]["pricetype"].unique())
            return {"status": "no_data", "commodity": name,
                    "detail": f"No {pricetype} price found for {name} with these filters.",
                    "price_types_that_exist_for_this_commodity": others,
                    "dataset_coverage": COVERAGE}
        result = {"status": "ok", "commodity": name, "unit": rows["unit"].iloc[0], "currency": "PHP",
                  "price_type": pricetype, "note": NOTE}
        result.update(summarize(rows))
        if rows["month"].max() < LAST_MONTH:
            result["warning"] = (f"This is the newest record for this selection ({rows['month'].max()}), "
                                 f"older than the dataset's latest month ({LAST_MONTH}).")
        return result
    except ValueError as error:
        return {"status": "error", "detail": str(error)}


# ---------- tool 2 ----------

def compare_market_prices(commodity, locations=None, date="", pricetype="Retail"):
    """Compare one commodity across places in the SAME month. No places = all markets."""
    try:
        locations = locations or []
        name, problem = find_commodity(commodity)
        if problem:
            return problem
        rows = pick_rows(name, pricetype)

        place_ids = {}  # place the user named -> list of market ids
        unknown = []
        for place in locations:
            found = find_markets(place)
            if found.empty:
                unknown.append(place)
            else:
                place_ids[place] = list(found["market_id"])
        if locations and not place_ids:
            return {"status": "not_found", "detail": f"No market, province or region matches: {', '.join(unknown)}."}

        if date.strip():
            month = to_month(date)
            if outside_coverage(month):
                return coverage_message(month)
        elif place_ids:
            # Latest month in which every named place has at least one record.
            month_sets = [set(rows[rows["market_id"].isin(ids)]["month"]) for ids in place_ids.values()]
            common = set.intersection(*month_sets)
            month = max(common) if common else None
        else:
            month = rows["month"].max() if len(rows) else None
        if month is None:
            latest = {place: (rows[rows["market_id"].isin(ids)]["month"].max() if rows["market_id"].isin(ids).any() else "no records")
                      for place, ids in place_ids.items()}
            return {"status": "no_data", "commodity": name, "dataset_coverage": COVERAGE,
                    "detail": "These places have no month in common with a recorded price for this commodity.",
                    "latest_record_per_place": latest}

        rows = rows[rows["month"] == month]
        if place_ids:
            all_ids = [i for ids in place_ids.values() for i in ids]
            rows = rows[rows["market_id"].isin(all_ids)]
        if rows.empty:
            return {"status": "no_data", "commodity": name, "detail": f"No {pricetype} prices for {name} in {month}.",
                    "dataset_coverage": COVERAGE}

        result = {"status": "ok", "commodity": name, "unit": rows["unit"].iloc[0], "currency": "PHP",
                  "price_type": pricetype, "month_compared": month, "note": NOTE}
        result.update(summarize(rows))
        if unknown:
            result["places_not_found"] = unknown
        if len(rows) >= 2:
            low = rows.loc[rows["price"].idxmin()]
            high = rows.loc[rows["price"].idxmax()]
            difference = float(high["price"] - low["price"])
            result["cheapest"] = f"{low['market']} (PHP {low['price']:.2f})"
            result["most_expensive"] = f"{high['market']} (PHP {high['price']:.2f})"
            result["difference_php"] = round(difference, 2)
            result["difference_percent_of_cheapest"] = round(difference / float(low["price"]) * 100, 1)
        else:
            result["warning"] = "Only one market has a record, so there is nothing to compare."
        return result
    except ValueError as error:
        return {"status": "error", "detail": str(error)}


# ---------- tool 3 ----------

def analyze_price_trend(commodity, location, start_date="", end_date="", pricetype="Retail"):
    """How a price changed in ONE market between two months or years."""
    try:
        name, problem = find_commodity(commodity)
        if problem:
            return problem
        market_row, problem = one_market(location)
        if problem:
            return problem
        start = to_month(start_date) if start_date.strip() else FIRST_MONTH
        end = to_month(end_date, end=True) if end_date.strip() else LAST_MONTH
        if start > end:
            return {"status": "error", "detail": "The start date is after the end date."}
        if start > LAST_MONTH or end < FIRST_MONTH:
            return coverage_message(f"{start} to {end}")

        everything = pick_rows(name, pricetype)
        everything = everything[everything["market_id"] == market_row["market_id"]]
        rows = everything[(everything["month"] >= start) & (everything["month"] <= end)].sort_values("date")
        if rows.empty:
            available = (f"{everything['month'].min()} to {everything['month'].max()}" if len(everything) else "none")
            return {"status": "no_data", "commodity": name, "market": market_row["market"],
                    "detail": f"No {pricetype} records for {name} in {market_row['market']} between {start} and {end}.",
                    "records_available_for_this_market": available}
        if len(rows) < 2:
            return {"status": "no_data", "detail": "Only one record in this period, so a change cannot be calculated.",
                    "record": row_info(next(rows.itertuples()))}

        first, last = rows.iloc[0], rows.iloc[-1]
        change = float(last["price"] - first["price"])
        percent = change / float(first["price"]) * 100
        cheapest, dearest = rows.loc[rows["price"].idxmin()], rows.loc[rows["price"].idxmax()]
        expected = (last["date"].year - first["date"].year) * 12 + last["date"].month - first["date"].month + 1
        yearly = rows.groupby(rows["date"].dt.year)["price"].mean().round(2)

        result = {
            "status": "ok", "commodity": name, "market": market_row["market"], "unit": rows["unit"].iloc[0],
            "currency": "PHP", "price_type": pricetype,
            "first_record": {"date": f"{first['date']:%Y-%m-%d}", "price_php": round(float(first["price"]), 2)},
            "last_record": {"date": f"{last['date']:%Y-%m-%d}", "price_php": round(float(last["price"]), 2)},
            "change_php": round(change, 2), "change_percent": round(percent, 1),
            "direction": "about the same" if abs(percent) < 0.5 else ("increased" if change > 0 else "decreased"),
            "average_php": round(float(rows["price"].mean()), 2),
            "lowest": {"date": f"{cheapest['date']:%Y-%m-%d}", "price_php": round(float(cheapest["price"]), 2)},
            "highest": {"date": f"{dearest['date']:%Y-%m-%d}", "price_php": round(float(dearest["price"]), 2)},
            "records_used": len(rows), "yearly_average_php": {int(y): float(v) for y, v in yearly.items()},
            "note": NOTE + " Changes are in pesos and are not adjusted for inflation.",
        }
        if len(rows) < expected:
            result["warning"] = f"{expected - len(rows)} monthly records are missing between the first and last record."
        if start_date.strip() and first["month"] > start:
            result["warning"] = (result.get("warning", "") + f" Records for this market start later than requested ({first['month']}).").strip()
        return result
    except ValueError as error:
        return {"status": "error", "detail": str(error)}


# ---------- tool 4 ----------

def estimate_grocery_cost(commodities, quantities_kg, location, date=""):
    """Cost of a basket (kilograms only) in ONE market, using Retail prices."""
    try:
        if len(commodities) == 0 or len(commodities) != len(quantities_kg):
            return {"status": "error", "detail": "Give one quantity (in kg) for every commodity."}
        market_row, problem = one_market(location)
        if problem:
            return problem
        month = to_month(date) if date.strip() else None
        if month and outside_coverage(month):
            return coverage_message(month)

        lines, unavailable = [], []
        for word, kilos in zip(commodities, quantities_kg):
            if kilos <= 0 or kilos > 1000:
                unavailable.append({"item": word, "reason": "quantity must be between 0 and 1000 kg"})
                continue
            name, problem = find_commodity(word)
            if problem:
                unavailable.append({"item": word, "reason": problem["detail"]})
                continue
            rows = pick_rows(name, "Retail")
            rows = rows[rows["market_id"] == market_row["market_id"]]
            if month:
                rows = rows[rows["month"] == month]
            if rows.empty:
                unavailable.append({"item": name, "reason": f"no recorded Retail price in {market_row['market']}"
                                    + (f" for {month}" if month else "")})
                continue
            latest = rows.sort_values("date").iloc[-1]
            if latest["unit"] != "KG":
                unavailable.append({"item": name, "reason": f"priced per '{latest['unit']}', which cannot be converted to kilograms"})
                continue
            lines.append({"commodity": name, "quantity_kg": kilos, "price_per_kg_php": round(float(latest["price"]), 2),
                          "price_date": f"{latest['date']:%Y-%m-%d}",
                          "subtotal_php": round(float(latest["price"]) * kilos, 2)})
        if not lines:
            return {"status": "no_data", "detail": "No item could be priced.", "unavailable": unavailable}

        result = {"status": "ok", "market": market_row["market"], "province": market_row["admin2"],
                  "currency": "PHP", "price_type": "Retail", "items": lines,
                  "estimated_total_php": round(sum(line["subtotal_php"] for line in lines), 2),
                  "note": "ESTIMATE only, based on recorded historical prices. " + NOTE}
        if unavailable:
            result["unavailable"] = unavailable
            result["warning"] = "The total does NOT include the unavailable items."
        if len({line["price_date"] for line in lines}) > 1:
            result["warning"] = result.get("warning", "") + " Items use different reporting dates."
        if max(line["price_date"] for line in lines)[:7] < LAST_MONTH:
            result["warning"] = result.get("warning", "") + f" These prices are older than the dataset's latest month ({LAST_MONTH})."
        return result
    except ValueError as error:
        return {"status": "error", "detail": str(error)}


# ---------- tool 5 ----------

def get_market_information(location):
    """Details of markets (province, region, coordinates, and whether price data exists)."""
    if not location.strip():
        return {"status": "need_location", "detail": "Ask the user which market, province or region."}
    found = find_markets(location)
    if found.empty:
        return {"status": "not_found", "detail": f"No market, province or region matches '{location}'."}
    info = []
    for r in found.head(10).itertuples():
        own = prices[prices["market_id"] == r.market_id]
        info.append({"market": r.market, "province": r.admin2, "region": r.admin1,
                     "latitude": r.latitude, "longitude": r.longitude,
                     "has_price_data": len(own) > 0,
                     "first_record": own["month"].min() if len(own) else None,
                     "last_record": own["month"].max() if len(own) else None})
    return {"status": "ok", "markets_found": len(found), "markets_shown": len(info), "markets": info,
            "note": "Source: WFP markets list. A market can be listed even if it has no price records."}
