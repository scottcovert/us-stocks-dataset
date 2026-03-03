"""
Project: Stock Icon Matcher
Purpose: One-time matching of stock descriptions to icons using OpenAI
Input: stockiconfinder.csv (only stocks from needicons.txt), icons in icons/*.png
Output: moreicons.csv - new symbol,icon_filename matches
Dependencies: openai, pandas
"""

import pandas as pd
from openai import OpenAI  # Changed this line
import json
import time
from pathlib import Path
import logging
from typing import Dict, List

# BEGIN SECTION 0.5: Configuration and Setup
# Initialize OpenAI client (replaces the old api_key setting)
client = OpenAI(
  api_key='YOUR_OPENAI_API_KEY'
)

logging.basicConfig(
  filename='stock_icon_matcher.log',
  level=logging.INFO,
  format='%(asctime)s - %(levelname)s - %(message)s'
)

ICON_DESCRIPTIONS = {
  'aerospace.png': 'Aircraft manufacturing, space technology, defense aviation, satellites, aerospace parts, aviation systems',
  'agriculture.png': 'Farming, crop production, agricultural equipment, seeds, irrigation, livestock, farming technology',
  'apparel.png': 'Clothing manufacturing, fashion design, textile production, accessories, garment industry',
  'automotive.png': 'Car manufacturing, auto parts, traditional vehicles, car dealerships, auto repair',
  'bank.png': 'Commercial banking, retail banking, lending, deposits, traditional banking services',
  'beverage.png': 'Drink manufacturing, soft drinks, alcoholic beverages, bottling, beverage distribution',
  'bigboxstore.png': 'big box, department store',
  'biotech.png': 'biotech, biotechnology, Biotechnology research, genetic engineering, biological products, non-pharmaceutical biotech',
  'chemicals.png': 'Chemical manufacturing, industrial chemicals, specialty chemicals, chemical processing',
  'computers.png': 'Computer hardware, PC manufacturing, computer peripherals, hardware components',
  'construction.png': 'construction, Building construction, civil engineering, construction materials, contractors, infrastructure development',
  'consumer.png': 'Consumer goods, household products, personal care items, general consumer products',
  'dna.png': 'Genetic research, genomics, DNA sequencing, genetic testing services',
  'ecommerce.png': 'ecommerce, Online retail, digital marketplaces, internet shopping platforms',
  'energy.png': 'Traditional energy generation, power distribution, general energy sector',
  'entertainment.png': 'Live entertainment, events, amusement parks, recreation services',
  'ev.png': 'ev, Electric vehicles, EV charging, electric vehicle technology, EV parts',
  'finance.png': 'Financial, Financial services, investment management, wealth management, fintech',
  'food.png': 'Food production, food processing, packaged foods, food distribution',
  'gaming.png': 'Video games, gaming hardware, esports, game development',
  'healthcare.png': 'Medical services, hospitals, clinics, healthcare providers, medical facilities',
  'hospitality.png': 'hospitality, Hotels, resorts, motels, tourism, accommodation services',
  'industrial.png': 'industrial, Heavy industry, industrial equipment, machinery, factory automation',
  'insurance.png': 'Insurance providers, insurance products, risk management, underwriting',
  'logistics.png': 'logistics, Supply chain management, warehousing, distribution centers',
  'logistics2.png': 'Freight forwarding, cargo handling, logistics technology',
  'manufacturing.png': 'General manufacturing, product assembly, production facilities',
  'maritime-shipping.png': 'Ocean shipping, marine transport, port operations, maritime services',
  'media.png': 'Digital media, publishing, news organizations, media production',
  'military.png': 'Defense contractors, military equipment, defense systems, military technology',
  'mining.png': 'Mineral extraction, mining operations, mining equipment, ore processing',
  'molecules.png': 'Molecular research, materials science, advanced materials',
  'movies.png': 'Film production, movie studios, cinema operations, film distribution',
  'oil.png': 'Oil refining, petroleum products, oil distribution',
  'oilandgas.png': 'Integrated oil and gas operations, energy conglomerates',
  'oilexploration.png': 'Oil and gas exploration, drilling operations, exploration technology',
  'pharma.png': 'Pharmaceutical manufacturing, drug development, medication distribution',
  'rawmaterials.png': 'Basic materials, commodity, materials, raw resource processing',
  'realestate.png': 'residential real estate, real estate, commercial real estate, Property development, real estate management, REIT, property investment',
  'restaurant.png': 'restaurant, dining, fine dining',
  'retail.png': 'consumer, retail, retail stores, consumer cyclical, consumer defensive, retail chains',
  'renewableenergy.png': 'Wind power, sustainable energy, alternative energy sources except solar',
  'semiconductor.png': 'Semiconductor manufacturing, chip design, integrated circuits, microprocessors',
  'shipping-land-air-and-sea.png': 'overland shipping, trucking, Multi-modal transportation, comprehensive shipping services, global logistics',
  'shoe.png': 'Footwear manufacturing, shoe retail, athletic footwear, shoe design',
  'software.png': 'software, Software development, applications, cloud services, IT solutions',
  'solar.png': 'solar, Solar energy, solar panels, photovoltaic technology, solar installations',
  'telecom.png': 'Telecommunications, wireless services, network infrastructure, communication technology',
  'transportation.png': 'transport, transportation, Passenger transportation, public transit, transportation services',
  'trucking.png': 'Road freight, trucking companies, ground transportation services',
  'tv.png': 'Television broadcasting, streaming services, TV content production',
  'unknown.png': 'unknown',
  'utilities.png': 'utilities, Public utilities, power companies, water utilities, gas utilities',
  'communication.png': 'communication, Communication services, messaging, collaboration tools, communication platforms',
  'appliances.png': 'appliances, Home appliances, electronic devices, household equipment manufacturing',
  'social-media.png': 'Social networking, social media, online communities',
  'bear.png': 'bear, Bear market funds, short positions, ultrashort ETFs, inverse market funds',
  'bull.png': 'bull, Bull market funds, long positions, large-cap funds, growth market ETFs',
  'internet.png': 'Internet services, web platforms, online services, internet infrastructure',
  'etf.png': 'ETF, Exchange Traded Funds, index funds, managed funds',
  'education.png': 'Education, teaching, university, college',
  'sports.png': 'Sports, sports broadcasting, tennis, football, basketball, hockey',
  'furniture.png': 'furniture, home decor',
  'travel.png': 'travel, travel industry, travel agency, trip advisor, travel booking',
  'robotics.png': 'robot, robotics',
  'automation.png': 'automation',
  'outdoorequipment.png': 'outdoors, outdoor equipment, camping, tents',
  'security.png': 'security',
  'medical.png': 'medical diagnostic, medical equipment, surgical equipment',
  'diagnostic.png': 'diagnostics, diagnostic',
  'cybersecurity.png': 'encryption, cybersecurity, computer security, internet security, network security',
  'lab.png': 'lab, laboratory',
  'airplane.png': 'airplane, air travel, air shipping, aeroplane, airline',
  'cigarette.png': 'tobacco, cannabis',
  'fund.png': 'mutual fund, fund, index fund, income fund, cap fund',
  'gambling.png': 'gamble, gambling, betting, bet',
  'firearms.png': 'firearms, guns, rifles',
}
# END SECTION 0.5

