#!/usr/bin/env python3
"""
CORRECT PIPELINE ARCHITECTURE
Following the intended flow: Query → AI-MAC → ASP Verification → Confidence Output

This implements the correct architecture where:
1. AI-MAC provides similarity-based component recommendations
2. ASP acts as verification layer using numeric_matrix_original_headers.csv rules
3. Final output includes confidence scores based on ASP verification
"""

import sys
import json
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass

# Add AI-MAC to path for imports
ai_mac_root = Path(__file__).parent / "AI-MAC"
sys.path.append(str(ai_mac_root / "src"))
sys.path.append(str(ai_mac_root))  # For config.py

# Import existing systems
from app import ProductionEquipmentAssistant, UserRequirement

# Setup logger
logger = logging.getLogger(__name__)

# Try to import AI-MAC components
try:
    from hybrid_search import HybridSearchEngine
    from query_processing import IntelligentQueryRouter
    AI_MAC_AVAILABLE = True
    logger.info("AI-MAC components successfully imported")
except ImportError as e:
    AI_MAC_AVAILABLE = False
    logger.warning(f"AI-MAC components not available - using fallback search. Import error: {e}")
except Exception as e:
    AI_MAC_AVAILABLE = False
    logger.warning(f"AI-MAC components failed to load - using fallback search. Error: {e}")

@dataclass
class CorrectPipelineResult:
    """Result from the correct pipeline architecture"""
    query: str
    ai_mac_recommendations: List[Dict[str, Any]]  # Step 1: AI-MAC results
    asp_verification_results: List[Dict[str, Any]]  # Step 2: ASP verification
    final_verified_components: List[Dict[str, Any]]  # Step 3: Final output
    confidence_scores: Dict[str, float]  # Confidence based on ASP verification
    verification_report: Dict[str, Any]  # Detailed verification report

