#!/usr/bin/env python3
"""
Setup script for DEHN Servus AI Competition Submission
Automated setup and verification for the hybrid retrieval system
"""

import subprocess
import sys
import os
from pathlib import Path

def run_command(cmd, cwd=None):
    """Run a command and return success status"""
    try:
        result = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"✗ Command failed: {cmd}")
            print(f"Error: {result.stderr}")
            return False
        return True
    except Exception as e:
        print(f"✗ Exception running command {cmd}: {e}")
        return False

def check_python_version():
    """Check if Python version is compatible"""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("✗ Python 3.8+ is required")
        return False
    print(f"✓ Python {version.major}.{version.minor}.{version.micro}")
    return True

def install_dependencies():
    """Install required dependencies"""
    print("\nInstalling dependencies...")
    
    # Install main requirements
    if not run_command("pip install -r requirements.txt"):
        return False
    
    # Install AI-MAC requirements
    if not run_command("pip install -r requirements.txt", cwd="AI-MAC"):
        return False
    
    print("✓ Dependencies installed successfully")
    return True

def verify_data_files():
    """Verify essential data files exist"""
    print("\nVerifying data files...")
    
    essential_files = [
        "building_blocks.csv",
        "solution_library.csv", 
        "numeric_matrix_original_headers.csv",
        "component_database.json",
        "AI-MAC/building_blocks.csv",
        "AI-MAC/solution_library.csv"
    ]
    
    missing_files = []
    for file_path in essential_files:
        if not Path(file_path).exists():
            missing_files.append(file_path)
    
    if missing_files:
        print("✗ Missing essential data files:")
        for file in missing_files:
            print(f"   - {file}")
        return False
    
    print("✓ All essential data files present")
    return True

def test_system():
    """Run basic system tests"""
    print("\nRunning system tests...")
    
    # Test integrated pipeline
    try:
        from integrated_pipeline import UnifiedProductionAssistant
        assistant = UnifiedProductionAssistant()
        print("✓ Integrated pipeline loads successfully")
    except Exception as e:
        print(f"✗ Integrated pipeline test failed: {e}")
        return False
    
    # Test web app imports
    try:
        from enhanced_web_app import EnhancedWebInterface
        print("✓ Web interface imports successfully")
    except Exception as e:
        print(f"✗ Web interface test failed: {e}")
        return False
    
    return True

def main():
    """Main setup function"""
    print("DEHN Servus AI - System Setup")
    print("=" * 50)
    
    # Check Python version
    if not check_python_version():
        sys.exit(1)
    
    # Install dependencies
    if not install_dependencies():
        print("\n✗ Setup failed during dependency installation")
        sys.exit(1)
    
    # Verify data files
    if not verify_data_files():
        print("\n✗ Setup failed - missing data files")
        sys.exit(1)
    
    # Test system
    if not test_system():
        print("\n✗ Setup failed during system tests")
        sys.exit(1)
    
    print("\n" + "=" * 50)
    print("Setup completed successfully!")
    print("\nNext steps:")
    print("1. Run web interface: python enhanced_web_app.py")
    print("2. Run pipeline demo: python integrated_pipeline.py")
    print("3. Run AI-MAC core: cd AI-MAC && python main.py --mode demo")
    print("\nFor more information, see README.md")

if __name__ == "__main__":
    main()