# BEGIN SECTION 1: Initial Setup and File Preparation
def prepare_working_file():
    """Create moreicons.csv from stockiconfinder.csv using needicons.txt list"""
    try:
        # Load symbols that need icons
        with open('needicons.txt', 'r') as f:
            needed_symbols = set(line.strip() for line in f)
        
        # Load and filter stock info
        df = pd.read_csv('stockiconfinder.csv')
        filtered_df = df[df['Ticker'].isin(needed_symbols)]
        
        # Save working file
        filtered_df.to_csv('moreicons.csv', index=False)
        
        print(f"Created moreicons.csv with {len(filtered_df)} stocks to process")
        logging.info(f"Working file created with {len(filtered_df)} stocks")
        
        return len(filtered_df)
    except Exception as e:
        logging.error(f"Error preparing working file: {str(e)}")
        raise
# END SECTION 1

# start section 1.5
def initialize_moreicons_csv():
    """Create fresh moreicons.csv with all stocks from needicons.txt"""
    try:
        # Load symbols that need icons
        with open('needicons.txt', 'r') as f:
            needed_symbols = set(line.strip() for line in f)
        
        # Load stock info
        df = pd.read_csv('stockiconfinder.csv')
        filtered_df = df[df['Ticker'].isin(needed_symbols)]
        
        # Create moreicons.csv with all stocks and unknown.png
        result_df = pd.DataFrame({
            'symbol': filtered_df['Ticker'],
            'icon_filename': 'unknown.png'
        })
        result_df.to_csv('moreicons.csv', index=False)
        
        total_stocks = len(result_df)
        print(f"Created fresh moreicons.csv with {total_stocks} stocks to process")
        logging.info(f"Initialized moreicons.csv with {total_stocks} stocks")
        
        return total_stocks
    except Exception as e:
        logging.error(f"Error initializing moreicons.csv: {str(e)}")
        raise
