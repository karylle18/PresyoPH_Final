# PresyoPH Data Guide

NOTE: This is a plain-language
description of the WFP price dataset, not an official publication. Facts about the dataset were
checked directly in the CSV files used by this project.

## What the price data is
PresyoPH uses the "Philippines - Food Prices" dataset published by the World Food Programme (WFP)
on the Humanitarian Data Exchange (HDX). HDX lists the Philippine Statistics Authority (PSA) retail
prices of agricultural commodities as the source. The dataset is shared under the Creative Commons
Attribution for Intergovernmental Organisations (CC BY-IGO) license, so WFP, PSA and HDX must be credited.

## Coverage in the file used by this project
The file has 247,458 price records from January 2000 to October 2026. There is one record per month
(dated the 15th). All prices are in Philippine pesos (PHP). It has 73 commodities. Most are priced
per kilogram. Eggs are priced per unit and cooking oil per 750 ml, so they cannot be added to a
per-kilogram grocery basket.

## Historical records, not live prices
Every price is a record of a past month. The newest month in the file is October 2026. PresyoPH
therefore talks about the "latest recorded price" and never about today's price. A real shop price
today can be different.

## Markets: cities before 2020, provinces after
Before May 2020 the markets are mostly cities, for example Davao City, Cebu City and Cagayan de Oro City.
From May 2020 most markets are named after provinces, for example Bukidnon, Misamis Oriental and
Davao del Sur. Metro Manila, Davao City and Zamboanga City have records across the whole period. Some
markets in the WFP markets list (24 of 132) have no price records at all.

## Price types
Retail prices exist for the whole period. Wholesale and Farm Gate prices exist only before May 2020.
PresyoPH uses Retail prices unless the user asks for another type, and never mixes price types in one comparison.

## Commodity names
Rice is recorded in several varieties (for example regular milled, well milled and special). A comparison
must use the same variety. Whole chicken is recorded as "Meat (chicken, whole)". Corn is recorded as maize,
and yellow maize has records in only a few markets in recent months.

## How comparisons and estimates are made
Comparisons use the same commodity, unit, price type and month for every market. Percentage change is
(last price - first price) / first price x 100. A grocery basket estimate multiplies each kilogram quantity by
the recorded price per kilogram in one market and adds the results. It is an estimate based on past records,
not a guaranteed shopping cost. Changes in pesos are not adjusted for inflation.
