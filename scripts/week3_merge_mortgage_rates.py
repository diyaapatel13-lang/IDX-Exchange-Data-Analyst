#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Weeks 2–3: Mortgage Rate Enrichment

What this script does
---------------------
Mortgage rates affect what buyers can afford, so this script adds the
national 30-year fixed mortgage rate to every sale and listing:

1. Downloads the weekly MORTGAGE30US series from FRED (St. Louis Federal
   Reserve). No API key is needed.
2. Averages the weekly rates into monthly rates, because the MLS data is
   analyzed by calendar month
3. Creates a year-month key on each dataset:
   - Sold: from CloseDate (the month the sale closed)
   - Listings: from ListingContractDate (the month the listing started)
4. Left-merges the monthly rate onto both datasets
5. Validates the merge by counting records with a valid date but no rate

Results from the last run
-------------------------
- Rates added to 547,162 listings and 397,473 sales
- Every record with a valid date matched a monthly rate
- From January 2024 to March 2026 the rate ranged from 6.05% (February 2026)
  to 7.06% (May 2024)

Outputs
-------
- outputs/monthly_mortgage_rates.csv
- processed/listings_with_mortgage_rates.csv
- processed/sold_with_mortgage_rates.csv
  (the new rate column is named MonthlyMortgageRate)

Created on Mon Oct 12 21:01:08 2026
@author: diyaapatel
"""

from pathlib import Path
import pandas as pd

# Folder locations
project_folder = Path("/Users/diyaapatel/Desktop/IDX-Exchange-Internship-Data")
processed_folder = project_folder / "processed"
outputs_folder = project_folder / "outputs"

outputs_folder.mkdir(exist_ok=True)

# Download the official weekly 30-year mortgage-rate series from FRED
fred_url = (
    "https://fred.stlouisfed.org/graph/"
    "fredgraph.csv?id=MORTGAGE30US"
)

print("Downloading FRED mortgage-rate data...")

mortgage_rates = pd.read_csv(fred_url)

# Standardize the two column names
mortgage_rates.columns = ["Date", "MortgageRate"]

mortgage_rates["Date"] = pd.to_datetime(
    mortgage_rates["Date"],
    errors="coerce"
)

mortgage_rates["MortgageRate"] = pd.to_numeric(
    mortgage_rates["MortgageRate"],
    errors="coerce"
)

mortgage_rates = mortgage_rates.dropna(
    subset=["Date", "MortgageRate"]
)

# Convert weekly rates into monthly averages
mortgage_rates["MortgageMonth"] = (
    mortgage_rates["Date"]
    .dt.to_period("M")
    .astype(str)
)

monthly_rates = (
    mortgage_rates
    .groupby("MortgageMonth", as_index=False)["MortgageRate"]
    .mean()
)

monthly_rates = monthly_rates.rename(
    columns={"MortgageRate": "MonthlyMortgageRate"}
)

monthly_output = outputs_folder / "monthly_mortgage_rates.csv"
monthly_rates.to_csv(monthly_output, index=False)

print("Monthly mortgage-rate observations:", len(monthly_rates))
print("Saved:", monthly_output)


def merge_mortgage_rates(
    input_file,
    date_column,
    output_file,
    dataset_name
):
    print("\nProcessing:", dataset_name)

    data = pd.read_csv(input_file, low_memory=False)

    if date_column not in data.columns:
        raise KeyError(
            f"{date_column} was not found in the {dataset_name} dataset."
        )

    data[date_column] = pd.to_datetime(
        data[date_column],
        errors="coerce"
    )

    data["MortgageMonth"] = (
        data[date_column]
        .dt.to_period("M")
        .astype(str)
    )

    merged_data = data.merge(
        monthly_rates,
        on="MortgageMonth",
        how="left"
    )

    valid_dates = merged_data[date_column].notna()

    missing_rates = merged_data.loc[
        valid_dates,
        "MonthlyMortgageRate"
    ].isna().sum()

    print("Rows:", len(merged_data))
    print("Invalid or missing dates:", (~valid_dates).sum())
    print("Valid dates missing a mortgage rate:", missing_rates)

    merged_data.to_csv(output_file, index=False)

    print("Saved:", output_file)


# Add rates to listings using ListingContractDate
merge_mortgage_rates(
    processed_folder / "combined_listings_residential.csv",
    "ListingContractDate",
    processed_folder / "listings_with_mortgage_rates.csv",
    "Listings"
)

# Add rates to sold properties using CloseDate
merge_mortgage_rates(
    processed_folder / "combined_sold_residential.csv",
    "CloseDate",
    processed_folder / "sold_with_mortgage_rates.csv",
    "Sold properties"
)

print("\nWeek 3 mortgage-rate merge complete.")
