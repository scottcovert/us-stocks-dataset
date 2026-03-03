"""
Project: force bigbox and restaurant (etc) icons
Script: force-icons.py
Purpose: Update specific stocks to have restaurant.png or bigboxstore.png icons
"""

import csv

# BEGIN SECTION 1: Read the lists of special stocks
with open('restaurantstocks.txt', 'r') as file:
    restaurant_stocks = set(line.strip() for line in file if line.strip())

with open('bigboxstorestocks.txt', 'r') as file:
    bigbox_stocks = set(line.strip() for line in file if line.strip())

# BEGIN SECTION 2: Read and update the CSV
stocks_data = []
with open('stockicons.csv', 'r') as csvfile:
    reader = csv.DictReader(csvfile)
    for row in reader:
        if row['symbol'] in restaurant_stocks:
            row['icon_filename'] = 'restaurant.png'
        elif row['symbol'] in bigbox_stocks:
            row['icon_filename'] = 'bigboxstore.png'
        stocks_data.append(row)

# BEGIN SECTION 3: Write updated data back to CSV
with open('stockicons.csv', 'w', newline='') as csvfile:
    writer = csv.DictWriter(csvfile, fieldnames=['symbol', 'icon_filename'])
    writer.writeheader()
    writer.writerows(stocks_data)

print("Process completed. Check stockicons.csv for results.")

# BEGIN SECTION 4: Verification report
restaurant_found = set()
bigbox_found = set()
for row in stocks_data:
    if row['symbol'] in restaurant_stocks:
        restaurant_found.add(row['symbol'])
    elif row['symbol'] in bigbox_stocks:
        bigbox_found.add(row['symbol'])

print("\nVerification Report:")
print(f"Restaurant stocks processed: {len(restaurant_found)} of {len(restaurant_stocks)}")
print(f"Big box stocks processed: {len(bigbox_found)} of {len(bigbox_stocks)}")

# Show any stocks that weren't found in the CSV
missing_restaurants = restaurant_stocks - restaurant_found
missing_bigbox = bigbox_stocks - bigbox_found

if missing_restaurants:
    print("\nMissing restaurant stocks:")
    print(", ".join(sorted(missing_restaurants)))

if missing_bigbox:
    print("\nMissing big box stocks:")
    print(", ".join(sorted(missing_bigbox)))