#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Weeks 11–12: Numbers for the 1-Page Market Intelligence Report

@author: diyaapatel

What this script does
---------------------
Prints every figure the handbook's report structure asks for, for one focus
area compared with all of CRMLS:

- Market Overview: median close price and days on market
- Pricing Trends: price per sq ft and sold-to-list ratio
- Market Activity: new listings vs. homes sold, and transaction volume ($)
- Competitive Landscape: top listing agents and offices by volume and units

It reads the row-level files made by week9_tableau_detail_extracts.py, so
the numbers match the Tableau dashboards.
"""

from pathlib import Path
import pandas as pd

project_folder = Path("/Users/diyaapatel/Desktop/IDX-Exchange-Internship-Data")
tableau_folder = project_folder / "tableau_exports"

# Focus area for the report
focus_column = "CountyOrParish"
focus_value = "Los Angeles"

# Latest 12 months vs. the 12 months before (sales end March 2026)
latest_start, latest_end = "2025-04-01", "2026-03-01"
prior_start, prior_end = "2024-04-01", "2025-03-01"

sold = pd.read_csv(tableau_folder / "tableau_sold_detail.csv", low_memory=False,
                   parse_dates=["CloseMonth"])
listings = pd.read_csv(tableau_folder / "tableau_listings_detail.csv", low_memory=False,
                       parse_dates=["ListingMonth"])

# Sold-to-list ratio: close price / final list price, ignoring placeholder prices
sold["SoldToListRatio"] = sold["ClosePrice"] / sold["ListPrice"].where(sold["ListPrice"] > 0)
sold.loc[~sold["SoldToListRatio"].between(0.5, 1.5), "SoldToListRatio"] = None

# Keep listings in the same months as the sales, so the comparison is fair
listings = listings[listings["ListingMonth"] <= sold["CloseMonth"].max()]


def in_period(df, column, start, end):
    return df[(df[column] >= start) & (df[column] <= end)]


def market_summary(s, l, name):
    latest_s = in_period(s, "CloseMonth", latest_start, latest_end)
    prior_s = in_period(s, "CloseMonth", prior_start, prior_end)
    latest_l = in_period(l, "ListingMonth", latest_start, latest_end)
    prior_l = in_period(l, "ListingMonth", prior_start, prior_end)

    def change(new, old):
        return f"{new / old - 1:+.1%}" if old else "n/a"

    print(f"\n==================== {name} ====================")
    print(f"Months covered: {s['CloseMonth'].min():%b %Y} to {s['CloseMonth'].max():%b %Y}")

    print("\nMARKET OVERVIEW")
    print(f"  Median close price: ${s['ClosePrice'].median():,.0f}")
    print(f"    latest 12 months ${latest_s['ClosePrice'].median():,.0f} vs prior "
          f"${prior_s['ClosePrice'].median():,.0f} "
          f"({change(latest_s['ClosePrice'].median(), prior_s['ClosePrice'].median())})")
    print(f"  Median days on market: {s['DaysOnMarket'].median():.0f}; average {s['DaysOnMarket'].mean():.1f}")
    print(f"    average DOM latest 12 months {latest_s['DaysOnMarket'].mean():.1f} vs prior "
          f"{prior_s['DaysOnMarket'].mean():.1f}")

    print("\nPRICING TRENDS")
    print(f"  Median price per sq ft: ${s['PricePerSquareFoot'].median():,.0f}")
    print(f"    latest 12 months ${latest_s['PricePerSquareFoot'].median():,.0f} vs prior "
          f"${prior_s['PricePerSquareFoot'].median():,.0f}")
    print(f"  Average sold-to-list ratio (close / final list price): {s['SoldToListRatio'].mean():.1%}")
    print(f"    latest 12 months {latest_s['SoldToListRatio'].mean():.1%} vs prior "
          f"{prior_s['SoldToListRatio'].mean():.1%}")
    print(f"  Average close-to-original-list ratio: {s['CloseToOriginalListPriceRatio'].mean():.1%}")
    print(f"  Share sold above list price: {(s['SoldToListRatio'] > 1).mean():.1%}")

    print("\nMARKET ACTIVITY")
    print(f"  New listings: {len(l):,}   Homes sold: {len(s):,}   "
          f"(sales per 100 new listings: {len(s) / len(l) * 100:.0f})")
    print(f"    latest 12 months: {len(latest_l):,} new listings vs {len(latest_s):,} sold")
    print(f"    prior 12 months:  {len(prior_l):,} new listings vs {len(prior_s):,} sold")
    print(f"    new listings change {change(len(latest_l), len(prior_l))}, "
          f"homes sold change {change(len(latest_s), len(prior_s))}")
    print(f"  Transaction volume: ${s['ClosePrice'].sum() / 1e9:,.2f}B")
    print(f"    latest 12 months ${latest_s['ClosePrice'].sum() / 1e9:,.2f}B vs prior "
          f"${prior_s['ClosePrice'].sum() / 1e9:,.2f}B "
          f"({change(latest_s['ClosePrice'].sum(), prior_s['ClosePrice'].sum())})")


def top_list(s, column, n=5):
    group = [column, "ListAgentId"] if column == "ListAgentName" and "ListAgentId" in s.columns else [column]
    table = (s.dropna(subset=[column])
             .groupby(group)
             .agg(Volume=("ClosePrice", "sum"), Units=("ListingKey", "nunique"))
             .reset_index())
    total = s["ClosePrice"].sum()
    for label, sort_by in [("volume", "Volume"), ("units", "Units")]:
        print(f"\n  Top {n} by {label}:")
        for _, r in table.sort_values(sort_by, ascending=False).head(n).iterrows():
            print(f"    {r[column]}: ${r['Volume'] / 1e6:,.1f}M, {r['Units']:,} sales "
                  f"({r['Volume'] / total:.1%} of volume)")


area_sold = sold[sold[focus_column] == focus_value]
area_listings = listings[listings[focus_column] == focus_value]

market_summary(area_sold, area_listings, focus_value)
print("\nCOMPETITIVE LANDSCAPE")
print("  Listing agents")
top_list(area_sold, "ListAgentName")
print("\n  Listing offices")
top_list(area_sold, "ListOfficeName")

market_summary(sold, listings, "ALL CRMLS")
