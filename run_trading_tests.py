"""
Test runner script for the comprehensive trading system.
Runs all trade-related tests including endpoints, services, and portfolio tests.
"""
import pytest
import sys
import os
from pathlib import Path

def run_all_trading_tests():
    """Run all trading system tests."""
    
    # Get the project root directory
    project_root = Path(__file__).parent
    testing_dir = project_root / "testing"
    
    # Test files to run
    test_files = [
        "test_trade_endpoints.py",
        "test_trade_service.py", 
        "test_portfolio_endpoints.py"
    ]
    
    print("🚀 Running comprehensive trading system tests...")
    print("=" * 60)
    
    # Check if test files exist
    missing_files = []
    for test_file in test_files:
        test_path = testing_dir / test_file
        if not test_path.exists():
            missing_files.append(test_file)
    
    if missing_files:
        print(f"❌ Missing test files: {', '.join(missing_files)}")
        return False
    
    # Run each test file
    all_passed = True
    results = {}
    
    for test_file in test_files:
        print(f"\n📋 Running {test_file}...")
        print("-" * 40)
        
        test_path = str(testing_dir / test_file)
        
        # Run pytest for this specific file
        exit_code = pytest.main([
            test_path,
            "-v",
            "--tb=short",
            "--no-header"
        ])
        
        results[test_file] = exit_code == 0
        if exit_code != 0:
            all_passed = False
            print(f"❌ {test_file} failed")
        else:
            print(f"✅ {test_file} passed")
    
    # Print summary
    print("\n" + "=" * 60)
    print("📊 TEST SUMMARY")
    print("=" * 60)
    
    for test_file, passed in results.items():
        status = "✅ PASSED" if passed else "❌ FAILED"
        print(f"{test_file:<30} {status}")
    
    print("-" * 60)
    if all_passed:
        print("🎉 ALL TRADING SYSTEM TESTS PASSED!")
        print("✅ Trade endpoints working correctly")
        print("✅ TradeBuilder pattern validated")
        print("✅ Trade service logic verified")
        print("✅ Portfolio endpoints functional")
        print("✅ Authentication and authorization working")
    else:
        print("❌ SOME TESTS FAILED")
        print("Please check the output above for details")
    
    print("=" * 60)
    return all_passed

def run_specific_test(test_name):
    """Run a specific test file."""
    testing_dir = Path(__file__).parent / "testing"
    test_path = testing_dir / f"test_{test_name}.py"
    
    if not test_path.exists():
        print(f"❌ Test file not found: {test_path}")
        return False
    
    print(f"🚀 Running {test_name} tests...")
    exit_code = pytest.main([
        str(test_path),
        "-v",
        "--tb=short"
    ])
    
    return exit_code == 0

def main():
    """Main function to handle command line arguments."""
    if len(sys.argv) > 1:
        test_name = sys.argv[1]
        if test_name in ["trade_endpoints", "trade_service", "portfolio_endpoints"]:
            success = run_specific_test(test_name)
        else:
            print(f"❌ Unknown test: {test_name}")
            print("Available tests: trade_endpoints, trade_service, portfolio_endpoints")
            return 1
    else:
        success = run_all_trading_tests()
    
    return 0 if success else 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
