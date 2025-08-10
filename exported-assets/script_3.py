# Let's check the actual column names and clean them up
print("Building Blocks columns:")
for i, col in enumerate(building_blocks.columns):
    print(f"{i}: '{col}'")

print("\n" + "="*50)
print("Solution Library columns:")
for i, col in enumerate(solution_library.columns):
    print(f"{i}: '{col}'")
    
print("\n" + "="*50)
# Get first few rows to understand the data structure
print("Building blocks sample:")
print(building_blocks.head(2).to_string())

print("\n" + "="*50)
print("Solution library sample:")
print(solution_library.head(2).to_string())