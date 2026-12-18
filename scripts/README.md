# Python Scripts

Scripts for the IDX Exchange Data Analyst Internship, listed in the order they run. Each script reads the previous step's output from the local data folder. The data itself is not stored in this repository.

| Script | Week | What it does |
|---|---|---|
| `week1_combine_mls.py` | 1 | Combines the monthly CRMLS listing and sold CSVs into two datasets, keeps only Residential properties, and prints row counts before and after each step. |
| `week2_data_exploration.py` | 2–3 | Reviews dataset size, data types, and property types; calculates missing values per column; and summarizes key numeric fields. |
| `week2_eda_visualizations.py` | 2–3 | Creates histograms, boxplots, and percentile tables for nine numeric fields; counts IQR outliers; and answers the handbook's EDA questions (median price, DOM, above/below list, date issues, county prices). |
| `week3_merge_mortgage_rates.py` | 2–3 | Downloads the FRED 30-year fixed mortgage rate, averages the weekly rates by month, joins them to sales (by close month) and listings (by listing month), and checks that no record is missing a rate. |
| `week4_clean_validate_data.py` | 4–5 | Converts date and numeric fields; flags invalid values, out-of-order dates, bad coordinates, and duplicate IDs; and saves cleaned datasets with validation summaries. |
| `week6_feature_engineering.py` | 6 | Calculates price ratios, price per sq ft, year/month fields, listing-to-contract days, and contract-to-close days, then summarizes by property type, subtype, county, MLS area, office, and school district. |
| `week7_outlier_analysis.py` | 7 | Applies the IQR method to ClosePrice, LivingArea, and DaysOnMarket; adds outlier flags; saves a full flagged dataset and a filtered dataset; and compares medians before and after. |
| `week8_tableau_exports.py` | 8 | Creates summary tables (by month, county, and subtype) and overall KPIs for quick reference in Tableau. |
| `week9_tableau_detail_extracts.py` | 8–10 | Exports one row per sale and per new listing so Tableau dashboards can be filtered by city, county, zip code, and property subtype at the same time. |
| `week12_report_numbers.py` | 11–12 | Prints every figure the market report needs for the focus area and all of CRMLS: median price, days on market, price per sq ft, sold-to-list ratio, new listings vs. homes sold, transaction volume, and the top 5 listing agents and offices by volume and units. |
