"""
Phase 2: Hybrid Retrieval System Implementation
Dense vector search, sparse search (BM25), and RRF fusion
"""
import numpy as np
import json
from typing import Dict, List, Any, Tuple, Optional
from pathlib import Path
import logging
from dataclasses import dataclass
from abc import ABC, abstractmethod

# Vector database imports
try:
    import chromadb
    from chromadb.config import Settings as ChromaSettings
    CHROMA_AVAILABLE = True
except ImportError:
    CHROMA_AVAILABLE = False

try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False

# Embedding and search imports
from sentence_transformers import SentenceTransformer
from rank_bm25 import BM25Okapi
import pickle

from config import settings

logger = logging.getLogger(__name__)

@dataclass
class SearchResult:
    """Search result with relevance score"""
    doc_id: str
    score: float
    content: str
    metadata: Dict[str, Any]

class VectorDatabase(ABC):
    """Abstract base class for vector databases"""
    
    @abstractmethod
    def add_documents(self, documents: List[Dict[str, Any]]) -> None:
        pass
    
    @abstractmethod
    def search(self, query_embedding: np.ndarray, top_k: int = 10) -> List[SearchResult]:
        pass
    
    @abstractmethod
    def save(self, path: str) -> None:
        pass
    
    @abstractmethod
    def load(self, path: str) -> None:
        pass

class ChromaVectorDB(VectorDatabase):
    """ChromaDB implementation for vector storage and retrieval"""
    
    def __init__(self, collection_name: str = "components", persist_dir: str = None):
        if not CHROMA_AVAILABLE:
            raise ImportError("ChromaDB not available. Install with: pip install chromadb")
        
        self.persist_dir = persist_dir or settings.CHROMA_PERSIST_DIR
        self.collection_name = collection_name
        
        # Initialize ChromaDB client
        self.client = chromadb.PersistentClient(path=self.persist_dir)
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"}
        )
        
        logger.info(f"Initialized ChromaDB collection: {collection_name}")
    
    def add_documents(self, documents: List[Dict[str, Any]]) -> None:
        """Add documents to ChromaDB collection"""
        ids = []
        embeddings = []
        metadatas = []
        documents_text = []
        
        for doc in documents:
            ids.append(doc['id'])
            embeddings.append(doc['embedding'].tolist())
            metadatas.append(doc['metadata'])
            documents_text.append(doc['dense_text'])
        
        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            metadatas=metadatas,
            documents=documents_text
        )
        
        logger.info(f"Added {len(documents)} documents to ChromaDB")
    
    def search(self, query_embedding: np.ndarray, top_k: int = 10) -> List[SearchResult]:
        """Search for similar documents"""
        results = self.collection.query(
            query_embeddings=[query_embedding.tolist()],
            n_results=top_k
        )
        
        search_results = []
        for i in range(len(results['ids'][0])):
            result = SearchResult(
                doc_id=results['ids'][0][i],
                score=1 - results['distances'][0][i],  # Convert distance to similarity
                content=results['documents'][0][i],
                metadata=results['metadatas'][0][i]
            )
            search_results.append(result)
        
        return search_results
    
    def save(self, path: str) -> None:
        """ChromaDB automatically persists data"""
        logger.info(f"ChromaDB data persisted to {self.persist_dir}")
    
    def load(self, path: str) -> None:
        """ChromaDB automatically loads persisted data"""
        logger.info(f"ChromaDB data loaded from {self.persist_dir}")

