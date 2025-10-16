import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# load excel data
print("Loading Excel file.")
all_sheets = pd.read_excel('data/data_analysis.xlsx', sheet_name=None, engine='openpyxl')

for name, sheet_df in all_sheets.items():
    print(f"\nSheet loaded: {name} ({len(sheet_df)} rows)")
    print(sheet_df.head(3))

# extract relevant sheets
orders_df = all_sheets['Orders']
cancels_df = all_sheets['Cancels']
inventory_df = all_sheets['Inventory']
product_df = all_sheets['Product']
store_df = all_sheets['Store']
calendar_df = all_sheets['Calendar']

#create sqlite db in memory
print("\nCreating SQLite database.")
conn = sqlite3.connect(':memory:')

orders_df.to_sql('orders', conn, if_exists='replace', index=False)
cancels_df.to_sql('cancels', conn, if_exists='replace', index=False)
inventory_df.to_sql('inventory', conn, if_exists='replace', index=False)
product_df.to_sql('product', conn, if_exists='replace', index=False)
store_df.to_sql('store', conn, if_exists='replace', index=False)
calendar_df.to_sql('calendar', conn, if_exists='replace', index=False)

# weekly days of cover for availability
query_weekly = """
WITH orders_with_week AS (
    SELECT
        o.STORE_NUM,
        o.ITEM_ID,
        o.ORDER_DT,
        c2."Week #" AS week_num,
        SUM(o.PLCD_QTY) AS total_order_qty
    FROM orders o
    LEFT JOIN calendar c2
        ON o.ORDER_DT = c2.Date
    GROUP BY o.STORE_NUM, o.ITEM_ID, o.ORDER_DT, c2."Week #"
),
cancels_with_week AS (
    SELECT
        c.STORE_NUM,
        c.ITEM_ID,
        c.ORDER_DT,
        cal."Week #" AS week_num,
        SUM(c.CNCL_QTY) AS total_cancel_qty
    FROM cancels c
    LEFT JOIN calendar cal
        ON c.ORDER_DT = cal.Date
    GROUP BY c.STORE_NUM, c.ITEM_ID, c.ORDER_DT, cal."Week #"
),
weekly_sales AS (
    SELECT
        o.STORE_NUM,
        o.ITEM_ID,
        o.week_num,
        SUM(o.total_order_qty) - COALESCE(SUM(c.total_cancel_qty), 0) AS net_sales_qty
    FROM orders_with_week o
    LEFT JOIN cancels_with_week c
        ON o.STORE_NUM = c.STORE_NUM
        AND o.ITEM_ID = c.ITEM_ID
        AND o.week_num = c.week_num
    GROUP BY o.STORE_NUM, o.ITEM_ID, o.week_num
),
inventory_weekly AS (
    SELECT
        i.STORE_NUM,
        i.ITEM_ID,
        cal."Week #" AS week_num,
        SUM(i.ON_HAND_QTY) AS total_on_hand_qty
    FROM inventory i
    LEFT JOIN calendar cal
        ON i.GREGORIAN_DATE = cal.Date
    GROUP BY i.STORE_NUM, i.ITEM_ID, cal."Week #"
)
SELECT
    w.week_num,
    w.STORE_NUM,
    s.CITY,
    s.STATE,
    s.REGION,
    w.ITEM_ID,
    p.PRODUCT_NAME,
    i.total_on_hand_qty,
    w.net_sales_qty,
    ROUND(i.total_on_hand_qty * 1.0 / NULLIF(w.net_sales_qty, 0), 2) AS days_of_cover
FROM weekly_sales w
LEFT JOIN inventory_weekly i
    ON w.STORE_NUM = i.STORE_NUM AND w.ITEM_ID = i.ITEM_ID AND w.week_num = i.week_num
LEFT JOIN store s ON w.STORE_NUM = s.STORE_NUM
LEFT JOIN product p ON w.ITEM_ID = p.ITEM_ID
WHERE w.net_sales_qty > 0 AND i.total_on_hand_qty IS NOT NULL;
"""

weekly_availability = pd.read_sql_query(query_weekly, conn)

# avg availability per item
item_weekly_avg = (
    weekly_availability
    .groupby(['ITEM_ID', 'PRODUCT_NAME'], as_index=False)
    .agg({'days_of_cover': 'mean'})
    .rename(columns={'days_of_cover': 'avg_weekly_availability'})
)

