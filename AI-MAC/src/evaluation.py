"""
Phase 5: Evaluation & Optimization Module
Comprehensive evaluation metrics and A/B testing framework
"""
import numpy as np
import json
from typing import Dict, List, Any, Tuple, Optional
from dataclasses import dataclass, asdict
from pathlib import Path
import logging
import time
from collections import defaultdict
import statistics

from query_processing import IntelligentQueryRouter, ContextAwareResponseGenerator
from hybrid_search import HybridSearchEngine
from reranking import RerankResult
from config import settings

logger = logging.getLogger(__name__)

@dataclass
class EvaluationResult:
    """Single evaluation result"""
    query: str
    relevant_docs: List[str]
    retrieved_docs: List[str]
    scores: List[float]
    response_time: float
    metrics: Dict[str, float]

@dataclass
class SystemMetrics:
    """Overall system performance metrics"""
    precision_at_k: Dict[int, float]
    recall_at_k: Dict[int, float]
    mrr: float
    context_relevance: float
    avg_response_time: float
    total_queries: int

class EvaluationMetrics:
    """Calculate various retrieval evaluation metrics"""
    
    @staticmethod
    def precision_at_k(retrieved_docs: List[str], relevant_docs: List[str], k: int) -> float:
        """Calculate Precision@K"""
        if not retrieved_docs or k == 0:
            return 0.0
        
        retrieved_k = retrieved_docs[:k]
        relevant_retrieved = len(set(retrieved_k) & set(relevant_docs))
        return relevant_retrieved / min(k, len(retrieved_k))
    
    @staticmethod
    def recall_at_k(retrieved_docs: List[str], relevant_docs: List[str], k: int) -> float:
        """Calculate Recall@K"""
        if not relevant_docs:
            return 0.0
        
        retrieved_k = retrieved_docs[:k]
        relevant_retrieved = len(set(retrieved_k) & set(relevant_docs))
        return relevant_retrieved / len(relevant_docs)
    
    @staticmethod
    def mean_reciprocal_rank(retrieved_docs: List[str], relevant_docs: List[str]) -> float:
        """Calculate Mean Reciprocal Rank (MRR)"""
        for i, doc in enumerate(retrieved_docs):
            if doc in relevant_docs:
                return 1.0 / (i + 1)
        return 0.0
    
    @staticmethod
    def context_relevance_score(results: List[RerankResult], query: str) -> float:
        """Calculate context relevance based on metadata alignment"""
        if not results:
            return 0.0
        
        query_lower = query.lower()
        relevance_scores = []
        
        for result in results:
            score = 0.0
            metadata = result.metadata
            
            # Category relevance
            category = metadata.get('category', '').lower()
            if category and category in query_lower:
                score += 0.3
            
            # Manufacturer relevance
            manufacturer = metadata.get('manufacturer', '').lower()
            if manufacturer and manufacturer in query_lower:
                score += 0.2
            
            # Type relevance
            comp_type = metadata.get('type', '').lower()
            if comp_type and any(word in query_lower for word in comp_type.split()):
                score += 0.3
            
            # Property relevance
            properties = metadata.get('properties', {})
            for prop_key, prop_value in properties.items():
                if any(word in query_lower for word in prop_key.lower().split()):
                    score += 0.1
                if str(prop_value).lower() in query_lower:
                    score += 0.1
            
            relevance_scores.append(min(score, 1.0))
        
        return statistics.mean(relevance_scores)

