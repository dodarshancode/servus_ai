"""
Matrix-Based Verification Layer for Component Recommendations
Integrates the numeric matching matrix as a constraint verification system
"""

import pandas as pd
import numpy as np
import json
import logging
from typing import List, Dict, Any, Tuple, Optional, Set
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)

@dataclass
class VerificationResult:
    """Result of matrix-based verification"""
    component_id: str
    process_ids: List[str]
    is_valid: bool
    confidence_score: float
    matrix_matches: List[Tuple[int, str]]  # (modular_element_id, process_name)
    violations: List[str]

class MatchingMatrixVerifier:
    """
    Verification layer using the numeric matching matrix to validate
    component-process compatibility from similarity search results
    """
    
    def __init__(self, matrix_path: str):
        """Initialize with the matching matrix CSV file"""
        self.matrix_path = matrix_path
        self.matrix_df = None
        self.process_mapping = {}
        self.modular_element_mapping = {}
        self.load_matrix()
        
    def load_matrix(self):
        """Load and parse the matching matrix"""
        try:
            # Load the matrix CSV
            self.matrix_df = pd.read_csv(self.matrix_path)
            
            # Extract process names from header row (row 0, columns 1+)
            process_headers = self.matrix_df.iloc[0, 1:].values  # Skip first column
            # Extract process IDs from second row (row 1, columns 1+)
            process_ids = self.matrix_df.iloc[1, 1:].values     # Process IDs
            
            # Create process mapping (ID -> Name), filtering out NaN, empty values, and "Unnamed" columns
            for i, (proc_id, proc_name) in enumerate(zip(process_ids, process_headers)):
                if (pd.notna(proc_id) and pd.notna(proc_name) and 
                    str(proc_id).strip() != '' and str(proc_name).strip() != '' and
                    not str(proc_name).startswith('Unnamed') and
                    str(proc_id).isdigit()):  # Ensure process ID is numeric
                    self.process_mapping[str(proc_id)] = str(proc_name)
            
            # Extract modular elements (rows 3+ are the actual data, skip row 2 which is "modular elements")
            matrix_data = self.matrix_df.iloc[3:].reset_index(drop=True)
            
            # Create modular element mapping
            for idx, row in matrix_data.iterrows():
                modular_id = idx + 1  # 1-indexed modular elements
                self.modular_element_mapping[modular_id] = {
                    'processes': [],
                    'matrix_row': row[1:].values  # Skip first column
                }
                
                # Find which processes this modular element supports
                for col_idx, value in enumerate(row[1:].values):
                    if pd.notna(value) and str(value).strip() == '1':
                        process_id = process_ids[col_idx]
                        if pd.notna(process_id):
                            self.modular_element_mapping[modular_id]['processes'].append(str(process_id))
            
            logger.info(f"Loaded matching matrix with {len(self.process_mapping)} processes and {len(self.modular_element_mapping)} modular elements")
            
        except Exception as e:
            logger.error(f"Failed to load matching matrix: {e}")
            raise
    
    def map_component_to_modular_element(self, component: Dict[str, Any]) -> Optional[int]:
        """
        Map a component from similarity search to a modular element in the matrix
        This is a heuristic mapping based on component properties
        """
        component_name = component.get('name', '').lower()
        component_category = component.get('category', '').lower()
        component_id = component.get('id', '')
        
        # Heuristic mapping rules based on component analysis
        mapping_rules = {
            # Robot-related components
            'robot': [1, 2, 4, 6, 10, 12, 17, 19],  # Modular elements that handle robot operations
            'kuka': [1, 2, 4, 6, 10, 12, 17, 19],
            
            # PLC and control components  
            'plc': [1, 4, 5, 6, 10, 11, 12, 15, 17, 18, 19],
            'siemens': [1, 4, 5, 6, 10, 11, 12, 15, 17, 18, 19],
            'cpu': [1, 4, 5, 6, 10, 11, 12, 15, 17, 18, 19],
            
            # Vision and camera systems
            'vision': [3, 7, 9, 11, 13, 14, 16],
            'camera': [3, 7, 9, 11, 13, 14, 16],
            'sensopart': [3, 7, 9, 11, 13, 14, 16],
            
            # Testing systems
            'test': [5, 8, 11, 15, 16, 18],
            'testing': [5, 8, 11, 15, 16, 18],
            
            # Printing systems
            'print': [3, 9, 16],
            'label': [1, 2, 3, 4, 6, 9, 10, 12, 16, 17, 19],
            'topex': [3, 9, 16],
        }
        
        # Find best matching modular element
        candidate_elements = set()
        
        for keyword, elements in mapping_rules.items():
            if (keyword in component_name or 
                keyword in component_category or 
                keyword in component_id.lower()):
                candidate_elements.update(elements)
        
        # If multiple candidates, return the first one (could be enhanced with more sophisticated logic)
        if candidate_elements:
            return min(candidate_elements)
        
        # Default fallback - return None if no mapping found
        return None
    
    def verify_component_process_compatibility(self, 
                                             component: Dict[str, Any], 
                                             target_processes: List[str]) -> VerificationResult:
        """
        Verify if a component can support the required processes using the matrix
        """
        component_id = component.get('id', 'unknown')
        
        # PRODUCTION FIX: Robust type checking for target_processes
        if target_processes is None:
            target_processes = ['100000']
        elif not isinstance(target_processes, (list, tuple)):
            # Handle single values (int, str, etc.)
            target_processes = [str(target_processes)] if target_processes else ['100000']
        else:
            # Handle list/tuple of values, convert all to strings
            target_processes = [str(p) for p in target_processes if p is not None]
        
        # Map component to modular element
        modular_element_id = self.map_component_to_modular_element(component)
        
        if modular_element_id is None:
            return VerificationResult(
                component_id=component_id,
                process_ids=target_processes,
                is_valid=False,
                confidence_score=0.0,
                matrix_matches=[],
                violations=[f"No modular element mapping found for component {component_id}"]
            )
        
        # Get supported processes for this modular element
        supported_processes = self.modular_element_mapping[modular_element_id]['processes']
        
        # Check compatibility
        violations = []
        matrix_matches = []
        valid_processes = []
        
        for process_id in target_processes:
            if process_id in supported_processes:
                process_name = self.process_mapping.get(process_id, f"Process {process_id}")
                matrix_matches.append((modular_element_id, process_name))
                valid_processes.append(process_id)
            else:
                process_name = self.process_mapping.get(process_id, f"Process {process_id}")
                violations.append(f"Modular element {modular_element_id} cannot support process {process_name} ({process_id})")
        
        # Calculate confidence score
        if target_processes:
            confidence_score = len(valid_processes) / len(target_processes)
        else:
            confidence_score = 0.0
        
        is_valid = len(violations) == 0 and confidence_score > 0.5
        
        return VerificationResult(
            component_id=component_id,
            process_ids=target_processes,
            is_valid=is_valid,
            confidence_score=confidence_score,
            matrix_matches=matrix_matches,
            violations=violations
        )
    
    def batch_verify_recommendations(self, 
                                   recommendations: List[Dict[str, Any]], 
                                   target_processes: List[str]) -> List[VerificationResult]:
        """
        Verify multiple recommendations against target processes
        """
        # PRODUCTION FIX: Robust type checking for target_processes
        if target_processes is None:
            target_processes = ['100000']
        elif not isinstance(target_processes, (list, tuple)):
            # Handle single values (int, str, etc.)
            target_processes = [str(target_processes)] if target_processes else ['100000']
        else:
            # Handle list/tuple of values, convert all to strings
            target_processes = [str(p) for p in target_processes if p is not None]
        
        results = []
        
        for component in recommendations:
            verification = self.verify_component_process_compatibility(component, target_processes)
            results.append(verification)
        
        return results
    
    def filter_valid_recommendations(self, 
                                   recommendations: List[Dict[str, Any]], 
                                   target_processes: List[str],
                                   min_confidence: float = 0.7) -> List[Dict[str, Any]]:
        """
        Filter recommendations to only include those that pass matrix verification
        """
        # PRODUCTION FIX: Robust type checking for target_processes
        if target_processes is None:
            target_processes = ['100000']
        elif not isinstance(target_processes, (list, tuple)):
            # Handle single values (int, str, etc.)
            target_processes = [str(target_processes)]
        else:
            # Handle list/tuple of values, convert all to strings
            target_processes = [str(p) for p in target_processes if p is not None]
        
        verified_results = self.batch_verify_recommendations(recommendations, target_processes)
        
        valid_recommendations = []
        for rec, verification in zip(recommendations, verified_results):
            if verification.is_valid and verification.confidence_score >= min_confidence:
                # Add verification metadata to recommendation
                rec['verification'] = {
                    'confidence_score': verification.confidence_score,
                    'matrix_matches': verification.matrix_matches,
                    'verified': True
                }
                valid_recommendations.append(rec)
            else:
                # Add verification failure info
                rec['verification'] = {
                    'confidence_score': verification.confidence_score,
                    'violations': verification.violations,
                    'verified': False
                }
        
        logger.info(f"Matrix verification: {len(valid_recommendations)}/{len(recommendations)} recommendations passed")
        
        return valid_recommendations
    
    def get_process_requirements(self, process_ids: List[str]) -> Dict[str, Any]:
        """
        Get the modular elements required for a set of processes
        """
        # PRODUCTION FIX: Robust type checking for process_ids
        if process_ids is None:
            process_ids = ['100000']
        elif not isinstance(process_ids, (list, tuple)):
            # Handle single values (int, str, etc.)
            process_ids = [str(process_ids)]
        else:
            # Handle list/tuple of values, convert all to strings
            process_ids = [str(p) for p in process_ids if p is not None]
        
        required_elements = set()
        process_details = {}
        
        for process_id in process_ids:
            process_name = self.process_mapping.get(process_id, f"Process {process_id}")
            process_details[process_id] = {
                'name': process_name,
                'supporting_elements': []
            }
            
            # Find modular elements that support this process
            for element_id, element_data in self.modular_element_mapping.items():
                if process_id in element_data['processes']:
                    required_elements.add(element_id)
                    process_details[process_id]['supporting_elements'].append(element_id)
        
        return {
            'required_modular_elements': list(required_elements),
            'process_details': process_details,
            'total_processes': len(process_ids),
            'coverage_percentage': len(required_elements) / len(self.modular_element_mapping) * 100
        }
    
    def generate_verification_report(self, 
                                   verification_results: List[VerificationResult]) -> Dict[str, Any]:
        """
        Generate a comprehensive verification report
        """
        total_components = len(verification_results)
        valid_components = sum(1 for r in verification_results if r.is_valid)
        
        avg_confidence = np.mean([r.confidence_score for r in verification_results])
        
        violations_summary = {}
        for result in verification_results:
            for violation in result.violations:
                violations_summary[violation] = violations_summary.get(violation, 0) + 1
        
        return {
            'summary': {
                'total_components_verified': total_components,
                'valid_components': valid_components,
                'validation_rate': valid_components / total_components if total_components > 0 else 0,
                'average_confidence': avg_confidence
            },
            'violations': violations_summary,
            'detailed_results': [
                {
                    'component_id': r.component_id,
                    'is_valid': r.is_valid,
                    'confidence_score': r.confidence_score,
                    'matrix_matches': r.matrix_matches,
                    'violations': r.violations
                }
                for r in verification_results
            ]
        }
    
    def extract_processes_from_query(self, query: str) -> List[str]:
        """
        Extract relevant process IDs from user query
        This is a heuristic approach - could be enhanced with NLP
        """
        query_lower = query.lower()
        relevant_processes = []
        
        # Process keyword mapping
        process_keywords = {
            '100000': ['apply label', 'labeling', 'label application'],
            '100001': ['print', 'printing', 'label print', 'provide label'],
            '100002': ['pick up', 'grab', 'manipulate', 'handle', 'robot'],
            '100003': ['offset', 'determine offset', 'position detection'],
            '100004': ['correct position', 'position correction', 'alignment'],
            '100005': ['apply label', 'label application'],
            '100006': ['read dmc', 'dmc code', 'barcode', 'code reading'],
            '100007': ['insert', 'plug-in', 'component insertion'],
            '100008': ['check component', 'inspection', 'quality check'],
            '100009': ['coding pin', 'pin control'],
            '100010': ['divider control'],
            '100011': ['static testing', 'static test'],
            '100012': ['dynamic testing', 'dynamic test'],
            '100013': ['isolation test', 'isolation testing'],
            '100014': ['test indicators', 'print test'],
            '100015': ['palletizing', 'pallet', 'stacking']
        }
        
        for process_id, keywords in process_keywords.items():
            for keyword in keywords:
                if keyword in query_lower:
                    relevant_processes.append(process_id)
                    break
        
        # If no specific processes found, default to main labeling process
        if not relevant_processes:
            relevant_processes = ['100000']  # Apply label main process
        
        # Ensure we always return a list of strings
        return list(set(relevant_processes))


