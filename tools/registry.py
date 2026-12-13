"""Declare each callable tool once. Its schema also validates incoming arguments.

The model reads each description to decide WHICH tool to call, so the descriptions
matter. Each tool has one job.
"""

from dataclasses import dataclass
from typing import Callable

from pydantic import BaseModel, ConfigDict, Field

from tools.price_tools import (analyze_price_trend, compare_market_prices, estimate_grocery_cost,
                               get_food_price, get_market_information)
from tools.retrieval import search


@dataclass(frozen=True)
class Tool:
    description: str
    inputs: type[BaseModel]
    run: Callable

    def declaration(self, name):
        return {
            "name": name,
            "description": self.description,
            "parameters": self.inputs.model_json_schema(),
        }


# ---------- input models (the "form" the model must fill in for each tool) ----------

class FoodPriceInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    commodity: str = Field(default="", description="Food name, e.g. rice, tomatoes, chicken. Leave empty to list available commodities.")
    location: str = Field(default="", description="Market, province or region, e.g. Davao City, Bukidnon, Northern Mindanao. Empty = all markets.")
    date: str = Field(default="", description="Month as YYYY-MM, or a year as YYYY. Leave empty for the latest record.")
    pricetype: str = Field(default="Retail", description="Retail, Wholesale or Farm Gate. Use Retail unless the user asks otherwise.")


class CompareInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    commodity: str = Field(description="Food name, e.g. rice, onions.")
    locations: list[str] = Field(default=[], description="Markets, provinces or regions to compare. Empty list = rank all markets.")
    date: str = Field(default="", description="Month as YYYY-MM. Leave empty for the latest month that all places share.")
    pricetype: str = Field(default="Retail", description="Retail, Wholesale or Farm Gate.")


class TrendInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    commodity: str = Field(description="Food name, e.g. rice.")
    location: str = Field(description="ONE market or province, e.g. Davao City.")
    start_date: str = Field(default="", description="YYYY or YYYY-MM. Empty = earliest record.")
    end_date: str = Field(default="", description="YYYY or YYYY-MM. Empty = latest record.")
    pricetype: str = Field(default="Retail", description="Retail, Wholesale or Farm Gate.")


class BasketInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    commodities: list[str] = Field(description="Food names, e.g. ['rice', 'chicken', 'tomatoes'].")
    quantities_kg: list[float] = Field(description="Kilograms for each food, in the same order as commodities.")
    location: str = Field(default="", description="ONE market or province. Ask the user if they have not said.")
    date: str = Field(default="", description="Month as YYYY-MM. Leave empty for the latest record.")


class MarketInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    location: str = Field(description="Market, province or region name.")


class DocumentInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(description="The concept or question to look up in the documents.")


# ---------- the tools ----------

TOOLS: dict[str, Tool] = {
    "get_food_price": Tool(
        "Look up the recorded price of a food in the WFP/PSA dataset for a place and month. "
        "Use for 'how much is X', 'price of X in Y', or 'what foods are available'.",
        FoodPriceInput, get_food_price),
    "compare_market_prices": Tool(
        "Compare the recorded price of ONE food across several markets/provinces in the same month, "
        "or rank all markets. Use for 'compare', 'cheapest', 'which province has the lowest price'.",
        CompareInput, compare_market_prices),
    "analyze_price_trend": Tool(
        "Calculate how a food's price changed over time in ONE market: change in pesos, percent change, "
        "average, lowest, highest and yearly averages. Use for 'how has the price changed' or comparing two years.",
        TrendInput, analyze_price_trend),
    "estimate_grocery_cost": Tool(
        "Estimate the cost of a grocery basket in kilograms for ONE market, with a breakdown. "
        "Use for 'how much would 5 kg rice and 2 kg chicken cost'.",
        BasketInput, estimate_grocery_cost),
    "get_market_information": Tool(
        "Get details about a market, province or region from the WFP markets list: location, coordinates, "
        "and whether price records exist. Use for 'where is', 'is X in the dataset', 'what markets are in Y'.",
        MarketInput, get_market_information),
    "search_documents": Tool(
        "Search the reference documents (WFP, FAO, PSA publications) for explanations about food prices, "
        "inflation, food security and affordability. Use for 'why', 'what is', 'what does it mean' questions. "
        "It does NOT contain prices.",
        DocumentInput, search),
}
