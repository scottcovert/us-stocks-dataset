import csv
import os
import time
from openai import OpenAI
import pandas as pd

# --- Configuration ---
PRIMARY_SYMBOL_FILE = 'marketcapmissingsic.csv' # Your list of symbols to classify
HELPER_INFO_FILE = 'stocks_max_info.csv'    # Your large CSV with descriptive info
OUTPUT_FILE = 'classified_slugs_from_helper.csv'
LOG_FILE = 'openai_helper_classification.log'

# Columns in HELPER_INFO_FILE to use for OpenAI prompt (choose one or combine)
# Prioritize which column you think has the best descriptive text.
# 'Description' is often very rich. 'Modern_Industry' might be more concise.
HELPER_TEXT_COLUMNS = ['Description', 'Modern_Industry', 'Industry', 'Name'] # Will try these in order
TICKER_COL_HELPER = 'Ticker' # Ticker column in HELPER_INFO_FILE

# Columns in PRIMARY_SYMBOL_FILE
SYMBOL_COL_PRIMARY = 'SYMBOL' # Assuming 'SYMBOL' is the header in your primary list

# OpenAI API Key
# --- OPTION 1: Using an Environment Variable (Recommended for security) ---
# OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY") # Set an environment variable named OPENAI_API_KEY
# if OPENAI_API_KEY:
#     print("Using OpenAI API key from environment variable.")

# --- OPTION 2: Hardcoding the API Key (Less secure, use for testing) ---
# Comment out Option 1 and uncomment Option 2 if you are hardcoding.
# Make sure to replace "YOUR_ACTUAL_OPENAI_API_KEY" with your real key.
# If OPENAI_API_KEY is still None after Option 1, this will be used:
if 'OPENAI_API_KEY' not in locals() or not OPENAI_API_KEY: # Check if it was set by env var
    OPENAI_API_KEY = "YOUR_OPENAI_API_KEY" # <<< YOUR ACTUAL KEY HERE
    if OPENAI_API_KEY == "YOUR_OPENAI_API_KEY": # Check against the real key
         print("Using hardcoded OpenAI API key.")
    else: # This case should not be hit if you replace the key above correctly
         print("WARNING: Hardcoded API key might be a placeholder or incorrect.")


client = None
# Generic placeholder strings to check against if the key is not meant to be used
placeholder_keys = ["YOUR_OPENAI_API_KEY_HERE", "sk-YOUR_PLACEHOLDER_KEY"]

if OPENAI_API_KEY and OPENAI_API_KEY not in placeholder_keys and OPENAI_API_KEY.startswith("sk-"):
    try:
        client = OpenAI(api_key=OPENAI_API_KEY)
        print("OpenAI client initialized successfully.")
    except Exception as e_openai_init:
        print(f"Error initializing OpenAI client with key: {e_openai_init}")
        client = None
else:
    print("OpenAI client NOT initialized.")
    if not OPENAI_API_KEY:
        print("Reason: API key is empty or None.")
    elif OPENAI_API_KEY in placeholder_keys:
        print("Reason: API key is a placeholder value. Please replace it with your actual key or set the OPENAI_API_KEY environment variable.")
    elif not OPENAI_API_KEY.startswith("sk-"):
        print("Reason: API key does not look like a valid OpenAI key (should start with 'sk-').")
    else:
        print("Reason: Unknown issue with API key (it might be set but failed other checks).")


