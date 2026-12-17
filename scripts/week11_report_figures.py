#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Weeks 11–12: Portfolio figures and written findings

Builds the charts and summary numbers shown in the repository README and
the 1-page market intelligence report.

Only aggregated results are saved (PNG charts and a Markdown summary).
No row-level MLS data is written into the repository.

Outputs (committed to GitHub)
-----------------------------
figures/*.png   charts embedded in the README
FINDINGS.md     key numbers for every phase, written from the data

Set FOCUS_AREA below to the county, city, or zip code chosen for the
1-page market intelligence report.
"""

import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import pandas as pd

# ---------------------------------------------------------
# Settings
# ---------------------------------------------------------
BASE_DIR = Path(
    os.environ.get(
        "IDX_DATA_DIR",
        "/Users/diyaapatel/Desktop/IDX-Exchange-Internship-Data",
    )
)
PROCESSED_DIR = BASE_DIR / "processed"

REPO_DIR = Path(__file__).resolve().parent.parent
FIG_DIR = REPO_DIR / "figures"
FIG_DIR.mkdir(exist_ok=True)
FINDINGS_FILE = REPO_DIR / "FINDINGS.md"

# Report focus. FOCUS_LEVEL is "CountyOrParish", "City", or "PostalCode".
FOCUS_LEVEL = "CountyOrParish"
FOCUS_AREA = "Los Angeles"

FILES = {
    "sold_combined": PROCESSED_DIR / "combined_sold_residential.csv",
    "sold_cleaned": PROCESSED_DIR / "sold_cleaned.csv",
    "sold_flagged": PROCESSED_DIR / "sold_full_with_outlier_flags.csv",
    "sold_filtered": PROCESSED_DIR / "sold_outliers_filtered.csv",
    "listings": PROCESSED_DIR / "listings_feature_engineered.csv",
}

COLORS = {"main": "#2b6cb0", "second": "#dd6b20", "grey": "#a0aec0"}
plt.rcParams.update({
    "figure.dpi": 120,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.3,
    "font.size": 10,
})

findings = []  # Markdown lines for FINDINGS.md


def note(text=""):
    findings.append(text)
    print(text)


def read_columns(path, columns):
    """Read only the requested columns that exist in the file."""
    if not path.exists():
        print(f"  Skipped (not found): {path.name}")
        return None
    available = pd.read_csv(path, nrows=0).columns.tolist()
    use = [c for c in columns if c in available]
    df = pd.read_csv(path, usecols=use, low_memory=False,
                     dtype={"PostalCode": "string"} if "PostalCode" in use else None)
    for c in df.columns:
        if c in NUMERIC:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def save(fig, name):
    fig.tight_layout()
    fig.savefig(FIG_DIR / name, bbox_inches="tight")
    plt.close(fig)
    print(f"  Saved figures/{name}")


def money(x):
    return f"${x:,.0f}"


def pct(x):
    return f"{x:.1%}"


NUMERIC = {
    "ClosePrice", "ListPrice", "OriginalListPrice", "LivingArea",
    "DaysOnMarket", "CloseToOriginalListPriceRatio", "PricePerSquareFoot",
    "ListingToContractDays", "ContractToCloseDays", "MortgageRate",
    "MonthlyMortgageRate", "CloseToListPriceRatio",
}

SOLD_COLS = [
    "ListingKey", "CloseDate", "ListingContractDate", "City", "CountyOrParish",
    "PostalCode", "PropertyType", "PropertySubType", "ClosePrice", "ListPrice",
    "OriginalListPrice", "LivingArea", "DaysOnMarket",
    "CloseToOriginalListPriceRatio", "PricePerSquareFoot",
    "ListingToContractDays", "ContractToCloseDays", "MortgageRate",
    "MonthlyMortgageRate", "ListOfficeName", "ListAgentFullName", "ListAgentFirstName",
    "ListAgentLastName",
]

# =========================================================
# Load data
# =========================================================
print("Loading analysis dataset (Week 7 filtered sold records)...")
sold = read_columns(FILES["sold_filtered"], SOLD_COLS)
if sold is None:
    raise SystemExit("Run Weeks 1–7 first: sold_outliers_filtered.csv is required.")

# Week 3 saved the rate as MonthlyMortgageRate.
if "MortgageRate" not in sold.columns and "MonthlyMortgageRate" in sold.columns:
    sold = sold.rename(columns={"MonthlyMortgageRate": "MortgageRate"})
filtered_rows = len(sold)  # Week 7 output size, before date checks below
sold["CloseDate"] = pd.to_datetime(sold["CloseDate"], errors="coerce")
sold = sold[sold["CloseDate"].notna() & (sold["ClosePrice"] > 0)]
sold = sold[sold["CloseDate"] >= "2024-01-01"]
if "PropertyType" in sold.columns:
    sold = sold[sold["PropertyType"] == "Residential"]
sold["Month"] = sold["CloseDate"].dt.to_period("M").dt.to_timestamp()

# Recompute the engineered metrics if a column is missing.
if "CloseToOriginalListPriceRatio" not in sold.columns:
    sold["CloseToOriginalListPriceRatio"] = sold["ClosePrice"] / sold["OriginalListPrice"]
if "PricePerSquareFoot" not in sold.columns:
    sold["PricePerSquareFoot"] = sold["ClosePrice"] / sold["LivingArea"].where(sold["LivingArea"] > 0)
if "ListPrice" in sold.columns:
    sold["SaleToListRatio"] = sold["ClosePrice"] / sold["ListPrice"].where(sold["ListPrice"] > 0)

# Placeholder list prices (e.g. $1) create impossible ratios such as 500,000.
# Keep ratios between 0.5 and 1.5 for ratio metrics only; the sale stays in.
RATIO_MIN, RATIO_MAX = 0.5, 1.5
bad_ratio = {}
for col in ["CloseToOriginalListPriceRatio", "SaleToListRatio"]:
    if col in sold.columns:
        bad = ~sold[col].between(RATIO_MIN, RATIO_MAX) & sold[col].notna()
        bad_ratio[col] = int(bad.sum())
        sold.loc[bad, col] = pd.NA
        sold[col] = pd.to_numeric(sold[col], errors="coerce")

first_month = sold["Month"].min()
last_month = sold["Month"].max()

note("# Key Findings")
note()
note("_Generated by `scripts/week11_report_figures.py` from cleaned, "
     "Residential-only CRMLS sold data. Figures cover "
     f"{first_month:%B %Y} through {last_month:%B %Y}._")
note()

# =========================================================
# Week 1: data assembly
# =========================================================
note("## Week 1: Data Assembly")
combined = read_columns(FILES["sold_combined"], ["PropertyType"])
if combined is not None:
    note(f"- Combined Residential sold records: **{len(combined):,}**")
note(f"- Final analysis dataset after cleaning and outlier filtering: "
     f"**{len(sold):,}** closed sales")
note()

# =========================================================
# Weeks 2–3: EDA and mortgage rates
# =========================================================
note("## Weeks 2–3: Exploratory Analysis and Mortgage Rates")
med_price = sold["ClosePrice"].median()
avg_price = sold["ClosePrice"].mean()
med_dom = sold["DaysOnMarket"].median()
note(f"- Median close price: **{money(med_price)}**; average: "
     f"**{money(avg_price)}**. The average is higher than the median because "
     f"a smaller number of very expensive homes pull it up (right-skewed prices).")
note(f"- Median days on market: **{med_dom:.0f}**")
if "SaleToListRatio" in sold.columns:
    r = sold["SaleToListRatio"].dropna()
    note(f"- Sold above list price: **{pct((r > 1).mean())}**; at list: "
         f"**{pct((r == 1).mean())}**; below list: **{pct((r < 1).mean())}**")

# Figure: DOM distribution
fig, ax = plt.subplots(figsize=(7, 4))
dom = sold["DaysOnMarket"].dropna()
ax.hist(dom.clip(upper=dom.quantile(0.99)), bins=50, color=COLORS["main"])
ax.axvline(med_dom, color=COLORS["second"], ls="--", label=f"Median: {med_dom:.0f} days")
ax.set(title="Days on Market Distribution (Closed Sales)",
       xlabel="Days on market", ylabel="Number of sales")
ax.legend()
save(fig, "01_dom_distribution.png")

# Figure: monthly median price vs mortgage rate
monthly = sold.groupby("Month").agg(
    MedianClosePrice=("ClosePrice", "median"),
    ClosedSales=("ClosePrice", "size"),
    AvgDOM=("DaysOnMarket", "mean"),
    AvgCloseToOrigRatio=("CloseToOriginalListPriceRatio", "mean"),
    MedianPPSF=("PricePerSquareFoot", "median"),
    MortgageRate=("MortgageRate", "mean") if "MortgageRate" in sold.columns else ("ClosePrice", "size"),
)
fig, ax = plt.subplots(figsize=(9, 4.5))
ax.plot(monthly.index, monthly["MedianClosePrice"], color=COLORS["main"], marker="o", ms=3)
ax.set_ylabel("Median close price", color=COLORS["main"])
ax.yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
if "MortgageRate" in sold.columns:
    ax2 = ax.twinx()
    ax2.plot(monthly.index, monthly["MortgageRate"], color=COLORS["second"], ls="--")
    ax2.set_ylabel("30-yr fixed mortgage rate (%)", color=COLORS["second"])
    ax2.grid(False)
    corr_price = monthly["MedianClosePrice"].corr(monthly["MortgageRate"])
    corr_vol = monthly["ClosedSales"].corr(monthly["MortgageRate"])
    note(f"- 30-year mortgage rates ranged from **{monthly['MortgageRate'].min():.2f}%** to "
         f"**{monthly['MortgageRate'].max():.2f}%** over the period.")
    note(f"- Month-level correlation with the mortgage rate: median price "
         f"**{corr_price:+.2f}**, number of closed sales **{corr_vol:+.2f}** "
         f"(correlation is not causation; seasonality also drives both).")
ax.set_title("Monthly Median Close Price vs. 30-Year Mortgage Rate")
save(fig, "02_price_vs_mortgage_rate.png")
if bad_ratio:
    note(f"- Ratios outside {RATIO_MIN}–{RATIO_MAX} were treated as missing for ratio "
         f"metrics only (placeholder list prices such as $1): "
         + ", ".join(f"{k} {v:,}" for k, v in bad_ratio.items()) + " records.")
note()

# =========================================================
# Weeks 4–5: data quality
# =========================================================
note("## Weeks 4–5: Data Cleaning and Validation")
cleaned_cols = pd.read_csv(FILES["sold_cleaned"], nrows=0).columns.tolist() \
    if FILES["sold_cleaned"].exists() else []
flag_cols = [c for c in cleaned_cols if c.endswith("_flag")]
if flag_cols:
    flags = pd.read_csv(FILES["sold_cleaned"], usecols=flag_cols, low_memory=False)
    counts = flags.apply(
        lambda s: s.astype(str).str.lower().isin(["true", "1"]).sum()
    ).sort_values()
    counts = counts[counts > 0]
    note(f"- Records checked: **{len(flags):,}**. Records were flagged, "
         f"not deleted, so the raw data stays intact.")
    for name, n in counts.sort_values(ascending=False).items():
        note(f"  - `{name}`: {n:,} ({n / len(flags):.2%})")
    if len(counts):
        fig, ax = plt.subplots(figsize=(8, 0.4 * len(counts) + 1.5))
        ax.barh(counts.index.str.replace("_flag", "").str.replace("_", " "),
                counts.values, color=COLORS["main"])
        ax.set(title="Data Quality Flags (Sold Records)", xlabel="Records flagged")
        save(fig, "03_data_quality_flags.png")
note()

# =========================================================
# Week 6: engineered metrics and segments
# =========================================================
note("## Week 6: Feature Engineering and Market Metrics")
for col, label in [
    ("CloseToOriginalListPriceRatio", "Average close-to-original-list ratio"),
    ("PricePerSquareFoot", "Median price per sq ft"),
    ("ListingToContractDays", "Median listing-to-contract days"),
    ("ContractToCloseDays", "Median contract-to-close (escrow) days"),
]:
    if col in sold.columns:
        val = sold[col].mean() if "Ratio" in col else sold[col].median()
        if "Ratio" in col:
            label += f" (median {sold[col].median():.3f})"
        shown = f"{val:.3f}" if "Ratio" in col else (money(val) if "Price" in col else f"{val:.0f}")
        note(f"- {label}: **{shown}**")

if "CountyOrParish" in sold.columns:
    county = (sold.groupby("CountyOrParish")
              .agg(Sales=("ClosePrice", "size"), MedianPrice=("ClosePrice", "median"),
                   MedianPPSF=("PricePerSquareFoot", "median"))
              .query("Sales >= 500").sort_values("MedianPrice"))
    top = county.tail(15)
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.barh(top.index, top["MedianPrice"], color=COLORS["main"])
    ax.xaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    ax.set(title="Median Close Price by County (500+ sales)", xlabel="Median close price")
    save(fig, "04_median_price_by_county.png")
    note(f"- Highest median-price county (500+ sales): **{county.index[-1]}** "
         f"({money(county['MedianPrice'].iloc[-1])}); lowest: **{county.index[0]}** "
         f"({money(county['MedianPrice'].iloc[0])}).")

if "PropertySubType" in sold.columns:
    sub = (sold.groupby("PropertySubType")
           .agg(Sales=("ClosePrice", "size"), MedianPrice=("ClosePrice", "median"),
                MedianPPSF=("PricePerSquareFoot", "median"),
                MedianDOM=("DaysOnMarket", "median"))
           .query("Sales >= 200").sort_values("Sales", ascending=False))
    note()
    note("| Property subtype | Sales | Median price | Median $/sq ft | Median DOM |")
    note("|---|---:|---:|---:|---:|")
    for name, r in sub.iterrows():
        note(f"| {name} | {r.Sales:,.0f} | {money(r.MedianPrice)} | "
             f"{money(r.MedianPPSF)} | {r.MedianDOM:.0f} |")
note()

# =========================================================
# Week 7: outliers
# =========================================================
note("## Week 7: Outlier Detection")
flagged = read_columns(FILES["sold_flagged"], ["ClosePrice", "LivingArea", "DaysOnMarket"])
if flagged is not None:
    removed = len(flagged) - filtered_rows
    note(f"- IQR filtering on ClosePrice, LivingArea, and DaysOnMarket: "
         f"{len(flagged):,} → {filtered_rows:,} records ({removed / len(flagged):.1%} set aside).")
    note()
    note("| Field | Median before | Median after |")
    note("|---|---:|---:|")
    for c in ["ClosePrice", "LivingArea", "DaysOnMarket"]:
        if c not in flagged.columns or c not in sold.columns:
            continue
        b, a = flagged[c].median(), sold[c].median()
        fmt = money if c == "ClosePrice" else (lambda v: f"{v:,.0f}")
        note(f"| {c} | {fmt(b)} | {fmt(a)} |")
note()

# =========================================================
# Weeks 8–10: market trends (mirrors the Tableau dashboards)
# =========================================================
note("## Weeks 8–10: Market Trends (Tableau dashboard companion)")

listings = read_columns(FILES["listings"],
                        ["ListingKey", "ListingContractDate", "PropertyType"])
if listings is not None:
    if "PropertyType" in listings.columns:
        listings = listings[listings["PropertyType"] == "Residential"]
    listings["Month"] = pd.to_datetime(listings["ListingContractDate"], errors="coerce") \
        .dt.to_period("M").dt.to_timestamp()
    listings = listings[listings["Month"] >= "2024-01-01"]
    if "ListingKey" in listings.columns:
        listings = listings.drop_duplicates("ListingKey")
    monthly["NewListings"] = listings.groupby("Month").size()

fig, ax = plt.subplots(figsize=(9, 4.5))
if "NewListings" in monthly.columns:
    ax.plot(monthly.index, monthly["NewListings"], label="New listings", color=COLORS["second"])
ax.plot(monthly.index, monthly["ClosedSales"], label="Closed sales", color=COLORS["main"])
ax.yaxis.set_major_formatter(mtick.StrMethodFormatter("{x:,.0f}"))
ax.set(title="New Listings vs. Closed Sales by Month", ylabel="Count")
ax.legend()
save(fig, "05_listings_vs_sales.png")

fig, axes = plt.subplots(1, 2, figsize=(11, 4))
axes[0].plot(monthly.index, monthly["AvgDOM"], color=COLORS["main"])
axes[0].set(title="Average Days on Market", ylabel="Days")
axes[1].plot(monthly.index, monthly["AvgCloseToOrigRatio"], color=COLORS["main"])
axes[1].axhline(1, color=COLORS["grey"], ls="--")
axes[1].yaxis.set_major_formatter(mtick.PercentFormatter(1.0))
axes[1].set(title="Average Close-to-Original-List Ratio")
for a in axes:
    a.tick_params(axis="x", rotation=45)
save(fig, "06_dom_and_ratio_trends.png")

# Year-over-year comparison of the latest 12 months with the 12 months before.
latest12 = monthly.loc[monthly.index > last_month - pd.DateOffset(months=12)]
prior12 = monthly.loc[(monthly.index <= last_month - pd.DateOffset(months=12)) &
                      (monthly.index > last_month - pd.DateOffset(months=24))]
if len(prior12) >= 6:
    cur = sold[sold["Month"].isin(latest12.index)]
    prev = sold[sold["Month"].isin(prior12.index)]
    chg = cur["ClosePrice"].median() / prev["ClosePrice"].median() - 1
    note(f"- Latest 12 months vs. prior 12: median close price "
         f"{money(prev['ClosePrice'].median())} → {money(cur['ClosePrice'].median())} "
         f"(**{chg:+.1%}**); closed sales {len(prev):,} → {len(cur):,} "
         f"(**{len(cur) / len(prev) - 1:+.1%}**); average DOM "
         f"{prev['DaysOnMarket'].mean():.0f} → {cur['DaysOnMarket'].mean():.0f} days.")
peak = monthly["MedianClosePrice"].idxmax()
note(f"- Highest monthly median close price: **{money(monthly['MedianClosePrice'].max())}** "
     f"in {peak:%B %Y}.")
busiest = monthly["ClosedSales"].idxmax()
note(f"- Busiest month for closings: **{busiest:%B %Y}** "
     f"({monthly['ClosedSales'].max():,.0f} sales).")

# Competitive landscape
if "ListOfficeName" in sold.columns:
    offices = (sold.groupby("ListOfficeName")
               .agg(Volume=("ClosePrice", "sum"), Units=("ClosePrice", "size"))
               .sort_values("Volume", ascending=False))
    top10 = offices.head(10)
    share = top10["Volume"].sum() / offices["Volume"].sum()
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(top10.index[::-1], top10["Volume"][::-1] / 1e9, color=COLORS["main"])
    ax.set(title="Top 10 Listing Offices by Sales Volume", xlabel="Sales volume ($ billions)")
    save(fig, "07_top_listing_offices.png")
    note(f"- Top listing office by sales volume: **{offices.index[0]}** "
         f"({money(offices['Volume'].iloc[0])} across {offices['Units'].iloc[0]:,} sales).")
    note(f"- The top 10 listing offices account for **{pct(share)}** of total sales "
         f"volume across {len(offices):,} offices.")
note()

# =========================================================
# Weeks 11–12: focus market for the 1-page report
# =========================================================
note(f"## Weeks 11–12: Focus Market ({FOCUS_AREA})")
if FOCUS_LEVEL in sold.columns:
    area = sold[sold[FOCUS_LEVEL].astype(str).str.strip().str.lower()
                == str(FOCUS_AREA).strip().lower()]
    if len(area) == 0:
        note(f"- No sales found where {FOCUS_LEVEL} = {FOCUS_AREA}. Check the spelling.")
    else:
        am = area.groupby("Month").agg(
            MedianClosePrice=("ClosePrice", "median"),
            Sales=("ClosePrice", "size"),
            AvgDOM=("DaysOnMarket", "mean"),
            Ratio=("CloseToOriginalListPriceRatio", "mean"),
            PPSF=("PricePerSquareFoot", "median"),
        )
        note(f"- Closed sales: **{len(area):,}**; median close price "
             f"**{money(area['ClosePrice'].median())}** vs. "
             f"{money(med_price)} for all of CRMLS.")
        note(f"- Median $/sq ft: **{money(area['PricePerSquareFoot'].median())}**; "
             f"average close-to-original-list ratio: "
             f"**{area['CloseToOriginalListPriceRatio'].mean():.3f}** "
             f"(median {area['CloseToOriginalListPriceRatio'].median():.3f}); "
             f"median DOM: **{area['DaysOnMarket'].median():.0f}** days.")
        if "SaleToListRatio" in area.columns:
            note(f"- Share sold above list price: "
                 f"**{pct((area['SaleToListRatio'] > 1).mean())}**")
        a_cur = area[area["Month"].isin(latest12.index)]
        a_prev = area[area["Month"].isin(prior12.index)]
        if len(a_prev) > 0:
            note(f"- Latest 12 months vs. prior 12: median price "
                 f"**{a_cur['ClosePrice'].median() / a_prev['ClosePrice'].median() - 1:+.1%}**, "
                 f"sales **{len(a_cur) / len(a_prev) - 1:+.1%}**.")
        if "ListOfficeName" in area.columns:
            ao = (area.groupby("ListOfficeName")
                  .agg(Volume=("ClosePrice", "sum"), Units=("ClosePrice", "size"))
                  .sort_values("Volume", ascending=False).head(5))
            note("- Top 5 listing offices by volume:")
            for name, r in ao.iterrows():
                note(f"  - {name}: {money(r.Volume)} ({r.Units:,.0f} sales)")

        fig, axes = plt.subplots(2, 2, figsize=(11, 7))
        axes[0, 0].plot(am.index, am["MedianClosePrice"], color=COLORS["main"])
        axes[0, 0].yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
        axes[0, 0].set_title("Median close price")
        axes[0, 1].bar(am.index, am["Sales"], width=20, color=COLORS["main"])
        axes[0, 1].set_title("Closed sales")
        axes[1, 0].plot(am.index, am["AvgDOM"], color=COLORS["main"])
        axes[1, 0].set_title("Average days on market")
        axes[1, 1].plot(am.index, am["Ratio"], color=COLORS["main"])
        axes[1, 1].axhline(1, color=COLORS["grey"], ls="--")
        axes[1, 1].yaxis.set_major_formatter(mtick.PercentFormatter(1.0))
        axes[1, 1].set_title("Close-to-original-list ratio")
        for a in axes.flat:
            a.tick_params(axis="x", rotation=45)
        fig.suptitle(f"{FOCUS_AREA}: Market Snapshot", fontsize=13)
        save(fig, "08_focus_market_snapshot.png")

note()

# =========================================================
# Appendix: tables and charts already saved by Weeks 2–7
# =========================================================
OUTPUT_DIR = BASE_DIR / "outputs"


def md_table(df, max_rows=25):
    """Convert a small DataFrame into a Markdown table (no extra packages)."""
    df = df.head(max_rows).copy()
    for c in df.columns:
        if pd.api.types.is_float_dtype(df[c]):
            df[c] = df[c].map(lambda v: "" if pd.isna(v) else
                              (f"{v:,.2f}" if abs(v) < 100 else f"{v:,.0f}"))
    header = "| " + " | ".join(map(str, df.columns)) + " |"
    rule = "|" + "---|" * len(df.columns)
    rows = ["| " + " | ".join("" if pd.isna(v) else str(v) for v in r) + " |"
            for r in df.itertuples(index=False)]
    return "\n".join([header, rule] + rows)


APPENDIX = [
    ("Weeks 2–3: Numeric percentiles (sold)", "eda_numeric_percentiles.csv", None),
    ("Weeks 2–3: IQR outlier counts by field", "eda_outlier_summary.csv", None),
    ("Weeks 2–3: Median close price by county", "county_price_summary.csv", 15),
    ("Weeks 2–3: Monthly 30-year mortgage rates", "monthly_mortgage_rates.csv", 40),
    ("Weeks 4–5: Sold validation summary", "sold_validation_summary.csv", None),
    ("Weeks 4–5: Listings validation summary", "listings_validation_summary.csv", None),
    ("Week 6: Sold by property subtype", "sold_by_property_subtype.csv", 10),
    ("Week 6: Sold by county", "sold_by_county.csv", 15),
    ("Week 7: IQR outlier summary", "week7_outlier_summary.csv", None),
    ("Week 7: Before vs. after filtering", "week7_before_after_comparison.csv", None),
]

appendix_written = False
for title, file_name, limit in APPENDIX:
    path = OUTPUT_DIR / file_name
    if not path.exists():
        continue
    if not appendix_written:
        note("## Appendix: Summary Tables from Weeks 2–7")
        note()
        appendix_written = True
    table = pd.read_csv(path)
    # Unnamed first column = saved index (e.g. statistic names); give it a label.
    table = table.rename(columns={c: "Field" for c in table.columns if c.startswith("Unnamed")})
    # Mortgage table: only the months covered by the MLS data.
    if "MortgageMonth" in table.columns:
        table = table[table["MortgageMonth"].astype(str) >= "2024-01"]
    # Group tables: hide groups too small to give a reliable median.
    count_col = next((c for c in ["PropertyCount", "count"] if c in table.columns), None)
    if count_col and file_name != "eda_numeric_percentiles.csv":
        table = table[pd.to_numeric(table[count_col], errors="coerce") >= 100]
    note(f"### {title}")
    note()
    note(md_table(table, limit or 25))
    note()

# Columns over 90% missing (Weeks 2–3 deliverable)
for name in ["sold", "listings"]:
    path = OUTPUT_DIR / f"{name}_missing_values.csv"
    if path.exists():
        mv = pd.read_csv(path)
        mv = mv.rename(columns={c: "Column" for c in mv.columns if c.startswith("Unnamed")})
        pct_col = next((c for c in mv.columns if "percent" in c.lower() or "%" in c), mv.columns[-1])
        mv[pct_col] = pd.to_numeric(mv[pct_col], errors="coerce")
        high = mv[mv[pct_col] > 90].sort_values(pct_col, ascending=False)
        if len(high):
            note(f"### Columns over 90% missing ({name})")
            note()
            note(md_table(high, 40))
            note()

# Copy the distribution and outlier charts made in Weeks 2 and 7.
import shutil
for sub in ["eda_graphs", "outlier_graphs"]:
    src = OUTPUT_DIR / sub
    if src.exists():
        dest = FIG_DIR / sub
        dest.mkdir(exist_ok=True)
        for png in src.glob("*.png"):
            shutil.copy2(png, dest / png.name)
        print(f"  Copied {sub}/ charts into figures/{sub}/")

note("## Key Takeaways")
note()
note("_Write 3–5 takeaways in your own words, based on the numbers above._")

FINDINGS_FILE.write_text("\n".join(findings) + "\n")
print(f"\nSaved {FINDINGS_FILE.name} and {len(list(FIG_DIR.glob('*.png')))} figures.")
