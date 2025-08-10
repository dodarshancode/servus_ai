"""
Integrated Pipeline: Similarity Search + Matrix Verification
Combines the AI-MAC similarity search with matrix-based constraint verification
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
from matrix_verification import IntegratedRecommendationSystem, MatchingMatrixVerifier

# Setup logger before AI-MAC imports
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
class PipelineResult:
    """Unified result from the integrated pipeline"""
    query: str
    similarity_recommendations: List[Dict[str, Any]]
    matrix_verification: List[Dict[str, Any]]  # Fixed attribute name to match test expectations
    asp_solutions: List[Dict[str, Any]]
    final_recommendation: Dict[str, Any]
    verification_report: Dict[str, Any]
    confidence_score: float

class UnifiedProductionAssistant:
    """
    Unified assistant that combines:
    1. Original ASP-based configuration solving (app.py)
    2. AI-MAC similarity search system
    3. Matrix-based verification layer
    """
    
    def __init__(self, 
                 data_file: str = 'dehn_production_data.json',
                 matrix_file: str = 'numeric_matrix_original_headers.csv'):
        """Initialize all subsystems"""
        
        # Initialize original ASP system
        self.asp_assistant = ProductionEquipmentAssistant(data_file)
        
        # Initialize matrix verification
        self.matrix_verifier = MatchingMatrixVerifier(matrix_file)
        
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
        
        # Initialize integrated recommendation system
        self.integrated_system = IntegratedRecommendationSystem(
            matrix_file, 
            self.similarity_engine
        )
        
        logger.info("Unified Production Assistant initialized")
    
    def _sanitize_process_list(self, target_processes) -> List[str]:
        """Helper method to ensure process IDs are always a list of strings"""
        if target_processes is None:
            return ['100000']
        elif not isinstance(target_processes, (list, tuple)):
            # Handle single values (int, str, etc.)
            return [str(target_processes)]
        else:
            # Handle list/tuple of values, convert all to strings
            return [str(p) for p in target_processes if p is not None]
    
    def process_query(self, 
                     query: str, 
                     top_k: int = 10,
                     use_asp_solver: bool = True,
                     min_matrix_confidence: float = 0.7) -> PipelineResult:
        """
        Process a user query through the complete integrated pipeline
        """
        logger.info(f"Processing query: '{query}'")
        
        # Step 1: Get similarity-based recommendations with matrix verification
        similarity_results = self.integrated_system.recommend_complete_solution(
            query, include_dependencies=True
        )
        
        # Step 2: Extract verified components
        verified_components = similarity_results['verified_recommendations']
        
        # Step 3: If ASP solver is enabled, get ASP-based solutions
        asp_solutions = []
        if use_asp_solver:
            try:
                # Convert query to UserRequirement format
                user_req = self._query_to_user_requirement(query, similarity_results['target_processes'])
                asp_solutions = self.asp_assistant.solve_configuration(user_req, max_solutions=5)
                logger.info(f"ASP solver found {len(asp_solutions)} solutions")
            except Exception as e:
                logger.warning(f"ASP solver failed: {e}")
        
        # Step 4: Combine and rank all recommendations
        final_recommendation = self._combine_recommendations(
            verified_components, 
            asp_solutions, 
            similarity_results
        )
        
        # Step 5: Calculate overall confidence
        confidence_score = self._calculate_pipeline_confidence(
            similarity_results, 
            verified_components, 
            asp_solutions
        )
        
        return PipelineResult(
            query=query,
            similarity_recommendations=similarity_results.get('verified_recommendations', []),
            matrix_verification=verified_components,
            asp_solutions=asp_solutions,
            final_recommendation=final_recommendation,
            verification_report=similarity_results.get('verification_report', {}),
            confidence_score=confidence_score
        )
    
    def _query_to_user_requirement(self, query: str, target_processes: List[str]) -> UserRequirement:
        """Convert query and processes to UserRequirement for ASP solver"""
        query_lower = query.lower()
        
        # PRODUCTION FIX: Use helper method for robust type checking
        target_processes = self._sanitize_process_list(target_processes)
        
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
        
        # Extract boundary conditions
        boundary_conditions = {}
        if 'automation' in query_lower:
            boundary_conditions['automation_level'] = 'Full automation'
        if 'label' in query_lower:
            boundary_conditions['label_size'] = '50x30'  # Default from solution library
        
        return UserRequirement(
            process_type='Main process',
            feature_requirements=feature_requirements,
            boundary_conditions=boundary_conditions,
            performance_criteria={'accuracy': 0.95},
            budget_constraint=None
        )
    
    def _combine_recommendations(self, 
                               verified_components: List[Dict[str, Any]],
                               asp_solutions: List[Dict[str, Any]],
                               similarity_results: Dict[str, Any]) -> Dict[str, Any]:
        """
        Combine recommendations from different sources into a final recommendation
        Uses matrix mapping to validate and filter ASP recommendations
        """
        # Start with matrix-verified components as the base
        final_components = verified_components.copy()
        
        # Process ASP components through matrix verification
        existing_ids = {comp.get('id', '') for comp in final_components}
        asp_components_processed = []
        unmapped_components = []
        
        # PRODUCTION FIX: Use helper method for robust type checking
        target_processes = self._sanitize_process_list(similarity_results.get('target_processes', ['100000']))
        
        for asp_solution in asp_solutions:
            for comp_id in asp_solution.get('selected_components', []):
                if comp_id not in existing_ids:
                    # Find component details
                    component_details = self._find_component_by_id(comp_id)
                    if component_details:
                        component_details['source'] = 'asp_solver'
                        component_details['asp_score'] = asp_solution.get('score', 0)
                        
                        # Verify ASP component through matrix
                        verification = self.matrix_verifier.verify_component_process_compatibility(
                            component_details, target_processes
                        )
                        
                        component_details['verification'] = {
                            'verified': verification.is_valid,
                            'confidence_score': verification.confidence_score,
                            'matrix_matches': verification.matrix_matches,
                            'violations': verification.violations
                        }
                        
                        if verification.is_valid:
                            # Matrix-verified ASP component
                            asp_components_processed.append(component_details)
                        else:
                            # ASP component not mapped in matrix - handle gracefully
                            component_details['matrix_status'] = 'unmapped'
                            component_details['note'] = 'No matrix mapping found - probable recommendation based on ASP solving'
                            unmapped_components.append(component_details)
                        
                        existing_ids.add(comp_id)
        
        # Add verified ASP components to final list
        final_components.extend(asp_components_processed)
        
        # Calculate combined score for final recommendation
        total_score = 0
        component_count = len(final_components)
        
        for comp in final_components:
            verification = comp.get('verification', {})
            matrix_score = verification.get('confidence_score', 0) * 0.4
            asp_score = comp.get('asp_score', 0) * 0.3
            similarity_score = comp.get('similarity_score', 0.5) * 0.3
            
            comp['combined_score'] = matrix_score + asp_score + similarity_score
            total_score += comp['combined_score']
        
        # Sort by combined score
        final_components.sort(key=lambda x: x.get('combined_score', 0), reverse=True)
        
        return {
        'components': final_components[:10],  # Top 10 verified components
        'unmapped_components': unmapped_components,  # ASP components without matrix mapping
        'total_score': total_score,
        'average_score': total_score / component_count if component_count > 0 else 0,
        'coverage_analysis': {
            'required_elements': similarity_results.get('coverage_analysis', {}).get('required_elements', []),
            'covered_elements': similarity_results.get('coverage_analysis', {}).get('covered_elements', 0),
            'coverage_percentage': similarity_results.get('coverage_analysis', {}).get('coverage_percentage', 0),
            'process_details': similarity_results.get('coverage_analysis', {}).get('process_details', {})
        },
        'recommendation_method': 'integrated_pipeline_with_matrix_validation',
        'matrix_filtering_applied': True
    }
    def _find_component_by_id(self, component_id: str) -> Optional[Dict[str, Any]]:
        """Find component details by ID from the component database"""
        # Search through building blocks
        for block in self.asp_assistant.building_blocks:
            if block.serial_number == component_id:
                return {
                    'id': block.serial_number,
                    'name': block.component_name,
                    'category': block.category,
                    'manufacturer': block.manufacturer,
                    'type': block.component_type,
                    'properties': block.properties
                }
        
        # Search through component database
        for category, items in self.integrated_system.component_db.items():
            if isinstance(items, list):
                for item in items:
                    if isinstance(item, dict) and item.get('id') == component_id:
                        return item
        
        return None
    
    def _calculate_pipeline_confidence(self, 
                                     similarity_results: Dict[str, Any],
                                     verified_components: List[Dict[str, Any]],
                                     asp_solutions: List[Dict[str, Any]]) -> float:
        """Calculate overall confidence in the pipeline results"""
        
        # Matrix verification confidence
        verification_report = similarity_results.get('verification_report', {})
        matrix_confidence = verification_report.get('summary', {}).get('validation_rate', 0)
        
        # Coverage confidence
        coverage_analysis = similarity_results.get('coverage_analysis', {})
        coverage_confidence = coverage_analysis.get('coverage_percentage', 0) / 100
        
        # ASP solver confidence (if available)
        asp_confidence = 0.8 if asp_solutions else 0.5
        
        # Component availability confidence
        component_confidence = min(len(verified_components) / 5, 1.0)  # Normalize to max 5 components
        
        # Weighted combination
        overall_confidence = (
            matrix_confidence * 0.3 +
            coverage_confidence * 0.25 +
            asp_confidence * 0.25 +
            component_confidence * 0.2
        )
        
        return min(overall_confidence, 1.0)
    
    def generate_comprehensive_report(self, result: PipelineResult) -> str:
        """Generate a comprehensive report of the pipeline results"""
        
        report = f"""
