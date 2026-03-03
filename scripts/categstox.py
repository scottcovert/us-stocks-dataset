import csv
import re
import os

# --- Configuration ---
MARKET_CAP_FILE = 'top500mktcap.txt'
STOCK_INFO_FILE = 'stocks_max_info.csv' # Source of Ticker and SIC Code
OUTPUT_FILE = 'marketcap_with_industry_slugs.csv'

# Column names in stocks_max_info.csv
TICKER_COLUMN_INFO = 'Ticker'
SIC_CODE_COLUMN_INFO = 'Industry' # Assuming this column contains the 4-digit SIC

# --- Define your SIC Patterns to Industry Slug mapping ---
# This is derived from your "Summary Table"
# The order matters: the first rule that matches an SIC code will be used.
SIC_TO_SLUG_RULES = [
    # Sector Nickname	SIC Patterns
    {'slug': 'energy', 'patterns': ['12xx', '13xx', '29xx', '46xx', '49xx', '517x', '3822', '5074', '7699']},
    {'slug': 'materials', 'patterns': ['10xx-14xx', '24xx', '26xx', '28xx', '32xx', '33xx', '34xx']}, # Note: 10xx-14xx covers 10xx,11xx,12xx,13xx,14xx but energy has 12xx,13xx defined first.
    {'slug': 'capitalgoods', 'patterns': ['35xx', '36xx', '37xx', '38xx', '39xx']}, # Note: Many overlaps, order is key.
    {'slug': 'commerc-prof-serv', 'patterns': ['73xx', '87xx', '76xx', '47xx']}, # 76xx also in energy, 47xx also in transport
    {'slug': 'transport', 'patterns': ['40xx-45xx', '47xx']}, # 47xx also in commerc-prof-serv
    {'slug': 'automotive', 'patterns': ['371x', '372x', '373x', '369x', '553x']},
    {'slug': 'cons-durab-apparel', 'patterns': ['23xx', '25xx', '36xx', '50xx']}, # 36xx also in capitalgoods
    {'slug': 'cons-serv', 'patterns': ['70xx', '72xx', '79xx', '82xx']},
    {'slug': 'cons-discr', 'patterns': ['56xx', '57xx', '59xx', '73xx', '78xx']}, # 73xx also in commerc-prof-serv
    {'slug': 'retail', 'patterns': ['52xx-59xx']}, # Broad, overlaps with cons-discr and food-staples-ret
    {'slug': 'food-staples-ret', 'patterns': ['54xx', '541x', '542x', '549x', '591x']},
    {'slug': 'food-bev-tobac', 'patterns': ['20xx', '21xx', '208x']},
    {'slug': 'household-persnl', 'patterns': ['284x', '267x', '3999']},
    {'slug': 'healthcr-equip-serv', 'patterns': ['38xx', '80xx']}, # 38xx also in capitalgoods
    {'slug': 'pharm-biotch-life', 'patterns': ['283x', '873x']},
    {'slug': 'banks', 'patterns': ['60xx']},
    {'slug': 'financ-divers', 'patterns': ['61xx', '62xx', '67xx']}, # 67xx also in realestate
    {'slug': 'insurance', 'patterns': ['63xx', '64xx']},
    {'slug': 'software-serv', 'patterns': ['7371-7379']},
    {'slug': 'tech-hardware', 'patterns': ['357x', '366x', '367x']}, # 367x also in semiconductor
    {'slug': 'semiconductor', 'patterns': ['367x']}, # If tech-hardware is first, this might not be hit specifically for 367x unless more specific
    {'slug': 'telecom', 'patterns': ['481x', '482x', '489x']},
    {'slug': 'media-entert', 'patterns': ['271x-273x', '483x', '484x', '781x', '792x', '794x', '799x']},
    {'slug': 'utilities', 'patterns': ['491x-495x']}, # Note: energy has 49xx which is broader
    {'slug': 'realestate', 'patterns': ['65xx', '67xx']} # 67xx also in financ-divers
]
# For efficiency, pre-compile regexes or normalize patterns
# We will handle this in the matching function for clarity first.