# top 10 and bottom 10 items by availbility
top10 = item_weekly_avg.sort_values('avg_weekly_availability', ascending=False).head(10)
bottom10 = item_weekly_avg.sort_values('avg_weekly_availability', ascending=True).head(10)

# Replace missing product names with ITEM_ID
top10['PRODUCT_NAME'] = top10.apply(
    lambda x: f"Item {x['ITEM_ID']}" if pd.isna(x['PRODUCT_NAME']) else x['PRODUCT_NAME'], axis=1
)
bottom10['PRODUCT_NAME'] = bottom10.apply(
    lambda x: f"Item {x['ITEM_ID']}" if pd.isna(x['PRODUCT_NAME']) else x['PRODUCT_NAME'], axis=1
)

# charting
sns.set_theme(style="whitegrid")

# Top 10 Items
plt.figure(figsize=(12, 6))
sns.barplot(data=top10, x='avg_weekly_availability', y='PRODUCT_NAME', palette='Greens_r')
plt.title('Top 10 Most Available Items (Average Weekly)', fontsize=14)
plt.xlabel('Average Weekly Days of Cover')
plt.ylabel('Product Name')
plt.tight_layout()
plt.show()

# Bottom 10 Items
plt.figure(figsize=(12, 6))
sns.barplot(data=bottom10, x='avg_weekly_availability', y='PRODUCT_NAME', palette='Reds_r')
plt.title('Bottom 10 Least Available Items (Average Weekly)', fontsize=14)
plt.xlabel('Average Weekly Days of Cover')
plt.ylabel('Product Name')
plt.tight_layout()
plt.show()

# aggregation by store, state, region
store_level = (
    weekly_availability.groupby('STORE_NUM', as_index=False)['days_of_cover']
    .mean().rename(columns={'days_of_cover': 'item_availability'})
)
state_level = (
    weekly_availability.groupby('STATE', as_index=False)['days_of_cover']
    .mean().rename(columns={'days_of_cover': 'item_availability'})
)
region_level = (
    weekly_availability.groupby('REGION', as_index=False)['days_of_cover']
    .mean().rename(columns={'days_of_cover': 'item_availability'})
)

# Availability by Store
plt.figure(figsize=(12, 6))
sns.barplot(data=store_level, x='STORE_NUM', y='item_availability', palette='coolwarm')
plt.title('Item Availability by Store (Average Weekly Days of Cover)', fontsize=14)
plt.xlabel('Store Number')
plt.ylabel('Average Days of Cover')
plt.tight_layout()
plt.show()

# Availability by State
plt.figure(figsize=(10, 6))
sns.barplot(data=state_level, x='STATE', y='item_availability', palette='coolwarm')
plt.title('Item Availability by State (Average Weekly Days of Cover)', fontsize=14)
plt.xlabel('State')
plt.ylabel('Average Days of Cover')
plt.tight_layout()
plt.show()

# Availability by Region
plt.figure(figsize=(10, 6))
sns.barplot(data=region_level, x='REGION', y='item_availability', palette='coolwarm')
plt.title('Item Availability by Region (Average Weekly Days of Cover)', fontsize=14)
plt.xlabel('Region')
plt.ylabel('Average Days of Cover')
plt.tight_layout()
plt.show()

# weekly trends for top and bottom items
top_ids = top10['ITEM_ID'].head(5).tolist()
bottom_ids = bottom10['ITEM_ID'].head(5).tolist()

trend_data = weekly_availability[
    weekly_availability['ITEM_ID'].isin(top_ids + bottom_ids)
]

plt.figure(figsize=(12, 6))
sns.lineplot(data=trend_data, x='week_num', y='days_of_cover', hue='PRODUCT_NAME', marker='o')
plt.title('Weekly Item Availability Trends (Top & Bottom 5 Items)', fontsize=14)
plt.xlabel('Week #')
plt.ylabel('Days of Cover')
plt.legend(title='Product', bbox_to_anchor=(1.05, 1), loc='upper left')
plt.tight_layout()
plt.show()

# results
print("\n10 Lowest Weekly Availability (Average):")
print(bottom10)

print("\n10 Highest Weekly Availability (Average):")
print(top10)

conn.close()
print("\nAnalysis complete! Database connection closed.")