# Production Equipment Recommendation Report

## Query Analysis
- **User Query**: {result.query}
- **Overall Confidence**: {result.confidence_score:.1%}
- **Pipeline Method**: Integrated Similarity Search + Matrix Verification + ASP Solving

## Process Analysis
Target Processes Identified:
"""
        
        # Add process details - handle both list and integer cases
        required_elements = result.final_recommendation.get('coverage_analysis', {}).get('required_elements', [])
        
        # PRODUCTION FIX: Handle case where required_elements might be an integer
        if isinstance(required_elements, int):
            # If it's an integer, it represents a count - use target processes instead
            process_list = result.final_recommendation.get('coverage_analysis', {}).get('process_details', {}).keys()
            if not process_list:
                # Fallback to extracting from query
                process_list = self.matrix_verifier.extract_processes_from_query(result.query)
        elif isinstance(required_elements, (list, tuple)):
            process_list = required_elements
        else:
            process_list = ['100000']  # Default fallback
        
        for i, process_id in enumerate(process_list):
            process_name = self.matrix_verifier.process_mapping.get(str(process_id), f"Process {process_id}")
            report += f"- **Process {process_id}**: {process_name}\n"
        
        report += f"""
## Matrix Verification Results
- **Validation Rate**: {result.verification_report.get('summary', {}).get('validation_rate', 0):.1%}
- **Components Verified**: {result.verification_report.get('summary', {}).get('valid_components', 0)}/{result.verification_report.get('summary', {}).get('total_components_verified', 0)}
- **Average Confidence**: {result.verification_report.get('summary', {}).get('average_confidence', 0):.2f}

