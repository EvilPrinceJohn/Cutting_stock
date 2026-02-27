"""
Test script for validation functions
"""
import sys
import io

# Set UTF-8 encoding for Windows console
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from core.pattern_utils import validate_instance, validate_patterns
from core.data_structures import Pattern

def test_validate_instance():
    """Test instance validation"""
    print("=== Testing validate_instance ===\n")
    
    # Test 1: Valid instance
    print("Test 1: Valid instance")
    is_valid, msg = validate_instance(390, [50, 100, 150], [10, 20, 30])
    print(f"Result: {is_valid}, Message: {msg}")
    assert is_valid == True
    print("✓ Passed\n")
    
    # Test 2: Negative roll length
    print("Test 2: Negative roll length")
    is_valid, msg = validate_instance(-100, [50, 100], [10, 20])
    print(f"Result: {is_valid}, Message: {msg}")
    assert is_valid == False
    assert "positiv" in msg.lower()
    print("✓ Passed\n")
    
    # Test 3: Zero roll length
    print("Test 3: Zero roll length")
    is_valid, msg = validate_instance(0, [50, 100], [10, 20])
    print(f"Result: {is_valid}, Message: {msg}")
    assert is_valid == False
    assert "positiv" in msg.lower()
    print("✓ Passed\n")
    
    # Test 4: Product length exceeds roll length
    print("Test 4: Product length exceeds roll length")
    is_valid, msg = validate_instance(100, [50, 150, 75], [10, 20, 30])
    print(f"Result: {is_valid}, Message: {msg}")
    assert is_valid == False
    assert "større enn rullengden" in msg
    print("✓ Passed\n")
    
    # Test 5: Negative demand
    print("Test 5: Negative demand")
    is_valid, msg = validate_instance(390, [50, 100], [10, -5])
    print(f"Result: {is_valid}, Message: {msg}")
    assert is_valid == False
    assert "etterspørsel" in msg.lower() and "positiv" in msg.lower()
    print("✓ Passed\n")
    
    # Test 6: Mismatched lengths
    print("Test 6: Mismatched product lengths and demands")
    is_valid, msg = validate_instance(390, [50, 100, 150], [10, 20])
    print(f"Result: {is_valid}, Message: {msg}")
    assert is_valid == False
    assert "antall" in msg.lower()
    print("✓ Passed\n")
    
    # Test 7: Negative product length
    print("Test 7: Negative product length")
    is_valid, msg = validate_instance(390, [-50, 100], [10, 20])
    print(f"Result: {is_valid}, Message: {msg}")
    assert is_valid == False
    assert "produktlengde" in msg.lower() and "positiv" in msg.lower()
    print("✓ Passed\n")

def test_validate_patterns():
    """Test pattern validation"""
    print("=== Testing validate_patterns ===\n")
    
    # Test 1: Valid patterns
    print("Test 1: Valid patterns")
    patterns = [Pattern([2, 0, 1]), Pattern([0, 3, 0])]
    is_valid, msg = validate_patterns(patterns, 3, [50, 100, 150], 390)
    print(f"Result: {is_valid}, Message: {msg}")
    assert is_valid == True
    print("✓ Passed\n")
    
    # Test 2: Empty pattern list
    print("Test 2: Empty pattern list")
    patterns = []
    is_valid, msg = validate_patterns(patterns, 3, [50, 100, 150], 390)
    print(f"Result: {is_valid}, Message: {msg}")
    assert is_valid == False
    assert "minst ett mønster" in msg.lower()
    print("✓ Passed\n")
    
    # Test 3: Pattern doesn't fit in roll
    print("Test 3: Pattern doesn't fit in roll")
    patterns = [Pattern([5, 5, 1])]  # 5*50 + 5*100 + 1*150 = 900 > 390
    is_valid, msg = validate_patterns(patterns, 3, [50, 100, 150], 390)
    print(f"Result: {is_valid}, Message: {msg}")
    assert is_valid == False
    assert "passer ikke i rullen" in msg
    print("✓ Passed\n")
    
    # Test 4: Wrong number of products in pattern
    print("Test 4: Wrong number of products in pattern")
    patterns = [Pattern([2, 1])]  # Only 2 products, expected 3
    is_valid, msg = validate_patterns(patterns, 3, [50, 100, 150], 390)
    print(f"Result: {is_valid}, Message: {msg}")
    assert is_valid == False
    assert "feil antall produkter" in msg
    print("✓ Passed\n")
    
    # Test 5: Negative quantities in pattern
    print("Test 5: Negative quantities in pattern")
    patterns = [Pattern([2, -1, 1])]
    is_valid, msg = validate_patterns(patterns, 3, [50, 100, 150], 390)
    print(f"Result: {is_valid}, Message: {msg}")
    assert is_valid == False
    assert "negative verdier" in msg
    print("✓ Passed\n")
    
    # Test 6: All patterns empty (all zeros)
    print("Test 6: All patterns empty (all zeros)")
    patterns = [Pattern([0, 0, 0]), Pattern([0, 0, 0])]
    is_valid, msg = validate_patterns(patterns, 3, [50, 100, 150], 390)
    print(f"Result: {is_valid}, Message: {msg}")
    assert is_valid == False
    assert "ikke-tomt" in msg
    print("✓ Passed\n")
    
    # Test 7: Mix of empty and non-empty patterns (should be valid)
    print("Test 7: Mix of empty and non-empty patterns")
    patterns = [Pattern([0, 0, 0]), Pattern([2, 1, 0])]
    is_valid, msg = validate_patterns(patterns, 3, [50, 100, 150], 390)
    print(f"Result: {is_valid}, Message: {msg}")
    assert is_valid == True
    print("✓ Passed\n")

if __name__ == "__main__":
    print("Testing validation functions...\n")
    try:
        test_validate_instance()
        print("\n" + "="*50)
        test_validate_patterns()
        print("\n" + "="*50)
        print("\n✅ All tests passed!")
    except AssertionError as e:
        print(f"\n❌ Test failed: {e}")
    except Exception as e:
        print(f"\n❌ Error during testing: {e}")
        import traceback
        traceback.print_exc()
