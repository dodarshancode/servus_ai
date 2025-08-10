"""
Phase 1: Data Preprocessing & Enrichment Module
Handles text cleaning, normalization, and contextual enhancement
"""
import json
import pandas as pd
import re
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
import logging
from config import settings

logger = logging.getLogger(__name__)

class ComponentPreprocessor:
    """Enhanced text processing for technical components"""
    
    def __init__(self):
        self.technical_abbrevs = settings.TECHNICAL_ABBREVIATIONS
        self.unit_normalizations = settings.UNIT_NORMALIZATIONS
        
    def clean_and_normalize_text(self, text: str) -> str:
        """Clean and normalize technical text while preserving terminology"""
        if not text or text == '-' or pd.isna(text):
            return ""
            
        # Handle technical abbreviations
        for abbrev, full_form in self.technical_abbrevs.items():
            # Replace abbreviations but preserve original in parentheses
            pattern = rf'\b{re.escape(abbrev)}\b'
            text = re.sub(pattern, f"{full_form} ({abbrev})", text, flags=re.IGNORECASE)
        
        # Normalize units while preserving original format
        for unit, normalized in self.unit_normalizations.items():
            pattern = rf'\[{re.escape(unit)}\]'
            text = re.sub(pattern, f"[{normalized} ({unit})]", text)
        
        # Clean extra whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        
        return text
    
    def extract_properties(self, component: Dict[str, Any]) -> Dict[str, str]:
        """Extract and structure property information"""
        properties = {}
        
        for i in range(1, 4):  # Property 1, 2, 3
            prop_key = f'Property {i}'
            val_key = f'Value {i}'
            
            prop = component.get(prop_key, '')
            val = component.get(val_key, '')
            
            if prop and val and prop != '-' and val != '-':
                properties[prop] = str(val)
        
        return properties
    
    def create_enriched_description(self, component: Dict[str, Any]) -> str:
        """Create contextually enriched component description"""
        base_desc = component.get('Component Description', '')
        if not base_desc or base_desc == '-':
            base_desc = component.get('Component names', '')
        
        # Start with category and manufacturer context
        category = component.get('Component category', '')
        manufacturer = component.get('Manufacturer', '')
        comp_type = component.get('type', '')
        
        context_parts = []
        
        if category and category != '-':
            context_parts.append(f"This is a {category}")
        
        if manufacturer and manufacturer != '-':
            context_parts.append(f"from {manufacturer}")
        
        if comp_type and comp_type != '-' and comp_type != component.get('Component names', ''):
            context_parts.append(f"of type {comp_type}")
        
        context = ". ".join(context_parts)
        if context:
            context += ". "
        
        # Add properties context
        properties = self.extract_properties(component)
        if properties:
            prop_strings = []
            for prop, val in properties.items():
                prop_strings.append(f"{prop}: {val}")
            context += f"Key specifications: {', '.join(prop_strings)}. "
        
        # Add usage and compatibility information
        storage_info = component.get('Storage location constructive', '')
        if storage_info and storage_info != '-':
            context += f"Storage reference: {storage_info}. "
        
        # Combine context with base description
        enriched_description = context + self.clean_and_normalize_text(base_desc)
        
        return enriched_description
    
    def create_searchable_fields(self, component: Dict[str, Any]) -> Dict[str, Any]:
        """Create multi-field indexing structure"""
        enriched_desc = self.create_enriched_description(component)
        
        # Dense text for semantic search
        dense_text = enriched_desc
        
        # Sparse text for exact matching (BM25)
        sparse_parts = []
        comp_names = component.get('Component names', '')
        comp_type = component.get('type', '')
        
        if comp_names and comp_names != '-':
            sparse_parts.append(comp_names)
        if comp_type and comp_type != '-':
            sparse_parts.append(comp_type)
        
        # Add property names and values for exact matching
        properties = self.extract_properties(component)
        for prop, val in properties.items():
            sparse_parts.extend([prop, val])
        
        sparse_text = ' '.join(sparse_parts)
        
        # Metadata for filtering (flatten properties to avoid dict in metadata)
        metadata = {
            'serial_number': str(component.get('Serial number', '')),
            'category': component.get('Component category', ''),
            'manufacturer': component.get('Manufacturer', ''),
            'type': component.get('type', ''),
            'storage_constructive': component.get('Storage location constructive', ''),
            'storage_control': component.get('Storage location control-related', ''),
            'storage_testing': component.get('Storage location for testing purposes', ''),
            'storage_robotics': component.get('Storage location robotically', '')
        }
        
        # Add properties as individual metadata fields (flatten the dict)
        for i, (prop_key, prop_value) in enumerate(properties.items(), 1):
            if i <= 3:  # Limit to 3 properties to avoid too many metadata fields
                clean_key = f"property_{i}_name"
                clean_value = f"property_{i}_value"
                metadata[clean_key] = str(prop_key)
                metadata[clean_value] = str(prop_value)
        
        # Store properties separately for use in other parts of the system
        metadata['properties_json'] = json.dumps(properties) if properties else ""
        
        return {
            'id': str(component.get('Serial number', '')),  # Ensure ID is always string
            'dense_text': dense_text,
            'sparse_text': sparse_text,
            'metadata': metadata,
            'original_component': component
        }

