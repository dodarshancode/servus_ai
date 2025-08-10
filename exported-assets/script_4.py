# Let's create a comprehensive analysis and processing of the data
import pandas as pd
import json
from datetime import datetime

# Clean and process the data
building_blocks_clean = building_blocks.copy()
solution_library_clean = solution_library.copy()

# Clean column names by stripping whitespace
solution_library_clean.columns = [col.strip() for col in solution_library_clean.columns]

# Extract key data for the production system
print("=== DEHN Production Equipment Engineering Assistant ===")
print("\nData Analysis Summary:")
print(f"Total Building Blocks: {len(building_blocks_clean)}")
print(f"Total Solutions: {len(solution_library_clean)}")

# Extract unique components and categories
unique_categories = building_blocks_clean['Component category'].dropna().unique()
unique_manufacturers = building_blocks_clean['Manufacturer'].dropna().unique()
unique_processes = solution_library_clean['Process name'].dropna().unique()

print(f"Unique Component Categories: {len(unique_categories)}")
print(f"Unique Manufacturers: {len(unique_manufacturers)}")
print(f"Unique Processes: {len(unique_processes)}")

# Create data structure for ASP-based configuration
print("\n=== Creating ASP Data Structures ===")

# Building blocks data structure for ASP facts
building_blocks_facts = []
for idx, row in building_blocks_clean.iterrows():
    if pd.notna(row['Serial number']) and pd.notna(row['Component names']):
        fact = {
            'serial_number': str(row['Serial number']).strip(),
            'component_name': str(row['Component names']).strip(),
            'category': str(row['Component category']).strip() if pd.notna(row['Component category']) else 'unknown',
            'manufacturer': str(row['Manufacturer']).strip() if pd.notna(row['Manufacturer']) else 'unknown',
            'type': str(row['type']).strip() if pd.notna(row['type']) else 'unknown',
            'properties': {}
        }
        
        # Add properties
        for i in range(1, 4):
            prop_col = f'Property {i}'
            val_col = f'Value {i}'
            if pd.notna(row[prop_col]) and pd.notna(row[val_col]):
                fact['properties'][str(row[prop_col]).strip()] = str(row[val_col]).strip()
        
        building_blocks_facts.append(fact)

print(f"Processed {len(building_blocks_facts)} building block facts")

# Solution library data structure
solution_facts = []
for idx, row in solution_library_clean.iterrows():
    if pd.notna(row['Process number']) and pd.notna(row['Process name']):
        fact = {
            'process_number': int(row['Process number']) if pd.notna(row['Process number']) else 0,
            'process_name': str(row['Process name']).strip(),
            'process_type': str(row['Process type']).strip() if pd.notna(row['Process type']) else 'unknown',
            'feature_classes': [
                str(row['Feature class 1']).strip() if pd.notna(row['Feature class 1']) else None,
                str(row['Feature class 2']).strip() if pd.notna(row['Feature class 2']) else None,
                str(row['Feature class 3']).strip() if pd.notna(row['Feature class 3']) else None
            ],
            'boundary_conditions': [
                str(row['Boundary condition 1']).strip() if pd.notna(row['Boundary condition 1']) else None,
                str(row['Boundary condition 2']).strip() if pd.notna(row['Boundary condition 2']) else None
            ],
            'links_process': str(row['Links process level']).strip() if pd.notna(row['Links process level']) else None,
            'links_module': str(row['Links module level']).strip() if pd.notna(row['Links module level']) else None
        }
        
        # Clean None values from lists
        fact['feature_classes'] = [fc for fc in fact['feature_classes'] if fc and fc != 'nan']
        fact['boundary_conditions'] = [bc for bc in fact['boundary_conditions'] if bc and bc != 'nan']
        
        solution_facts.append(fact)

print(f"Processed {len(solution_facts)} solution facts")

# Create metadata mappings
print("\n=== Creating Metadata Mappings ===")
feature_to_category = {}
if not metadata.empty:
    for idx, row in metadata.iterrows():
        if pd.notna(row['Feature classes']) and pd.notna(row['Component category']):
            feature = str(row['Feature classes']).strip()
            category = str(row['Component category']).strip()
            if feature not in feature_to_category:
                feature_to_category[feature] = []
            if category not in feature_to_category[feature]:
                feature_to_category[feature].append(category)

print(f"Created {len(feature_to_category)} feature-to-category mappings")

# Save processed data
data_export = {
    'building_blocks': building_blocks_facts,
    'solutions': solution_facts,
    'feature_mappings': feature_to_category,
    'metadata': {
        'total_components': len(building_blocks_facts),
        'total_solutions': len(solution_facts),
        'categories': list(unique_categories),
        'manufacturers': list(unique_manufacturers),
        'processes': list(unique_processes)
    }
}

with open('dehn_production_data.json', 'w') as f:
    json.dump(data_export, f, indent=2)

print("\nData exported to 'dehn_production_data.json'")
print("Ready for ASP-based configuration system implementation")