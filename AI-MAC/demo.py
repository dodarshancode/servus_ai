"""
Quick demo of the Hybrid Retrieval System
Uses minimal dependencies and simple configuration
"""
import sys
import json
import logging
from pathlib import Path

# Use simple config to avoid pydantic issues
import simple_config as config

# Setup basic logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

def load_and_preprocess_data():
    """Load and preprocess the component data"""
    logger.info("Loading component data...")
    
    # Load JSON data if available
    json_path = Path("tableConvert.com_ckg41n.json")
    if json_path.exists():
        with open(json_path, 'r', encoding='utf-8') as f:
            components = json.load(f)
        logger.info(f"Loaded {len(components)} components from JSON")
        return components
    
    # Fallback to CSV if JSON not available
    try:
        import pandas as pd
        csv_path = Path("building_blocks.csv")
        if csv_path.exists():
            df = pd.read_csv(csv_path)
            components = df.to_dict('records')
            logger.info(f"Loaded {len(components)} components from CSV")
            return components
    except ImportError:
        logger.error("pandas not available and no JSON data found")
        return []
    
    return []

def simple_text_search(components, query, top_k=5):
    """Simple text-based search as fallback"""
    query_lower = query.lower()
    results = []
    
    for comp in components:
        score = 0
        content = ""
        
        # Get searchable text
        desc = comp.get('Component Description', '')
        name = comp.get('Component names', '')
        category = comp.get('Component category', '')
        manufacturer = comp.get('Manufacturer', '')
        
        searchable_text = f"{desc} {name} {category} {manufacturer}".lower()
        content = desc or name or "No description available"
        
        # Simple scoring based on keyword matches
        query_words = query_lower.split()
        for word in query_words:
            if word in searchable_text:
                score += searchable_text.count(word)
        
        if score > 0:
            results.append({
                'id': comp.get('Serial number', 'Unknown'),
                'score': score,
                'content': content[:200] + "..." if len(content) > 200 else content,
                'category': category,
                'manufacturer': manufacturer,
                'component': comp
            })
    
    # Sort by score and return top-k
    results.sort(key=lambda x: x['score'], reverse=True)
    return results[:top_k]

def demo_search_system():
    """Demonstrate the search system"""
    print("\n" + "="*60)
    print("HYBRID RETRIEVAL SYSTEM - DEMO")
    print("="*60)
    
    # Load data
    components = load_and_preprocess_data()
    if not components:
        print("❌ No component data found. Please ensure data files are present.")
        return
    
    print(f"✅ Loaded {len(components)} technical components")
    
    # Demo queries
    test_queries = [
        "KUKA robot 6kg payload",
        "SIEMENS PLC CPU",
        "robot programming function",
        "200000",  # Part number
        "automation control"
    ]
    
    print(f"\n📊 Component Statistics:")
    categories = {}
    manufacturers = {}
    
    for comp in components:
        cat = comp.get('Component category', 'Unknown')
        mfg = comp.get('Manufacturer', 'Unknown')
        categories[cat] = categories.get(cat, 0) + 1
        manufacturers[mfg] = manufacturers.get(mfg, 0) + 1
    
    print(f"  • Categories: {len(categories)} ({', '.join(list(categories.keys())[:5])}...)")
    print(f"  • Manufacturers: {len(manufacturers)} ({', '.join(list(manufacturers.keys())[:3])}...)")
    
    # Run demo searches
    print(f"\n🔍 Demo Search Results:")
    for i, query in enumerate(test_queries, 1):
        print(f"\n[Query {i}] {query}")
        print("-" * 40)
        
        results = simple_text_search(components, query, top_k=3)
        
        if results:
            for j, result in enumerate(results, 1):
                print(f"{j}. {result['id']} (Score: {result['score']})")
                print(f"   {result['manufacturer']} - {result['category']}")
                print(f"   {result['content']}")
        else:
            print("   No results found")
    
    print(f"\n✨ Demo completed! The full system includes:")
    print("  • Dense vector search with embeddings")
    print("  • Sparse BM25 search for exact matches")
    print("  • Reciprocal Rank Fusion for result combination")
    print("  • ColBERT reranking for improved relevance")
    print("  • Intelligent query type detection")
    print("  • FastAPI production server")
    print("  • Comprehensive evaluation metrics")
    
    print(f"\n🚀 To run the full system:")
    print("  1. Install dependencies: pip install -r requirements-minimal.txt")
    print("  2. Run preprocessing: python -c \"from src.preprocessing import main; main()\"")
    print("  3. Start API server: python -c \"from src.api import main; main()\"")

if __name__ == "__main__":
    demo_search_system()
