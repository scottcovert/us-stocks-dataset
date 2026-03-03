"""
filename: clean_sector_names.py
purpose: Remove 'Office of' and similar prefixes from Modern_Sector column
input/output: stocks_max_info.csv (updates in place)
requires: pandas
"""

import pandas as pd

def clean_sector_name(sector):
  prefixes_to_remove = [
    'Office of ',
    'Office for ',
    'Department of ',
    'Division of ',
    'Bureau of '
  ]
  
  cleaned_sector = sector
  for prefix in prefixes_to_remove:
    if isinstance(cleaned_sector, str) and cleaned_sector.startswith(prefix):
      cleaned_sector = cleaned_sector[len(prefix):]
  
  return cleaned_sector

# Load and clean
df = pd.read_csv('stocks_max_info.csv')
df['Modern_Sector'] = df['Modern_Sector'].apply(clean_sector_name)
df.to_csv('stocks_max_info.csv', index=False)

print("Sector names cleaned")