class IntegratedRecommendationSystem:
    """
    Integrated system that combines similarity search with matrix verification
    """
    
    def __init__(self, 
                 matrix_path: str,
                 similarity_search_system=None):
        """Initialize the integrated system"""
        self.matrix_verifier = MatchingMatrixVerifier(matrix_path)
        self.similarity_system = similarity_search_system
        
        # Load component mappings
        self.load_component_mappings()
        
    def load_component_mappings(self):
        """Load component database for mapping between systems"""
        try:
            with open('/Users/darshann/Documents/servus_ai/component_database.json', 'r') as f:
                self.component_db = json.load(f)
            logger.info("Loaded component database for mapping")
        except Exception as e:
            logger.warning(f"Could not load component database: {e}")
            self.component_db = {}
    
    def extract_processes_from_query(self, query: str) -> List[str]:
        """
        Extract relevant process IDs from user query
        This is a heuristic approach - could be enhanced with NLP
        """
        query_lower = query.lower()
        relevant_processes = []
        
        # Process keyword mapping
        process_keywords = {
            '100000': ['apply label', 'labeling', 'label application'],
            '100001': ['print', 'printing', 'label print', 'provide label'],
            '100002': ['pick up', 'grab', 'manipulate', 'handle', 'robot'],
            '100003': ['offset', 'determine offset', 'position detection'],
            '100004': ['correct position', 'position correction', 'alignment'],
            '100005': ['apply label', 'label application'],
            '100006': ['read dmc', 'dmc code', 'barcode', 'code reading'],
            '100007': ['insert', 'plug-in', 'component insertion'],
            '100008': ['check component', 'inspection', 'quality check'],
            '100009': ['coding pin', 'pin control'],
            '100010': ['divider control'],
            '100011': ['static testing', 'static test'],
            '100012': ['dynamic testing', 'dynamic test'],
            '100013': ['isolation test', 'isolation testing'],
            '100014': ['test indicators', 'print test'],
            '100015': ['palletizing', 'pallet', 'stacking']
        }
        
        for process_id, keywords in process_keywords.items():
            for keyword in keywords:
                if keyword in query_lower:
                    relevant_processes.append(process_id)
                    break
        
        # If no specific processes found, default to main labeling process
        if not relevant_processes:
            relevant_processes = ['100000']  # Apply label main process
        
        # Ensure we always return a list of strings
        return list(set(relevant_processes))
    
    def get_recommendations_with_verification(self, 
                                            query: str, 
                                            top_k: int = 10,
                                            min_confidence: float = 0.7) -> Dict[str, Any]:
        """
        Get component recommendations using similarity search and verify with matrix
        """
        # Extract target processes from query
        target_processes = self.extract_processes_from_query(query)
        
        # Get similarity search results (if AI-MAC system is available)
        similarity_results = []
        if self.similarity_system:
            try:
                similarity_results = self.similarity_system.search(query, top_k=top_k * 2)  # Get more for filtering
            except Exception as e:
                logger.warning(f"Similarity search failed: {e}")
        
        # If no similarity system, use component database directly
        if not similarity_results:
            similarity_results = self._fallback_component_search(query, top_k * 2)
        
        # Convert similarity results to component format for verification
        components_for_verification = []
        for result in similarity_results:
            if hasattr(result, 'metadata'):
                component = result.metadata
            else:
                component = result
            components_for_verification.append(component)
        
        # Verify recommendations using matrix
        verified_components = self.matrix_verifier.filter_valid_recommendations(
            components_for_verification, 
            target_processes, 
            min_confidence
        )
        
        # Generate verification report
        verification_results = self.matrix_verifier.batch_verify_recommendations(
            components_for_verification, 
            target_processes
        )
        verification_report = self.matrix_verifier.generate_verification_report(verification_results)
        
        # Get process requirements
        process_requirements = self.matrix_verifier.get_process_requirements(target_processes)
        
        return {
            'query': query,
            'target_processes': target_processes,
            'process_names': [self.matrix_verifier.process_mapping.get(pid, f"Process {pid}") for pid in target_processes],
            'similarity_results': len(similarity_results),
            'verified_recommendations': verified_components[:top_k],
            'verification_report': verification_report,
            'process_requirements': process_requirements,
            'matrix_constraints_applied': True
        }
    
    def _fallback_component_search(self, query: str, top_k: int) -> List[Dict[str, Any]]:
        """
        Fallback component search using simple keyword matching
        """
        components = []
        query_lower = query.lower()
        
        # Search through component database
        for category, items in self.component_db.items():
            if isinstance(items, list):
                for item in items:
                    if isinstance(item, dict):
                        # Simple keyword matching
                        searchable_text = (
                            item.get('name', '') + ' ' +
                            item.get('category', '') + ' ' +
                            item.get('manufacturer', '') + ' ' +
                            ' '.join(item.get('use_cases', [])) + ' ' +
                            item.get('description', '')
                        ).lower()
                        
                        if any(word in searchable_text for word in query_lower.split()):
                            components.append(item)
        
        return components[:top_k]
    
    def recommend_complete_solution(self, 
                                  query: str, 
                                  include_dependencies: bool = True) -> Dict[str, Any]:
        """
        Recommend a complete solution including all necessary components
        """
        # Get initial recommendations
        initial_results = self.get_recommendations_with_verification(query)
        
        if not include_dependencies:
            return initial_results
        
        # Get process requirements
        target_processes = initial_results['target_processes']
        process_requirements = initial_results['process_requirements']
        
        # Find additional components needed for complete coverage
        required_elements = process_requirements['required_modular_elements']
        current_elements = set()
        
        # Map verified components to modular elements
        for component in initial_results['verified_recommendations']:
            element_id = self.matrix_verifier.map_component_to_modular_element(component)
            if element_id:
                current_elements.add(element_id)
        
        # Find missing elements
        missing_elements = set(required_elements) - current_elements
        
        # Search for components to fill missing elements
        additional_components = []
        for element_id in missing_elements:
            # This is a simplified approach - could be enhanced
            element_processes = self.matrix_verifier.modular_element_mapping[element_id]['processes']
            if element_processes:
                # Search for components that might fill this element
                process_name = self.matrix_verifier.process_mapping.get(element_processes[0], '')
                additional_search = self._fallback_component_search(process_name, 3)
                
                for comp in additional_search:
                    # Ensure element_processes is always a list
                    if not isinstance(element_processes, list):
                        element_processes = [str(element_processes)] if element_processes else ['100000']
                    else:
                        element_processes = [str(p) for p in element_processes]
                    
                    verification = self.matrix_verifier.verify_component_process_compatibility(comp, element_processes)
                    if verification.is_valid:
                        comp['verification'] = {
                            'confidence_score': verification.confidence_score,
                            'matrix_matches': verification.matrix_matches,
                            'verified': True,
                            'fills_missing_element': element_id
                        }
                        additional_components.append(comp)
                        break
        
        return {
            **initial_results,
            'additional_components': additional_components,
            'missing_elements': list(missing_elements),
            'coverage_analysis': {
                'required_elements': len(required_elements),
                'covered_elements': len(current_elements),
                'coverage_percentage': len(current_elements) / len(required_elements) * 100 if required_elements else 100
            }
        }


