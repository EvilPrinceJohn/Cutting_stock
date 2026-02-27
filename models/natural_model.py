from ortools.linear_solver import pywraplp
from core.solver_utils import create_solver


def solve_natural(instance, integer=True, preferred_solver=None, fallback_solver=None, verbose=False, max_rolls=None):
    """
    Solve the natural formulation of the cutting stock problem.
    
    Args:
        instance: CuttingStockInstance with problem data
        integer: If True, solve as MIP; if False, solve as LP relaxation
        preferred_solver: Preferred solver name (e.g., 'HIGHS', 'SCIP')
        fallback_solver: Fallback solver if preferred is unavailable
        verbose: If True, enable detailed solver output
        max_rolls: Maximum number of rolls to consider (None = use sum of demands)
    
    Returns:
        Dictionary with solver results
    """
    print(f"\n{'='*60}")
    print(f"🔧 Naturlig modell ({'heltall' if integer else 'LP'})")
    print(f"{'='*60}")
    
    # Create solver with appropriate type
    problem_type = 'MIP' if integer else 'LP'
    solver, solver_name = create_solver(preferred_solver, fallback_solver, problem_type)
    print(f"Solver: {solver_name}")
    
    # Enable/disable verbose solver output
    if verbose:
        solver.EnableOutput()

    n_products = len(instance.product_lengths)
    
    # Use provided max_rolls or default to sum of demands
    if max_rolls is None:
        max_rolls = sum(instance.demands)  # enkel øvre grense (pedagogisk)
    print(f"Antall produkter: {n_products}")
    print(f"Maksimalt antall ruller (øvre grense): {max_rolls}")
    print(f"Produktlengder: {instance.product_lengths}")
    print(f"Etterspørsel: {instance.demands}")
    print(f"Rullelengde: {instance.roll_length}")

    print("\n🔨 Bygger modell...")
    x = {}
    y = {}

    for r in range(max_rolls):
        y[r] = solver.IntVar(0, 1, f'y_{r}') if integer else solver.NumVar(0, 1, f'y_{r}')
        for i in range(n_products):
            x[r, i] = solver.IntVar(0, instance.demands[i], f'x_{r}_{i}')

    solver.Minimize(solver.Sum(y[r] for r in range(max_rolls)))

    for i in range(n_products):
        solver.Add(solver.Sum(x[r, i] for r in range(max_rolls)) >= instance.demands[i])

    for r in range(max_rolls):
        solver.Add(
            solver.Sum(instance.product_lengths[i] * x[r, i] for i in range(n_products))
            <= instance.roll_length * y[r]
        )

    print(f"Variabler: {max_rolls} rull-variabler + {max_rolls * n_products} kutt-variabler")
    print(f"Restriksjoner: {n_products} etterspørsel + {max_rolls} kapasitet")
    print("\n🔍 Løser modell...")
    status = solver.Solve()
    
    status_map = {
        pywraplp.Solver.OPTIMAL: "OPTIMAL",
        pywraplp.Solver.FEASIBLE: "FEASIBLE",
        pywraplp.Solver.INFEASIBLE: "INFEASIBLE",
        pywraplp.Solver.UNBOUNDED: "UNBOUNDED",
    }
    print(f"✓ Status: {status_map.get(status, 'UKJENT')}")

    # Extract solution summary (lightweight for UI)
    used_rolls = []
    if status in (pywraplp.Solver.OPTIMAL, pywraplp.Solver.FEASIBLE):
        obj_value = solver.Objective().Value()
        print(f"📊 Objektiv (antall ruller): {obj_value:.4f}")
        
        # For LP, keep fractional values; for integer, round them
        for r in range(max_rolls):
            y_val = y[r].solution_value()
            if y_val > 1e-6:  # Include fractional rolls for LP
                if integer:
                    # Integer mode: round values
                    used_rolls.append({
                        "roll": r,
                        "y": int(round(y_val)),
                        "cuts": [int(round(x[r, i].solution_value())) for i in range(n_products)],
                        "used_len": sum(instance.product_lengths[i] * int(round(x[r, i].solution_value()))
                                        for i in range(n_products)),
                        "is_fractional": False
                    })
                else:
                    # LP mode: keep fractional values
                    cuts_vals = [x[r, i].solution_value() for i in range(n_products)]
                    used_rolls.append({
                        "roll": r,
                        "y": y_val,
                        "cuts": cuts_vals,
                        "used_len": sum(instance.product_lengths[i] * cuts_vals[i]
                                        for i in range(n_products)),
                        "is_fractional": True
                    })
        
        print(f"✓ Antall brukte ruller: {len(used_rolls)}")
    else:
        print("⚠️  Ingen løsning funnet")

    return {
        "solver": solver_name,
        "status": status,
        "objective": solver.Objective().Value() if status in (pywraplp.Solver.OPTIMAL, pywraplp.Solver.FEASIBLE) else None,
        "used_rolls": used_rolls,
        "is_integer": integer,
    }