# end section 1.5

# BEGIN SECTION 2: Data Loading and Batch Processing
def load_and_prepare_batches(csv_file: str, batch_size: int = 10) -> List[Dict]:
    """Loads CSV and splits stocks into batches for processing"""
    try:
        df = pd.read_csv(csv_file)
        logging.info(f"CSV columns found: {df.columns.tolist()}")
        
        # Fill NaN values with empty strings
        text_columns = ['Name', 'Sector', 'Description', 'Modern_Sector', 'Modern_Industry']
        df[text_columns] = df[text_columns].fillna('')
        
        # Convert DataFrame to list of dictionaries
        stocks_list = []
        for _, row in df.iterrows():
            stock_dict = {
                'symbol': row['Ticker'],
                'name': str(row['Name']),  # Ensure string
                'sector': str(row['Sector']),
                'description': str(row['Description']),
                'modern_sector': str(row['Modern_Sector']),
                'modern_industry': str(row['Modern_Industry'])
            }
            stocks_list.append(stock_dict)
            
        logging.info(f"First stock dict: {stocks_list[0]}")
        
        return [stocks_list[i:i + batch_size] for i in range(0, len(stocks_list), batch_size)]
        
    except Exception as e:
        logging.error(f"Error loading CSV: {str(e)}")
        raise
# END SECTION 2

# BEGIN SECTION 3: OpenAI Processing
def process_batch(batch: List[Dict], custom_prompt: str = None, retry_count: int = 3) -> Dict[str, str]:
  """Process a batch of stocks through OpenAI API"""
  
  # Create a set of valid symbols for validation
  valid_symbols = {stock['symbol'] for stock in batch}
  
  # Check for direct matches first
  matches = {}
  for stock in batch:
    direct_match = apply_direct_matches(stock)
    if direct_match:
      matches[stock['symbol']] = direct_match
    else:
      matches[stock['symbol']] = 'unknown.png'
  
  # Only process remaining unknowns with OpenAI
  unknown_batch = [stock for stock in batch if matches[stock['symbol']] == 'unknown.png']
  if unknown_batch:
    # Use custom prompt if provided, otherwise use default
    if custom_prompt is None:
      prompt = f"""Given these icon options and their meanings:
{json.dumps(ICON_DESCRIPTIONS, indent=2)}

For these stocks, match using this priority:
1. First check the Company Name for obvious matches (e.g., "Airlines" in name = aerospace.png)
2. Then try to match based on the Sector
3. Finally, use the Description if still unclear
4. Use unknown.png if still unsure

IMPORTANT RULES:
1. ONLY use icons from the exact list provided above
2. ONLY process the exact symbols provided in the input list
3. You MUST provide a match for EVERY symbol in the input list
4. If you're not sure about a match, use 'unknown.png'
5. Respond with only symbol:icon.png pairs, one per line

Stocks to process:
{json.dumps(unknown_batch, indent=2)}

Example matches:
American Airlines Group Inc.:aerospace.png
Apple Inc.:computers.png
First Solar Inc.:solar.png
Unknown Corp:unknown.png"""
    else:
      prompt = custom_prompt

    for attempt in range(retry_count):
      try:
        response = client.chat.completions.create(
          model="gpt-3.5-turbo",
          messages=[
            {"role": "system", "content": "You are a helpful assistant that matches stocks to appropriate icons. Check company names first for obvious matches, then sector, then description."},
            {"role": "user", "content": prompt}
          ],
          temperature=0.35
        )
        
        # Parse response and validate icons
        ai_matches = {}
        
        # First, ensure all unknown batch symbols start as unknown
        for stock in unknown_batch:
          ai_matches[stock['symbol']] = 'unknown.png'
        
        # Then update with valid matches from the response
        response_text = response.choices[0].message.content
        for line in response_text.strip().split('\n'):
          if ':' in line:
            symbol, icon = line.strip().split(':')
            symbol = symbol.strip()
            icon = icon.strip()
            
            # Only process if it's a valid symbol and icon
            if symbol in valid_symbols:
              if icon in ICON_DESCRIPTIONS:
                ai_matches[symbol] = icon
              else:
                logging.warning(f"Invalid icon suggested for {symbol}: {icon}, using unknown.png")
            else:
              logging.warning(f"Invalid symbol received from API: {symbol}")
        
        # Update main matches dict with AI results
        matches.update(ai_matches)
        return matches
        
      except Exception as e:
        logging.warning(f"Attempt {attempt + 1} failed: {str(e)}")
        if attempt == retry_count - 1:
          logging.error(f"All attempts failed for batch")
          raise
        time.sleep(5)  # Wait before retry
  
  return matches
