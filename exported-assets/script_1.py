# Let's analyze the data structure more deeply to understand the relationships
# Clean up column names for better analysis
building_blocks.columns = building_blocks.columns.str.strip()
solution_library.columns = solution_library.columns.str.strip()
metadata.columns = metadata.columns.str.strip()

print("Building Blocks - Unique categories:")
print(building_blocks['Component category'].unique())

print("\n" + "="*80)
print("Building Blocks - Component types and manufacturers:")
component_analysis = building_blocks.groupby(['Component category', 'Manufacturer']).size().reset_index(name='count')
print(component_analysis.head(15))

print("\n" + "="*80)
print("Solution Library - Process analysis:")
process_info = solution_library[['Process number', 'Process name', 'Process type', 'Feature class 1', 'Feature class 2', 'Feature class 3']].head(10)
print(process_info)

print("\n" + "="*80)
print("Metadata - Feature classes and component categories:")
feature_component_mapping = metadata[['Feature classes', 'Component category', 'Manufacturer']].dropna().head(15)
print(feature_component_mapping)