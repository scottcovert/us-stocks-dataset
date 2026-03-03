"""
Project: Stock Icon Matcher
Purpose: Trim stocks_max_info.csv to only stocks needing icons and specific columns
Input: stocks_max_info.csv, needicons.txt
Output: stockiconfinder.csv
Dependencies: pandas
"""

import pandas as pd
import logging
from pathlib import Path

# BEGIN SECTION 1: Setup and Configuration
logging.basicConfig(
  filename='trim_stock_info.log',
  level=logging.INFO,
  format='%(asctime)s - %(levelname)s - %(message)s'
)

NEEDED_COLUMNS = ['Ticker', 'Name', 'Description', 'Sector', 'Modern_Sector', 'Modern_Industry']
# END SECTION 1

# BEGIN SECTION 2: Main Processing
def trim_stock_info():
  try:
    # Read the list of needed symbols
    with open('needicons.txt', 'r') as f:
      needed_symbols = set(line.strip() for line in f)
    
    logging.info(f"Loaded {len(needed_symbols)} symbols from needicons.txt")
    
    # Read and filter the main CSV
    df = pd.read_csv('stocks_max_info.csv')
    logging.info(f"Original dataframe shape: {df.shape}")
    
    # Filter rows and columns
    df_filtered = df[df['Ticker'].isin(needed_symbols)][NEEDED_COLUMNS]
    logging.info(f"Filtered dataframe shape: {df_filtered.shape}")
    
    # Save to new CSV
    df_filtered.to_csv('stockiconfinder.csv', index=False)
    
    print(f"Processed {len(needed_symbols)} symbols")
    print(f"Created stockiconfinder.csv with {len(df_filtered)} rows and {len(NEEDED_COLUMNS)} columns")
    
  except Exception as e:
    logging.error(f"Error processing files: {str(e)}")
    print(f"Error: {str(e)}")
    raise

if __name__ == "__main__":
  trim_stock_info()
# END SECTION 2