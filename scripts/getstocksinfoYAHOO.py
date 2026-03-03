"""
Project: Stock Market Extended Metrics
Purpose: Get additional stock metrics using Yahoo Finance and merge with existing classifications
Input: 719morestocks.csv (from Polygon data) (OR OTHER FILE NAME)
Output: master_stock_data.csv (or edited filename)
Requirements: pandas, yfinance
"""

import pandas as pd
import yfinance as yf
from tqdm import tqdm
import time
import logging

# BEGIN CONFIG
INPUT_FILE = '719morestocks.csv'
OUTPUT_FILE = '719newstockswithyahoo.csv'
PROGRESS_FILE = 'yahoo_metrics_progress.csv'
# END CONFIG

# BEGIN LOGGING SETUP
logging.basicConfig(
  filename='yahoo_metrics_updates.log',
  level=logging.INFO,
  format='%(asctime)s - %(levelname)s - %(message)s'
)
# END LOGGING SETUP

# BEGIN YAHOO DATA COLLECTION
def get_yahoo_metrics(ticker):
  try:
    stock = yf.Ticker(ticker)
    info = stock.info
    
    # DEBUG: Print raw info
    print(f"\nDEBUG Raw Yahoo Data for {ticker}:")
    print("longBusinessSummary:", info.get('longBusinessSummary', None))
    
    return {
      'Beta': float(info.get('beta')) if info.get('beta') is not None else None,
      'PE_Ratio': float(info.get('trailingPE')) if info.get('trailingPE') is not None else None,
      'Company_Description': info.get('longBusinessSummary', None),
      'Business_Summary': None,
      '': None,  # Adding empty column
      'Avg_Volume': int(info.get('averageVolume')) if info.get('averageVolume') is not None else None,
      'Float_Shares': int(info.get('floatShares')) if info.get('floatShares') is not None else None,
      'Latest_Analyst_Rec': 'irrelevant',
      '52Week_High': float(info.get('fiftyTwoWeekHigh')) if info.get('fiftyTwoWeekHigh') is not None else None,
      '52Week_Low': float(info.get('fiftyTwoWeekLow')) if info.get('fiftyTwoWeekLow') is not None else None
    }
  except Exception as e:
    logging.error(f"Error processing {ticker}: {str(e)}")
    return {
      'Beta': None,
      'PE_Ratio': None,
      'Company_Description': None,
      'Business_Summary': None,
      '': None,  # Adding empty column
      'Avg_Volume': None,
      'Float_Shares': None,
      'Latest_Analyst_Rec': 'irrelevant',
      '52Week_High': None,
      '52Week_Low': None
    }
# END YAHOO DATA COLLECTION

# BEGIN MAIN PROCESS
def update_master_data():
  try:
    # Read existing classification data
    print(f"Reading {INPUT_FILE}...")
    master_df = pd.read_csv(INPUT_FILE, encoding='latin1')  # This encoding handles 0xa0
    
    # Optional: Clean any remaining non-breaking spaces
    for column in master_df.select_dtypes(include=['object']).columns:
      master_df[column] = master_df[column].str.replace('\xa0', ' ') if master_df[column].dtype == 'object' else master_df[column]
    
    print(f"Successfully loaded {len(master_df)} records")
    
    print("\nProcessing first 3 stocks to review data:")
    print("-" * 80)
    
    # Process first 3 stocks
    for index, row in master_df.head(3).iterrows():
      ticker = row['Ticker']
      metrics = get_yahoo_metrics(ticker)
      
      # Update master dataframe with new metrics
      for key, value in metrics.items():
        master_df.at[index, key] = value
      
      print(f"\nStock: {ticker}")
      print(f"Beta: {metrics['Beta']}")
      print(f"PE Ratio: {metrics['PE_Ratio']}")
      print(f"Avg Volume: {metrics['Avg_Volume']}")
      print(f"Latest Analyst Rec: {metrics['Latest_Analyst_Rec']}")
      print(f"Company Description: {metrics['Company_Description'][:100]}..." if metrics['Company_Description'] else "Company Description: None")
      
      # Save progress
      master_df.to_csv(PROGRESS_FILE, index=False)
      time.sleep(1)
    
    proceed = input("\nDo you want to continue with all stocks? (yes/no): ").lower()
    
    if proceed not in ['yes', 'y']:
      print(f"Operation cancelled. Partial results saved to {PROGRESS_FILE}")
      return
    
    # Process remaining stocks with progress bar
    for index, row in tqdm(master_df.iloc[3:].iterrows(), 
                          total=len(master_df)-3, 
                          desc="Processing remaining stocks"):
      ticker = row['Ticker']
      metrics = get_yahoo_metrics(ticker)
      
      for key, value in metrics.items():
        master_df.at[index, key] = value
      
      # Save progress every 10 stocks
      if index % 10 == 0:
        master_df.to_csv(PROGRESS_FILE, index=False)
      time.sleep(1)
    
    # Save final results
    master_df.to_csv(OUTPUT_FILE, index=False)
    logging.info(f"Successfully processed {len(master_df)} stocks")
    print(f"\nResults saved to {OUTPUT_FILE}")
    
  except Exception as e:
    logging.error(f"Major error in processing: {str(e)}")
    print(f"Error occurred: {str(e)}")
    print("Check yahoo_metrics_updates.log for details")
# END MAIN PROCESS

if __name__ == "__main__":
  print("Starting Yahoo metrics update...")
  update_master_data()