"""
Phase 4: Query Processing Pipeline
Intelligent query routing and context-aware response generation
"""
import re
from typing import Dict, List, Any, Tuple, Optional
from dataclasses import dataclass
from enum import Enum
import logging

from hybrid_search import HybridSearchEngine, SearchResult
from reranking import AdvancedReranker, RerankResult
from config import settings

logger = logging.getLogger(__name__)

class QueryType(Enum):
    """Types of queries for intelligent routing"""
    PART_NUMBER = "part_number"
    SEMANTIC = "semantic"
    TECHNICAL_SPEC = "technical_spec"
    CATEGORY = "category"
    MANUFACTURER = "manufacturer"
    MIXED = "mixed"

@dataclass
class QueryAnalysis:
    """Analysis results for a query"""
    query_type: QueryType
    confidence: float
    extracted_entities: Dict[str, List[str]]
    suggested_weights: Dict[str, float]
    metadata_filters: Dict[str, Any]

class QueryAnalyzer:
    """Analyze queries to determine optimal search strategy"""
    
    def __init__(self):
        # Patterns for different query types
        self.part_number_patterns = [
            r'\b\d{6}\b',  # 6-digit serial numbers
            r'\bKR\s*\d+\s*R\d+\b',  # KUKA robot models
            r'\bCPU\s*\d+\b',  # CPU models
            r'\b[A-Z]{2,}\s*\d+\b'  # General part patterns
        ]
        
        self.technical_spec_patterns = [
            r'(\d+(?:\.\d+)?)\s*(kg|kilogram)',  # Weight specs
            r'(\d+(?:\.\d+)?)\s*(mm|millimeter)',  # Distance specs
            r'(\d+(?:\.\d+)?)\s*(V|volt)',  # Voltage specs
            r'(\d+(?:\.\d+)?)\s*(A|ampere)',  # Current specs
            r'(\d+(?:\.\d+)?)\s*(W|watt)',  # Power specs
            r'(\d+(?:\.\d+)?)\s*(Hz|hertz)'  # Frequency specs
        ]
        
        self.manufacturers = [
            'KUKA', 'SIEMENS', 'DEHN', 'ABB', 'FANUC', 'OMRON', 'SCHNEIDER'
        ]
        
        self.categories = [
            'robot', 'PLC', 'CPU', 'sensor', 'actuator', 'cable', 'module',
            'hardware', 'software', 'program', 'function', 'data block'
        ]
    
    def analyze_query(self, query: str) -> QueryAnalysis:
        """Analyze query and determine optimal search strategy"""
        query_lower = query.lower()
        extracted_entities = {
            'part_numbers': [],
            'manufacturers': [],
            'categories': [],
            'technical_specs': [],
            'keywords': []
        }
        
        # Check for part numbers
        for pattern in self.part_number_patterns:
            matches = re.findall(pattern, query, re.IGNORECASE)
            extracted_entities['part_numbers'].extend(matches)
        
        # Check for manufacturers
        for manufacturer in self.manufacturers:
            if manufacturer.lower() in query_lower:
                extracted_entities['manufacturers'].append(manufacturer)
        
        # Check for categories
        for category in self.categories:
            if category.lower() in query_lower:
                extracted_entities['categories'].append(category)
        
        # Check for technical specifications
        for pattern in self.technical_spec_patterns:
            matches = re.findall(pattern, query, re.IGNORECASE)
            extracted_entities['technical_specs'].extend(matches)
        
        # Determine query type and confidence
        query_type, confidence = self._determine_query_type(extracted_entities, query)
        
        # Suggest search weights based on query type
        suggested_weights = self._suggest_weights(query_type, extracted_entities)
        
        # Create metadata filters
        metadata_filters = self._create_metadata_filters(extracted_entities)
        
        return QueryAnalysis(
            query_type=query_type,
            confidence=confidence,
            extracted_entities=extracted_entities,
            suggested_weights=suggested_weights,
            metadata_filters=metadata_filters
        )
    
    def _determine_query_type(self, entities: Dict[str, List[str]], query: str) -> Tuple[QueryType, float]:
        """Determine the primary query type and confidence"""
        
        # Part number query
        if entities['part_numbers']:
            return QueryType.PART_NUMBER, 0.9
        
        # Technical specification query
        if entities['technical_specs']:
            if len(entities['technical_specs']) >= 2:
                return QueryType.TECHNICAL_SPEC, 0.8
            else:
                return QueryType.TECHNICAL_SPEC, 0.6
        
        # Category-specific query
        if entities['categories'] and not entities['manufacturers']:
            return QueryType.CATEGORY, 0.7
        
        # Manufacturer-specific query
        if entities['manufacturers'] and not entities['categories']:
            return QueryType.MANUFACTURER, 0.7
        
        # Mixed query
        if entities['manufacturers'] and entities['categories']:
            return QueryType.MIXED, 0.8
        
        # Default to semantic
        return QueryType.SEMANTIC, 0.5
    
    def _suggest_weights(self, query_type: QueryType, entities: Dict[str, List[str]]) -> Dict[str, float]:
        """Suggest dense/sparse weights based on query type"""
        
        if query_type == QueryType.PART_NUMBER:
            return {'dense': 0.2, 'sparse': 0.8}
        elif query_type == QueryType.TECHNICAL_SPEC:
            return {'dense': 0.4, 'sparse': 0.6}
        elif query_type == QueryType.SEMANTIC:
            return {'dense': 0.8, 'sparse': 0.2}
        elif query_type in [QueryType.CATEGORY, QueryType.MANUFACTURER]:
            return {'dense': 0.6, 'sparse': 0.4}
        else:  # MIXED
            return {'dense': 0.5, 'sparse': 0.5}
    
    def _create_metadata_filters(self, entities: Dict[str, List[str]]) -> Dict[str, Any]:
        """Create metadata filters based on extracted entities"""
        filters = {}
        
        if entities['manufacturers']:
            filters['manufacturer'] = entities['manufacturers']
        
        if entities['categories']:
            filters['category'] = entities['categories']
        
        return filters

