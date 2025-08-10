"""
Configuration settings for the Hybrid Retrieval System
"""
import os
from typing import Dict, Any, List
try:
    from pydantic_settings import BaseSettings
    from pydantic import Field
except ImportError:
    from pydantic import BaseSettings, Field
from pathlib import Path

class Settings(BaseSettings):
    """Application settings with environment variable support"""
    
    # Project paths
    PROJECT_ROOT: Path = Path(__file__).parent
    DATA_DIR: Path = PROJECT_ROOT / "data"
    MODELS_DIR: Path = PROJECT_ROOT / "models"
    LOGS_DIR: Path = PROJECT_ROOT / "logs"
    
    # Vector database settings
    VECTOR_DB_TYPE: str = Field(default="chroma", description="chroma or faiss")
    CHROMA_PERSIST_DIR: str = "./chroma_db"
    FAISS_INDEX_PATH: str = "./faiss_index"
    
    # Embedding model settings
    EMBEDDING_MODEL: str = Field(default="sentence-transformers/all-MiniLM-L6-v2", 
                                description="Embedding model name")
    EMBEDDING_DIMENSION: int = 384
    
    # Alternative embedding models for production
    MISTRAL_EMBED_MODEL: str = "mistral-embed"
    VOYAGE_EMBED_MODEL: str = "voyage-3-large"
    BGE_EMBED_MODEL: str = "BAAI/bge-m3"
    
    # Search settings
    DEFAULT_TOP_K: int = 10
    RERANK_TOP_K: int = 5
    RRF_K: int = 60  # Reciprocal Rank Fusion constant
    
    # ColBERT settings
    COLBERT_MODEL: str = "colbert-ir/colbertv2.0"
    COLBERT_CHECKPOINT: str = "colbert-ir/colbertv2.0"
    
    # Query processing
    DENSE_WEIGHT: float = 0.5
    SPARSE_WEIGHT: float = 0.5
    
    # Technical abbreviations and units
    TECHNICAL_ABBREVIATIONS: Dict[str, str] = {
        "PLC": "Programmable Logic Controller",
        "KUKA": "KUKA Robotics",
        "PROFINET": "Process Field Network",
        "CPU": "Central Processing Unit",
        "PN": "PROFINET",
        "DP": "Decentralized Periphery",
        "TIA": "Totally Integrated Automation",
        "DB": "Data Block",
        "FB": "Function Block",
        "FC": "Function",
        "OB": "Organization Block"
    }
    
    UNIT_NORMALIZATIONS: Dict[str, str] = {
        "kg": "kilogram",
        "mm": "millimeter", 
        "m": "meter",
        "A": "ampere",
        "V": "volt",
        "W": "watt",
        "Hz": "hertz"
    }
    
    # API settings
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    API_WORKERS: int = 1
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
    
    # Evaluation settings
    EVAL_METRICS: List[str] = ["precision_at_k", "recall_at_k", "mrr", "context_relevance"]
    EVAL_K_VALUES: List[int] = [1, 3, 5, 10]
    
    # A/B Testing configurations
    AB_TEST_CONFIGS: List[Dict[str, Any]] = [
        {"model": "sentence-transformers/all-MiniLM-L6-v2", "rrf_k": 60, "dense_weight": 0.5},
        {"model": "BAAI/bge-m3", "rrf_k": 60, "dense_weight": 0.6},
        {"model": "sentence-transformers/all-mpnet-base-v2", "rrf_k": 50, "dense_weight": 0.7}
    ]
    
    class Config:
        env_file = ".env"
        case_sensitive = True

# Global settings instance
settings = Settings()

# Ensure directories exist
settings.DATA_DIR.mkdir(exist_ok=True)
settings.MODELS_DIR.mkdir(exist_ok=True)
settings.LOGS_DIR.mkdir(exist_ok=True)
