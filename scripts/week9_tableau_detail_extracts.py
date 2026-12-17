#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Weeks 8–10: Row-level Tableau extracts

Why this script exists
----------------------
week8_tableau_exports.py writes pre-aggregated summaries (one grouping
column per file). Those can't power the required dashboards, which must be
filterable by city, county, zip code AND PropertySubType at the same time.
A median can't be re-aggregated either: the median of several county medians
is not the median of the combined counties.

This script exports one row per transaction / listing with only the columns
Tableau needs. Tableau then computes MEDIAN, AVG, COUNTD and so on for
whatever filters are active.

Outputs (written to tableau_exports/, which .gitignore keeps out of GitHub)
-------------------------------------------------------------------------
- tableau_sold_detail.csv      -> market_analysis + competitive_analysis
- tableau_listings_detail.csv  -> "New listings" dashboard
"""

import os
from pathlib import Path

import pandas as pd

# ---------------------------------------------------------
# Project folders (same layout as the earlier weekly scripts).
# Set IDX_DATA_DIR to override without editing the file.
# ---------------------------------------------------------
BASE_DIR = Path(
    os.environ.get(
        "IDX_DATA_DIR",
        "/Users/diyaapatel/Desktop/IDX-Exchange-Internship-Data",
    )
)
PROCESSED_DIR = BASE_DIR / "processed"
TABLEAU_DIR = BASE_DIR / "tableau_exports"
TABLEAU_DIR.mkdir(exist_ok=True)

# Week 7 output: Residential, cleaned, IQR-filtered sold records
SOLD_FILE = PROCESSED_DIR / "sold_outliers_filtered.csv"
# Week 6 output: feature-engineered listings
LISTINGS_FILE = PROCESSED_DIR / "listings_feature_engineered.csv"

# Columns needed for both workbooks. Missing ones are skipped with a warning.
SOLD_COLUMNS = [
    # identifiers and time
    "ListingKey", "ListingId", "CloseDate", "SaleYearMonth",
    # filters required by the handbook
    "City", "CountyOrParish", "PostalCode", "PropertyType", "PropertySubType",
    # market_analysis measures
    "ClosePrice", "OriginalListPrice", "ListPrice", "LivingArea",
    "DaysOnMarket", "CloseToOriginalListPriceRatio", "PricePerSquareFoot",
    "ListingToContractDays", "ContractToCloseDays", "MortgageRate",
    "MonthlyMortgageRate",
    # competitive_analysis fields
    "ListAgentFullName", "ListAgentFirstName", "ListAgentLastName",
    "ListAgentMlsId", "ListAgentKey",
    "ListOfficeName", "ListOfficeKey", "BuyerOfficeName",
    # map fields
    "Latitude", "Longitude",
    # optional extra dimensions for your own-design dashboards
    "MLSAreaMajor", "SchoolDistrict",
]

LISTING_COLUMNS = [
    "ListingKey", "ListingId", "ListingContractDate", "ListingYearMonth",
    "City", "CountyOrParish", "PostalCode", "PropertyType", "PropertySubType",
    "ListPrice", "OriginalListPrice", "LivingArea", "MortgageRate",
    "MonthlyMortgageRate",
]

NUMERIC_COLUMNS = [
    "ClosePrice", "OriginalListPrice", "ListPrice", "LivingArea",
    "DaysOnMarket", "CloseToOriginalListPriceRatio", "PricePerSquareFoot",
    "ListingToContractDays", "ContractToCloseDays", "MortgageRate",
    "Latitude", "Longitude", "MonthlyMortgageRate",
]


def load_selected_columns(file_path, desired_columns):
    """Read only the desired columns that actually exist in the file."""
    available = pd.read_csv(file_path, nrows=0).columns.tolist()
    selected = [c for c in desired_columns if c in available]
    missing = [c for c in desired_columns if c not in available]
    if missing:
        print(f"  Note: not in {file_path.name}: {missing}")
    # Read IDs and zip codes as text so leading zeros / long keys survive.
    text_cols = {
        c: "string"
        for c in ["ListingKey", "ListingId", "PostalCode",
                  "ListAgentMlsId", "ListAgentKey", "ListOfficeKey"]
        if c in selected
    }
    return pd.read_csv(
        file_path, usecols=selected, dtype=text_cols, low_memory=False
    )


def clean_zip(series):
    """Keep the 5-digit zip so Tableau can assign the ZIP Code geographic role."""
    return series.astype("string").str.extract(r"(\d{5})", expand=False)


def clean_text(series):
    """Trim whitespace and standardize capitalization for filter fields."""
    return series.astype("string").str.strip().str.title()


def add_year_month(df, date_col, out_col):
    """Create a first-of-month date (Tableau treats it as a true date)."""
    if date_col in df.columns:
        dates = pd.to_datetime(df[date_col], errors="coerce")
        df[out_col] = dates.dt.to_period("M").dt.to_timestamp()
    return df


def build_agent_name(df):
    """One display column for the Top 100 listing agents dashboard."""
    if "ListAgentFullName" in df.columns:
        name = df["ListAgentFullName"].astype("string").str.strip()
    else:
        name = pd.Series(pd.NA, index=df.index, dtype="string")

    if {"ListAgentFirstName", "ListAgentLastName"} <= set(df.columns):
        first_last = (
            df["ListAgentFirstName"].astype("string").str.strip().fillna("")
            + " "
            + df["ListAgentLastName"].astype("string").str.strip().fillna("")
        ).str.strip()
        name = name.fillna(first_last.replace("", pd.NA))

    df["ListAgentName"] = name.str.title()

    # Agents can share a name, so pair the name with an ID when one exists.
    # Use ListAgentId in Tableau's Detail shelf and ListAgentName as the label.
    for id_col in ["ListAgentMlsId", "ListAgentKey"]:
        if id_col in df.columns:
            df["ListAgentId"] = df[id_col]
            break
    return df


# =========================================================
# SOLD DETAIL
# =========================================================
print("Loading sold data...")
sold = load_selected_columns(SOLD_FILE, SOLD_COLUMNS)
rows_loaded = len(sold)
print(f"  Rows loaded: {rows_loaded:,}")

for col in NUMERIC_COLUMNS:
    if col in sold.columns:
        sold[col] = pd.to_numeric(sold[col], errors="coerce")

# Week 3 saved the rate as MonthlyMortgageRate; use one name in Tableau.
sold = sold.rename(columns={"MonthlyMortgageRate": "MortgageRate"})

# Placeholder original list prices (e.g. $1) create impossible ratios.
# Blank the ratio outside 0.5–1.5 so AVG() in Tableau is not distorted;
# the sale itself stays in for counts and volume.
if "CloseToOriginalListPriceRatio" in sold.columns:
    bad = ~sold["CloseToOriginalListPriceRatio"].between(0.5, 1.5)
    print(f"  Ratios outside 0.5–1.5 set to blank: {int(bad.sum()):,}")
    sold.loc[bad, "CloseToOriginalListPriceRatio"] = pd.NA

# Safety checks: Residential only, valid close price and close date.
if "PropertyType" in sold.columns:
    sold = sold[sold["PropertyType"] == "Residential"]
sold = sold[sold["ClosePrice"] > 0]
sold["CloseDate"] = pd.to_datetime(sold["CloseDate"], errors="coerce")
sold = sold[sold["CloseDate"].notna()]
sold = add_year_month(sold, "CloseDate", "CloseMonth")

# The required range starts January 2024.
sold = sold[sold["CloseMonth"] >= "2024-01-01"]

for col in ["City", "CountyOrParish", "ListOfficeName", "BuyerOfficeName"]:
    if col in sold.columns:
        sold[col] = clean_text(sold[col])
if "PostalCode" in sold.columns:
    sold["PostalCode"] = clean_zip(sold["PostalCode"])

sold = build_agent_name(sold)

# One row per sale so units are counted correctly.
key = "ListingKey" if "ListingKey" in sold.columns else "ListingId"
if key in sold.columns:
    before = len(sold)
    sold = sold.drop_duplicates(subset=key)
    print(f"  Duplicate {key} rows removed: {before - len(sold):,}")

sold = sold.drop(
    columns=[c for c in ["ListAgentFirstName", "ListAgentLastName"]
             if c in sold.columns]
)

print(f"  Rows exported: {len(sold):,} (from {rows_loaded:,})")
print(f"  Months covered: {sold['CloseMonth'].min():%Y-%m} "
      f"to {sold['CloseMonth'].max():%Y-%m}")
print(f"  Missing zip codes: {sold['PostalCode'].isna().sum():,}"
      if "PostalCode" in sold.columns else "")

sold_out = TABLEAU_DIR / "tableau_sold_detail.csv"
sold.to_csv(sold_out, index=False)
print(f"Saved: {sold_out.name}")


# =========================================================
# LISTINGS DETAIL (new listings by month)
# =========================================================
print("\nLoading listing data...")
listings = load_selected_columns(LISTINGS_FILE, LISTING_COLUMNS)
rows_loaded = len(listings)
print(f"  Rows loaded: {rows_loaded:,}")

listings = listings.rename(columns={"MonthlyMortgageRate": "MortgageRate"})
for col in ["ListPrice", "OriginalListPrice", "LivingArea", "MortgageRate"]:
    if col in listings.columns:
        listings[col] = pd.to_numeric(listings[col], errors="coerce")

if "PropertyType" in listings.columns:
    listings = listings[listings["PropertyType"] == "Residential"]

# A "new listing" is counted in the month its listing contract began.
listings = add_year_month(listings, "ListingContractDate", "ListingMonth")
listings = listings[listings["ListingMonth"] >= "2024-01-01"]

for col in ["City", "CountyOrParish"]:
    if col in listings.columns:
        listings[col] = clean_text(listings[col])
if "PostalCode" in listings.columns:
    listings["PostalCode"] = clean_zip(listings["PostalCode"])

# The same listing can show up in several monthly files; keep one row.
key = "ListingKey" if "ListingKey" in listings.columns else "ListingId"
if key in listings.columns:
    before = len(listings)
    listings = listings.drop_duplicates(subset=key)
    print(f"  Duplicate {key} rows removed: {before - len(listings):,}")

print(f"  Rows exported: {len(listings):,} (from {rows_loaded:,})")

listings_out = TABLEAU_DIR / "tableau_listings_detail.csv"
listings.to_csv(listings_out, index=False)
print(f"Saved: {listings_out.name}")

# =========================================================
# Tableau build notes (see README for the full checklist)
# - Median close price: MEDIAN([ClosePrice]) by MONTH([CloseMonth])
# - Avg DOM:            AVG([DaysOnMarket])
# - Close/orig ratio:   AVG([CloseToOriginalListPriceRatio])
# - Closed sales:       COUNTD([ListingKey]) on the sold source
# - New listings:       COUNTD([ListingKey]) on the listings source
# - Sales volume:       SUM([ClosePrice]); units: COUNTD([ListingKey])
# - Top 100:            Top N filter on ListAgentId / ListOfficeName by SUM([ClosePrice])
# - Heat maps:          PostalCode -> Geographic Role -> ZIP Code/Postcode
# - Shared filters:     relate both sources on City, CountyOrParish,
#                       PostalCode, PropertySubType and month, then apply the
#                       filters to "All Using Related Data Sources"
# =========================================================
print("\nWeek 9 Tableau detail extracts complete.")