def demo_integrated_system():
    """Demonstrate the integrated recommendation system"""
    print("\n" + "="*80)
    print("INTEGRATED RECOMMENDATION SYSTEM - MATRIX VERIFICATION DEMO")
    print("="*80)
    
    # Initialize the integrated system
    matrix_path = "/Users/darshann/Documents/servus_ai/numeric_matrix_original_headers.csv"
    system = IntegratedRecommendationSystem(matrix_path)
    
    # Test queries
    test_queries = [
        "KUKA robot for label application",
        "SIEMENS PLC for automation control",
        "vision system for offset detection",
        "testing equipment for quality control",
        "complete labeling solution"
    ]
    
    for query in test_queries:
        print(f"\n🔍 Query: '{query}'")
        print("-" * 60)
        
        try:
            results = system.recommend_complete_solution(query)
            
            print(f"Target Processes: {', '.join(results['process_names'])}")
            print(f"Verified Recommendations: {len(results['verified_recommendations'])}")
            print(f"Validation Rate: {results['verification_report']['summary']['validation_rate']:.1%}")
            print(f"Coverage: {results['coverage_analysis']['coverage_percentage']:.1f}%")
            
            # Show top recommendations
            for i, comp in enumerate(results['verified_recommendations'][:3]):
                verification = comp.get('verification', {})
                print(f"  {i+1}. {comp.get('name', 'Unknown')} (Confidence: {verification.get('confidence_score', 0):.2f})")
            
        except Exception as e:
            print(f"❌ Error processing query: {e}")
    
    print(f"\n✅ Demo completed successfully!")


if __name__ == "__main__":
    demo_integrated_system()