class DataLoader:
    """Load and preprocess component data from various sources"""
    
    def __init__(self, data_dir: Path = None):
        self.data_dir = data_dir or settings.PROJECT_ROOT
        self.preprocessor = ComponentPreprocessor()
    
    def load_json_data(self, filepath: str) -> List[Dict[str, Any]]:
        """Load component data from JSON file"""
        full_path = self.data_dir / filepath
        
        try:
            with open(full_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            logger.info(f"Loaded {len(data)} components from {filepath}")
            return data
        except Exception as e:
            logger.error(f"Error loading JSON data from {filepath}: {e}")
            return []
    
    def load_csv_data(self, filepath: str) -> List[Dict[str, Any]]:
        """Load component data from CSV file"""
        full_path = self.data_dir / filepath
        
        try:
            df = pd.read_csv(full_path)
            data = df.to_dict('records')
            logger.info(f"Loaded {len(data)} components from {filepath}")
            return data
        except Exception as e:
            logger.error(f"Error loading CSV data from {filepath}: {e}")
            return []
    
    def load_all_component_data(self) -> List[Dict[str, Any]]:
        """Load all component data from available sources"""
        all_components = []
        
        # Load from JSON (enriched descriptions)
        json_components = self.load_json_data('tableConvert.com_ckg41n.json')
        all_components.extend(json_components)
        
        # Load from CSV files if JSON is not available or incomplete
        if not json_components:
            csv_components = self.load_csv_data('building_blocks.csv')
            all_components.extend(csv_components)
        
        # Load solution library data
        solution_components = self.load_csv_data('solution_library.csv')
        
        # Convert solution library format to component format
        for solution in solution_components:
            component = {
                'Serial number': str(solution.get('Process number', '')),  # Ensure string ID
                'Component names': solution.get('Process name', ''),
                'Component Description': solution.get('Notes', ''),
                'Component category': solution.get('Process type', ''),
                'Manufacturer': 'DEHN',  # Assuming internal processes
                'type': solution.get('Process type', ''),
                'Property 1': 'Feature class 1',
                'Value 1': solution.get('Feature class 1', ''),
                'Property 2': 'Feature class 2', 
                'Value 2': solution.get('Feature class 2', ''),
                'Property 3': 'Feature class 3',
                'Value 3': solution.get('Feature class 3', ''),
                'Storage location constructive': solution.get('Storage location constructive', ''),
                'Storage location control-related': solution.get('Storage location control-related', ''),
                'Storage location for testing purposes': solution.get('Storage location for testing purposes', ''),
                'Storage location robotically': solution.get('Storage location robotically', '')
            }
            all_components.append(component)
        
        logger.info(f"Total components loaded: {len(all_components)}")
        return all_components
    
    def preprocess_components(self, components: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Preprocess all components for indexing"""
        processed_components = []
        
        for component in components:
            try:
                processed = self.preprocessor.create_searchable_fields(component)
                if processed['dense_text'].strip():  # Only include components with content
                    processed_components.append(processed)
            except Exception as e:
                logger.warning(f"Error processing component {component.get('Serial number', 'unknown')}: {e}")
                continue
        
        logger.info(f"Successfully preprocessed {len(processed_components)} components")
        return processed_components

def main():
    """Main preprocessing pipeline"""
    # Setup logging
    logging.basicConfig(level=settings.LOG_LEVEL)
    
    # Load and preprocess data
    loader = DataLoader()
    raw_components = loader.load_all_component_data()
    processed_components = loader.preprocess_components(raw_components)
    
    # Save processed data
    output_path = settings.DATA_DIR / 'processed_components.json'
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(processed_components, f, indent=2, ensure_ascii=False)
    
    logger.info(f"Saved {len(processed_components)} processed components to {output_path}")
    
    # Print sample for verification
    if processed_components:
        print("\nSample processed component:")
        sample = processed_components[0]
        print(f"ID: {sample['id']}")
        print(f"Dense text: {sample['dense_text'][:200]}...")
        print(f"Sparse text: {sample['sparse_text'][:100]}...")
        print(f"Category: {sample['metadata']['category']}")
        print(f"Manufacturer: {sample['metadata']['manufacturer']}")

if __name__ == "__main__":
    main()
