"""
Phase 3: ColBERT Reranking Enhancement
Token-level late interaction for fine-grained matching
"""
import numpy as np
from typing import List, Dict, Any, Optional
import logging
from dataclasses import dataclass

try:
    from colbert import Searcher
    from colbert.infra import Run, RunConfig, ColBERTConfig
    COLBERT_AVAILABLE = True
except ImportError:
    COLBERT_AVAILABLE = False

try:
    from llama_index.postprocessor import ColbertRerank
    LLAMAINDEX_COLBERT_AVAILABLE = True
except ImportError:
    LLAMAINDEX_COLBERT_AVAILABLE = False

from hybrid_search import SearchResult
from config import settings

logger = logging.getLogger(__name__)

@dataclass
class RerankResult:
    """Reranked search result with enhanced relevance score"""
    doc_id: str
    original_score: float
    rerank_score: float
    final_score: float
    content: str
    metadata: Dict[str, Any]

class ColBERTReranker:
    """ColBERT-based reranking for improved relevance"""
    
    def __init__(self, 
                 model_name: str = None,
                 top_k: int = None,
                 keep_retrieval_score: bool = True):
        
        self.model_name = model_name or settings.COLBERT_MODEL
        self.top_k = top_k or settings.RERANK_TOP_K
        self.keep_retrieval_score = keep_retrieval_score
        
        # Initialize reranker based on available libraries
        self.reranker = None
        self.reranker_type = None
        
        if LLAMAINDEX_COLBERT_AVAILABLE:
            try:
                self.reranker = ColbertRerank(
                    top_n=self.top_k,
                    model=self.model_name,
                    keep_retrieval_score=keep_retrieval_score
                )
                self.reranker_type = "llamaindex"
                logger.info(f"Initialized LlamaIndex ColBERT reranker: {self.model_name}")
            except Exception as e:
                logger.warning(f"Failed to initialize LlamaIndex ColBERT: {e}")
        
        if self.reranker is None and COLBERT_AVAILABLE:
            try:
                # Initialize ColBERT directly
                self._init_colbert_direct()
                self.reranker_type = "direct"
                logger.info(f"Initialized direct ColBERT reranker: {self.model_name}")
            except Exception as e:
                logger.warning(f"Failed to initialize direct ColBERT: {e}")
        
        if self.reranker is None:
            logger.warning("ColBERT reranking not available. Using fallback scoring.")
            self.reranker_type = "fallback"
    
    def _init_colbert_direct(self):
        """Initialize ColBERT directly"""
        # This would require setting up ColBERT index and searcher
        # For now, we'll implement a placeholder
        pass
    
    def rerank(self, 
               query: str, 
               search_results: List[SearchResult],
               top_k: Optional[int] = None) -> List[RerankResult]:
        """Rerank search results using ColBERT"""
        
        top_k = top_k or self.top_k
        
        if self.reranker_type == "llamaindex":
            return self._rerank_llamaindex(query, search_results, top_k)
        elif self.reranker_type == "direct":
            return self._rerank_direct(query, search_results, top_k)
        else:
            return self._rerank_fallback(query, search_results, top_k)
    
    def _rerank_llamaindex(self, 
                          query: str, 
                          search_results: List[SearchResult],
                          top_k: int) -> List[RerankResult]:
        """Rerank using LlamaIndex ColBERT"""
        try:
            # Convert SearchResults to LlamaIndex NodeWithScore format
            from llama_index.schema import NodeWithScore, TextNode
            
            nodes_with_scores = []
            for result in search_results:
                node = TextNode(
                    text=result.content,
                    id_=result.doc_id,
                    metadata=result.metadata
                )
                node_with_score = NodeWithScore(node=node, score=result.score)
                nodes_with_scores.append(node_with_score)
            
            # Apply reranking
            reranked_nodes = self.reranker.postprocess_nodes(
                nodes_with_scores, 
                query_str=query
            )
            
            # Convert back to RerankResult
            rerank_results = []
            for node_with_score in reranked_nodes[:top_k]:
                node = node_with_score.node
                original_score = next(
                    (r.score for r in search_results if r.doc_id == node.id_), 
                    0.0
                )
                
                rerank_result = RerankResult(
                    doc_id=node.id_,
                    original_score=original_score,
                    rerank_score=node_with_score.score,
                    final_score=node_with_score.score,
                    content=node.text,
                    metadata=node.metadata or {}
                )
                rerank_results.append(rerank_result)
            
            return rerank_results
            
        except Exception as e:
            logger.error(f"LlamaIndex ColBERT reranking failed: {e}")
            return self._rerank_fallback(query, search_results, top_k)
    
    def _rerank_direct(self, 
                      query: str, 
                      search_results: List[SearchResult],
                      top_k: int) -> List[RerankResult]:
        """Rerank using direct ColBERT implementation"""
        # Placeholder for direct ColBERT implementation
        # This would require more complex setup with ColBERT indexing
        logger.warning("Direct ColBERT reranking not fully implemented. Using fallback.")
        return self._rerank_fallback(query, search_results, top_k)
    
    def _rerank_fallback(self, 
                        query: str, 
                        search_results: List[SearchResult],
                        top_k: int) -> List[RerankResult]:
        """Fallback reranking using simple text similarity"""
        from sentence_transformers import SentenceTransformer, util
        
        try:
            # Use a lightweight model for fallback reranking
            model = SentenceTransformer('all-MiniLM-L6-v2')
            
            # Encode query
            query_embedding = model.encode([query])
            
            # Encode documents
            documents = [result.content for result in search_results]
            doc_embeddings = model.encode(documents)
            
            # Calculate similarities
            similarities = util.cos_sim(query_embedding, doc_embeddings)[0]
            
            # Create rerank results
            rerank_results = []
            for i, (result, similarity) in enumerate(zip(search_results, similarities)):
                rerank_score = float(similarity)
                
                # Combine original and rerank scores
                if self.keep_retrieval_score:
                    final_score = 0.7 * rerank_score + 0.3 * result.score
                else:
                    final_score = rerank_score
                
                rerank_result = RerankResult(
                    doc_id=result.doc_id,
                    original_score=result.score,
                    rerank_score=rerank_score,
                    final_score=final_score,
                    content=result.content,
                    metadata=result.metadata
                )
                rerank_results.append(rerank_result)
            
            # Sort by final score and return top-k
            rerank_results.sort(key=lambda x: x.final_score, reverse=True)
            return rerank_results[:top_k]
            
        except Exception as e:
            logger.error(f"Fallback reranking failed: {e}")
            
            # Last resort: return original results as RerankResult
            return [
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

class AdvancedReranker:
    """Advanced reranking with multiple strategies"""
    
    def __init__(self):
        self.colbert_reranker = ColBERTReranker()
        
    def rerank_with_metadata_boost(self, 
                                  query: str,
                                  search_results: List[SearchResult],
                                  metadata_weights: Dict[str, float] = None) -> List[RerankResult]:
        """Rerank with metadata-based score boosting"""
        
        # Default metadata weights
        if metadata_weights is None:
            metadata_weights = {
                'category_match': 1.2,
                'manufacturer_match': 1.1,
                'exact_type_match': 1.3
            }
        
        # First apply ColBERT reranking
        rerank_results = self.colbert_reranker.rerank(query, search_results)
        
        # Apply metadata boosting
        query_lower = query.lower()
        for result in rerank_results:
            boost_factor = 1.0
            metadata = result.metadata
            
            # Category match boost
            category = metadata.get('category', '').lower()
            if category and category in query_lower:
                boost_factor *= metadata_weights.get('category_match', 1.0)
            
            # Manufacturer match boost
            manufacturer = metadata.get('manufacturer', '').lower()
            if manufacturer and manufacturer in query_lower:
                boost_factor *= metadata_weights.get('manufacturer_match', 1.0)
            
            # Exact type match boost
            comp_type = metadata.get('type', '').lower()
            if comp_type and comp_type in query_lower:
                boost_factor *= metadata_weights.get('exact_type_match', 1.0)
            
            # Apply boost
            result.final_score *= boost_factor
        
        # Re-sort by final score
        rerank_results.sort(key=lambda x: x.final_score, reverse=True)
        
        return rerank_results
    
    def rerank_with_property_matching(self, 
                                    query: str,
                                    search_results: List[SearchResult]) -> List[RerankResult]:
        """Rerank with property-specific matching"""
        
        # Extract potential property values from query
        import re
        
        # Common property patterns
        property_patterns = {
            'load_capacity': r'(\d+(?:\.\d+)?)\s*kg',
            'range': r'(\d+(?:\.\d+)?)\s*mm',
            'voltage': r'(\d+(?:\.\d+)?)\s*V',
            'current': r'(\d+(?:\.\d+)?)\s*A'
        }
        
        query_properties = {}
        for prop_name, pattern in property_patterns.items():
            matches = re.findall(pattern, query.lower())
            if matches:
                query_properties[prop_name] = float(matches[0])
        
        # First apply standard reranking
        rerank_results = self.colbert_reranker.rerank(query, search_results)
        
        # Apply property matching boost
        if query_properties:
            query_lower = query.lower()  # Define query_lower here
            for result in rerank_results:
                properties = result.metadata.get('properties', {})
                score = result.final_score
                
                import json
                properties_json = result.metadata.get('properties_json', '')
                if properties_json:
                    try:
                        properties = json.loads(properties_json)
                        for prop_key, prop_value in properties.items():
                            if any(word in query_lower for word in prop_key.lower().split()):
                                score += 0.1
                            if str(prop_value).lower() in query_lower:
                                score += 0.1
                    except json.JSONDecodeError:
                        pass
                
                # Also check individual property fields
                for i in range(1, 4):
                    prop_name = result.metadata.get(f'property_{i}_name', '')
                    prop_value = result.metadata.get(f'property_{i}_value', '')
                    if prop_name and any(word in query_lower for word in prop_name.lower().split()):
                        score += 0.1
                    if prop_value and str(prop_value).lower() in query_lower:
                        score += 0.1
                
                for prop_name, query_value in query_properties.items():
                    # Check if component has matching property
                    for prop_key, prop_value in properties.items():
                        if prop_name.replace('_', ' ') in prop_key.lower():
                            try:
                                comp_value = float(re.findall(r'(\d+(?:\.\d+)?)', str(prop_value))[0])
                                # Boost if values are close (within 20%)
                                if abs(comp_value - query_value) / query_value <= 0.2:
                                    score *= 1.5
                                    break
                            except (ValueError, IndexError):
                                continue
                
                result.final_score = score
            
            # Re-sort by final score
            rerank_results.sort(key=lambda x: x.final_score, reverse=True)
        
        return rerank_results

def main():
    """Test reranking functionality"""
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
    
    # Initialize search engine
    search_engine = HybridSearchEngine()
    search_engine.index_documents(processed_components)
    
    # Initialize reranker
    reranker = AdvancedReranker()
    
    # Test queries
    test_queries = [
        "KUKA robot 6kg payload 900mm range",
        "SIEMENS CPU PROFINET PLC",
        "robot programming function alignment"
    ]
    
    print("\n=== Reranking Test Results ===")
    for query in test_queries:
        print(f"\nQuery: {query}")
        
        # Get initial search results
        search_results = search_engine.search(query, top_k=10)
        print(f"Initial results: {len(search_results)}")
        
        # Apply reranking
        reranked_results = reranker.rerank_with_metadata_boost(query, search_results)
        
        print("Top 3 reranked results:")
        for i, result in enumerate(reranked_results[:3], 1):
            print(f"{i}. {result.doc_id}")
            print(f"   Original: {result.original_score:.3f}, Rerank: {result.rerank_score:.3f}, Final: {result.final_score:.3f}")
            print(f"   Category: {result.metadata.get('category', 'N/A')}")
            print(f"   Content: {result.content[:80]}...")

if __name__ == "__main__":
    main()
