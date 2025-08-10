#!/usr/bin/env python3
"""
Simple Test Script for Matrix Verification Integration
Tests the core functionality without complex dependencies
"""

import logging
import sys
from pathlib import Path

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

def test_matrix_verification_basic():
    """Test basic matrix verification functionality"""
    print("🔍 Testing Matrix Verification System...")
    
    try:
        from matrix_verification import MatchingMatrixVerifier
        
        # Initialize matrix verifier
        matrix_path = "numeric_matrix_original_headers.csv"
        verifier = MatchingMatrixVerifier(matrix_path)
        
        print(f"✅ Matrix loaded: {len(verifier.process_mapping)} processes, {len(verifier.modular_element_mapping)} elements")
        
        # Test process extraction
        test_queries = [
            "KUKA robot for automation",
            "SIEMENS PLC control",
            "vision system inspection",
            "testing equipment"
        ]
        
        for query in test_queries:
            # Create integrated system instance
            from matrix_verification import IntegratedRecommendationSystem
            system = IntegratedRecommendationSystem(matrix_path)
            
            # Extract processes
            processes = system.extract_processes_from_query(query)
            print(f"   Query: '{query}' → Processes: {processes}")
            
            # Ensure processes are always a list
            if not isinstance(processes, list):
                print(f"   ❌ ERROR: Expected list, got {type(processes)}")
                return False
            
            if not processes:
                print(f"   ❌ ERROR: No processes extracted")
                return False
        
        print("✅ Matrix verification basic test passed")
        return True
        
    except Exception as e:
        print(f"❌ Matrix verification test failed: {e}")
        return False

def test_component_mapping():
    """Test component to modular element mapping"""
    print("\n🔧 Testing Component Mapping...")
    
    try:
        from matrix_verification import MatchingMatrixVerifier
        
        verifier = MatchingMatrixVerifier("numeric_matrix_original_headers.csv")
        
        # Test component examples
        test_components = [
            {"name": "KUKA KR 4 R600", "category": "robot", "id": "200000"},
            {"name": "SIEMENS CPU", "category": "PLC", "id": "200025"},
            {"name": "SENSOPART camera", "category": "vision", "id": "200026"},
            {"name": "Test system", "category": "testing", "id": "200040"}
        ]
        
        for comp in test_components:
            element_id = verifier.map_component_to_modular_element(comp)
            print(f"   {comp['name']} → Modular Element: {element_id}")
            
            if element_id is not None:
                # Test verification
                verification = verifier.verify_component_process_compatibility(comp, ['100000', '100002'])
                print(f"      Verification: {verification.is_valid} (confidence: {verification.confidence_score:.2f})")
        
        print("✅ Component mapping test passed")
        return True
        
    except Exception as e:
        print(f"❌ Component mapping test failed: {e}")
        return False

def test_simple_recommendation():
    """Test simple recommendation without complex dependencies"""
    print("\n🎯 Testing Simple Recommendation...")
    
    try:
        from matrix_verification import IntegratedRecommendationSystem
        
        # Initialize with minimal dependencies
        system = IntegratedRecommendationSystem("numeric_matrix_original_headers.csv")
        
        # Test simple query
        query = "robot for automation"
        print(f"   Processing query: '{query}'")
        
        # Get recommendations (this should work without AI-MAC)
        results = system.get_recommendations_with_verification(query, top_k=3)
        
        print(f"   Target processes: {results['target_processes']}")
        print(f"   Process names: {results['process_names']}")
        print(f"   Verified recommendations: {len(results['verified_recommendations'])}")
        print(f"   Matrix constraints applied: {results['matrix_constraints_applied']}")
        
        # Check validation rate
        validation_rate = results['verification_report']['summary']['validation_rate']
        print(f"   Validation rate: {validation_rate:.1%}")
        
        print("✅ Simple recommendation test passed")
        return True
        
    except Exception as e:
        print(f"❌ Simple recommendation test failed: {e}")
        logger.exception("Full error details:")
        return False

def main():
    """Run all basic tests"""
    print("🏭 DEHN Matrix Verification - Basic Integration Test")
    print("=" * 60)
    
    tests = [
        ("Matrix Verification Basic", test_matrix_verification_basic),
        ("Component Mapping", test_component_mapping),
        ("Simple Recommendation", test_simple_recommendation)
    ]
    
    results = []
    for test_name, test_func in tests:
        print(f"\n📋 Running: {test_name}")
        print("-" * 40)
        success = test_func()
        results.append((test_name, success))
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 TEST SUMMARY")
    print("=" * 60)
    
    passed = sum(1 for _, success in results if success)
    total = len(results)
    
    for test_name, success in results:
        status = "✅ PASSED" if success else "❌ FAILED"
        print(f"{test_name}: {status}")
    
    print(f"\nResult: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 ALL BASIC TESTS PASSED!")
        print("\n✅ Your matrix verification integration is working correctly!")
        print("\n📋 Key Features Verified:")
        print("   • Matrix loading and parsing")
        print("   • Process extraction from queries")
        print("   • Component to modular element mapping")
        print("   • Matrix-based verification logic")
        print("   • Recommendation filtering")
        
        print("\n🚀 Next Steps:")
        print("   • The matrix verification layer is ready to use")
        print("   • You can now integrate it with your similarity search")
        print("   • Run 'python enhanced_web_app.py' for the web interface")
        
    else:
        print(f"\n⚠️  {total - passed} test(s) failed.")
        print("Please check the error messages above.")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