def parse_sic_pattern(pattern_str):
    """
    Parses an SIC pattern string into a usable format.
    '12xx' -> prefix '12'
    '517x' -> prefix '517'
    '3822' -> exact '3822'
    '10xx-14xx' -> range (1000, 1499)
    '7371-7379' -> range (7371, 7379)
    """
    pattern_str = str(pattern_str).strip() # Ensure it's a string

    # Range pattern (e.g., 10xx-14xx or 7371-7379)
    if '-' in pattern_str:
        parts = pattern_str.split('-')
        if len(parts) == 2:
            start_str, end_str = parts[0].strip(), parts[1].strip()
            try:
                # Handle 'xx' by setting to 00 for start and 99 for end
                start_val = int(start_str.replace('xx', '00').replace('x', '0'))
                end_val = int(end_str.replace('xx', '99').replace('x', '9'))
                return ('range', start_val, end_val)
            except ValueError:
                return ('invalid', pattern_str) # Could not parse range parts

    # Prefix pattern (e.g., 12xx or 517x)
    if pattern_str.lower().endswith('xx'):
        return ('prefix', pattern_str[:-2])
    if pattern_str.lower().endswith('x'):
        return ('prefix', pattern_str[:-1])

    # Exact match (e.g., 3822)
    if pattern_str.isdigit() and len(pattern_str) == 4:
        return ('exact', pattern_str)

    return ('invalid', pattern_str) # Default if no known pattern type

def sic_matches_parsed_pattern(sic_code_str, parsed_pattern):
    """Checks if an SIC code string matches a parsed pattern."""
    sic_type, val1, val2 = parsed_pattern[0], None, None
    if len(parsed_pattern) > 1: val1 = parsed_pattern[1]
    if len(parsed_pattern) > 2: val2 = parsed_pattern[2]

    if sic_type == 'exact':
        return sic_code_str == val1
    elif sic_type == 'prefix':
        return sic_code_str.startswith(val1)
    elif sic_type == 'range':
        try:
            sic_int = int(sic_code_str)
            return val1 <= sic_int <= val2
        except ValueError:
            return False # SIC code is not a valid integer
    return False


def get_industry_slug_for_sic(sic_code, rules):
    """
    Finds the industry slug for a given SIC code based on the rules.
    SIC code should be a 4-digit string.
    """
    if not sic_code or not isinstance(sic_code, str) or not sic_code.isdigit() or len(sic_code) != 4:
        # Handle cases like NaN, non-string, or non-4-digit
        if isinstance(sic_code, float) and pd.isna(sic_code): # specifically for pandas NaN
             pass # Will return None
        elif sic_code: # If it's not empty, log it
            print(f"Warning: Invalid SIC code format: '{sic_code}' (type: {type(sic_code)}). Expected 4-digit string.")
        return None # Or a default slug like 'unknown_sic_format'

    for rule in rules:
        slug = rule['slug']
        for pattern_str in rule['patterns']:
            parsed_pattern = parse_sic_pattern(pattern_str)
            if parsed_pattern[0] == 'invalid':
                print(f"Warning: Invalid SIC pattern string '{pattern_str}' in rule for slug '{slug}'. Skipping this pattern.")
                continue
            if sic_matches_parsed_pattern(sic_code, parsed_pattern):
                return slug
    return 'unclassified_sic' # If no rule matches


