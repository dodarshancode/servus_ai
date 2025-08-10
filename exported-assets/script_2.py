# Let's handle the encoding issues and analyze the data
import pandas as pd
import numpy as np

# Reload the files with proper encoding
try:
    building_blocks = pd.read_csv('building_blocks.csv', encoding='utf-8')
except:
    building_blocks = pd.read_csv('building_blocks.csv', encoding='latin-1')

try:
    solution_library = pd.read_csv('solution_library.csv', encoding='utf-8')
except:
    solution_library = pd.read_csv('solution_library.csv', encoding='latin-1')

# Clean the data and analyze
print("Building Blocks - Component Categories:")
if 'Component category' in building_blocks.columns:
    categories = building_blocks['Component category'].dropna().unique()
    print(categories[:20])  # Show first 20
else:
    print("Available columns:", list(building_blocks.columns))

print("\n" + "="*80)
print("Solution Library - Process Analysis:")
if 'Process number' in solution_library.columns:
    processes = solution_library[['Process number', 'Process name']].dropna().head(10)
    print(processes)
else:
    print("Available columns:", list(solution_library.columns))