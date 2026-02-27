"""
Validation utilities for cutting stock instances and patterns.
"""
from typing import Tuple, List, Optional
from core.data_structures import Pattern


def validate_instance(roll_length, product_lengths, demands) -> Tuple[bool, Optional[str]]:
    """
    Validate a cutting stock instance.
    
    Args:
        roll_length: Length of the roll (must be positive integer)
        product_lengths: List of product lengths (must be positive integers)
        demands: List of demands (must be positive integers)
    
    Returns:
        Tuple (is_valid, error_message):
        - If valid: (True, None)
        - If invalid: (False, "Norwegian error message describing the problem")
    """
    # Check roll length is positive
    try:
        roll_length = int(roll_length)
    except (ValueError, TypeError):
        return (False, "Rullengden må være et heltall")
    
    if roll_length <= 0:
        return (False, "Rullengden må være positiv (større enn 0)")
    
    # Check product lengths and demands are lists
    if not isinstance(product_lengths, list) or not isinstance(demands, list):
        return (False, "Produktlengder og etterspørsler må være lister")
    
    # Check number of products matches demands
    if len(product_lengths) != len(demands):
        return (False, f"Antall produktlengder ({len(product_lengths)}) må være lik antall etterspørsler ({len(demands)})")
    
    # Check we have at least one product
    if len(product_lengths) == 0:
        return (False, "Du må angi minst ett produkt")
    
    # Validate each product length
    for i, length in enumerate(product_lengths):
        try:
            length = int(length)
        except (ValueError, TypeError):
            return (False, f"Produktlengde {i+1} må være et heltall")
        
        if length <= 0:
            return (False, f"Produktlengde {i+1} må være positiv (større enn 0)")
        
        if length > roll_length:
            return (False, f"Produktlengde {i+1} ({length} cm) er større enn rullengden ({roll_length} cm). Det er umulig å kutte dette produktet.")
    
    # Validate each demand
    for i, demand in enumerate(demands):
        try:
            demand = int(demand)
        except (ValueError, TypeError):
            return (False, f"Etterspørsel {i+1} må være et heltall")
        
        if demand <= 0:
            return (False, f"Etterspørsel {i+1} må være positiv (større enn 0)")
    
    # All validations passed
    return (True, None)


def validate_patterns(patterns: List[Pattern], n_products: int, 
                      product_lengths: List[int], roll_length: int) -> Tuple[bool, Optional[str]]:
    """
    Validate a list of patterns against an instance.
    
    Args:
        patterns: List of Pattern objects to validate
        n_products: Expected number of products
        product_lengths: List of product lengths from instance
        roll_length: Roll length from instance
    
    Returns:
        Tuple (is_valid, error_message):
        - If valid: (True, None)
        - If invalid: (False, "Norwegian error message describing the problem")
    """
    # Check at least one pattern provided
    if not patterns or len(patterns) == 0:
        return (False, "Du må angi minst ett mønster")
    
    # Check if any pattern is non-empty (at least one quantity > 0)
    has_non_empty = False
    for pattern in patterns:
        if any(q > 0 for q in pattern.quantities):
            has_non_empty = True
            break
    
    if not has_non_empty:
        return (False, "Minst ett mønster må være ikke-tomt (ha minst én positiv verdi)")
    
    # Validate each pattern
    for i, pattern in enumerate(patterns):
        # Check correct number of products
        if len(pattern.quantities) != n_products:
            return (False, f"Mønster {i+1} har feil antall produkter (forventet {n_products}, fikk {len(pattern.quantities)})")
        
        # Check all quantities are non-negative integers
        for j, qty in enumerate(pattern.quantities):
            try:
                qty = int(qty)
            except (ValueError, TypeError):
                return (False, f"Mønster {i+1}, produkt {j+1}: verdien må være et heltall")
            
            if qty < 0:
                return (False, f"Mønster {i+1} inneholder negative verdier (produkt {j+1}: {qty})")
        
        # Check pattern fits within roll
        required_length = sum(pattern.quantities[j] * product_lengths[j] for j in range(n_products))
        if required_length > roll_length:
            return (False, f"Mønster {i+1} passer ikke i rullen (krever {required_length} cm, rullen er {roll_length} cm)")
    
    # All validations passed
    return (True, None)
