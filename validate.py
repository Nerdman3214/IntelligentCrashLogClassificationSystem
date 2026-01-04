#!/usr/bin/env python3
"""
Installation and system validation script.

Checks that all components are properly installed and working.
"""

import sys
from pathlib import Path


def check_python_version():
    """Check Python version."""
    print("Checking Python version...")
    version = sys.version_info
    if version.major == 3 and version.minor >= 11:
        print(f"  ✓ Python {version.major}.{version.minor}.{version.micro}")
        return True
    else:
        print(f"  ✗ Python {version.major}.{version.minor} (requires 3.11+)")
        return False


def check_dependencies():
    """Check that all dependencies are installed."""
    print("\nChecking dependencies...")
    
    dependencies = [
        ("scikit-learn", "sklearn"),
        ("spaCy", "spacy"),
        ("FastAPI", "fastapi"),
        ("numpy", "numpy"),
        ("pandas", "pandas"),
        ("pydantic", "pydantic"),
        ("uvicorn", "uvicorn"),
        ("pytest", "pytest"),
        ("structlog", "structlog"),
    ]
    
    all_ok = True
    for name, module in dependencies:
        try:
            __import__(module)
            print(f"  ✓ {name}")
        except ImportError:
            print(f"  ✗ {name} (not installed)")
            all_ok = False
    
    return all_ok


def check_project_structure():
    """Check that project structure is correct."""
    print("\nChecking project structure...")
    
    required_dirs = [
        "parser",
        "feature_extraction",
        "clustering",
        "api",
        "data",
        "tests",
    ]
    
    required_files = [
        "README.md",
        "requirements.txt",
        "setup.sh",
        "data/crash_logs.txt",
    ]
    
    all_ok = True
    
    for dir_name in required_dirs:
        if Path(dir_name).is_dir():
            print(f"  ✓ {dir_name}/")
        else:
            print(f"  ✗ {dir_name}/ (missing)")
            all_ok = False
    
    for file_name in required_files:
        if Path(file_name).is_file():
            print(f"  ✓ {file_name}")
        else:
            print(f"  ✗ {file_name} (missing)")
            all_ok = False
    
    return all_ok


def check_imports():
    """Check that project modules can be imported."""
    print("\nChecking project imports...")
    
    modules = [
        "parser.crash_parser",
        "feature_extraction.text_features",
        "feature_extraction.semantic_features",
        "clustering.log_clusterer",
        "clustering.priority_detector",
        "api.server",
    ]
    
    all_ok = True
    for module in modules:
        try:
            __import__(module)
            print(f"  ✓ {module}")
        except Exception as e:
            print(f"  ✗ {module} ({str(e)[:50]})")
            all_ok = False
    
    return all_ok


def check_parser():
    """Check that parser works correctly."""
    print("\nTesting crash log parser...")
    
    try:
        from parser.crash_parser import CrashLogParser
        
        parser = CrashLogParser()
        
        # Test basic parsing
        result = parser.parse_single("Exception: Test error")
        
        if result is not None:
            print(f"  ✓ Parser initialization")
            print(f"  ✓ Basic parsing works")
            
            # Test defensive parsing
            result = parser.parse_single("")
            if result is not None:
                print(f"  ✓ Defensive parsing (empty input)")
            
            result = parser.parse_single("!@#$%^&*()")
            if result is not None:
                print(f"  ✓ Defensive parsing (malformed input)")
            
            return True
        else:
            print(f"  ✗ Parser returned None")
            return False
            
    except Exception as e:
        print(f"  ✗ Parser test failed: {e}")
        return False


def check_data_files():
    """Check that sample data exists."""
    print("\nChecking sample data...")
    
    data_file = Path("data/crash_logs.txt")
    
    if data_file.exists():
        with open(data_file) as f:
            content = f.read()
        
        if len(content) > 100:
            print(f"  ✓ Sample crash logs found ({len(content)} bytes)")
            return True
        else:
            print(f"  ✗ Sample data too small")
            return False
    else:
        print(f"  ✗ data/crash_logs.txt not found")
        return False


def check_tests():
    """Check that tests can be discovered."""
    print("\nChecking test suite...")
    
    test_files = list(Path("tests").glob("test_*.py"))
    
    if len(test_files) >= 4:
        print(f"  ✓ Found {len(test_files)} test files")
        for test_file in sorted(test_files):
            print(f"    - {test_file.name}")
        return True
    else:
        print(f"  ✗ Expected at least 4 test files, found {len(test_files)}")
        return False


def main():
    """Run all validation checks."""
    print("""
╔════════════════════════════════════════════════════════════════════════════╗
║                                                                            ║
║            System Validation - Crash Log Classification System            ║
║                                                                            ║
╚════════════════════════════════════════════════════════════════════════════╝
    """)
    
    checks = [
        ("Python Version", check_python_version),
        ("Dependencies", check_dependencies),
        ("Project Structure", check_project_structure),
        ("Module Imports", check_imports),
        ("Parser Functionality", check_parser),
        ("Sample Data", check_data_files),
        ("Test Suite", check_tests),
    ]
    
    results = []
    
    for name, check_func in checks:
        try:
            result = check_func()
            results.append((name, result))
        except Exception as e:
            print(f"\n  ✗ {name} check failed with error: {e}")
            results.append((name, False))
    
    # Print summary
    print("\n" + "="*80)
    print("VALIDATION SUMMARY")
    print("="*80 + "\n")
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"  {status:8} {name}")
    
    print(f"\n  Score: {passed}/{total} checks passed")
    
    if passed == total:
        print("\n✅ All checks passed! System is ready to use.")
        print("\nNext steps:")
        print("  1. Run example: python example_usage.py")
        print("  2. Run showcase: python showcase.py")
        print("  3. Start API: python -m api.server")
        print("  4. Run tests: pytest tests/ -v")
        return 0
    else:
        print("\n⚠️  Some checks failed. Please review the output above.")
        print("\nTo install dependencies: ./setup.sh")
        return 1


if __name__ == "__main__":
    sys.exit(main())
