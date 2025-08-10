"""
Main orchestration script for the Hybrid Retrieval System
Production-ready setup with all phases integrated
"""
import sys
import argparse
import logging
from pathlib import Path
import json

# Add src directory to path
sys.path.append(str(Path(__file__).parent / "src"))

from config import settings
from preprocessing import DataLoader
from hybrid_search import HybridSearchEngine
from query_processing import IntelligentQueryRouter, ContextAwareResponseGenerator
from reranking import AdvancedReranker
from evaluation import ABTestFramework, SystemEvaluator
from api import main as run_api

# Setup logging
logging.basicConfig(
    level=settings.LOG_LEVEL,
    format=settings.LOG_FORMAT,
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(settings.LOGS_DIR / "system.log")
    ]
)
logger = logging.getLogger(__name__)

class HybridRetrievalSystem:
    """Main system orchestrator"""
    
    def __init__(self):
        self.processed_components = []
        self.search_engine = None
        self.router = None
        self.response_generator = None
        
    def run_preprocessing(self):
        """Phase 1: Data Preprocessing & Enrichment"""
        logger.info("=== Phase 1: Data Preprocessing & Enrichment ===")
        
        loader = DataLoader()
        raw_components = loader.load_all_component_data()
        self.processed_components = loader.preprocess_components(raw_components)
        
        # Save processed data
        output_path = settings.DATA_DIR / 'processed_components.json'
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(self.processed_components, f, indent=2, ensure_ascii=False)
        
        logger.info(f"✓ Preprocessed {len(self.processed_components)} components")
        return True
    
    def build_search_indices(self):
        """Phase 2: Hybrid Search Implementation"""
        logger.info("=== Phase 2: Hybrid Search Implementation ===")
        
        if not self.processed_components:
            data_path = settings.DATA_DIR / 'processed_components.json'
            with open(data_path, 'r', encoding='utf-8') as f:
                self.processed_components = json.load(f)
        
        # Initialize hybrid search engine
        self.search_engine = HybridSearchEngine(vector_db_type=settings.VECTOR_DB_TYPE)
        
        # Index documents
        self.search_engine.index_documents(self.processed_components)
        
        # Save indices
        indices_path = settings.MODELS_DIR / "search_indices"
        self.search_engine.save_indices(str(indices_path))
        
        logger.info("✓ Built and saved search indices")
        return True
    
    def initialize_reranking(self):
        """Phase 3: ColBERT Reranking Enhancement"""
        logger.info("=== Phase 3: ColBERT Reranking Enhancement ===")
        
        # Initialize reranker (will use fallback if ColBERT not available)
        reranker = AdvancedReranker()
        
        # Initialize router with reranking
        self.router = IntelligentQueryRouter(self.search_engine, reranker)
        
        logger.info("✓ Initialized reranking system")
        return True
    
    def setup_query_processing(self):
        """Phase 4: Query Processing Pipeline"""
        logger.info("=== Phase 4: Query Processing Pipeline ===")
        
        # Initialize response generator
        self.response_generator = ContextAwareResponseGenerator()
        
        logger.info("✓ Set up query processing pipeline")
        return True
    
    def run_evaluation(self, run_ab_test=True):
        """Phase 5: Evaluation & Optimization"""
        logger.info("=== Phase 5: Evaluation & Optimization ===")
        
        if run_ab_test:
            # Run A/B testing
            ab_framework = ABTestFramework(self.processed_components)
            results = ab_framework.run_ab_test(settings.AB_TEST_CONFIGS)
            comparison = ab_framework.compare_configurations(results)
            
            # Save results
            from dataclasses import asdict
            results_path = settings.DATA_DIR / 'evaluation_results.json'
            with open(results_path, 'w', encoding='utf-8') as f:
                serializable_results = {}
                for config, metrics in results.items():
                    serializable_results[config] = asdict(metrics)
                
                json.dump({
                    'ab_test_results': serializable_results,
                    'comparison': comparison
                }, f, indent=2)
            
            logger.info("✓ Completed A/B testing and evaluation")
            
            # Print best configuration
            best_config = comparison['best_overall']['config']
            best_score = comparison['best_overall']['score']
            logger.info(f"Best configuration: {best_config} (Score: {best_score:.3f})")
            
        else:
            # Run basic evaluation
            evaluator = SystemEvaluator(self.router)
            test_queries = [
                {'query': 'KUKA robot 6kg', 'relevant_docs': ['200000']},
                {'query': 'SIEMENS PLC CPU', 'relevant_docs': ['200025']},
                {'query': 'robot programming', 'relevant_docs': ['200022', '200023']}
            ]
            metrics = evaluator.evaluate_system(test_queries)
            logger.info(f"✓ Basic evaluation completed. MRR: {metrics.mrr:.3f}")
        
        return True
    
    def test_system(self):
        """Test the complete system with sample queries"""
        logger.info("=== System Testing ===")
        
        test_queries = [
            "KUKA robot with 6kg payload",
            "SIEMENS PLC CPU PROFINET",
            "robot programming function alignment",
            "200000",  # Part number search
            "automation control system"
        ]
        
        print("\n" + "="*60)
        print("HYBRID RETRIEVAL SYSTEM - TEST RESULTS")
        print("="*60)
        
        for i, query in enumerate(test_queries, 1):
            print(f"\n[Query {i}] {query}")
            print("-" * 40)
            
            try:
                results, analysis = self.router.process_query(query, top_k=3)
                
                print(f"Query Type: {analysis.query_type.value} (confidence: {analysis.confidence:.2f})")
                print(f"Search Strategy: Dense={analysis.suggested_weights['dense']:.1f}, Sparse={analysis.suggested_weights['sparse']:.1f}")
                
                if results:
                    for j, result in enumerate(results, 1):
                        print(f"{j}. {result.doc_id} (Score: {result.final_score:.3f})")
                        print(f"   {result.metadata.get('manufacturer', 'N/A')} - {result.metadata.get('category', 'N/A')}")
                        print(f"   {result.content[:80]}...")
                else:
                    print("No results found")
                    
            except Exception as e:
                print(f"Error: {e}")
        
        print("\n" + "="*60)
        logger.info("✓ System testing completed")
        return True
    
    def run_full_pipeline(self, skip_preprocessing=False, skip_indexing=False, run_ab_test=True):
        """Run the complete pipeline"""
        logger.info("Starting Hybrid Retrieval System - Full Pipeline")
        
        try:
            # Phase 1: Preprocessing
            if not skip_preprocessing:
                self.run_preprocessing()
            else:
                # Load existing processed data
                data_path = settings.DATA_DIR / 'processed_components.json'
                if data_path.exists():
                    with open(data_path, 'r', encoding='utf-8') as f:
                        self.processed_components = json.load(f)
                    logger.info(f"Loaded {len(self.processed_components)} processed components")
                else:
                    logger.error("No processed components found. Run preprocessing first.")
                    return False
            
            # Phase 2: Search Indices
            if not skip_indexing:
                self.build_search_indices()
            else:
                # Load existing indices
                self.search_engine = HybridSearchEngine(vector_db_type=settings.VECTOR_DB_TYPE)
                indices_path = settings.MODELS_DIR / "search_indices"
                if indices_path.exists():
                    self.search_engine.load_indices(str(indices_path))
                    logger.info("Loaded existing search indices")
                else:
                    logger.warning("No existing indices found. Building new ones...")
                    self.build_search_indices()
            
            # Phase 3: Reranking
            self.initialize_reranking()
            
            # Phase 4: Query Processing
            self.setup_query_processing()
            
            # Phase 5: Evaluation
            self.run_evaluation(run_ab_test=run_ab_test)
            
            # Test the system
            self.test_system()
            
            logger.info("🎉 Hybrid Retrieval System setup completed successfully!")
            return True
            
        except Exception as e:
            logger.error(f"Pipeline failed: {e}")
            return False