## Recommended Components
"""
        
        # Add component recommendations
        for i, comp in enumerate(result.final_recommendation['components'][:5]):
            verification = comp.get('verification', {})
            report += f"""
### {i+1}. {comp.get('name', 'Unknown Component')}
- **ID**: {comp.get('id', 'N/A')}
- **Category**: {comp.get('category', 'N/A')}
- **Manufacturer**: {comp.get('manufacturer', 'N/A')}
- **Source**: {comp.get('source', 'similarity_search')}
- **Matrix Confidence**: {verification.get('confidence_score', 0):.2f}
- **Combined Score**: {comp.get('combined_score', 0):.2f}
- **Verified**: {'✅' if verification.get('verified', False) else '❌'}
"""
        
        # Add unmapped components section if any exist
        unmapped_components = result.final_recommendation.get('unmapped_components', [])
        if unmapped_components:
            report += f"""
## Unmapped Components (No Matrix History)
*These components were suggested by ASP solving but have no matrix mapping history:*
"""
            for i, comp in enumerate(unmapped_components[:3]):
                report += f"""
### {i+1}. {comp.get('name', 'Unknown Component')} ⚠️
- **ID**: {comp.get('id', 'N/A')}
- **Category**: {comp.get('category', 'N/A')}
- **Manufacturer**: {comp.get('manufacturer', 'N/A')}
- **Status**: {comp.get('matrix_status', 'unmapped')}
- **Note**: {comp.get('note', 'No matrix mapping found')}
- **ASP Score**: {comp.get('asp_score', 0):.2f}
"""
        
        report += f"""
