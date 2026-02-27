from ortools.linear_solver import pywraplp
from core.data_structures import Pattern
from core.solver_utils import create_solver


def solve_knapsack(instance, duals, preferred_solver=None, fallback_solver=None, verbose=False):
    """
    Solve the knapsack pricing subproblem for column generation.
    
    Args:
        instance: CuttingStockInstance with problem data
        duals: List of dual values from master problem
        preferred_solver: Preferred MIP solver name (e.g., 'HIGHS', 'SCIP')
        fallback_solver: Fallback MIP solver if preferred is unavailable
        verbose: If True, enable detailed solver output
    
    Returns:
        Dictionary with solver results including new pattern
    """
    # Knapsack is MIP - create MIP solver
    solver, solver_name = create_solver(preferred_solver, fallback_solver, 'MIP')
    
    # Enable/disable verbose solver output
    if verbose:
        solver.EnableOutput()

    n = len(instance.product_lengths)
    a = [solver.IntVar(0, instance.roll_length, f'a_{i}') for i in range(n)]

    solver.Add(sum(instance.product_lengths[i] * a[i] for i in range(n)) <= instance.roll_length)
    solver.Maximize(sum(duals[i] * a[i] for i in range(n)))

    status = solver.Solve()

    if status == pywraplp.Solver.OPTIMAL:
        value = solver.Objective().Value()
        pattern = Pattern([int(round(a[i].solution_value())) for i in range(n)])
        return {
            "solver": solver_name,
            "status": status,
            "value": value,
            "pattern": pattern,
        }

    return {"solver": solver_name, "status": status, "value": None, "pattern": None}