# Findings: E-commerce Fulfillment Experience & Negative Reviews

## Executive summary

This project analyzes whether delivery performance explains negative customer reviews in an Olist e-commerce order sample. The analysis uses an order-level table built from orders, reviews, customers, product categories, order items, and payments.

Key results:

- Orders delivered within 7 days have a **7.9%** negative review rate, while orders delivered after 30 days have a **65.1%** negative review rate.
- Orders delivered later than the promised delivery date have a **62.8%** negative review rate, compared with **9.6%** for orders delivered on time or early.
- A counterfactual estimate suggests that reducing the review risk of orders taking more than 21 days to the 15-21 day bucket level would reduce the overall negative review rate from **13.2%** to **9.9%**.
- Customer repeat purchase rate in this sample is **0.7%**, so the platform appears more acquisition-driven than retention-driven.

## Data quality checks

| table       |   rows |   unique_primary_key |   missing_cells |
|:------------|-------:|---------------------:|----------------:|
| orders      |  20000 |                20000 |            1022 |
| order_items |  22735 |                19832 |               0 |
| reviews     |  20000 |                20000 |               0 |
| customers   |  20000 |                20000 |               0 |

Cleaning decisions:

- Delivery timestamp missingness was treated as structural because undelivered orders naturally have no customer delivery date. The analysis keeps an `is_delivered` flag instead of dropping these rows blindly.
- Price strings containing `R$` were standardized before numeric conversion.
- 0 duplicated item rows were removed.
- 0 extreme price rows were removed using a product-level median rule.

## Delivery time and negative review rate

| delivery_bucket   |   orders |   negative_review_rate |   median_delivery_days |
|:------------------|---------:|-----------------------:|-----------------------:|
| <=7 days          |     6840 |                    7.9 |                      5 |
| 8-14 days         |     7253 |                    9.9 |                     10 |
| 15-21 days        |     3054 |                   12.4 |                     17 |
| 22-30 days        |     1405 |                   26.6 |                     25 |
| >30 days          |      842 |                   65.1 |                     37 |

## Promised-date breach analysis

| delivery_breach       |   orders |   negative_review_rate |   median_delivery_days |   median_promise_gap_days |
|:----------------------|---------:|-----------------------:|-----------------------:|--------------------------:|
| on time or early      |    18085 |                    9.6 |                      9 |                       -13 |
| late vs promised date |     1311 |                   62.8 |                     31 |                         6 |

## Category summary

| category              |   orders |   negative_review_rate |   median_delivery_days |
|:----------------------|---------:|-----------------------:|-----------------------:|
| bed_bath_table        |     1819 |                   15.5 |                     10 |
| health_beauty         |     1756 |                   12.5 |                      9 |
| sports_leisure        |     1502 |                   10.7 |                     10 |
| computers_accessories |     1337 |                   14.2 |                     11 |
| furniture_decor       |     1292 |                   15.8 |                     11 |
| housewares            |     1106 |                   12.6 |                      8 |
| watches_gifts         |     1077 |                   13.7 |                     10 |
| telephony             |      827 |                   14.1 |                     10 |

## Delivery segment check

| negative_review   |   orders |   median_seller_processing_days |   median_carrier_shipping_days |   median_delivery_days |
|:------------------|---------:|--------------------------------:|-------------------------------:|-----------------------:|
| score 3-5         |    16831 |                               2 |                              6 |                      9 |
| score 1-2         |     2563 |                               2 |                             10 |                     15 |

## Logistic regression: delivery bucket odds ratios

Model observations: 19,394; pseudo R-squared: 0.116.

| term                             |   odds_ratio |   ci_low |   ci_high |   p_value |
|:---------------------------------|-------------:|---------:|----------:|----------:|
| C(delivery_bucket)[T.8-14 days]  |         1.38 |     1.22 |      1.56 | 2.17e-07  |
| C(delivery_bucket)[T.15-21 days] |         1.88 |     1.62 |      2.18 | 1.08e-16  |
| C(delivery_bucket)[T.22-30 days] |         4.87 |     4.15 |      5.72 | 5.31e-83  |
| C(delivery_bucket)[T.>30 days]   |        25.33 |    21.11 |     30.38 | 3.43e-265 |

## Business recommendations

1. **Promise-date calibration**: late delivery relative to the promised date is a stronger customer-experience risk than absolute delivery time alone. The platform should set promised delivery windows using route/category-level historical percentiles rather than optimistic averages.
2. **Long-tail delivery intervention**: orders expected to exceed 21 days should trigger proactive notifications, coupon compensation, or carrier switching.
3. **Peak-month capacity planning**: monthly trend spikes should be reviewed against campaign calendars and carrier constraints. Capacity should be secured before high-volume periods.

## Evidence boundary

This is observational data. The analysis supports a strong operational association between delivery performance and review outcomes, but an A/B test would be needed to confirm the causal impact of notifications, coupons, or promise-date changes.
