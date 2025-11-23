"""Test runner script for NOCFO homework assignment.

Runs all test files and reports results with simple assert-based testing.
"""

import sys
import traceback
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))


def run_test_file(test_file_path):
    """Run all test functions in a test file."""
    # Import the test module
    module_name = test_file_path.stem
    
    # Read and execute the test file
    with open(test_file_path, 'r', encoding='utf-8') as f:
        code = f.read()
    
    # Create a namespace for the module
    namespace = {'__name__': module_name, '__file__': str(test_file_path)}
    
    try:
        exec(code, namespace)
    except Exception as e:
        print(f"  [FAIL] ERROR loading {module_name}: {e}")
        return 0, 1, 0
    
    # Find all test functions
    test_functions = [
        (name, func) for name, func in namespace.items()
        if callable(func) and name.startswith('test_')
    ]
    
    passed = 0
    failed = 0
    skipped = 0
    
    for test_name, test_func in test_functions:
        try:
            test_func()
            passed += 1
            print(f"  [PASS] {test_name}")
        except AssertionError as e:
            failed += 1
            print(f"  [FAIL] {test_name}")
            print(f"     {str(e)}")
        except Exception as e:
            failed += 1
            print(f"  [FAIL] {test_name} (ERROR)")
            print(f"     {type(e).__name__}: {str(e)}")
            # Uncomment for full traceback:
            # traceback.print_exc()
    
    return passed, failed, skipped


def main():
    """Run all tests and report results."""
    print("="*80)
    print("NOCFO HOMEWORK - TEST SUITE")
    print("="*80)
    print()
    
    test_dir = Path(__file__).parent
    test_files = [
        test_dir / "test_helpers.py",
        test_dir / "test_find_attachment.py",
        test_dir / "test_find_transaction.py",
    ]
    
    total_passed = 0
    total_failed = 0
    total_skipped = 0
    
    for test_file in test_files:
        if not test_file.exists():
            print(f"[WARN] Test file not found: {test_file}")
            continue
            
        print(f"\nRunning {test_file.name}...")
        print("-" * 80)
        
        passed, failed, skipped = run_test_file(test_file)
        total_passed += passed
        total_failed += failed
        total_skipped += skipped
        
        print(f"\n  Results: {passed} passed, {failed} failed, {skipped} skipped")
    
    # Summary
    print("\n" + "="*80)
    print("SUMMARY")
    print("="*80)
    print(f"Total Passed:  {total_passed}")
    print(f"Total Failed:  {total_failed}")
    print(f"Total Skipped: {total_skipped}")
    print(f"Total Tests:   {total_passed + total_failed + total_skipped}")
    print()
    
    if total_failed == 0:
        print("[SUCCESS] ALL TESTS PASSED!")
        return 0
    else:
        print("[FAIL] SOME TESTS FAILED")
        return 1


if __name__ == "__main__":
    sys.exit(main())