# END SECTION 3

# BEGIN SECTION 5: Direct Matching Rules
def apply_direct_matches(stock_dict: Dict) -> str:
  """Apply direct matching rules based on company name"""
  # Safely get name with default empty string, convert to string if float
  name = stock_dict.get('name', '')
  if isinstance(name, float):
    logging.warning(f"Found float instead of string for name in stock {stock_dict.get('symbol', 'UNKNOWN')}")
    name = ''
  else:
    name = str(name).upper()
  
  # Skip processing if name is empty
  if not name:
    return None
    
  # Bear market funds - check these first
  if any(term in name for term in ['SHORT', 'ULTRASHORT', 'INVERSE', 'BEAR', 'DECLINE']):
    return 'bear.png'
    
  # Bull market funds - check these second
  if any(term in name for term in ['GROWTH', 'LONG', 'LARGE-CAP', 'BULL', 'LEVERAGED', 'INNOVATION']):
    return 'bull.png'
  
  # ETF matching - expanded matching
  etf_indicators = [
    'ETF', 
    ' FUND', 
    'TRUST',
    'ISHARES',
    'VANGUARD',
    'PROSHARES',
    'INVESCO',
    'GLOBAL X',
    'ARK ',
    'AVANTIS',
    'BETABUILDERS',
    'BLACKROCK',
    'ABRDN',
    'STRATEGY K-1'
  ]
  
  if any(indicator in name for indicator in etf_indicators):
    return 'etf.png'
    
  # REIT matching - check this last
  if 'REIT' in name or 'REAL ESTATE' in name:
    return 'realestate.png'
    
  return None  # No direct match found
  
  
# BEGIN SECTION 4: Strategy Processing and Main Execution
def process_with_strategy(batch: List[Dict], strategy: str) -> Dict[str, str]:
    """Process batch using specified strategy"""
    
    strategy_prompts = {
        'name': """Look ONLY at the Company Name field to find obvious matches with these PRIORITY RULES:
                  1. If name contains 'REIT' or 'Real Estate' = realestate.png
                  2. If name contains 'ETF' = etf.png
                  3. If name contains 'UltraShort' or 'Short' = bear.png
                  4. If name contains 'Long' or 'Large-Cap' = bull.png
                  5. For other names, match obvious keywords (e.g., "Airlines" = aerospace.png)
                  If the name doesn't give a clear match, use unknown.png""",
        'sector': """Look ONLY at the Sector field to determine the icon.
                    If the sector doesn't give a clear match, use unknown.png""",
        'description': """Look at the first 20 words of the Description to determine the icon.
                        If the description doesn't give a clear match, use unknown.png""",
         'description_long': """Look at the first 60 words of the Description to determine the icon.
                             Use this longer description to find specific business activities and markets.
                             If the description doesn't give a clear match, use unknown.png""",
        'modern_sector': """Look ONLY at the Modern_Sector field to determine the icon.
                          If the modern sector doesn't give a clear match, use unknown.png""",
        'modern_industry': """Look ONLY at the Modern_Industry field to determine the icon.
                            If the modern industry doesn't give a clear match, use unknown.png""",
        'all': """Match using this priority:
                 1. Check Company Name for obvious matches
                 2. Check Modern_Industry
                 3. Check Modern_Sector
                 4. Check Sector
                 5. Check first 20 words of Description
                 6. Use unknown.png if still unsure"""
    }
    
    # Truncate description based on strategy
    if strategy in ['description', 'all']:
        word_limit = 20
    elif strategy == 'description_long':
        word_limit = 60
    else:
        word_limit = None
        
    if word_limit:
        for stock in batch:
            if stock.get('description') and isinstance(stock['description'], str):
                stock['description'] = ' '.join(stock['description'].split()[:word_limit])
            else:
                stock['description'] = ''  # Empty string for missing descriptions
    
    prompt = f"""Given these icon options and their meanings:
{json.dumps(ICON_DESCRIPTIONS, indent=2)}

{strategy_prompts[strategy]}

IMPORTANT RULES:
1. ONLY use icons from the exact list provided above
2. ONLY process the exact symbols provided in the input list
3. You MUST provide a match for EVERY symbol in the input list
4. If you're not sure about a match, use 'unknown.png'
5. Respond with only symbol:icon.png pairs, one per line

Stocks to process:
{json.dumps(batch, indent=2)}"""

    return process_batch(batch, prompt)
    