class IntelligentQueryRouter:
    """Route queries to optimal search strategies"""
    
    def __init__(self, search_engine: HybridSearchEngine, reranker: AdvancedReranker = None):
        self.search_engine = search_engine
        self.reranker = reranker or AdvancedReranker()
        self.analyzer = QueryAnalyzer()
    
    def process_query(self, 
                     query: str, 
                     top_k: int = None,
                     use_reranking: bool = True) -> Tuple[List[RerankResult], QueryAnalysis]:
        """Process query with intelligent routing"""
        
        top_k = top_k or settings.DEFAULT_TOP_K
        
        # Analyze query
        analysis = self.analyzer.analyze_query(query)
        
        logger.info(f"Query type: {analysis.query_type.value}, confidence: {analysis.confidence:.2f}")
        
        # Apply metadata filtering if available
        # Note: This would require extending the search engine to support filtering
        
        # Perform search with suggested weights
        search_results = self.search_engine.search(
            query=query,
            top_k=top_k * 2,  # Get more results for reranking
            dense_weight=analysis.suggested_weights['dense'],
            sparse_weight=analysis.suggested_weights['sparse']
        )
        
        # Apply reranking if requested
        if use_reranking and search_results:
            if analysis.query_type == QueryType.TECHNICAL_SPEC:
                # Use property-aware reranking for technical specs
                reranked_results = self.reranker.rerank_with_property_matching(query, search_results)
            else:
                # Use metadata-boosted reranking
                reranked_results = self.reranker.rerank_with_metadata_boost(query, search_results)
            
            return reranked_results[:top_k], analysis
        else:
            # Convert SearchResults to RerankResults
            rerank_results = [
                RerankResult(
                    doc_id=result.doc_id,
                    original_score=result.score,
                    rerank_score=result.score,
                    final_score=result.score,
                    content=result.content,
                    metadata=result.metadata
                )
                for result in search_results[:top_k]
            ]
            return rerank_results, analysis

