#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Week 1: Monthly Dataset Aggregation

Created on Mon Oct 12 20:38:53 2026
@author: diyaapatel

What this script does
---------------------
The IDX Exchange FTP server provides one CSV per month for listings
(CRMLSListingYYYYMM.csv) and one per month for sold properties
(CRMLSSoldYYYYMM.csv). Trend analysis needs all months in one place, so this
script:

1. Finds every monthly listing and sold file in the raw data folder
2. Reads each file and prints its row count
3. Concatenates the monthly files into one listings dataset and one sold dataset
4. Confirms no rows were lost during concatenation
5. Filters both datasets to PropertyType == "Residential"
6. Saves the two combined datasets as new CSVs

Row counts (from the console output of the last run)
-----------------------------------------------------
Dataset    Files   Rows after concatenation   Rows after Residential filter
Listings   28      <fill in>                  547,162
Sold       27      <fill in>                  397,473

Data coverage: listings through April 2026 and sales through March 2026,
the latest months available on the FTP server when the data was pulled.

Outputs (saved locally; data files are not stored on GitHub)
------------------------------------------------------------
- processed/combined_listings_residential.csv
- processed/combined_sold_residential.csv
"""

from pathlib import Path
import pandas as pd

# ---------------------------------------------------------
# Folder locations
# ---------------------------------------------------------
project_folder = Path("/Users/diyaapatel/Desktop/IDX-Exchange-Internship-Data")
raw_folder = project_folder / "raw"              # monthly files from the FTP server
processed_folder = project_folder / "processed"  # combined outputs

processed_folder.mkdir(exist_ok=True)

# ---------------------------------------------------------
# Locate all available monthly files
# ---------------------------------------------------------
# sorted() keeps the files in date order (YYYYMM is in the file name)
listing_files = sorted(raw_folder.glob("CRMLSListing*.csv"))
sold_files = sorted(raw_folder.glob("CRMLSSold*.csv"))

print("Listing files found:", len(listing_files))
print("Sold files found:", len(sold_files))


def combine_and_filter(files, dataset_name):
    """
    Read every monthly file, stack them into one dataset, confirm the row
    count, and keep only Residential properties.
    """
    dataframes = []
    total_file_rows = 0

    # Read each monthly file and track its row count
    for file in files:
        dataframe = pd.read_csv(file, low_memory=False)
        print(f"Reading: {file.name} ({len(dataframe):,} rows)")
        total_file_rows += len(dataframe)
        dataframes.append(dataframe)

    # Stack all months into one dataset
    combined = pd.concat(dataframes, ignore_index=True)

    # Check: the combined dataset should have exactly as many rows as
    # all the monthly files added together
    print(f"\n{dataset_name} rows across all files:", f"{total_file_rows:,}")
    print(f"{dataset_name} rows after concatenation:", f"{len(combined):,}")
    if total_file_rows == len(combined):
        print("Row counts match: no rows were lost during concatenation.")
    else:
        print("WARNING: row counts do not match.")

    if "PropertyType" not in combined.columns:
        raise KeyError(f"PropertyType was not found in the {dataset_name} files.")

    # Keep Residential properties only. Strip spaces and ignore capitalization
    # so values like " residential" are not missed.
    residential = combined[
        combined["PropertyType"]
        .astype(str)
        .str.strip()
        .str.lower()
        .eq("residential")
    ].copy()

    removed = len(combined) - len(residential)
    print(f"{dataset_name} rows after Residential filter:", f"{len(residential):,}")
    print(f"{dataset_name} non-Residential rows removed:", f"{removed:,}\n")

    return residential


# ---------------------------------------------------------
# Combine and filter each dataset separately
# ---------------------------------------------------------
listings_residential = combine_and_filter(listing_files, "Listing")
sold_residential = combine_and_filter(sold_files, "Sold")

# ---------------------------------------------------------
# Save processed datasets
# ---------------------------------------------------------
listing_output = processed_folder / "combined_listings_residential.csv"
sold_output = processed_folder / "combined_sold_residential.csv"

listings_residential.to_csv(listing_output, index=False)
sold_residential.to_csv(sold_output, index=False)

print("Week 1 processing complete.")
print("Saved:", listing_output)
print("Saved:", sold_output) sold_output)
