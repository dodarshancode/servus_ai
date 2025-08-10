"""
Production-ready FastAPI application for the Hybrid Retrieval System
"""
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
import logging
import json
from pathlib import Path
import uvicorn

from query_processing import IntelligentQueryRouter, ContextAwareResponseGenerator
from hybrid_search import HybridSearchEngine
from reranking import AdvancedReranker
from preprocessing import DataLoader
from evaluation import ABTestFramework
from config import settings

# Setup logging
logging.basicConfig(
    level=settings.LOG_LEVEL,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Pydantic models for API
class SearchRequest(BaseModel):
    query: str = Field(..., description="Search query")
    top_k: int = Field(default=10, ge=1, le=50, description="Number of results to return")
    use_reranking: bool = Field(default=True, description="Whether to apply reranking")
    include_analysis: bool = Field(default=True, description="Include query analysis in response")

class ComponentResult(BaseModel):
    doc_id: str
    score: float
    content: str
    metadata: Dict[str, Any]
    category: Optional[str] = None
    manufacturer: Optional[str] = None

class SearchResponse(BaseModel):
    query: str
    results: List[ComponentResult]
    total_results: int
    response_time: float
    query_analysis: Optional[Dict[str, Any]] = None
    explanation: Optional[str] = None

class HealthResponse(BaseModel):
    status: str
    version: str
    components_indexed: int
    models_loaded: bool

class EvaluationRequest(BaseModel):
    run_ab_test: bool = Field(default=False, description="Run A/B testing")
    configurations: Optional[List[Dict[str, Any]]] = Field(default=None, description="Custom configurations for A/B testing")

# Global variables for system components
search_engine: Optional[HybridSearchEngine] = None
router: Optional[IntelligentQueryRouter] = None
response_generator: Optional[ContextAwareResponseGenerator] = None
processed_components: List[Dict[str, Any]] = []

# FastAPI app initialization
app = FastAPI(
    title="Hybrid Retrieval System for Technical Components",
    description="Production-ready hybrid search system with dense/sparse retrieval and ColBERT reranking",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    """Initialize system components on startup"""
    global search_engine, router, response_generator, processed_components
    
    logger.info("Starting Hybrid Retrieval System...")
    
    try:
        # Load processed components
        data_path = settings.DATA_DIR / 'processed_components.json'
        
        if not data_path.exists():
            logger.info("Processed components not found. Running preprocessing...")
            loader = DataLoader()
            raw_components = loader.load_all_component_data()
            processed_components = loader.preprocess_components(raw_components)
            
            # Save processed data
            with open(data_path, 'w', encoding='utf-8') as f:
                json.dump(processed_components, f, indent=2, ensure_ascii=False)
        else:
            with open(data_path, 'r', encoding='utf-8') as f:
                processed_components = json.load(f)
        
        logger.info(f"Loaded {len(processed_components)} processed components")
        
        # Initialize search engine
        search_engine = HybridSearchEngine(vector_db_type=settings.VECTOR_DB_TYPE)
        
        # Check if indices exist
        indices_path = settings.MODELS_DIR / "search_indices"
        if indices_path.exists():
            logger.info("Loading existing search indices...")
            search_engine.load_indices(str(indices_path))
        else:
            logger.info("Building search indices...")
            search_engine.index_documents(processed_components)
            search_engine.save_indices(str(indices_path))
        
        # Initialize router and response generator
        reranker = AdvancedReranker()
        router = IntelligentQueryRouter(search_engine, reranker)
        response_generator = ContextAwareResponseGenerator()
        
        logger.info("Hybrid Retrieval System initialized successfully")
        
    except Exception as e:
        logger.error(f"Failed to initialize system: {e}")
        raise

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    return HealthResponse(
        status="healthy" if search_engine is not None else "unhealthy",
        version="1.0.0",
        components_indexed=len(processed_components),
        models_loaded=search_engine is not None
    )

@app.post("/search", response_model=SearchResponse)
async def search_components(request: SearchRequest):
    """Main search endpoint"""
    if not router:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    import time
    start_time = time.time()
    
    try:
        # Process query
        results, analysis = router.process_query(
            query=request.query,
            top_k=request.top_k,
            use_reranking=request.use_reranking
        )
        
        response_time = time.time() - start_time
        
        # Convert results to API format
        component_results = []
        for result in results:
            component_result = ComponentResult(
                doc_id=result.doc_id,
                score=result.final_score,
                content=result.content,
                metadata=result.metadata,
                category=result.metadata.get('category'),
                manufacturer=result.metadata.get('manufacturer')
            )
            component_results.append(component_result)
        
        # Generate explanation if requested
        explanation = None
        if request.include_analysis and response_generator:
            context = response_generator.generate_response_context(
                request.query, results, analysis
            )
            explanation = response_generator.generate_explanation(context)
        
        # Prepare query analysis for response
        query_analysis_dict = None
        if request.include_analysis:
            query_analysis_dict = {
                'type': analysis.query_type.value,
                'confidence': analysis.confidence,
                'entities': analysis.extracted_entities,
                'suggested_weights': analysis.suggested_weights
            }
        
        return SearchResponse(
            query=request.query,
            results=component_results,
            total_results=len(component_results),
            response_time=response_time,
            query_analysis=query_analysis_dict,
            explanation=explanation
        )
        
    except Exception as e:
        logger.error(f"Search error: {e}")
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")

@app.get("/components/{component_id}")
async def get_component_details(component_id: str):
    """Get detailed information about a specific component"""
    if not processed_components:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    # Find component by ID
    component = next(
        (comp for comp in processed_components if comp['id'] == component_id),
        None
    )
    
    if not component:
        raise HTTPException(status_code=404, detail="Component not found")
    
    return {
        "component_id": component_id,
        "details": component,
        "related_components": await find_related_components(component_id)
    }

async def find_related_components(component_id: str, limit: int = 5) -> List[Dict[str, Any]]:
    """Find components related to the given component"""
    if not search_engine:
        return []
    
    # Find the component
    component = next(
        (comp for comp in processed_components if comp['id'] == component_id),
        None
    )
    
    if not component:
        return []
    
    # Search for similar components based on category and manufacturer
    category = component['metadata'].get('category', '')
    manufacturer = component['metadata'].get('manufacturer', '')
    
    query = f"{category} {manufacturer}".strip()
    if not query:
        query = component['dense_text'][:100]  # Use first 100 chars as fallback
    
    try:
        results = search_engine.search(query, top_k=limit + 1)
        # Filter out the original component
        related = [
            {
                'doc_id': result.doc_id,
                'score': result.score,
                'category': result.metadata.get('category'),
                'manufacturer': result.metadata.get('manufacturer')
            }
            for result in results
            if result.doc_id != component_id
        ]
        return related[:limit]
    except Exception as e:
        logger.error(f"Error finding related components: {e}")
        return []

@app.get("/categories")
async def get_categories():
    """Get all available component categories"""
    if not processed_components:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    categories = set()
    for comp in processed_components:
        category = comp['metadata'].get('category')
        if category and category != 'Unknown':
            categories.add(category)
    
    return {"categories": sorted(list(categories))}

@app.get("/manufacturers")
async def get_manufacturers():
    """Get all available manufacturers"""
    if not processed_components:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    manufacturers = set()
    for comp in processed_components:
        manufacturer = comp['metadata'].get('manufacturer')
        if manufacturer and manufacturer != 'Unknown':
            manufacturers.add(manufacturer)
    
    return {"manufacturers": sorted(list(manufacturers))}

@app.post("/evaluate")
async def run_evaluation(request: EvaluationRequest, background_tasks: BackgroundTasks):
    """Run system evaluation and A/B testing"""
    if not processed_components:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    if request.run_ab_test:
        # Run A/B testing in background
        background_tasks.add_task(
            run_ab_testing_task,
            request.configurations or settings.AB_TEST_CONFIGS
        )
        return {"message": "A/B testing started in background", "status": "running"}
    else:
        return {"message": "Evaluation endpoint ready", "status": "ready"}

async def run_ab_testing_task(configurations: List[Dict[str, Any]]):
    """Background task for A/B testing"""
    try:
        logger.info("Starting A/B testing task...")
        ab_framework = ABTestFramework(processed_components)
        results = ab_framework.run_ab_test(configurations)
        comparison = ab_framework.compare_configurations(results)
        
        # Save results
        results_path = settings.DATA_DIR / 'evaluation_results.json'
        with open(results_path, 'w', encoding='utf-8') as f:
            from dataclasses import asdict
            serializable_results = {}
            for config, metrics in results.items():
                serializable_results[config] = asdict(metrics)
            
            json.dump({
                'ab_test_results': serializable_results,
                'comparison': comparison
            }, f, indent=2)
        
        logger.info(f"A/B testing completed. Results saved to {results_path}")
        
    except Exception as e:
        logger.error(f"A/B testing failed: {e}")

@app.get("/evaluation/results")
async def get_evaluation_results():
    """Get latest evaluation results"""
    results_path = settings.DATA_DIR / 'evaluation_results.json'
    
    if not results_path.exists():
        raise HTTPException(status_code=404, detail="No evaluation results found")
    
    try:
        with open(results_path, 'r', encoding='utf-8') as f:
            results = json.load(f)
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load results: {str(e)}")

@app.get("/stats")
async def get_system_stats():
    """Get system statistics"""
    if not processed_components:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    # Calculate statistics
    categories = {}
    manufacturers = {}
    
    for comp in processed_components:
        category = comp['metadata'].get('category', 'Unknown')
        manufacturer = comp['metadata'].get('manufacturer', 'Unknown')
        
        categories[category] = categories.get(category, 0) + 1
        manufacturers[manufacturer] = manufacturers.get(manufacturer, 0) + 1
    
    return {
        "total_components": len(processed_components),
        "categories": dict(sorted(categories.items(), key=lambda x: x[1], reverse=True)),
        "manufacturers": dict(sorted(manufacturers.items(), key=lambda x: x[1], reverse=True)),
        "system_config": {
            "embedding_model": settings.EMBEDDING_MODEL,
            "vector_db_type": settings.VECTOR_DB_TYPE,
            "rerank_top_k": settings.RERANK_TOP_K
        }
    }

def main():
    """Run the FastAPI application"""
    uvicorn.run(
        "api:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        workers=settings.API_WORKERS,
        reload=False,
        log_level=settings.LOG_LEVEL.lower()
    )

if __name__ == "__main__":
    main()