def read_stock_info_to_sic_map(filename, ticker_col, sic_col):
    """Reads the stock_max_info.csv and creates a Ticker -> SIC Code map."""
    sic_map = {}
    if not os.path.exists(filename):
        print(f"Error: Stock info file '{filename}' not found.")
        return None
    try:
        # Using pandas for easier handling of various CSV complexities
        import pandas as pd # Import pandas here if not already global
        # Try common encodings
        df = None
        encodings_to_try = ['utf-8', 'latin1', 'iso-8859-1', 'cp1252']
        for enc in encodings_to_try:
            try:
                df = pd.read_csv(filename, encoding=enc, dtype={sic_col: str}) # Read SIC as string
                print(f"Successfully read '{filename}' with encoding '{enc}'.")
                break
            except UnicodeDecodeError:
                print(f"Encoding '{enc}' failed for '{filename}'.")
            except Exception as e_read:
                print(f"Error reading '{filename}' with encoding '{enc}': {e_read}")
                return None # Critical read error

        if df is None:
            print(f"Error: Could not read '{filename}' with any attempted encodings.")
            return None

        if ticker_col not in df.columns:
            print(f"Error: Ticker column '{ticker_col}' not found in '{filename}'.")
            print(f"Available columns: {df.columns.tolist()}")
            return None
        if sic_col not in df.columns:
            print(f"Error: SIC Code column '{sic_col}' not found in '{filename}'.")
            print(f"Available columns: {df.columns.tolist()}")
            return None

        for index, row in df.iterrows():
            ticker = str(row[ticker_col]).strip()
            sic_code_val = row[sic_col] # Already read as string

            # Ensure sic_code_val is a string and pad if necessary, or handle NaN
            if pd.isna(sic_code_val):
                sic_code = None # Explicitly None for missing SIC
            elif isinstance(sic_code_val, str):
                sic_code = sic_code_val.strip()
                if sic_code.isdigit() and len(sic_code) < 4:
                    sic_code = sic_code.zfill(4) # Pad with leading zeros if it's like '234'
                elif not sic_code.isdigit() or len(sic_code) != 4:
                    # print(f"Warning: Non-standard SIC '{sic_code}' for ticker '{ticker}'. Will attempt matching.")
                    pass # Let the matching function handle it / log it
            else: # Should not happen if dtype=str is used correctly, but as a fallback
                sic_code = str(sic_code_val).strip()
                if sic_code.endswith('.0'): sic_code = sic_code[:-2] # Handle if it was read as float '1234.0'
                if sic_code.isdigit() and len(sic_code) < 4:
                    sic_code = sic_code.zfill(4)

            if ticker:
                sic_map[ticker] = sic_code
        print(f"Built SIC map for {len(sic_map)} tickers from '{filename}'.")
        return sic_map
    except ImportError:
        print("Error: pandas library is required. Please install it (pip install pandas).")
        return None
    except Exception as e:
        print(f"Error processing stock info file '{filename}': {e}")
        return None


def main():
    print("Starting SIC code to industry slug mapping...")

    # 1. Read Market Cap Data
    market_cap_data = []
    if not os.path.exists(MARKET_CAP_FILE):
        print(f"Error: Market cap file '{MARKET_CAP_FILE}' not found.")
        return

    with open(MARKET_CAP_FILE, 'r', encoding='utf-8') as mc_file:
        reader = csv.reader(mc_file)
        header = next(reader) # SYMBOL,MarketCap
        if header != ['SYMBOL', 'MarketCap']:
            print(f"Warning: Unexpected header in {MARKET_CAP_FILE}: {header}")
        for row in reader:
            if len(row) == 2:
                market_cap_data.append({'symbol': row[0].strip(), 'market_cap': row[1].strip()})
    print(f"Read {len(market_cap_data)} symbols from '{MARKET_CAP_FILE}'.")

    # 2. Read Stock Info to get SIC Codes
    # Ensure pandas is available for this function
    try:
        import pandas as pd
    except ImportError:
        print("Error: pandas library is required for reading stock info. Please install it (pip install pandas).")
        return

    ticker_to_sic = read_stock_info_to_sic_map(STOCK_INFO_FILE, TICKER_COLUMN_INFO, SIC_CODE_COLUMN_INFO)
    if ticker_to_sic is None:
        return

    # 3. Process and generate output
    output_rows = [['SYMBOL', 'MarketCap', 'SIC_Code', 'Industry_Slug']]
    symbols_without_sic = 0
    symbols_with_unclassified_sic = 0

    for item in market_cap_data:
        symbol = item['symbol']
        market_cap = item['market_cap']
        sic_code = ticker_to_sic.get(symbol) # Get SIC code as string

        industry_slug = None
        if sic_code:
            industry_slug = get_industry_slug_for_sic(sic_code, SIC_TO_SLUG_RULES)
            if industry_slug == 'unclassified_sic':
                symbols_with_unclassified_sic +=1
        else:
            symbols_without_sic += 1
            # print(f"Symbol {symbol} not found in SIC map or SIC is missing.")

        output_rows.append([symbol, market_cap, sic_code if sic_code else 'N/A', industry_slug if industry_slug else 'N/A'])

    # 4. Write to output CSV
    with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8') as outfile:
        writer = csv.writer(outfile)
        writer.writerows(output_rows)

    print(f"\nProcessing complete. Output saved to '{OUTPUT_FILE}'.")
    print(f"Symbols processed: {len(market_cap_data)}")
    print(f"Symbols where SIC code was not found/missing in '{STOCK_INFO_FILE}': {symbols_without_sic}")
    print(f"Symbols with an SIC code that did not match any slug rule: {symbols_with_unclassified_sic}")

if __name__ == "__main__":
    # Make sure pandas is imported if read_stock_info_to_sic_map uses it
    import pandas
    main()