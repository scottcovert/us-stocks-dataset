#!/usr/bin/env python3

# extract-symbols.py
# Purpose: Extract stock symbols from a raw text file

import re
import os

# File paths
input_file = "stocksrawpaste.txt"
output_file = "symbolsextracted.txt"

# Check if input file exists
if not os.path.exists(input_file):
    print(f"Error: Input file '{input_file}' not found.")
    exit(1)

print(f"Reading from {input_file}...")

# List to store extracted symbols
symbols = []

# Pattern to match stock symbols (uppercase letters and possibly numbers)
symbol_pattern = re.compile(r'^[A-Z0-9]+$')

try:
    with open(input_file, 'r', encoding='utf-8') as f:
        for line in f:
            # Strip whitespace
            line = line.strip()
            
            # Skip empty lines
            if not line:
                continue
                
            # Check if line matches our symbol pattern
            if symbol_pattern.match(line):
                symbols.append(line)
                print(f"Found symbol: {line}")
    
    # Remove duplicates while preserving order
    unique_symbols = []
    for symbol in symbols:
        if symbol not in unique_symbols:
            unique_symbols.append(symbol)
    
    print(f"Found {len(unique_symbols)} unique stock symbols.")
    
    # Write symbols to output file
    with open(output_file, 'w', encoding='utf-8') as f:
        for symbol in unique_symbols:
            f.write(symbol + '\n')
    
    print(f"Successfully wrote symbols to {output_file}")
    
except Exception as e:
    print(f"Error processing file: {str(e)}")