class FAISSVectorDB(VectorDatabase):
    """FAISS implementation for vector storage and retrieval"""
    
    def __init__(self, dimension: int = 384, index_type: str = "IVF"):
        if not FAISS_AVAILABLE:
            raise ImportError("FAISS not available. Install with: pip install faiss-cpu")
        
        self.dimension = dimension
        self.index_type = index_type
        self.documents = {}  # Store document metadata
        
        # Initialize FAISS index
        if index_type == "IVF":
            quantizer = faiss.IndexFlatIP(dimension)
            self.index = faiss.IndexIVFFlat(quantizer, dimension, 100)  # 100 clusters
        else:
            self.index = faiss.IndexFlatIP(dimension)
        
        self.is_trained = False
        logger.info(f"Initialized FAISS index: {index_type}")
    
    def add_documents(self, documents: List[Dict[str, Any]]) -> None:
        """Add documents to FAISS index"""
        embeddings = np.array([doc['embedding'] for doc in documents]).astype('float32')
        
        # Train index if needed
        if not self.is_trained and hasattr(self.index, 'train'):
            self.index.train(embeddings)
            self.is_trained = True
        
        # Add embeddings to index
        self.index.add(embeddings)
        
        # Store document metadata
        for i, doc in enumerate(documents):
            idx = self.index.ntotal - len(documents) + i
            self.documents[idx] = {
                'id': doc['id'],
                'content': doc['dense_text'],
                'metadata': doc['metadata']
            }
        
        logger.info(f"Added {len(documents)} documents to FAISS index")
    
    def search(self, query_embedding: np.ndarray, top_k: int = 10) -> List[SearchResult]:
        """Search for similar documents"""
        query_embedding = query_embedding.astype('float32').reshape(1, -1)
        scores, indices = self.index.search(query_embedding, top_k)
        
        search_results = []
        for i, (score, idx) in enumerate(zip(scores[0], indices[0])):
            if idx in self.documents:
                doc = self.documents[idx]
                result = SearchResult(
                    doc_id=doc['id'],
                    score=float(score),
                    content=doc['content'],
                    metadata=doc['metadata']
                )
                search_results.append(result)
        
        return search_results
    
    def save(self, path: str) -> None:
        """Save FAISS index and metadata"""
        faiss.write_index(self.index, f"{path}.index")
        with open(f"{path}.metadata", 'wb') as f:
            pickle.dump(self.documents, f)
        logger.info(f"Saved FAISS index to {path}")
    
    def load(self, path: str) -> None:
        """Load FAISS index and metadata"""
        self.index = faiss.read_index(f"{path}.index")
        with open(f"{path}.metadata", 'rb') as f:
            self.documents = pickle.load(f)
        self.is_trained = True
        logger.info(f"Loaded FAISS index from {path}")

class SparseSearchEngine:
    """BM25-based sparse search for exact matching"""
    
    def __init__(self):
        self.bm25 = None
        self.documents = []
        self.tokenized_corpus = []
    
    def add_documents(self, documents: List[Dict[str, Any]]) -> None:
        """Add documents to BM25 index"""
        self.documents = documents
        
        # Tokenize sparse text for BM25
        self.tokenized_corpus = []
        for doc in documents:
            tokens = doc['sparse_text'].lower().split()
            self.tokenized_corpus.append(tokens)
        
        # Initialize BM25
        self.bm25 = BM25Okapi(self.tokenized_corpus)
        logger.info(f"Initialized BM25 index with {len(documents)} documents")
    
    def search(self, query: str, top_k: int = 10) -> List[SearchResult]:
        """Search using BM25 scoring"""
        if not self.bm25:
            return []
        
        tokenized_query = query.lower().split()
        scores = self.bm25.get_scores(tokenized_query)
        
        # Get top-k results
        top_indices = np.argsort(scores)[::-1][:top_k]
        
        search_results = []
        for idx in top_indices:
            if scores[idx] > 0:  # Only include results with positive scores
                doc = self.documents[idx]
                result = SearchResult(
                    doc_id=doc['id'],
                    score=float(scores[idx]),
                    content=doc['dense_text'],
                    metadata=doc['metadata']
                )
                search_results.append(result)
        
        return search_results
    
    def save(self, path: str) -> None:
        """Save BM25 index"""
        with open(path, 'wb') as f:
            pickle.dump({
                'bm25': self.bm25,
                'documents': self.documents,
                'tokenized_corpus': self.tokenized_corpus
            }, f)
        logger.info(f"Saved BM25 index to {path}")
    
    def load(self, path: str) -> None:
        """Load BM25 index"""
        with open(path, 'rb') as f:
            data = pickle.load(f)
            self.bm25 = data['bm25']
            self.documents = data['documents']
            self.tokenized_corpus = data['tokenized_corpus']
        logger.info(f"Loaded BM25 index from {path}")

