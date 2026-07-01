# Project Story: E-commerce Fulfillment Experience & Negative Review Analysis

## One-sentence pitch

I analyzed a 20,000-order Olist e-commerce dataset to identify how delivery performance affects negative reviews, then translated the findings into logistics and customer-experience recommendations.

## STAR summary

### Situation

The business question was vague: customers seemed unhappy with logistics, but the team did not know whether the issue came from delivery speed, promise-date breaches, category mix, or regional differences.

### Task

My task was to build a clean order-level analysis dataset, define measurable customer-experience metrics, identify the drivers of negative reviews, and propose actions that could be tested by the operations team.

### Action

- Joined orders, reviews, customers, order items, product categories, and payments into an order-level wide table.
- Cleaned delivery timestamps, product category strings, and price fields containing currency text; also added duplicate and outlier checks to make the pipeline auditable.
- Defined negative reviews as review scores <= 2.
- Engineered delivery days, seller processing days, carrier shipping days, promised-date breach, and delivery-time buckets.
- Compared negative review rates across delivery buckets and promised-date breach groups.
- Checked whether the pattern remained visible across major product categories.
- Used logistic regression to test whether delivery delay remained associated with negative reviews after controlling for category and state.
- Built a counterfactual estimate for reducing long-tail delivery risk.

### Result

The analysis found that negative review risk rises sharply with delivery time and becomes especially high when the order misses the promised delivery date. The final recommendations focused on promise-date calibration, proactive intervention for orders expected to exceed 21 days, and peak-period logistics planning.

## Resume bullet version

- Built an order-level analysis pipeline on a 20,000-order Olist e-commerce dataset by joining orders, reviews, customers, items, products, and payments; cleaned timestamps, currency-formatted prices, and category strings, with duplicate/outlier checks using Python/pandas.
- Engineered delivery-performance metrics including delivery days, promised-date breach, seller processing time, carrier shipping time, and negative-review labels; analyzed negative review rate by delivery bucket, category, month, and breach status.
- Applied segmented analysis and logistic regression to test whether delivery performance remained associated with negative reviews after controlling for product category and customer state.
- Produced CSV result tables, visualizations, and a business findings report with recommendations on promise-date calibration, long-tail delivery intervention, and peak-period capacity planning.

## Interview questions to prepare

1. Why did you define negative reviews as score <= 2 instead of <= 3?
2. What is the analysis unit of your final table?
3. Why should missing customer delivery dates not be blindly dropped?
4. What is the difference between `customer_id` and `customer_unique_id`?
5. How do you know the delivery effect is not only caused by product category mix?
6. What does logistic regression add beyond a simple group comparison?
7. What would you test with an A/B experiment next?
8. Which recommendation has the lowest implementation cost?
9. What data would you need to estimate ROI more precisely?
10. What are the limits of this analysis?
