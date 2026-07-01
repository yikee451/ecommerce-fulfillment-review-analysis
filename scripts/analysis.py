"""
E-commerce Fulfillment Experience & Negative Review Analysis

Run from the repository root:
    python scripts/analysis.py

Outputs:
    outputs/findings.md
    outputs/tables/*.csv
    outputs/figures/*.png

Core question:
    Does delivery performance explain negative customer reviews?
"""
from pathlib import Path
import warnings

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "raw"
OUT = ROOT / "outputs"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
for path in [OUT, TABLES, FIGURES]:
    path.mkdir(parents=True, exist_ok=True)


def clean_price(series: pd.Series) -> pd.Series:
    """Remove currency text such as 'R$ ' and convert to float."""
    return (
        series.astype(str)
        .str.replace("R$ ", "", regex=False)
        .str.replace(",", ".", regex=False)
        .astype(float)
    )


def negative_rate(score: pd.Series) -> float:
    """Negative review rate: score <= 2."""
    return (score <= 2).mean() * 100


def save_bar(df: pd.DataFrame, x: str, y: str, title: str, filename: str, rotation: int = 0) -> None:
    ax = df.plot(kind="bar", x=x, y=y, legend=False)
    ax.set_title(title)
    ax.set_xlabel("")
    ax.set_ylabel(y)
    if rotation:
        ax.tick_params(axis="x", rotation=rotation)
    plt.tight_layout()
    plt.savefig(FIGURES / filename, dpi=160)
    plt.close()