class TestDataGenerator:
    """Generate test queries and ground truth for evaluation"""
    
    def __init__(self, components: List[Dict[str, Any]]):
        self.components = components
    
    def generate_test_queries(self) -> List[Dict[str, Any]]:
        """Generate diverse test queries with ground truth"""
        test_queries = []
        
        # Part number queries
        for i, comp in enumerate(self.components[:5]):
            serial = comp.get('id', '')
            if serial:
                test_queries.append({
                    'query': serial,
                    'type': 'part_number',
                    'relevant_docs': [serial],
                    'description': f'Exact part number search for {serial}'
                })
        
        # Category-based queries
        categories = set(comp['metadata'].get('category', '') for comp in self.components)
        for category in list(categories)[:3]:
            if category and category != 'Unknown':
                relevant_docs = [
                    comp['id'] for comp in self.components 
                    if comp['metadata'].get('category') == category
                ][:10]  # Limit to top 10
                
                test_queries.append({
                    'query': f"{category} components",
                    'type': 'category',
                    'relevant_docs': relevant_docs,
                    'description': f'Category search for {category}'
                })
        
        # Manufacturer queries
        manufacturers = set(comp['metadata'].get('manufacturer', '') for comp in self.components)
        for manufacturer in list(manufacturers)[:3]:
            if manufacturer and manufacturer != 'Unknown':
                relevant_docs = [
                    comp['id'] for comp in self.components 
                    if comp['metadata'].get('manufacturer') == manufacturer
                ][:10]
                
                test_queries.append({
                    'query': f"{manufacturer} products",
                    'type': 'manufacturer',
                    'relevant_docs': relevant_docs,
                    'description': f'Manufacturer search for {manufacturer}'
                })
        
        # Technical specification queries
        tech_queries = [
            {
                'query': 'robot 6kg payload',
                'type': 'technical_spec',
                'relevant_docs': self._find_components_with_property('load capacity', '6'),
                'description': 'Technical specification search for 6kg payload'
            },
            {
                'query': 'PLC CPU PROFINET',
                'type': 'mixed',
                'relevant_docs': self._find_components_with_keywords(['PLC', 'CPU', 'PROFINET']),
                'description': 'Mixed query for PLC CPU with PROFINET'
            }
        ]
        test_queries.extend(tech_queries)
        
        # Semantic queries
        semantic_queries = [
            {
                'query': 'robotic arm for assembly tasks',
                'type': 'semantic',
                'relevant_docs': self._find_components_with_keywords(['robot', 'arm', 'assembly']),
                'description': 'Semantic search for assembly robots'
            },
            {
                'query': 'automation control system',
                'type': 'semantic',
                'relevant_docs': self._find_components_with_keywords(['automation', 'control', 'PLC']),
                'description': 'Semantic search for control systems'
            }
        ]
        test_queries.extend(semantic_queries)
        
        return test_queries
    
    def _find_components_with_property(self, prop_name: str, value: str) -> List[str]:
        """Find components with specific property value"""
        relevant_docs = []
        for comp in self.components:
            properties = comp['metadata'].get('properties', {})
            for prop_key, prop_value in properties.items():
                if prop_name.lower() in prop_key.lower() and value in str(prop_value):
                    relevant_docs.append(comp['id'])
                    break
        return relevant_docs[:10]
    
    def _find_components_with_keywords(self, keywords: List[str]) -> List[str]:
        """Find components containing specific keywords"""
        relevant_docs = []
        for comp in self.components:
            text = comp['dense_text'].lower()
            if any(keyword.lower() in text for keyword in keywords):
                relevant_docs.append(comp['id'])
        return relevant_docs[:10]

