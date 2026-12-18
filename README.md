# IDX Exchange – Data Analyst Internship

An end-to-end real estate analytics pipeline built on CRMLS (California Regional MLS) listing and sold data. The pipeline combines monthly files, cleans and validates them, adds mortgage rates, engineers market metrics, handles outliers, and feeds Tableau dashboards and a market intelligence report.

**Tools:** Python (pandas, matplotlib), Tableau Desktop Public Edition, FRED API
**Data:** Monthly CRMLS listing and sold CSVs (CoreLogic Trestle API). Sales cover January 2024 to March 2026 and listings cover January 2024 to April 2026, the latest months on the FTP server when the data was pulled.

| Deliverable | Link |
|---|---|
| Tableau Public dashboards | [public.tableau.com/app/profile/diyaa.patel](https://public.tableau.com/app/profile/diyaa.patel/vizzes) |
| Key findings (all phases) | [FINDINGS.md](FINDINGS.md) |
| 1-page market intelligence report (Los Angeles County) | [Market Intelligence Report - Diyaa Patel.pdf](<Market Intelligence Report - Diyaa Patel.pdf>) |

---

## Pipeline

| Week | Script | Output |
|---|---|---|
| 1 | `week1_combine_mls.py` | Combined, Residential-only listing and sold datasets |
| 2–3 | `week2_data_exploration.py`, `week2_eda_visualizations.py` | Structure, missing-value, and distribution reports |
| 2–3 | `week3_merge_mortgage_rates.py` | Datasets enriched with monthly 30-year mortgage rates |
| 4–5 | `week4_clean_validate_data.py` | Cleaned datasets with validation flags |
| 6 | `week6_feature_engineering.py` | Market metrics and segment summaries |
| 7 | `week7_outlier_analysis.py` | Flagged dataset and IQR-filtered analysis dataset |
| 8–10 | `week8_tableau_exports.py`, `week9_tableau_detail_extracts.py` | Tableau data sources |
| 11–12 | `week12_report_numbers.py` | Figures for the 1-page market intelligence report |

---

## Week 0–1: Data Pipeline and Aggregation

**What I did**
- Downloaded 28 monthly listing files and 27 sold files from the IDX Exchange FTP server. Listings run through April 2026 and sales through March 2026.
- Combined the monthly files into one listings dataset and one sold dataset.
- Filtered both to `PropertyType == "Residential"` and logged row counts before and after each step.
- Reviewed the Trestle Property metadata to learn field definitions and data types.

**Results**

| Dataset | Residential records |
|---|---:|
| Sold | 397,473 |
| Listings | 547,162 |

**What I learned:** Each file is a monthly snapshot, so the same listing can show up in more than one month. Duplicates have to be handled before counting listings or sales.

---

## Weeks 2–3: Exploratory Data Analysis and Mortgage Rates

**What I did**
- Reviewed dimensions, data types, and missing values, and flagged columns that are more than 90% null.
- Created histograms, boxplots, and percentile summaries for nine numeric fields: ClosePrice, ListPrice, OriginalListPrice, LivingArea, LotSizeAcres, Bedrooms, Bathrooms, DaysOnMarket, and YearBuilt.
- Fetched the FRED `MORTGAGE30US` series, averaged the weekly rates by month, and joined them to sold records (by `CloseDate` month) and listings (by `ListingContractDate` month). That added rates to 547,162 listings and 397,473 sales, and every record with a valid date got a rate.

![ClosePrice distribution](figures/eda_graphs/ClosePrice_distribution.png)
![LivingArea distribution](figures/eda_graphs/LivingArea_distribution.png)

![Days on market distribution](figures/01_dom_distribution.png)

![Median price vs mortgage rate](figures/02_price_vs_mortgage_rate.png)

**What I found**

| Question | Answer |
|---|---|
| Median vs. average close price | $820,000 median vs. $1,188,768 average. Prices are right-skewed, so a small number of very expensive homes pull the average far above the typical sale. |
| Days on market | Median of 19 days and average of 37. Half of homes went under contract within about 3 weeks, and a long tail of slow sellers raises the average. |
| Sold above vs. below list | 43.0% above list price, 18.0% at list, 39.1% below (cleaned data) |
| Date problems | 498 sales have a contract date before the listing date, and 58 list after they closed |
| Highest median-price counties (100+ sales) | San Mateo ($1.70M), Santa Clara ($1.60M), Santa Cruz ($1.20M), San Francisco ($1.18M), Orange ($1.18M) |

- **Extreme values to fix in later weeks:** a $0 and a $989.5M sale, a 17-million-sq-ft "home," days on market from −288 to 12,430, and a year built of 1776.
- **Missing data:** 17 sold columns and 13 listing columns are more than 90% empty (for example TaxYear, FireplacesTotal, and the school-district fields). None are core analysis fields.
- **Mortgage rates:** The 30-year fixed rate ranged from **6.05%** (February 2026) to **7.06%** (May 2024). Every sale and listing was matched to a monthly rate.
- **Rates vs. the market:** Month by month, rates actually moved *with* sales (correlation +0.39) and prices (+0.33), not against them. That doesn't mean higher rates help sales. Spring 2024 had both the highest rates and the busiest selling season, while late 2025 to early 2026 had the lowest rates but fell in the slow winter months. Over this period, **seasonality drives the market more than rate changes do.**

---

## Weeks 4–5: Data Cleaning and Validation

**What I did**
- Converted date fields (CloseDate, PurchaseContractDate, ListingContractDate, ContractStatusChangeDate) and numeric fields to the correct types.
- Flagged invalid values: ClosePrice ≤ 0, LivingArea ≤ 0, DaysOnMarket < 0, and negative bedroom or bathroom counts.
- Checked that dates are in order (listing, then purchase contract, then close) with `listing_after_close_flag`, `purchase_after_close_flag`, and `negative_timeline_flag`.
- Checked coordinates for missing values, zero values, positive longitudes, and points outside California.
- **Flagged records instead of deleting them**, so the raw data stays available for review.

![Data quality flags](figures/03_data_quality_flags.png)

**What I found**
- Overall data quality is high. Of 397,473 sales, about 1% have any issue, and the most common one is missing coordinates (3,970 sales).
- Listings are much more likely to lack coordinates: 80,247 listings (about 15%) are missing them. Zip code and city are nearly complete, so zip-level maps are not affected.
- 498 sales have an out-of-order timeline and 664 share a listing ID with another record. These are flagged and kept, because some may be real cases such as relisted homes or deals recorded after the fact.
- Only 1 sale has a ClosePrice of $0 or less, and 144 have a living area of 0 or less.

---

## Week 6: Feature Engineering and Market Metrics

**What I did**

| Metric | Formula |
|---|---|
| Close-to-original-list ratio | ClosePrice / OriginalListPrice |
| Price per sq ft | ClosePrice / LivingArea |
| Year, Month, YearMonth | from CloseDate |
| Listing-to-contract days | PurchaseContractDate − ListingContractDate |
| Contract-to-close days | CloseDate − PurchaseContractDate |

- Added school districts and created summaries by property type, subtype, county, MLS area, listing office, and buyer office.

![Median price by county](figures/04_median_price_by_county.png)

**What I found** (after outlier filtering)
- Median price per sq ft is **$527**. A typical home takes **22 days** to go from listing to accepted offer and **29 days** in escrow.
- Price varies widely by county: among counties with 500+ sales, the median ranges from **$1,375,000** in Santa Clara to **$308,500** in Lake County.

| Property subtype | Sales | Median price | Median $/sq ft | Median DOM |
|---|---:|---:|---:|---:|
| Single-family | 245,129 | $840,000 | $515 | 15 |
| Condominium | 59,153 | $625,000 | $567 | 20 |
| Townhouse | 21,936 | $800,000 | $563 | 15 |
| Manufactured on land | 4,270 | $330,000 | $229 | 21 |

- Single-family homes make up about 73% of sales. Condos are cheaper overall but cost more **per square foot** than single-family homes, and they take longer to sell (20 vs. 15 days). That is why the analysis should filter by subtype instead of mixing them.

---

## Week 7: Outlier Detection

**What I did**
- Applied the IQR method (1.5 × IQR) to ClosePrice, LivingArea, and DaysOnMarket.
- Added a flag column for each field plus `any_iqr_outlier_flag`, then saved two files: a full dataset with flags and a filtered dataset for analysis.
- Compared row counts and medians before and after filtering.

**What I found**

| | Before | After | Change |
|---|---:|---:|---:|
| Records | 397,473 | 335,376 | −62,097 (15.6%) |
| Median close price | $820,000 | $785,000 | −4.3% |
| Median living area | 1,641 sq ft | 1,568 sq ft | −4.4% |
| Median days on market | 19 | 16 | −15.8% |

- The IQR upper limits were $2,387,500 for price, 3,672 sq ft for size, and 108 days on market. The lower limits were all negative, so only the high end was flagged.
- These limits flag many **real** luxury homes, not just errors. Before filtering, San Mateo had the highest county median ($1.70M); after filtering, Santa Clara does. That is likely because a large share of San Mateo sales are above the $2.39M cutoff (its average sale was $2.2M).
- So I use the **filtered** data for typical-home medians and keep the **full flagged** data for totals like sales counts and dollar volume.

---

## Weeks 8–10: Tableau Dashboards

**Data prep:** `week9_tableau_detail_extracts.py` exports one row per sale and one row per new listing. Tableau then calculates medians and counts for any combination of city, county, zip code, and PropertySubType filters. Pre-totaled tables can't do that, because a median of medians is not the true median.

**market_analysis.twbx** (6 dashboards): monthly median close price, average days on market, average close-to-original-list ratio, new listings, closed sales, and **median price per sq ft by property type** (my own design, comparing single-family homes, condos, and townhouses)

**competitive_analysis.twbx** (5 dashboards): top 100 listing agents and top 100 listing offices by sales volume and units, zip code heat maps of median close price and homes sold, and **close-to-list ratio by zip code** (my own design, showing where homes sell above asking)

Every dashboard can be filtered by city, county, zip code, and property subtype. [View the dashboards on Tableau Public](https://public.tableau.com/app/profile/diyaa.patel/vizzes).

### Dashboard screenshots (filtered to Los Angeles County)

**market_analysis.twbx**

| Monthly median close price | Average days on market |
|---|---|
| ![Median close price](figures/tableau/01_median_close_price.png) | ![Average days on market](figures/tableau/02_avg_days_on_market.png) |
| **Close-to-original-list ratio** | **Median price per sq ft by property type** (my design) |
| ![Close-to-list ratio](figures/tableau/03_close_to_list_ratio.png) | ![Price per sq ft by property type](figures/tableau/06_price_per_sqft_by_type.png) |
| **New listings** | **Closed sales** |
| ![New listings](figures/tableau/04_new_listings.png) | ![Closed sales](figures/tableau/05_closed_sales.png) |

**competitive_analysis.twbx**

**Top 100 listing agents** (volume and units)

![Top listing agents](figures/tableau/07_top_agents.png)

**Top 100 listing offices** (volume and units)

![Top listing offices](figures/tableau/08_top_offices.png)

| Median close price by zip | Homes sold by zip | Close-to-list ratio by zip (my design) |
|---|---|---|
| ![Median price map](figures/tableau/09_map_median_price.png) | ![Homes sold map](figures/tableau/10_map_homes_sold.png) | ![Close-to-list ratio map](figures/tableau/11_map_close_to_list.png) |

On the close-to-list map, blue zip codes sell above asking and red zip codes sell below.

### Python charts (all of CRMLS)

![New listings vs closed sales](figures/05_listings_vs_sales.png)

![DOM and price ratio trends](figures/06_dom_and_ratio_trends.png)

![Top listing offices](figures/07_top_listing_offices.png)

**What I found** (April 2025–March 2026 vs. April 2024–March 2025)
- **Prices are flat and sales are slowing.** The median close price slipped 1.3% ($795,000 → $785,000), closed sales fell 8.3% (156,985 → 144,030), and average days on market rose from 25 to 29.
- **The market is seasonal.** The peak monthly median was $812,000 in June 2024, and the busiest month for closings was May 2024 with 15,799 sales.
- **Brokerage competition is spread out.** Compass leads with $24.8B in volume across 20,744 sales, but the top 10 offices hold only 24.2% of total volume among 17,326 listing offices.
- **Homes typically sell right at their original asking price.** The close-to-original-list ratio has a median of **1.000** and an average of **0.996**. I excluded 1,364 ratios outside 0.5–1.5 from this metric because they come from placeholder list prices such as $1.

---

## Weeks 11–12: Market Intelligence Report

**Focus market:** Los Angeles County. Full report: [Market Intelligence Report - Diyaa Patel.pdf](<Market Intelligence Report - Diyaa Patel.pdf>). Figures from `week12_report_numbers.py`, matching the Tableau dashboards.

| Metric | Los Angeles | All CRMLS |
|---|---:|---:|
| Closed sales | 82,691 | 335,098 |
| Median close price | $855,000 | $785,000 |
| Median price, latest 12 months vs. prior | +1.2% | −1.3% |
| Median $/sq ft | $594 | $527 |
| Avg. sold-to-list ratio | 100.8% | 100.6% |
| Sold above list price | 46.3% | 42.9% |
| New listings, latest 12 months vs. prior | −18.8% | −19.3% |
| Homes sold, latest 12 months vs. prior | −4.4% | −8.2% |
| Transaction volume, latest 12 months vs. prior | −3.5% | −9.6% |

**Top listing agents in LA County by volume:** Stephanie Vitacco ($231.2M, 217 sales), Tracy B Do ($220.5M, 172), Cesi Pagano ($213.3M, 234), Stephanie Younger ($212.6M, 153), Neal Weichel ($157.5M, 164)

**Top listing offices in LA County by volume:** Compass ($7.82B, 6,415 sales), Coldwell Banker Realty ($3.71B, 3,301), Berkshire Hathaway HomeServices California Properties ($1.66B, 1,508), Equity Union ($1.53B, 1,469), Rodeo Realty ($1.35B, 1,248)

![Focus market snapshot](figures/08_focus_market_snapshot.png)

**Key takeaways**
1. **LA is outperforming the region.** Its median price rose 1.2% while CRMLS fell 1.3%, and dollar volume fell only 3.5% vs. 9.6%.
2. **Shrinking supply is supporting prices.** New listings fell 18.8% while sales fell 4.4%, lifting sales per 100 new listings from 58 to 69.
3. **Competition is cooling, but sellers still lead.** The sold-to-list ratio slipped from 101.2% to 100.3%, yet 46.3% of homes still sell above asking.
4. **Brokerage share is concentrated at the top; agent share is not.** Compass holds 9.8% of LA volume, while the top agent holds 0.3%.

---

## How to Run

1. Put the CRMLS monthly CSVs in your local data folder. Data files are not stored in this repository.
2. Set `IDX_DATA_DIR` to that folder, or edit `BASE_DIR` in each script.
3. Run the scripts in week order. Each one reads the previous week's output.
4. `week11_report_figures.py` regenerates `figures/` and `FINDINGS.md`. Set `FOCUS_AREA` at the top of the script to change the report market.

## Data Privacy

The MLS data is confidential. This repository holds code, aggregate charts, and summary statistics only. No CSV files, raw records, or credentials are included.