def main() -> None:
    # 1. Load data
    orders = pd.read_csv(DATA / "orders.csv")
    items = pd.read_csv(DATA / "order_items.csv")
    products = pd.read_csv(DATA / "products.csv")
    reviews = pd.read_csv(DATA / "reviews.csv")
    customers = pd.read_csv(DATA / "customers.csv")
    translations = pd.read_csv(DATA / "category_translation.csv")
    payments = pd.read_csv(DATA / "payments.csv")

    # 2. Clean and standardize fields
    date_cols = [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]
    for col in date_cols:
        orders[col] = pd.to_datetime(orders[col], errors="coerce")
    reviews["review_creation_date"] = pd.to_datetime(reviews["review_creation_date"], errors="coerce")

    orders["is_delivered"] = orders["order_status"].eq("delivered")

    items["price"] = clean_price(items["price"])
    items["freight_value"] = pd.to_numeric(items["freight_value"], errors="coerce")

    before_dup = len(items)
    items = items.drop_duplicates()
    removed_duplicates = before_dup - len(items)

    # Remove extreme price errors by comparing each item with the median price of the same product.
    product_median_price = items.groupby("product_id")["price"].transform("median")
    before_outlier = len(items)
    items = items[items["price"].le(product_median_price * 10)].copy()
    removed_price_outliers = before_outlier - len(items)

    products["product_category_name"] = products["product_category_name"].astype(str).str.strip().str.lower()
    translations["product_category_name"] = translations["product_category_name"].astype(str).str.strip().str.lower()
    products = products.merge(translations, on="product_category_name", how="left")
    products["category"] = products["product_category_name_english"].fillna(products["product_category_name"])

    # Reviews can have repeated order_id. Keep the latest review record per order.
    reviews = reviews.sort_values("review_creation_date").drop_duplicates("order_id", keep="last")

    # Build order-level product summary.
    item_enriched = items.merge(products[["product_id", "category"]], on="product_id", how="left")
    order_value = item_enriched.groupby("order_id", as_index=False).agg(
        item_count=("order_item_id", "count"),
        order_value=("price", "sum"),
        freight_value=("freight_value", "sum"),
    )
    # Use the most expensive item as the representative category for multi-item orders.
    order_category = (
        item_enriched.sort_values("price", ascending=False)
        .drop_duplicates("order_id")[["order_id", "category"]]
    )

    payment_summary = payments.groupby("order_id", as_index=False).agg(
        payment_value=("payment_value", "sum"),
        payment_installments=("payment_installments", "max"),
        payment_types=("payment_type", lambda x: ", ".join(sorted(x.dropna().unique()))),
    )

    # 3. Create analysis table at order level.
    df = (
        orders.merge(reviews[["order_id", "review_score"]], on="order_id", how="left", validate="1:1")
        .merge(customers[["customer_id", "customer_unique_id", "customer_state"]], on="customer_id", how="left", validate="m:1")
        .merge(order_value, on="order_id", how="left", validate="1:1")
        .merge(order_category, on="order_id", how="left", validate="1:1")
        .merge(payment_summary, on="order_id", how="left", validate="1:1")
    )
    delivered = df[df["is_delivered"]].copy()
    delivered["delivery_days"] = (
        delivered["order_delivered_customer_date"] - delivered["order_purchase_timestamp"]
    ).dt.days
    delivered["seller_processing_days"] = (
        delivered["order_delivered_carrier_date"] - delivered["order_purchase_timestamp"]
    ).dt.days
    delivered["carrier_shipping_days"] = (
        delivered["order_delivered_customer_date"] - delivered["order_delivered_carrier_date"]
    ).dt.days
    delivered["promise_gap_days"] = (
        delivered["order_delivered_customer_date"] - delivered["order_estimated_delivery_date"]
    ).dt.days
    delivered["delivery_breach"] = delivered["promise_gap_days"].gt(0)
    delivered["negative_review"] = delivered["review_score"].le(2)
    delivered["purchase_month"] = delivered["order_purchase_timestamp"].dt.to_period("M").astype(str)
    delivered["delivery_bucket"] = pd.cut(
        delivered["delivery_days"],
        bins=[-np.inf, 7, 14, 21, 30, np.inf],
        labels=["<=7 days", "8-14 days", "15-21 days", "22-30 days", ">30 days"],
    )

    # 4. Analysis tables.
    data_quality = pd.DataFrame(
        [
            ["orders", len(orders), orders["order_id"].nunique(), orders.isna().sum().sum()],
            ["order_items", len(items), items["order_id"].nunique(), items.isna().sum().sum()],
            ["reviews", len(reviews), reviews["order_id"].nunique(), reviews.isna().sum().sum()],
            ["customers", len(customers), customers["customer_id"].nunique(), customers.isna().sum().sum()],
        ],
        columns=["table", "rows", "unique_primary_key", "missing_cells"],
    )

    speed = delivered.groupby("delivery_bucket", observed=True).agg(
        orders=("order_id", "nunique"),
        negative_review_rate=("review_score", negative_rate),
        median_delivery_days=("delivery_days", "median"),
    ).reset_index()

    breach = delivered.groupby("delivery_breach").agg(
        orders=("order_id", "nunique"),
        negative_review_rate=("review_score", negative_rate),
        median_delivery_days=("delivery_days", "median"),
        median_promise_gap_days=("promise_gap_days", "median"),
    ).reset_index()
    breach["delivery_breach"] = breach["delivery_breach"].map({False: "on time or early", True: "late vs promised date"})

    month = delivered.groupby("purchase_month").agg(
        orders=("order_id", "nunique"),
        negative_review_rate=("review_score", negative_rate),
        median_delivery_days=("delivery_days", "median"),
    ).reset_index()

    top_categories = delivered["category"].value_counts().head(8).index
    category = delivered[delivered["category"].isin(top_categories)].groupby("category").agg(
        orders=("order_id", "nunique"),
        negative_review_rate=("review_score", negative_rate),
        median_delivery_days=("delivery_days", "median"),
    ).sort_values("orders", ascending=False).reset_index()

    stratified = delivered[delivered["category"].isin(top_categories)].pivot_table(
        index="category",
        columns="delivery_bucket",
        values="review_score",
        aggfunc=negative_rate,
        observed=True,
    ).round(1)

    segment = delivered.dropna(subset=["seller_processing_days", "carrier_shipping_days"]).copy()
    segment_summary = segment.groupby("negative_review").agg(
        orders=("order_id", "nunique"),
        median_seller_processing_days=("seller_processing_days", "median"),
        median_carrier_shipping_days=("carrier_shipping_days", "median"),
        median_delivery_days=("delivery_days", "median"),
    ).reset_index()
    segment_summary["negative_review"] = segment_summary["negative_review"].map({False: "score 3-5", True: "score 1-2"})

    # RFM at customer level.
    analysis_date = delivered["order_purchase_timestamp"].max() + pd.Timedelta(days=1)
    customer_rfm = delivered.groupby("customer_unique_id").agg(
        recency_days=("order_purchase_timestamp", lambda s: (analysis_date - s.max()).days),
        frequency=("order_id", "nunique"),
        monetary_value=("payment_value", "sum"),
    ).reset_index()
    repeat_purchase_rate = customer_rfm["frequency"].gt(1).mean() * 100

    # Logistic regression: negative review ~ delivery bucket + state + category.
    logistic_table = None
    logistic_note = ""
    try:
        import statsmodels.formula.api as smf
        model_data = delivered.dropna(subset=["delivery_bucket", "review_score", "customer_state", "category"]).copy()
        top_states = model_data["customer_state"].value_counts().head(5).index
        model_data["state_group"] = np.where(model_data["customer_state"].isin(top_states), model_data["customer_state"], "OTHER")
        model_data["category_group"] = np.where(model_data["category"].isin(top_categories), model_data["category"], "other")
        model_data["bad"] = model_data["negative_review"].astype(int)
        model = smf.logit("bad ~ C(delivery_bucket) + C(state_group) + C(category_group)", data=model_data).fit(disp=False)
        params = model.params
        conf = model.conf_int()
        logistic_table = pd.DataFrame({
            "term": params.index,
            "odds_ratio": np.exp(params.values),
            "ci_low": np.exp(conf[0].values),
            "ci_high": np.exp(conf[1].values),
            "p_value": model.pvalues.values,
        })
        logistic_table = logistic_table[logistic_table["term"].str.contains("delivery_bucket", regex=False)].copy()
        logistic_table[["odds_ratio", "ci_low", "ci_high"]] = logistic_table[["odds_ratio", "ci_low", "ci_high"]].round(2)
        logistic_table["p_value"] = logistic_table["p_value"].map(lambda x: f"{x:.2e}")
        logistic_note = f"Model observations: {int(model.nobs):,}; pseudo R-squared: {model.prsquared:.3f}."
    except Exception as exc:  # pragma: no cover
        logistic_table = pd.DataFrame({"note": ["statsmodels is unavailable or model fitting failed", str(exc)]})
        logistic_note = "Logistic regression was skipped. Install statsmodels and rerun the script."

    # Counterfactual: bring >21-day orders to the 15-21 day negative review rate.
    slow_mask = delivered["delivery_days"].gt(21)
    baseline_rate = delivered["negative_review"].mean() * 100
    target_rate = delivered.loc[delivered["delivery_bucket"].eq("15-21 days"), "negative_review"].mean()
    slow_count = int(slow_mask.sum())
    saved_reviews = delivered.loc[slow_mask, "negative_review"].sum() - slow_count * target_rate
    counterfactual_rate = (delivered["negative_review"].mean() - saved_reviews / len(delivered)) * 100
    counterfactual = pd.DataFrame({
        "scenario": ["baseline", "if >21-day orders match 15-21-day negative review rate"],
        "negative_review_rate": [baseline_rate, counterfactual_rate],
    })

    # 5. Save tables.
    tables = {
        "data_quality.csv": data_quality,
        "delivery_bucket_summary.csv": speed,
        "delivery_breach_summary.csv": breach,
        "monthly_trend.csv": month,
        "category_summary.csv": category,
        "category_by_delivery_bucket.csv": stratified.reset_index(),
        "delivery_segment_summary.csv": segment_summary,
        "customer_rfm_sample.csv": customer_rfm.head(200),
        "logistic_delivery_odds_ratios.csv": logistic_table,
        "counterfactual_summary.csv": counterfactual,
    }
    for filename, table in tables.items():
        table.to_csv(TABLES / filename, index=False)

    # 6. Save figures.
    save_bar(speed, "delivery_bucket", "negative_review_rate", "Negative review rate rises with delivery time", "negative_rate_by_delivery_bucket.png", rotation=25)
    save_bar(breach, "delivery_breach", "negative_review_rate", "Missing the promised date is a major review risk", "negative_rate_by_breach.png", rotation=15)
    ax = month.plot(x="purchase_month", y="negative_review_rate", legend=False)
    ax.set_title("Monthly negative review rate")
    ax.set_xlabel("")
    ax.set_ylabel("negative_review_rate")
    ax.tick_params(axis="x", rotation=45)
    plt.tight_layout()
    plt.savefig(FIGURES / "monthly_negative_review_rate.png", dpi=160)
    plt.close()
    save_bar(category, "category", "negative_review_rate", "Negative review rate by top category", "negative_rate_by_category.png", rotation=45)

    # 7. Save findings markdown.
    def md_table(table: pd.DataFrame, digits: int = 1) -> str:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            return table.round(digits).to_markdown(index=False)

    key_fast = speed.loc[speed["delivery_bucket"].eq("<=7 days"), "negative_review_rate"].iloc[0]
    key_slow = speed.loc[speed["delivery_bucket"].eq(">30 days"), "negative_review_rate"].iloc[0]
    on_time_rate = breach.loc[breach["delivery_breach"].eq("on time or early"), "negative_review_rate"].iloc[0]
    late_rate = breach.loc[breach["delivery_breach"].eq("late vs promised date"), "negative_review_rate"].iloc[0]

    findings = f"""# Findings: E-commerce Fulfillment Experience & Negative Reviews

## Executive summary

This project analyzes whether delivery performance explains negative customer reviews in an Olist e-commerce order sample. The analysis uses an order-level table built from orders, reviews, customers, product categories, order items, and payments.

Key results:

- Orders delivered within 7 days have a **{key_fast:.1f}%** negative review rate, while orders delivered after 30 days have a **{key_slow:.1f}%** negative review rate.
- Orders delivered later than the promised delivery date have a **{late_rate:.1f}%** negative review rate, compared with **{on_time_rate:.1f}%** for orders delivered on time or early.
- A counterfactual estimate suggests that reducing the review risk of orders taking more than 21 days to the 15-21 day bucket level would reduce the overall negative review rate from **{baseline_rate:.1f}%** to **{counterfactual_rate:.1f}%**.
- Customer repeat purchase rate in this sample is **{repeat_purchase_rate:.1f}%**, so the platform appears more acquisition-driven than retention-driven.

## Data quality checks

{md_table(data_quality, 0)}

Cleaning decisions:

- Delivery timestamp missingness was treated as structural because undelivered orders naturally have no customer delivery date. The analysis keeps an `is_delivered` flag instead of dropping these rows blindly.
- Price strings containing `R$` were standardized before numeric conversion.
- {removed_duplicates} duplicated item rows were removed.
- {removed_price_outliers} extreme price rows were removed using a product-level median rule.

## Delivery time and negative review rate

{md_table(speed)}

## Promised-date breach analysis

{md_table(breach)}

## Category summary

{md_table(category)}

## Delivery segment check

{md_table(segment_summary)}

## Logistic regression: delivery bucket odds ratios

{logistic_note}

{md_table(logistic_table, 3)}

## Business recommendations

1. **Promise-date calibration**: late delivery relative to the promised date is a stronger customer-experience risk than absolute delivery time alone. The platform should set promised delivery windows using route/category-level historical percentiles rather than optimistic averages.
2. **Long-tail delivery intervention**: orders expected to exceed 21 days should trigger proactive notifications, coupon compensation, or carrier switching.
3. **Peak-month capacity planning**: monthly trend spikes should be reviewed against campaign calendars and carrier constraints. Capacity should be secured before high-volume periods.

## Evidence boundary

This is observational data. The analysis supports a strong operational association between delivery performance and review outcomes, but an A/B test would be needed to confirm the causal impact of notifications, coupons, or promise-date changes.
"""
    (OUT / "findings.md").write_text(findings, encoding="utf-8")

    print("Analysis complete.")
    print(f"Findings: {OUT / 'findings.md'}")
    print(f"Tables: {TABLES}")
    print(f"Figures: {FIGURES}")


if __name__ == "__main__":
    main()