class HybridSearchEngine:
    """Main hybrid search engine combining dense and sparse retrieval"""
    
    def __init__(self, 
                 embedding_model_name: str = None,
                 vector_db_type: str = "chroma",
                 dimension: int = None):
        
        self.embedding_model_name = embedding_model_name or settings.EMBEDDING_MODEL
        self.vector_db_type = vector_db_type
        self.dimension = dimension or settings.EMBEDDING_DIMENSION
        
        # Initialize embedding model
        self.embedding_model = SentenceTransformer(self.embedding_model_name)
        self.dimension = self.embedding_model.get_sentence_embedding_dimension()
        
        # Initialize vector database
        if vector_db_type == "chroma":
            self.vector_db = ChromaVectorDB()
        elif vector_db_type == "faiss":
            self.vector_db = FAISSVectorDB(dimension=self.dimension)
        else:
            raise ValueError(f"Unsupported vector database type: {vector_db_type}")
        
        # Initialize sparse search
        self.sparse_engine = SparseSearchEngine()
        
        logger.info(f"Initialized HybridSearchEngine with {embedding_model_name}")
    
    def index_documents(self, processed_components: List[Dict[str, Any]]) -> None:
        """Index all processed components"""
        logger.info("Starting document indexing...")
        
        # Generate embeddings for dense search
        dense_texts = [comp['dense_text'] for comp in processed_components]
        embeddings = self.embedding_model.encode(dense_texts, show_progress_bar=True)
        
        # Prepare documents for vector database
        vector_docs = []
        for comp, embedding in zip(processed_components, embeddings):
            vector_docs.append({
                'id': comp['id'],
                'embedding': embedding,
                'dense_text': comp['dense_text'],
                'metadata': comp['metadata']
            })
        
        # Index in vector database
        self.vector_db.add_documents(vector_docs)
        
        # Index in sparse search engine
        self.sparse_engine.add_documents(processed_components)
        
        logger.info("Document indexing completed")
    
    def reciprocal_rank_fusion(self, 
                             dense_results: List[SearchResult], 
                             sparse_results: List[SearchResult], 
                             k: int = 60) -> List[SearchResult]:
        """Combine results using Reciprocal Rank Fusion"""
        combined_scores = {}
        all_docs = {}
        
        # Process dense results
        for rank, result in enumerate(dense_results):
            combined_scores[result.doc_id] = combined_scores.get(result.doc_id, 0) + 1/(rank + k)
            all_docs[result.doc_id] = result
        
        # Process sparse results
        for rank, result in enumerate(sparse_results):
            combined_scores[result.doc_id] = combined_scores.get(result.doc_id, 0) + 1/(rank + k)
            all_docs[result.doc_id] = result
        
        # Sort by combined score
        sorted_results = sorted(combined_scores.items(), key=lambda x: x[1], reverse=True)
        
        # Create final results list
        final_results = []
        for doc_id, score in sorted_results:
            result = all_docs[doc_id]
            result.score = score  # Update with RRF score
            final_results.append(result)
        
        return final_results
    
    def search(self, 
               query: str, 
               top_k: int = None,
               dense_weight: float = None,
               sparse_weight: float = None,
               use_rrf: bool = True) -> List[SearchResult]:
        """Perform hybrid search"""
        top_k = top_k or settings.DEFAULT_TOP_K
        dense_weight = dense_weight or settings.DENSE_WEIGHT
        sparse_weight = sparse_weight or settings.SPARSE_WEIGHT
        
        # Generate query embedding for dense search
        query_embedding = self.embedding_model.encode([query])[0]
        
        # Perform dense search
        dense_results = self.vector_db.search(query_embedding, top_k * 2)
        
        # Perform sparse search
        sparse_results = self.sparse_engine.search(query, top_k * 2)
        
        if use_rrf:
            # Use Reciprocal Rank Fusion
            combined_results = self.reciprocal_rank_fusion(
                dense_results, sparse_results, settings.RRF_K
            )
        else:
            # Use weighted combination
            combined_scores = {}
            all_docs = {}
            
            # Weight dense results
            for result in dense_results:
                combined_scores[result.doc_id] = result.score * dense_weight
                all_docs[result.doc_id] = result
            
            # Weight sparse results
            for result in sparse_results:
                if result.doc_id in combined_scores:
                    combined_scores[result.doc_id] += result.score * sparse_weight
                else:
                    combined_scores[result.doc_id] = result.score * sparse_weight
                    all_docs[result.doc_id] = result
            
            # Sort by combined score
            sorted_results = sorted(combined_scores.items(), key=lambda x: x[1], reverse=True)
            combined_results = [all_docs[doc_id] for doc_id, _ in sorted_results]
        
        return combined_results[:top_k]
    
    def save_indices(self, base_path: str) -> None:
        """Save all search indices"""
        base_path = Path(base_path)
        base_path.mkdir(exist_ok=True)
        
        # Save vector database
        self.vector_db.save(str(base_path / "vector_db"))
        
        # Save sparse search engine
        self.sparse_engine.save(str(base_path / "sparse_engine.pkl"))
        
        # Save configuration
        config = {
            'embedding_model_name': self.embedding_model_name,
            'vector_db_type': self.vector_db_type,
            'dimension': self.dimension
        }
        with open(base_path / "config.json", 'w') as f:
            json.dump(config, f, indent=2)
        
        logger.info(f"Saved all indices to {base_path}")
    
    def load_indices(self, base_path: str) -> None:
        """Load all search indices"""
        base_path = Path(base_path)
        
        # Load configuration
        with open(base_path / "config.json", 'r') as f:
            config = json.load(f)
        
        # Verify configuration matches
        if config['embedding_model_name'] != self.embedding_model_name:
            logger.warning(f"Model mismatch: expected {self.embedding_model_name}, got {config['embedding_model_name']}")
        
        # Load vector database
        self.vector_db.load(str(base_path / "vector_db"))
        
        # Load sparse search engine
        self.sparse_engine.load(str(base_path / "sparse_engine.pkl"))
        
        logger.info(f"Loaded all indices from {base_path}")