class SystemEvaluator:
    """Comprehensive system evaluation"""
    
    def __init__(self, router: IntelligentQueryRouter):
        self.router = router
        self.metrics_calculator = EvaluationMetrics()
    
    def evaluate_system(self, test_queries: List[Dict[str, Any]]) -> SystemMetrics:
        """Evaluate system performance on test queries"""
        
        logger.info(f"Starting evaluation with {len(test_queries)} test queries")
        
        evaluation_results = []
        response_times = []
        
        for test_query in test_queries:
            query = test_query['query']
            relevant_docs = test_query['relevant_docs']
            
            # Measure response time
            start_time = time.time()
            results, analysis = self.router.process_query(query, top_k=20)
            response_time = time.time() - start_time
            
            response_times.append(response_time)
            
            # Extract retrieved document IDs
            retrieved_docs = [result.doc_id for result in results]
            scores = [result.final_score for result in results]
            
            # Calculate metrics for this query
            query_metrics = {}
            for k in settings.EVAL_K_VALUES:
                query_metrics[f'precision_at_{k}'] = self.metrics_calculator.precision_at_k(
                    retrieved_docs, relevant_docs, k
                )
                query_metrics[f'recall_at_{k}'] = self.metrics_calculator.recall_at_k(
                    retrieved_docs, relevant_docs, k
                )
            
            query_metrics['mrr'] = self.metrics_calculator.mean_reciprocal_rank(
                retrieved_docs, relevant_docs
            )
            query_metrics['context_relevance'] = self.metrics_calculator.context_relevance_score(
                results, query
            )
            
            evaluation_result = EvaluationResult(
                query=query,
                relevant_docs=relevant_docs,
                retrieved_docs=retrieved_docs,
                scores=scores,
                response_time=response_time,
                metrics=query_metrics
            )
            evaluation_results.append(evaluation_result)
        
        # Calculate overall metrics
        overall_metrics = self._calculate_overall_metrics(evaluation_results, response_times)
        
        logger.info(f"Evaluation completed. MRR: {overall_metrics.mrr:.3f}, "
                   f"Avg Response Time: {overall_metrics.avg_response_time:.3f}s")
        
        return overall_metrics
    
    def _calculate_overall_metrics(self, 
                                  results: List[EvaluationResult], 
                                  response_times: List[float]) -> SystemMetrics:
        """Calculate overall system metrics from individual results"""
        
        precision_at_k = {}
        recall_at_k = {}
        mrr_scores = []
        context_relevance_scores = []
        
        for result in results:
            for k in settings.EVAL_K_VALUES:
                if k not in precision_at_k:
                    precision_at_k[k] = []
                    recall_at_k[k] = []
                
                precision_at_k[k].append(result.metrics[f'precision_at_{k}'])
                recall_at_k[k].append(result.metrics[f'recall_at_{k}'])
            
            mrr_scores.append(result.metrics['mrr'])
            context_relevance_scores.append(result.metrics['context_relevance'])
        
        # Calculate averages
        avg_precision_at_k = {k: statistics.mean(scores) for k, scores in precision_at_k.items()}
        avg_recall_at_k = {k: statistics.mean(scores) for k, scores in recall_at_k.items()}
        avg_mrr = statistics.mean(mrr_scores)
        avg_context_relevance = statistics.mean(context_relevance_scores)
        avg_response_time = statistics.mean(response_times)
        
        return SystemMetrics(
            precision_at_k=avg_precision_at_k,
            recall_at_k=avg_recall_at_k,
            mrr=avg_mrr,
            context_relevance=avg_context_relevance,
            avg_response_time=avg_response_time,
            total_queries=len(results)
        )

class ABTestFramework:
    """A/B testing framework for different configurations"""
    
    def __init__(self, processed_components: List[Dict[str, Any]]):
        self.processed_components = processed_components
        self.test_data_generator = TestDataGenerator(processed_components)
    
    def run_ab_test(self, configurations: List[Dict[str, Any]]) -> Dict[str, SystemMetrics]:
        """Run A/B test with different configurations"""
        
        # Generate test queries
        test_queries = self.test_data_generator.generate_test_queries()
        logger.info(f"Generated {len(test_queries)} test queries for A/B testing")
        
        results = {}
        
        for i, config in enumerate(configurations):
            config_name = f"config_{i+1}_{config.get('model', 'unknown').split('/')[-1]}"
            logger.info(f"Testing configuration: {config_name}")
            
            try:
                # Initialize search engine with this configuration
                search_engine = HybridSearchEngine(
                    embedding_model_name=config['model'],
                    vector_db_type=settings.VECTOR_DB_TYPE
                )
                search_engine.index_documents(self.processed_components)
                
                # Initialize router
                router = IntelligentQueryRouter(search_engine)
                
                # Override weights if specified
                if 'dense_weight' in config:
                    settings.DENSE_WEIGHT = config['dense_weight']
                    settings.SPARSE_WEIGHT = 1.0 - config['dense_weight']
                
                if 'rrf_k' in config:
                    settings.RRF_K = config['rrf_k']
                
                # Evaluate this configuration
                evaluator = SystemEvaluator(router)
                metrics = evaluator.evaluate_system(test_queries)
                
                results[config_name] = metrics
                
                logger.info(f"Configuration {config_name} - MRR: {metrics.mrr:.3f}")
                
            except Exception as e:
                logger.error(f"Error testing configuration {config_name}: {e}")
                continue
        
        return results
    
    def compare_configurations(self, results: Dict[str, SystemMetrics]) -> Dict[str, Any]:
        """Compare A/B test results and provide recommendations"""
        
        if not results:
            return {
                "error": "No valid results to compare",
                "configurations": {},
                "best_overall": {"config": "none", "score": 0.0},
                "best_by_metric": {},
                "recommendations": ["No configurations completed successfully"]
            }
        
        comparison = {
            'configurations': {},
            'best_overall': None,
            'best_by_metric': {},
            'recommendations': []
        }
        
        # Extract metrics for comparison
        for config_name, metrics in results.items():
            comparison['configurations'][config_name] = {
                'mrr': metrics.mrr,
                'precision_at_5': metrics.precision_at_k.get(5, 0),
                'recall_at_5': metrics.recall_at_k.get(5, 0),
                'context_relevance': metrics.context_relevance,
                'response_time': metrics.avg_response_time
            }
        
        # Find best configuration for each metric
        metrics_to_compare = ['mrr', 'precision_at_5', 'recall_at_5', 'context_relevance']
        
        for metric in metrics_to_compare:
            best_config = max(
                comparison['configurations'].items(),
                key=lambda x: x[1][metric]
            )
            comparison['best_by_metric'][metric] = {
                'config': best_config[0],
                'value': best_config[1][metric]
            }
        
        # Determine overall best (weighted average)
        weights = {'mrr': 0.3, 'precision_at_5': 0.25, 'recall_at_5': 0.25, 'context_relevance': 0.2}
        
        overall_scores = {}
        for config_name, config_metrics in comparison['configurations'].items():
            score = sum(
                config_metrics[metric] * weight 
                for metric, weight in weights.items()
            )
            overall_scores[config_name] = score
        
        best_overall = max(overall_scores.items(), key=lambda x: x[1])
        comparison['best_overall'] = {
            'config': best_overall[0],
            'score': best_overall[1]
        }
        
        # Generate recommendations
        comparison['recommendations'] = self._generate_recommendations(comparison)
        
        return comparison
    
    def _generate_recommendations(self, comparison: Dict[str, Any]) -> List[str]:
        """Generate actionable recommendations based on A/B test results"""
        recommendations = []
        
        best_overall = comparison['best_overall']['config']
        best_by_metric = comparison['best_by_metric']
        
        recommendations.append(f"Overall best configuration: {best_overall}")
        
        if best_by_metric['mrr']['config'] == best_overall:
            recommendations.append("The best overall configuration also excels at ranking relevance (MRR)")
        else:
            recommendations.append(f"For better ranking, consider: {best_by_metric['mrr']['config']}")
        
        if best_by_metric['context_relevance']['config'] == best_overall:
            recommendations.append("The best configuration provides excellent contextual relevance")
        else:
            recommendations.append(f"For better context matching, consider: {best_by_metric['context_relevance']['config']}")
        
        # Response time analysis
        configs = comparison['configurations']
        fastest_config = min(configs.items(), key=lambda x: x[1]['response_time'])
        if fastest_config[1]['response_time'] < 0.5:
            recommendations.append(f"Fastest response time: {fastest_config[0]} ({fastest_config[1]['response_time']:.3f}s)")
        
        return recommendations

