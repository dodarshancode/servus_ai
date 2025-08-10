import pandas as pd
import numpy as np

# Load and examine the provided data files
building_blocks = pd.read_csv('building_blocks.csv')
solution_library = pd.read_csv('solution_library.csv')
metadata = pd.read_csv('metadata.csv')
matrix = pd.read_csv('matrix.csv')

print("Building Blocks Dataset:")
print(f"Shape: {building_blocks.shape}")
print(f"Columns: {list(building_blocks.columns)}")
print("\nFirst few rows:")
print(building_blocks.head(3))

print("\n" + "="*80)
print("Solution Library Dataset:")
print(f"Shape: {solution_library.shape}")
print(f"Columns: {list(solution_library.columns)}")
print("\nFirst few rows:")
print(solution_library.head(3))

print("\n" + "="*80)
print("Metadata Dataset:")
print(f"Shape: {metadata.shape}")
print(f"Columns: {list(metadata.columns)}")
print("\nFirst few rows:")
print(metadata.head(3))

print("\n" + "="*80)
print("Matrix Dataset:")
print(f"Shape: {matrix.shape}")
print(f"Columns: {list(matrix.columns)}")
print("\nFirst few rows:")
print(matrix.head(3))