def main():
    """Main function for testing hybrid search"""
    from preprocessing import DataLoader
    
    # Setup logging
    logging.basicConfig(level=settings.LOG_LEVEL)
    
    # Load processed data
    data_path = settings.DATA_DIR / 'processed_components.json'
    if not data_path.exists():
        logger.error("Processed components not found. Run preprocessing first.")
        return
    
    with open(data_path, 'r', encoding='utf-8') as f:
        processed_components = json.load(f)
    
    # Initialize hybrid search engine
    search_engine = HybridSearchEngine(vector_db_type=settings.VECTOR_DB_TYPE)
    
    # Index documents
    search_engine.index_documents(processed_components)
    
    # Save indices
    search_engine.save_indices(str(settings.MODELS_DIR / "search_indices"))
    
    # Test search
    test_queries = [
        "KUKA robot with 6kg payload",
        "SIEMENS PLC CPU PROFINET",
        "robot programming function",
        "data block for robot inputs"
    ]
    
    print("\n=== Hybrid Search Test Results ===")
    for query in test_queries:
        print(f"\nQuery: {query}")
        results = search_engine.search(query, top_k=3)
        
        for i, result in enumerate(results, 1):
            print(f"{i}. {result.doc_id} (Score: {result.score:.3f})")
            print(f"   Category: {result.metadata.get('category', 'N/A')}")
            print(f"   Manufacturer: {result.metadata.get('manufacturer', 'N/A')}")
            print(f"   Content: {result.content[:100]}...")

if __name__ == "__main__":
    main()
