from ortools.linear_solver import pywraplp
from core.solver_utils import create_solver
from core.data_structures import CuttingStockInstance, Pattern
from typing import List


def solve_static_master(instance: CuttingStockInstance, patterns: List[Pattern], integer=True,
                       preferred_solver=None, fallback_solver=None, verbose=False):
    """
    Solve static pattern-based master problem.
    
    Given a fixed set of patterns, decide how many times to use each pattern
    to satisfy all demands while minimizing the total number of rolls used.
    
    Args:
        instance: CuttingStockInstance with roll_length, product_lengths, demands
        patterns: List of Pattern objects (each with quantities list)
        integer: If True, use integer variables; if False, use continuous variables
        preferred_solver: Preferred solver name (e.g., 'HIGHS', 'SCIP')
        fallback_solver: Fallback solver if preferred is unavailable
        verbose: If True, enable detailed solver output
        
    Returns:
        Dictionary with:
            - solver: Name of solver used
            - status: OR-Tools status code
            - objective: Optimal objective value (total rolls used) if solved
            - pattern_usage: List of dicts with pattern_id, pattern, count, utilization
    """
    print(f"\n{'='*60}")
    print(f"📋 Statisk master ({'heltall' if integer else 'LP'})")
    print(f"{'='*60}")
    
    # Create solver with appropriate type
    problem_type = 'MIP' if integer else 'LP'
    solver, solver_name = create_solver(preferred_solver, fallback_solver, problem_type)
    print(f"Solver: {solver_name}")
    
    # Enable/disable verbose solver output
    if verbose:
        solver.EnableOutput()
    
    n_patterns = len(patterns)
    n_products = len(instance.product_lengths)
    
    print(f"Antall mønstre: {n_patterns}")
    print(f"Antall produkter: {n_products}")
    print(f"Etterspørsel: {instance.demands}")
    print("\nMønstre:")
    for p, pattern in enumerate(patterns):
        print(f"  Mønster {p}: {pattern.quantities}")
    
    print("\n🔨 Bygger modell...")
    # Variables: x[p] = how many times to use pattern p
    x = []
    for p in range(n_patterns):
        if integer:
            x.append(solver.IntVar(0, solver.infinity(), f'x_{p}'))
        else:
            x.append(solver.NumVar(0, solver.infinity(), f'x_{p}'))
    
    # Objective: minimize total number of rolls used
    solver.Minimize(solver.Sum(x))
    
    # Constraints: for each product i, sum over patterns must meet demand
    for i in range(n_products):
        solver.Add(
            solver.Sum(patterns[p].quantities[i] * x[p] for p in range(n_patterns))
            >= instance.demands[i]
        )
    
    print(f"Variabler: {n_patterns} mønster-variabler")
    print(f"Restriksjoner: {n_products} etterspørsel")
    print("\n🔍 Løser modell...")
    
    # Solve the problem
    status = solver.Solve()
    
    status_map = {
        pywraplp.Solver.OPTIMAL: "OPTIMAL",
        pywraplp.Solver.FEASIBLE: "FEASIBLE",
        pywraplp.Solver.INFEASIBLE: "INFEASIBLE",
        pywraplp.Solver.UNBOUNDED: "UNBOUNDED",
    }
    print(f"✓ Status: {status_map.get(status, 'UKJENT')}")
    
    # Extract solution
    objective = None
    pattern_usage = []
    
    if status in (pywraplp.Solver.OPTIMAL, pywraplp.Solver.FEASIBLE):
        objective = solver.Objective().Value()
        print(f"📊 Objektiv (antall ruller): {objective:.4f}")
        
        # Build pattern usage list (only include patterns actually used)
        patterns_used = 0
        for p in range(n_patterns):
            count = x[p].solution_value()
            # Only include patterns with count > epsilon (to handle floating point)
            if count > 0.001:
                patterns_used += 1
                # Calculate utilization for this pattern
                used_length = sum(
                    instance.product_lengths[i] * patterns[p].quantities[i]
                    for i in range(n_products)
                )
                
                pattern_usage.append({
                    "pattern_id": p,
                    "pattern": patterns[p],
                    "count": count,
                    "utilization": used_length,
                })
                print(f"  Mønster {p}: {count:.2f} ganger (utnyttelse: {used_length}/{instance.roll_length})")
        
        print(f"✓ Antall mønstre brukt: {patterns_used}")
    else:
        print("⚠️  Ingen løsning funnet")
    
    return {
        "solver": solver_name,
        "status": status,
        "objective": objective,
        "pattern_usage": pattern_usage,
    }