## Coverage Analysis
- **Required Elements**: {result.final_recommendation.get('coverage_analysis', {}).get('required_elements', 0)}
- **Covered Elements**: {result.final_recommendation.get('coverage_analysis', {}).get('covered_elements', 0)}
- **Coverage Percentage**: {result.final_recommendation.get('coverage_analysis', {}).get('coverage_percentage', 0):.1f}%

## System Integration Status
- **Similarity Search**: {'✅ Active' if AI_MAC_AVAILABLE and self.similarity_engine else '❌ Limited'}
- **Matrix Verification**: ✅ Active
- **ASP Solver**: {'✅ Active' if result.asp_solutions else '❌ Inactive'}

---
*Generated by Unified Production Assistant - Matrix Verification Pipeline*
"""
        
        return report


def main():
    """Main function to run the integrated pipeline"""
    print("🏭 Unified Production Equipment Assistant")
    print("=" * 60)
    print("Integrating Similarity Search + Matrix Verification + ASP Solving")
    print()
    
    try:
        # Initialize the unified system
        assistant = UnifiedProductionAssistant()
        
        # Interactive query processing
        while True:
            print("\n" + "-" * 60)
            query = input("Enter your equipment query (or 'quit' to exit): ").strip()
            
            if query.lower() in ['quit', 'exit', 'q']:
                break
            
            if not query:
                continue
            
            print(f"\n🔍 Processing: '{query}'")
            print("=" * 40)
            
            try:
                # Process through integrated pipeline
                result = assistant.process_query(query, top_k=10)
                
                # Generate and display report
                report = assistant.generate_comprehensive_report(result)
                print(report)
                
                # Ask if user wants detailed verification info
                show_details = input("\nShow detailed verification results? (y/n): ").strip().lower()
                if show_details == 'y':
                    print("\n## Detailed Verification Results")
                    for detail in result.verification_report.get('detailed_results', []):
                        print(f"- **{detail['component_id']}**: {detail['confidence_score']:.2f} confidence")
                        if detail['violations']:
                            for violation in detail['violations']:
                                print(f"  ⚠️  {violation}")
                
            except Exception as e:
                logger.error(f"Error processing query: {e}")
                print(f"❌ Error: {e}")
    
    except Exception as e:
        logger.error(f"System initialization failed: {e}")
        print(f"❌ System Error: {e}")
        return
    
    print("\n👋 Thank you for using the Unified Production Assistant!")


if __name__ == "__main__":
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    main()