# --- Define your TARGET SLUGS ---
SIC_TO_SLUG_RULES_FOR_LIST_EXTRACTION = [ # Keep this for deriving the target slugs
    {'slug': 'energy', 'patterns': ['12xx', '13xx', '29xx', '46xx', '49xx', '517x', '3822', '5074', '7699']},
    {'slug': 'materials', 'patterns': ['10xx-14xx', '24xx', '26xx', '28xx', '32xx', '33xx', '34xx']},
    {'slug': 'capitalgoods', 'patterns': ['35xx', '36xx', '37xx', '38xx', '39xx']},
    {'slug': 'commerc-prof-serv', 'patterns': ['73xx', '87xx', '76xx', '47xx']},
    {'slug': 'transport', 'patterns': ['40xx-45xx', '47xx']},
    {'slug': 'automotive', 'patterns': ['371x', '372x', '373x', '369x', '553x']},
    {'slug': 'cons-durab-apparel', 'patterns': ['23xx', '25xx', '36xx', '50xx']},
    {'slug': 'cons-serv', 'patterns': ['70xx', '72xx', '79xx', '82xx']},
    {'slug': 'cons-discr', 'patterns': ['56xx', '57xx', '59xx', '73xx', '78xx']},
    {'slug': 'retail', 'patterns': ['52xx-59xx']},
    {'slug': 'food-staples-ret', 'patterns': ['54xx', '541x', '542x', '549x', '591x']},
    {'slug': 'food-bev-tobac', 'patterns': ['20xx', '21xx', '208x']},
    {'slug': 'household-persnl', 'patterns': ['284x', '267x', '3999']},
    {'slug': 'healthcr-equip-serv', 'patterns': ['38xx', '80xx']},
    {'slug': 'pharm-biotch-life', 'patterns': ['283x', '873x']},
    {'slug': 'banks', 'patterns': ['60xx']},
    {'slug': 'financ-divers', 'patterns': ['61xx', '62xx', '67xx']},
    {'slug': 'insurance', 'patterns': ['63xx', '64xx']},
    {'slug': 'software-serv', 'patterns': ['7371-7379']},
    {'slug': 'tech-hardware', 'patterns': ['357x', '366x', '367x']},
    {'slug': 'semiconductor', 'patterns': ['367x']},
    {'slug': 'telecom', 'patterns': ['481x', '482x', '489x']},
    {'slug': 'media-entert', 'patterns': ['271x-273x', '483x', '484x', '781x', '792x', '794x', '799x']},
    {'slug': 'utilities', 'patterns': ['491x-495x']},
    {'slug': 'realestate', 'patterns': ['65xx', '67xx']}
]
TARGET_SLUGS_LIST = sorted(list(set([rule['slug'] for rule in SIC_TO_SLUG_RULES_FOR_LIST_EXTRACTION])))