def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description="Hybrid Retrieval System for Technical Components")
    parser.add_argument("--mode", choices=["full", "api", "preprocess", "index", "evaluate", "test"], 
                       default="full", help="Operation mode")
    parser.add_argument("--skip-preprocessing", action="store_true", 
                       help="Skip preprocessing phase")
    parser.add_argument("--skip-indexing", action="store_true", 
                       help="Skip indexing phase")
    parser.add_argument("--no-ab-test", action="store_true", 
                       help="Skip A/B testing in evaluation")
    parser.add_argument("--config", help="Path to custom configuration file")
    
    args = parser.parse_args()
    
    # Load custom config if provided
    if args.config:
        with open(args.config, 'r') as f:
            custom_config = json.load(f)
        # Update settings (simplified - in production, use proper config management)
        for key, value in custom_config.items():
            if hasattr(settings, key):
                setattr(settings, key, value)
    
    # Initialize system
    system = HybridRetrievalSystem()
    
    if args.mode == "full":
        success = system.run_full_pipeline(
            skip_preprocessing=args.skip_preprocessing,
            skip_indexing=args.skip_indexing,
            run_ab_test=not args.no_ab_test
        )
        if success:
            print("\n🚀 System is ready! You can now:")
            print("  • Run API server: python main.py --mode api")
            print("  • Test queries: python main.py --mode test")
            print("  • Run evaluation: python main.py --mode evaluate")
        
    elif args.mode == "api":
        print("🌐 Starting API server...")
        run_api()
        
    elif args.mode == "preprocess":
        system.run_preprocessing()
        
    elif args.mode == "index":
        system.build_search_indices()
        
    elif args.mode == "evaluate":
        # Load existing components and indices
        data_path = settings.DATA_DIR / 'processed_components.json'
        with open(data_path, 'r', encoding='utf-8') as f:
            system.processed_components = json.load(f)
        
        system.search_engine = HybridSearchEngine(vector_db_type=settings.VECTOR_DB_TYPE)
        indices_path = settings.MODELS_DIR / "search_indices"
        system.search_engine.load_indices(str(indices_path))
        system.initialize_reranking()
        
        system.run_evaluation(run_ab_test=not args.no_ab_test)
        
    elif args.mode == "test":
        # Load existing system
        data_path = settings.DATA_DIR / 'processed_components.json'
        with open(data_path, 'r', encoding='utf-8') as f:
            system.processed_components = json.load(f)
        
        system.search_engine = HybridSearchEngine(vector_db_type=settings.VECTOR_DB_TYPE)
        indices_path = settings.MODELS_DIR / "search_indices"
        system.search_engine.load_indices(str(indices_path))
        system.initialize_reranking()
        system.setup_query_processing()
        
        system.test_system()

if __name__ == "__main__":
    main()
