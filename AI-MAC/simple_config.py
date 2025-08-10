"""
Simple configuration without pydantic dependencies
"""
import os
from pathlib import Path
from typing import Dict, Any, List

# Project paths
PROJECT_ROOT = Path(__file__).parent
DATA_DIR = PROJECT_ROOT / "data"
MODELS_DIR = PROJECT_ROOT / "models"
LOGS_DIR = PROJECT_ROOT / "logs"

# Create directories
DATA_DIR.mkdir(exist_ok=True)
MODELS_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)

# Vector database settings
VECTOR_DB_TYPE = os.getenv("VECTOR_DB_TYPE", "chroma")
CHROMA_PERSIST_DIR = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")
FAISS_INDEX_PATH = os.getenv("FAISS_INDEX_PATH", "./faiss_index")

# Embedding model settings (use stable, lightweight model)
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
EMBEDDING_DIMENSION = int(os.getenv("EMBEDDING_DIMENSION", "384"))

# Disable multiprocessing to avoid segfaults
SENTENCE_TRANSFORMERS_DEVICE = "cpu"
TOKENIZERS_PARALLELISM = "false"

# Search settings
DEFAULT_TOP_K = int(os.getenv("DEFAULT_TOP_K", "10"))
RERANK_TOP_K = int(os.getenv("RERANK_TOP_K", "5"))
RRF_K = int(os.getenv("RRF_K", "60"))

# Query processing
DENSE_WEIGHT = float(os.getenv("DENSE_WEIGHT", "0.5"))
SPARSE_WEIGHT = float(os.getenv("SPARSE_WEIGHT", "0.5"))

# ColBERT settings
COLBERT_MODEL = os.getenv("COLBERT_MODEL", "colbert-ir/colbertv2.0")

# Technical abbreviations and units
TECHNICAL_ABBREVIATIONS = {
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

UNIT_NORMALIZATIONS = {
    "kg": "kilogram",
    "mm": "millimeter", 
    "m": "meter",
    "A": "ampere",
    "V": "volt",
    "W": "watt",
    "Hz": "hertz"
}

# API settings
API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8000"))
API_WORKERS = int(os.getenv("API_WORKERS", "1"))

# Logging
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# Evaluation settings
EVAL_METRICS = ["precision_at_k", "recall_at_k", "mrr", "context_relevance"]
EVAL_K_VALUES = [1, 3, 5, 10]

# A/B Testing configurations (use models with same dimension to avoid ChromaDB issues)
AB_TEST_CONFIGS = [
    {"model": "sentence-transformers/all-MiniLM-L6-v2", "rrf_k": 60, "dense_weight": 0.5},
    {"model": "sentence-transformers/paraphrase-MiniLM-L6-v2", "rrf_k": 50, "dense_weight": 0.6},
    {"model": "sentence-transformers/all-MiniLM-L12-v2", "rrf_k": 70, "dense_weight": 0.4},
]

# Simple settings object to maintain compatibility
class SimpleSettings:
    def __init__(self):
        for key, value in globals().items():
            if key.isupper():
                setattr(self, key, value)

settings = SimpleSettings()