# Logging setup
import logging
logging.basicConfig(filename=LOG_FILE,
                    level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - [%(funcName)s] - %(message)s')


def load_helper_info(filename, ticker_col, text_cols_priority):
    """Loads helper info from stocks_max_info.csv into a dictionary."""
    helper_map = {}
    if not os.path.exists(filename):
        logging.error(f"Helper info file '{filename}' not found.")
        print(f"ERROR: Helper info file '{filename}' not found.")
        return None
    try:
        df = pd.read_csv(filename, dtype=str).fillna('') # Read all as string, fill NaN with empty string
        if ticker_col not in df.columns:
            logging.error(f"Ticker column '{ticker_col}' not found in helper file '{filename}'.")
            print(f"ERROR: Ticker column '{ticker_col}' not found in helper file '{filename}'.")
            return None

        logging.info(f"Building helper map from '{filename}'...")
        for index, row in df.iterrows():
            ticker = str(row[ticker_col]).strip()
            if not ticker:
                continue

            # Find the first available and non-empty helper text based on priority
            found_text = ""
            used_col_name = ""
            for col_name in text_cols_priority:
                if col_name in row and pd.notna(row[col_name]) and str(row[col_name]).strip():
                    found_text = str(row[col_name]).strip()
                    used_col_name = col_name
                    break # Found a suitable text

            if found_text:
                helper_map[ticker] = {"text": found_text, "source_column": used_col_name}
            # else:
                # logging.debug(f"No usable helper text found for ticker {ticker} in specified columns.")

        logging.info(f"Helper map built for {len(helper_map)} tickers.")
        return helper_map
    except Exception as e:
        logging.error(f"Error reading or processing helper info file '{filename}': {e}")
        print(f"ERROR: Could not process helper info file '{filename}': {e}")
        return None


def get_slug_from_text_with_openai(text_to_classify, ticker, source_column_name, target_slugs):
    if not client:
        logging.warning(f"OpenAI client not available for {ticker}. Cannot get slug from text.")
        return "openai_client_error", "N/A"
    if not text_to_classify or str(text_to_classify).strip().lower() in ['n/a', '']:
        logging.info(f"No valid helper text for {ticker} (from {source_column_name}: '{text_to_classify}') to send to OpenAI.")
        return "no_text_for_openai", "N/A"

    prompt = f"""You are an expert financial analyst.
A stock with the ticker '{ticker}' has the following information from the '{source_column_name}' field:
"{text_to_classify}"

I need to classify this stock into one of the following predefined industry slugs:
{', '.join(target_slugs)}

Based on the provided information ("{text_to_classify}"), which ONE of the listed slugs is the MOST appropriate and direct match?
Return ONLY the matching slug name from the list. Do not add any other text or explanation.
If you are highly uncertain or no slug is a good fit, return "NO_GOOD_MATCH".
"""
    try:
        logging.info(f"Querying OpenAI for {ticker} (Source Col: {source_column_name}, Text: {str(text_to_classify)[:100]}...).")
        completion = client.chat.completions.create(
            model="gpt-3.5-turbo", # Or gpt-4 for potentially better results but higher cost/latency
            messages=[
                {"role": "system", "content": "You are an expert financial analyst providing single best-match industry classifications."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.1,
            timeout=30.0
        )
        raw_response = completion.choices[0].message.content.strip()

        if raw_response in target_slugs:
            logging.info(f"OpenAI for {ticker} suggested slug: {raw_response}")
            return raw_response, f"OpenAI_Helper_{source_column_name}"
        elif raw_response == "NO_GOOD_MATCH":
            logging.info(f"OpenAI for {ticker} indicated NO_GOOD_MATCH.")
            return "openai_no_good_match", f"OpenAI_Helper_{source_column_name}"
        else:
            logging.warning(f"OpenAI for {ticker} gave unlisted/unexpected response: '{raw_response}'.")
            for slug in target_slugs: # Attempt to find target slug in response
                if slug in raw_response:
                    logging.info(f"Found target slug '{slug}' within OpenAI's unlisted response for {ticker}. Using it.")
                    return slug, f"OpenAI_Helper_{source_column_name}_PartialMatch"
            return "openai_unclassified_response", f"OpenAI_Helper_{source_column_name}"
    except openai.APIConnectionError as e:
        logging.error(f"OpenAI API Connection Error for {ticker}: {e}")
        return "openai_connection_error", f"OpenAI_Helper_{source_column_name}"
    except openai.RateLimitError as e:
        logging.error(f"OpenAI Rate Limit Error for {ticker}: {e}. Try increasing OpenAI request delay.")
        return "openai_ratelimit_error", f"OpenAI_Helper_{source_column_name}"
    except openai.APITimeoutError as e:
        logging.error(f"OpenAI API Timeout Error for {ticker}: {e}")
        return "openai_timeout_error", f"OpenAI_Helper_{source_column_name}"
    except Exception as e:
        logging.error(f"OpenAI API General Error for {ticker}: {e}")
        return "openai_api_error", f"OpenAI_Helper_{source_column_name}"


def main():
    logging.info(f"Starting classification using helper text from '{HELPER_INFO_FILE}' for symbols in '{PRIMARY_SYMBOL_FILE}'.")
    if not client:
        print("WARNING: OpenAI client is not initialized. Slug mapping via OpenAI will be skipped, resulting in 'N/A' slugs.")
        logging.warning("OpenAI client is not initialized. Slug mapping via OpenAI will be skipped.")

    helper_data_map = load_helper_info(HELPER_INFO_FILE, TICKER_COL_HELPER, HELPER_TEXT_COLUMNS)
    if helper_data_map is None:
        print("Failed to load helper data. Exiting.")
        return

    # Read the primary symbol list
    primary_symbols_df = None
    try:
        # Assuming primary symbol file might be simple CSV (Symbol, MarketCap) or more complex
        # We only strictly need the symbol column
        primary_symbols_df = pd.read_csv(PRIMARY_SYMBOL_FILE, dtype=str).fillna('')
        if SYMBOL_COL_PRIMARY not in primary_symbols_df.columns:
            print(f"ERROR: Symbol column '{SYMBOL_COL_PRIMARY}' not found in '{PRIMARY_SYMBOL_FILE}'.")
            logging.error(f"Symbol column '{SYMBOL_COL_PRIMARY}' not found in '{PRIMARY_SYMBOL_FILE}'.")
            return
    except FileNotFoundError:
        print(f"ERROR: Primary symbol file '{PRIMARY_SYMBOL_FILE}' not found.")
        logging.error(f"Primary symbol file '{PRIMARY_SYMBOL_FILE}' not found.")
        return
    except Exception as e:
        print(f"ERROR: Could not read primary symbol file '{PRIMARY_SYMBOL_FILE}': {e}")
        logging.error(f"Could not read primary symbol file '{PRIMARY_SYMBOL_FILE}': {e}")
        return

    output_data = []
    headers = list(primary_symbols_df.columns) + ['Helper_Text_Used', 'Helper_Text_Source_Column', 'Assigned_Slug', 'Slug_Source']
    
    total_symbols = len(primary_symbols_df)
    processed_count = 0
    successful_openai_maps = 0

    print(f"Processing {total_symbols} symbols from '{PRIMARY_SYMBOL_FILE}'...")

    for index, row in primary_symbols_df.iterrows():
        symbol = str(row[SYMBOL_COL_PRIMARY]).strip()
        if not symbol:
            continue

        processed_count += 1
        print(f"\nProcessing {symbol} ({processed_count}/{total_symbols})...")
        logging.info(f"Processing symbol: {symbol}")

        helper_info = helper_data_map.get(symbol)
        helper_text_to_use = "N/A"
        helper_text_source_col = "N/A"
        assigned_slug = "N/A"
        slug_source_details = "NoHelperInfoFound"

        if helper_info:
            helper_text_to_use = helper_info["text"]
            helper_text_source_col = helper_info["source_column"]
            logging.info(f"Using helper text from column '{helper_text_source_col}' for {symbol}.")
            
            if client: # Only proceed if OpenAI client is available
                assigned_slug, slug_source_details = get_slug_from_text_with_openai(
                    helper_text_to_use, symbol, helper_text_source_col, TARGET_SLUGS_LIST
                )
                if assigned_slug not in ["openai_client_error", "no_text_for_openai", "openai_no_good_match", "openai_unclassified_response", "openai_api_error", "openai_connection_error", "openai_ratelimit_error", "openai_timeout_error"]:
                    successful_openai_maps +=1
            else:
                slug_source_details = "OpenAI_Client_Unavailable"
        
        current_row_data = list(row) # Get existing data from the row
        output_data.append(current_row_data + [helper_text_to_use, helper_text_source_col, assigned_slug, slug_source_details])
        
        time.sleep(1.2) # API rate limiting for OpenAI

    # Write output
    try:
        with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8') as outfile:
            writer = csv.writer(outfile)
            writer.writerow(headers) # Write updated headers
            writer.writerows(output_data)
        print(f"\nProcessing complete. Output saved to '{OUTPUT_FILE}'")
        logging.info(f"Classification process complete. Output saved to {OUTPUT_FILE}")
        print(f"Symbols processed: {processed_count}")
        print(f"Successfully mapped by OpenAI: {successful_openai_maps}")
    except Exception as e:
        print(f"ERROR: Could not write output file '{OUTPUT_FILE}': {e}")
        logging.error(f"Could not write output file '{OUTPUT_FILE}': {e}")

if __name__ == "__main__":
    main()