class ContextAwareResponseGenerator:
    """Generate contextual responses with relationship information"""
    
    def __init__(self):
        pass
    
    def find_compatibility_relationships(self, components: List[RerankResult]) -> Dict[str, List[str]]:
        """Find compatibility relationships between components"""
        relationships = {
            'manufacturer_groups': {},
            'category_groups': {},
            'potential_combinations': []
        }
        
        # Group by manufacturer
        for component in components:
            manufacturer = component.metadata.get('manufacturer', 'Unknown')
            if manufacturer not in relationships['manufacturer_groups']:
                relationships['manufacturer_groups'][manufacturer] = []
            relationships['manufacturer_groups'][manufacturer].append(component.doc_id)
        
        # Group by category
        for component in components:
            category = component.metadata.get('category', 'Unknown')
            if category not in relationships['category_groups']:
                relationships['category_groups'][category] = []
            relationships['category_groups'][category].append(component.doc_id)
        
        # Find potential combinations (same manufacturer, different categories)
        for manufacturer, comp_ids in relationships['manufacturer_groups'].items():
            if len(comp_ids) > 1:
                categories = set()
                for comp_id in comp_ids:
                    comp = next((c for c in components if c.doc_id == comp_id), None)
                    if comp:
                        categories.add(comp.metadata.get('category', ''))
                
                if len(categories) > 1:
                    relationships['potential_combinations'].append({
                        'manufacturer': manufacturer,
                        'components': comp_ids,
                        'categories': list(categories)
                    })
        
        return relationships
    
    def group_by_category(self, components: List[RerankResult]) -> Dict[str, List[RerankResult]]:
        """Group components by category"""
        groups = {}
        
        for component in components:
            category = component.metadata.get('category', 'Other')
            if category not in groups:
                groups[category] = []
            groups[category].append(component)
        
        return groups
    
    def generate_response_context(self, 
                                query: str, 
                                results: List[RerankResult],
                                analysis: QueryAnalysis) -> Dict[str, Any]:
        """Generate comprehensive context for response"""
        
        context = {
            'query': query,
            'query_analysis': {
                'type': analysis.query_type.value,
                'confidence': analysis.confidence,
                'entities': analysis.extracted_entities
            },
            'results': results,
            'summary': {
                'total_results': len(results),
                'top_score': results[0].final_score if results else 0,
                'manufacturers': list(set(r.metadata.get('manufacturer', '') for r in results)),
                'categories': list(set(r.metadata.get('category', '') for r in results))
            },
            'relationships': self.find_compatibility_relationships(results),
            'category_groups': self.group_by_category(results)
        }
        
        return context
    
    def generate_explanation(self, context: Dict[str, Any]) -> str:
        """Generate human-readable explanation of results"""
        
        query_type = context['query_analysis']['type']
        results = context['results']
        
        if not results:
            return "No matching components found for your query."
        
        explanation = f"Found {len(results)} relevant components for your {query_type.replace('_', ' ')} query.\n\n"
        
        # Add query-specific insights
        if query_type == 'part_number':
            explanation += "Results prioritized exact part number matches.\n"
        elif query_type == 'technical_spec':
            explanation += "Results ranked by technical specification relevance.\n"
        elif query_type == 'semantic':
            explanation += "Results ranked by semantic similarity to your query.\n"
        
        # Add manufacturer/category insights
        manufacturers = context['summary']['manufacturers']
        categories = context['summary']['categories']
        
        if len(manufacturers) > 1:
            explanation += f"Components from multiple manufacturers: {', '.join(manufacturers[:3])}.\n"
        
        if len(categories) > 1:
            explanation += f"Multiple component types found: {', '.join(categories[:3])}.\n"
        
        # Add compatibility insights
        relationships = context['relationships']
        if relationships['potential_combinations']:
            explanation += "\nCompatible component combinations found:\n"
            for combo in relationships['potential_combinations'][:2]:
                explanation += f"- {combo['manufacturer']}: {', '.join(combo['categories'])}\n"
        
        return explanation

def main():
    """Test query processing pipeline"""
    from hybrid_search import HybridSearchEngine
    import json
    
    # Setup logging
    logging.basicConfig(level=settings.LOG_LEVEL)
    
    # Load processed data
    data_path = settings.DATA_DIR / 'processed_components.json'
    if not data_path.exists():
        logger.error("Processed components not found. Run preprocessing first.")
        return
    
    with open(data_path, 'r', encoding='utf-8') as f:
        processed_components = json.load(f)
    
    # Initialize components
    search_engine = HybridSearchEngine()
    search_engine.index_documents(processed_components)
    
    router = IntelligentQueryRouter(search_engine)
    response_generator = ContextAwareResponseGenerator()
    
    # Test queries
    test_queries = [
        "200000",  # Part number query
        "KUKA robot 6kg payload",  # Technical spec query
        "SIEMENS PLC programming",  # Mixed query
        "robot arm for assembly tasks"  # Semantic query
    ]
    
    print("\n=== Query Processing Test Results ===")
    for query in test_queries:
        print(f"\n{'='*50}")
        print(f"Query: {query}")
        
        # Process query
        results, analysis = router.process_query(query, top_k=5)
        
        # Generate context and explanation
        context = response_generator.generate_response_context(query, results, analysis)
        explanation = response_generator.generate_explanation(context)
        
        print(f"\nQuery Analysis:")
        print(f"  Type: {analysis.query_type.value}")
        print(f"  Confidence: {analysis.confidence:.2f}")
        print(f"  Entities: {analysis.extracted_entities}")
        
        print(f"\nExplanation:")
        print(explanation)
        
        print(f"\nTop Results:")
        for i, result in enumerate(results[:3], 1):
            print(f"{i}. {result.doc_id} (Score: {result.final_score:.3f})")
            print(f"   {result.metadata.get('manufacturer', 'N/A')} - {result.metadata.get('category', 'N/A')}")

if __name__ == "__main__":
    main()