def catch_remaining_etfs(final_matches: Dict[str, str], all_stocks: List[Dict]) -> Dict[str, str]:
    """Final pass to catch any ETFs still marked as unknown"""
    updated_matches = final_matches.copy()
    
    for stock in all_stocks:
        symbol = stock['symbol']
        if (updated_matches[symbol] == 'unknown.png' and 
            'ETF' in stock['name'].upper()):
            updated_matches[symbol] = 'etf.png'
            logging.info(f"Caught remaining ETF: {symbol}")
    
    return updated_matches    

def main():
    try:
        while True:
            choice = input("\nChoose F to start fresh from needicons.txt\nor\nChoose C to continue working on moreicons.csv\n: ").upper()
            if choice in ['F', 'C']:
                break
            print("Invalid choice. Please enter F or C.")
        
        if choice == 'F':
            total_stocks = initialize_moreicons_csv()
        else:
            if not Path('moreicons.csv').exists():
                print("moreicons.csv not found. Creating fresh file...")
                total_stocks = initialize_moreicons_csv()
            else:
                df = pd.read_csv('moreicons.csv')
                total_stocks = len(df)
                print(f"Continuing with existing moreicons.csv containing {total_stocks} stocks")
        
        # Load current matches from moreicons.csv
        df = pd.read_csv('moreicons.csv')
        final_matches = dict(zip(df['symbol'], df['icon_filename']))
        
        print(f"\nCurrently processing {total_stocks} stocks")
        print(f"Matched: {sum(1 for x in final_matches.values() if x != 'unknown.png')}")
        print(f"Unknown: {sum(1 for x in final_matches.values() if x == 'unknown.png')}")
        
        while True:
            print("\nChoose matching strategy:")
            print("1. Company Name only")
            print("2. Sector only")
            print("3. Description only (first 20 words)")
            print("4. Modern Sector only")
            print("5. Modern Industry only")
            print("6. All fields (prioritized)")
            print("7. Save and exit")
            print("8. Description LONG (first 60 words)")
            
            choice = input("\nEnter choice (1-8): ")
            
            if choice == '7':
                break
                
            strategy_map = {
                '1': 'name',
                '2': 'sector',
                '3': 'description',
                '4': 'modern_sector',
                '5': 'modern_industry',
                '6': 'all',
                '8': 'description_long'
            }
            
            if choice not in strategy_map:
                print("Invalid choice")
                continue
                
            strategy = strategy_map[choice]
            
            # Process all stocks in moreicons.csv
            all_stocks = []
            for batch in load_and_prepare_batches('stockiconfinder.csv', batch_size=10):
                all_stocks.extend(batch)
            
            # Filter to only process stocks in our final_matches dict
            unmatched_stocks = [stock for stock in all_stocks 
                              if stock['symbol'] in final_matches 
                              and final_matches[stock['symbol']] == 'unknown.png']
            
            print(f"\nProcessing {len(unmatched_stocks)} unmatched stocks using {strategy} strategy...")
            
            # Process in batches
            batch_size = 10
            for i in range(0, len(unmatched_stocks), batch_size):
                batch = unmatched_stocks[i:i + batch_size]
                matches = process_with_strategy(batch, strategy)
                
                # Update matches
                final_matches.update(matches)
                
                non_unknown = sum(1 for x in matches.values() if x != 'unknown.png')
                print(f"Batch {i//batch_size + 1}: Found {non_unknown} matches")
                time.sleep(1)  # API rate limit respect
            
            # Save ALL progress (both matched and unknown)
            with open('moreicons.csv', 'w') as f:
                f.write('symbol,icon_filename\n')
                for symbol, icon in final_matches.items():
                    f.write(f"{symbol},{icon}\n")
            
            remaining_unknown = sum(1 for x in final_matches.values() if x == 'unknown.png')
            total_matched = total_stocks - remaining_unknown
            print(f"\nProgress saved. {total_matched} stocks matched, {remaining_unknown} stocks still unknown.")
        
        print("\nFinal results saved to moreicons.csv")
        
    except Exception as e:
        logging.error(f"Main execution error: {str(e)}")
        raise

if __name__ == "__main__":
    main()
# END SECTION 4