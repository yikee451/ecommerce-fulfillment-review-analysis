# E-commerce Fulfillment Experience & Negative Review Analysis

This project analyzes how delivery performance affects customer review scores using a 20,000-order sample from the Olist Brazilian E-commerce public dataset.

The business question is intentionally simple:

> Customers seem unhappy with logistics. Can we use data to identify what is driving negative reviews and propose operational improvements?

## Project overview

The analysis builds an order-level dataset by joining order, review, customer, item, product category, and payment tables. It then evaluates whether delivery speed and delivery promise breaches are associated with negative customer reviews.

Core methods:

- Data cleaning
- Table joins
- Feature engineering
- Metric analysis
- Segmented analysis
- Logistic regression
- Counterfactual estimation
- Business recommendation writing

## Repository structure

```text
ecommerce-fulfillment-review-analysis/
├── data/
│   └── raw/                         # Raw CSV files
├── scripts/
│   └── analysis.py                  # Reproducible analysis pipeline
├── outputs/
│   ├── findings.md                  # Main analysis summary
│   ├── tables/                      # CSV result tables
│   └── figures/                     # Visualization outputs
├── docs/
│   └── project_story.md             # Resume/interview project story
├── notebooks/
│   └── analysis.ipynb               # Optional notebook wrapper
├── requirements.txt
└── README.md
```

## Key questions

1. Do longer delivery times increase the probability of negative reviews?
2. Is missing the promised delivery date more damaging than long delivery time itself?
3. Are review differences explained by category or region mix, or does delivery remain the main issue?
4. Which operational actions should be prioritized?

## Dataset

The raw data is based on the Olist Brazilian E-commerce public dataset. The project uses a 20,000-order sample with seven tables:

| File | Description |
|---|---|
| `orders.csv` | Order status and logistics timestamps |
| `order_items.csv` | Product-level order items, price, and freight |
| `products.csv` | Product metadata and category |
| `reviews.csv` | Customer review scores |
| `customers.csv` | Customer location and unique customer ID |
| `payments.csv` | Payment type and payment value |
| `category_translation.csv` | Portuguese-to-English category mapping |

Important data note: `customer_id` is order-level, while `customer_unique_id` is the real user-level identifier.

## How to run

Create a Python environment and install dependencies:

```bash
pip install -r requirements.txt
```

Run the analysis:

```bash
python scripts/analysis.py
```

The script will generate:

- `outputs/findings.md`
- `outputs/tables/*.csv`
- `outputs/figures/*.png`

## Main outputs

The analysis produces:

- Negative review rate by delivery-time bucket
- Negative review rate by promised-date breach
- Monthly order and review trend
- Category-level negative review summary
- Delivery segment comparison between negative and non-negative reviews
- Logistic regression odds ratios for delivery buckets
- Counterfactual estimate for reducing long-tail delivery risk

## Business interpretation

The project turns a vague business question into a measurable analysis framework:

- Define negative review as review score <= 2
- Define delivery performance using delivery days and promised-date breach
- Compare negative review rates across interpretable delivery buckets
- Check category-level robustness to avoid simple confounding
- Use logistic regression as a robustness check
- Translate findings into operational recommendations

## Evidence boundary

This project uses observational data. It can identify strong operational associations and prioritize business actions, but it cannot fully prove causality. Recommended actions such as proactive notifications, coupon compensation, or promise-date recalibration should be validated with A/B testing.

## License and data use

The Olist public dataset is distributed under a non-commercial license. This repository is intended for educational and portfolio use only. Check the original dataset terms before any commercial use.
