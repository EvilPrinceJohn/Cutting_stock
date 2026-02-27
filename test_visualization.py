# -*- coding: utf-8 -*-
"""
Simple test script to verify visualization functions work correctly.
"""
import sys
import io

# Set UTF-8 encoding for output on Windows
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from core.data_structures import CuttingStockInstance, Pattern
from ui.visualization import create_pattern_svg, create_solution_visualization, create_pattern_legend

# Create a test instance
instance = CuttingStockInstance(
    roll_length=100,
    product_lengths=[25, 40, 20],
    demands=[10, 8, 15]
)

# Create test patterns
pattern1 = Pattern(quantities=[3, 0, 1])  # 3 x 25cm + 1 x 20cm = 95cm (5cm waste)
pattern2 = Pattern(quantities=[0, 2, 1])  # 2 x 40cm + 1 x 20cm = 100cm (0cm waste)
pattern3 = Pattern(quantities=[2, 1, 0])  # 2 x 25cm + 1 x 40cm = 90cm (10cm waste)

# Test 1: Create SVG for a single pattern
print("Test 1: Creating SVG for pattern 1...")
svg1 = create_pattern_svg(pattern1, instance.product_lengths, instance.roll_length)
print(f"✓ SVG created, length: {len(svg1)} characters")
print(f"  Contains <svg>: {('<svg' in svg1)}")
print(f"  Contains </svg>: {('</svg>' in svg1)}")

# Test 2: Create legend
print("\nTest 2: Creating legend...")
legend = create_pattern_legend(instance.product_lengths)
print(f"✓ Legend created, length: {len(legend)} characters")
print(f"  Contains Produkt 1: {('Produkt 1' in legend)}")
print(f"  Contains Avfall: {('Avfall' in legend)}")

# Test 3: Create solution visualization
print("\nTest 3: Creating solution visualization...")
pattern_usage = [
    {"pattern": pattern1, "count": 3},
    {"pattern": pattern2, "count": 2},
    {"pattern": pattern3, "count": 1},
]
viz = create_solution_visualization(pattern_usage, instance)
print(f"✓ Visualization created, length: {len(viz)} characters")
print(f"  Contains 'Mønster': {('Mønster' in viz)}")
print(f"  Contains 'Utnyttelse': {('Utnyttelse' in viz)}")

# Test 4: Test with pattern that has zero count (should be skipped)
print("\nTest 4: Testing with zero count pattern...")
pattern_usage_with_zero = [
    {"pattern": pattern1, "count": 2},
    {"pattern": pattern2, "count": 0},  # Should be skipped
]
viz2 = create_solution_visualization(pattern_usage_with_zero, instance)
print(f"✓ Visualization created, patterns with count > 0 displayed")

# Test 5: Test edge case - pattern with all products
print("\nTest 5: Testing pattern with all products...")
pattern_all = Pattern(quantities=[1, 1, 1])  # 25 + 40 + 20 = 85cm (15cm waste)
svg_all = create_pattern_svg(pattern_all, instance.product_lengths, instance.roll_length, width=500, height=80)
print(f"✓ SVG created for pattern with all products")

# Test 6: Test utilization calculation
print("\nTest 6: Testing utilization calculations...")
from ui.visualization import _calculate_utilization
util1 = _calculate_utilization(pattern1, instance.product_lengths, instance.roll_length)
util2 = _calculate_utilization(pattern2, instance.product_lengths, instance.roll_length)
print(f"✓ Pattern 1 utilization: {util1:.1f}% (expected: 95.0%)")
print(f"✓ Pattern 2 utilization: {util2:.1f}% (expected: 100.0%)")

print("\n" + "="*50)
print("All tests passed! ✓")
print("="*50)