def main():
    """Main evaluation and A/B testing pipeline"""
    from hybrid_search import HybridSearchEngine
    
    # Setup logging
    logging.basicConfig(level=settings.LOG_LEVEL)
    
    # Load processed data
    data_path = settings.DATA_DIR / 'processed_components.json'
    if not data_path.exists():
        logger.error("Processed components not found. Run preprocessing first.")
        return
    
    with open(data_path, 'r', encoding='utf-8') as f:
        processed_components = json.load(f)
    
    # Run A/B testing
    ab_framework = ABTestFramework(processed_components)
    
    # Test configurations from settings
    test_configs = settings.AB_TEST_CONFIGS
    
    logger.info("Starting A/B testing...")
    ab_results = ab_framework.run_ab_test(test_configs)
    
    # Compare results
    comparison = ab_framework.compare_configurations(ab_results)
    
    # Save results
    results_path = settings.DATA_DIR / 'evaluation_results.json'
    with open(results_path, 'w', encoding='utf-8') as f:
        # Convert SystemMetrics to dict for JSON serialization
        serializable_results = {}
        for config, metrics in ab_results.items():
            serializable_results[config] = asdict(metrics)
        
        json.dump({
            'ab_test_results': serializable_results,
            'comparison': comparison
        }, f, indent=2)
    
    # Print results
    print("\n=== A/B Testing Results ===")
    print(f"Best Overall Configuration: {comparison['best_overall']['config']}")
    print(f"Overall Score: {comparison['best_overall']['score']:.3f}")
    
    print("\nBest by Metric:")
    for metric, best in comparison['best_by_metric'].items():
        print(f"  {metric}: {best['config']} ({best['value']:.3f})")
    
    print("\nRecommendations:")
    for rec in comparison['recommendations']:
        print(f"  • {rec}")
    
    print(f"\nDetailed results saved to: {results_path}")

if __name__ == "__main__":
    main()