class CorrectProductionAssistant:
    """
    Correct implementation following the intended architecture:
    Query → AI-MAC Similarity Search → ASP Verification → Confidence Output
    """
    
    def __init__(self, 
                 data_file: str = 'dehn_production_data.json',
                 matrix_file: str = 'numeric_matrix_original_headers.csv'):
        """Initialize with correct architecture"""
        
        # Initialize ASP system (this will be our verification layer)
        self.asp_assistant = ProductionEquipmentAssistant(data_file)
        
        # Initialize AI-MAC similarity search (if available)
        self.similarity_engine = None
        if AI_MAC_AVAILABLE:
            try:
                self.similarity_engine = HybridSearchEngine()
                # Try to load existing indices
                indices_path = Path("AI-MAC/models/search_indices")
                if indices_path.exists():
                    self.similarity_engine.load_indices(str(indices_path))
                    logger.info("Loaded AI-MAC search indices")
                else:
                    logger.warning("AI-MAC indices not found - similarity search may be limited")
            except Exception as e:
                logger.warning(f"Failed to initialize AI-MAC system: {e}")
                self.similarity_engine = None
        
        # Load numeric matrix for ASP verification rules
        self.matrix_file = matrix_file
        self._load_matrix_rules()
        
        logger.info("Correct Production Assistant initialized")
    
    def _load_matrix_rules(self):
        """Load numeric matrix rules for ASP verification"""
        try:
            import pandas as pd
            self.matrix_df = pd.read_csv(self.matrix_file)
            logger.info(f"Loaded matrix rules from {self.matrix_file}")
        except Exception as e:
            logger.warning(f"Failed to load matrix rules: {e}")
            self.matrix_df = None
    
    def process_query_correct_flow(self, query: str, top_k: int = 10) -> CorrectPipelineResult:
        """
        Process query using the CORRECT architecture:
        1. AI-MAC Similarity Search
        2. ASP Verification Layer  
        3. Confidence-scored Output
        """
        logger.info(f"🔍 STEP 1: AI-MAC Similarity Search for: '{query}'")
        
        # STEP 1: AI-MAC Similarity Search
        ai_mac_recommendations = self._get_ai_mac_recommendations(query, top_k)
        logger.info(f"AI-MAC found {len(ai_mac_recommendations)} recommendations")
        
        logger.info(f"🧠 STEP 2: ASP Verification Layer")
        
        # STEP 2: ASP Verification Layer
        asp_verification_results = self._verify_with_asp(query, ai_mac_recommendations)
        logger.info(f"ASP verified {len(asp_verification_results)} components")
        
        logger.info(f"🎯 STEP 3: Generate Confidence-scored Output")
        
        # STEP 3: Generate Final Output with Confidence
        final_components, confidence_scores = self._generate_final_output(
            ai_mac_recommendations, asp_verification_results
        )
        
        # Generate verification report
        verification_report = self._generate_verification_report(
            ai_mac_recommendations, asp_verification_results, confidence_scores
        )
        
        return CorrectPipelineResult(
            query=query,
            ai_mac_recommendations=ai_mac_recommendations,
            asp_verification_results=asp_verification_results,
            final_verified_components=final_components,
            confidence_scores=confidence_scores,
            verification_report=verification_report
        )
    
    def _get_ai_mac_recommendations(self, query: str, top_k: int) -> List[Dict[str, Any]]:
        """STEP 1: Get recommendations from AI-MAC similarity search"""
        recommendations = []
        
        if self.similarity_engine:
            try:
                # Use AI-MAC hybrid search
                search_results = self.similarity_engine.search(
                    query=query,
                    top_k=top_k,
                    use_rrf=True  # Use Reciprocal Rank Fusion
                )
                
                for result in search_results:
                    recommendations.append({
                        'id': result.doc_id,
                        'name': result.content,
                        'similarity_score': result.score,
                        'metadata': result.metadata,
                        'source': 'ai_mac_similarity'
                    })
                    
            except Exception as e:
                logger.warning(f"AI-MAC search failed: {e}")
                recommendations = self._fallback_search(query, top_k)
        else:
            recommendations = self._fallback_search(query, top_k)
        
        return recommendations
    
    def _fallback_search(self, query: str, top_k: int) -> List[Dict[str, Any]]:
        """Fallback search when AI-MAC is not available"""
        # Simple keyword-based search through building blocks
        recommendations = []
        query_lower = query.lower()
        
        for block in self.asp_assistant.building_blocks[:top_k]:
            if any(keyword in block.component_name.lower() for keyword in query_lower.split()):
                recommendations.append({
                    'id': block.serial_number,
                    'name': block.component_name,
                    'category': block.category,
                    'manufacturer': block.manufacturer,
                    'similarity_score': 0.5,  # Default score for fallback
                    'source': 'fallback_search'
                })
        
        return recommendations
    
    def _verify_with_asp(self, query: str, ai_mac_recommendations: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """STEP 2: Verify AI-MAC recommendations using ASP and numeric matrix rules"""
        verification_results = []
        
        # Convert query to UserRequirement for ASP
        user_req = self._query_to_user_requirement(query)
        
        # For each AI-MAC recommendation, check if it satisfies ASP constraints
        for recommendation in ai_mac_recommendations:
            verification = self._verify_component_with_asp(recommendation, user_req)
            verification_results.append({
                **recommendation,
                'asp_verification': verification
            })
        
        return verification_results
    
    def _verify_component_with_asp(self, component: Dict[str, Any], user_req: UserRequirement) -> Dict[str, Any]:
        """Verify a single component using ASP rules and numeric matrix"""
        try:
            # Create a modified user requirement that includes this specific component
            modified_req = UserRequirement(
                process_type=user_req.process_type,
                feature_requirements=user_req.feature_requirements,
                boundary_conditions={
                    **user_req.boundary_conditions,
                    'preferred_component': component['id']
                },
                performance_criteria=user_req.performance_criteria,
                budget_constraint=user_req.budget_constraint
            )
            
            # Run ASP solver
            asp_solutions = self.asp_assistant.solve_configuration(modified_req, max_solutions=3)
            
            # Check if the component appears in any ASP solution
            component_verified = False
            confidence_score = 0.0
            
            for solution in asp_solutions:
                if component['id'] in solution.get('selected_components', []):
                    component_verified = True
                    confidence_score = max(confidence_score, solution.get('score', 0))
            
            # Additional verification using numeric matrix rules
            matrix_verification = self._verify_against_matrix(component)
            
            return {
                'verified': component_verified,
                'confidence_score': confidence_score,
                'asp_solutions_count': len(asp_solutions),
                'matrix_verification': matrix_verification,
                'verification_method': 'asp_with_matrix'
            }
            
        except Exception as e:
            logger.warning(f"ASP verification failed for {component['id']}: {e}")
            return {
                'verified': False,
                'confidence_score': 0.0,
                'error': str(e),
                'verification_method': 'asp_with_matrix'
            }
    
    def _verify_against_matrix(self, component: Dict[str, Any]) -> Dict[str, Any]:
        """Verify component against numeric matrix rules"""
        if self.matrix_df is None:
            return {'matrix_available': False}
        
        # This is where you would implement the specific matrix verification logic
        # based on your numeric_matrix_original_headers.csv structure
        
        return {
            'matrix_available': True,
            'matrix_score': 0.5,  # Placeholder - implement actual matrix logic
            'matrix_rules_passed': True  # Placeholder
        }
    
    def _query_to_user_requirement(self, query: str) -> UserRequirement:
        """Convert query to UserRequirement for ASP solver"""
        query_lower = query.lower()
        
        # Extract features from query
        feature_requirements = []
        if 'robot' in query_lower:
            feature_requirements.extend(['Manipulate', 'Grab', 'Apply'])
        if 'vision' in query_lower or 'camera' in query_lower:
            feature_requirements.extend(['Recognize', 'Control'])
        if 'print' in query_lower or 'label' in query_lower:
            feature_requirements.extend(['Press', 'Provide'])
        if 'test' in query_lower:
            feature_requirements.extend(['Evaluate'])
        
        # Default features if none found
        if not feature_requirements:
            feature_requirements = ['Apply', 'Control']
        
        return UserRequirement(
            process_type='Main process',
            feature_requirements=feature_requirements,
            boundary_conditions={'automation_level': 'Full automation'},
            performance_criteria={'accuracy': 0.95},
            budget_constraint=None
        )
    
    def _generate_final_output(self, ai_mac_recs: List[Dict[str, Any]], 
                             asp_verifications: List[Dict[str, Any]]) -> tuple:
        """STEP 3: Generate final confidence-scored output"""
        final_components = []
        confidence_scores = {}
        
        for verification in asp_verifications:
            asp_result = verification.get('asp_verification', {})
            
            if asp_result.get('verified', False):
                # Component passed ASP verification
                component = {
                    'id': verification['id'],
                    'name': verification['name'],
                    'similarity_score': verification['similarity_score'],
                    'asp_confidence': asp_result['confidence_score'],
                    'matrix_verification': asp_result.get('matrix_verification', {}),
                    'final_confidence': self._calculate_final_confidence(verification),
                    'verification_status': 'VERIFIED'
                }
                final_components.append(component)
                confidence_scores[verification['id']] = component['final_confidence']
            else:
                # Component failed ASP verification
                confidence_scores[verification['id']] = 0.0
        
        # Sort by final confidence
        final_components.sort(key=lambda x: x['final_confidence'], reverse=True)
        
        return final_components, confidence_scores
    
    def _calculate_final_confidence(self, verification: Dict[str, Any]) -> float:
        """Calculate final confidence score combining AI-MAC similarity and ASP verification"""
        similarity_score = verification.get('similarity_score', 0.0)
        asp_verification = verification.get('asp_verification', {})
        asp_confidence = asp_verification.get('confidence_score', 0.0)
        
        # Weighted combination: 40% similarity, 60% ASP verification
        final_confidence = (similarity_score * 0.4) + (asp_confidence * 0.6)
        
        return min(final_confidence, 1.0)  # Cap at 1.0
    
    def _generate_verification_report(self, ai_mac_recs: List[Dict[str, Any]], 
                                    asp_verifications: List[Dict[str, Any]], 
                                    confidence_scores: Dict[str, float]) -> Dict[str, Any]:
        """Generate detailed verification report"""
        verified_count = sum(1 for v in asp_verifications 
                           if v.get('asp_verification', {}).get('verified', False))
        
        return {
            'total_ai_mac_recommendations': len(ai_mac_recs),
            'asp_verified_components': verified_count,
            'verification_rate': verified_count / len(ai_mac_recs) if ai_mac_recs else 0,
            'average_confidence': sum(confidence_scores.values()) / len(confidence_scores) if confidence_scores else 0,
            'max_confidence': max(confidence_scores.values()) if confidence_scores else 0,
            'verification_method': 'ai_mac_similarity_with_asp_verification'
        }

def demonstrate_correct_architecture():
    """Demonstrate the correct pipeline architecture"""
    print("🏭 CORRECT PIPELINE ARCHITECTURE DEMONSTRATION")
    print("="*80)
    print("Flow: Query → AI-MAC Similarity → ASP Verification → Confidence Output")
    print("="*80)
    
    # Initialize correct assistant
    assistant = CorrectProductionAssistant()
    
    # Test with a comprehensive query
    test_query = "Industrial robot for automated label application in production line"
    
    print(f"\n🔍 Testing Query: '{test_query}'")
    print("-" * 60)
    
    # Process using correct flow
    result = assistant.process_query_correct_flow(test_query, top_k=5)
    
    # Display results
    print(f"\n📊 RESULTS SUMMARY:")
    print(f"AI-MAC Recommendations: {len(result.ai_mac_recommendations)}")
    print(f"ASP Verified Components: {result.verification_report['asp_verified_components']}")
    print(f"Verification Rate: {result.verification_report['verification_rate']:.1%}")
    print(f"Average Confidence: {result.verification_report['average_confidence']:.2f}")
    
    print(f"\n✅ FINAL VERIFIED COMPONENTS:")
    for i, comp in enumerate(result.final_verified_components[:3], 1):
        print(f"  {i}. {comp['name']} (ID: {comp['id']})")
        print(f"     Final Confidence: {comp['final_confidence']:.2f}")
        print(f"     AI-MAC Score: {comp['similarity_score']:.2f}")
        print(f"     ASP Confidence: {comp['asp_confidence']:.2f}")
        print(f"     Status: {comp['verification_status']}")
    
    return result

if __name__ == "__main__":
    demonstrate_correct_architecture()
