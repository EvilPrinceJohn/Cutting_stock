from ortools.linear_solver import pywraplp


# Available solvers by problem type
MIP_SOLVERS = ['GUROBI', 'SCIP', 'HIGHS']
LP_SOLVERS = ['GUROBI', 'SCIP', 'GLOP', 'HIGHS']


def create_solver(preferred: str = None, fallback: str = None, problem_type: str = 'MIP'):
    """
    Try to create preferred solver; if unavailable, try fallback.
    
    Args:
        preferred: Preferred solver name (e.g., 'HIGHS', 'SCIP', 'GLOP')
        fallback: Fallback solver name if preferred is unavailable
        problem_type: 'MIP' or 'LP' - determines valid solver options
        
    Returns:
        Tuple of (solver, solver_name_used)
        
    Raises:
        RuntimeError: If neither preferred nor fallback solver could be created
    """
    # Validate solver names
    valid_solvers = MIP_SOLVERS if problem_type == 'MIP' else LP_SOLVERS
    
    if preferred and preferred not in valid_solvers:
        print(f"⚠️  Warning: {preferred} is not a valid {problem_type} solver. Valid options: {valid_solvers}")
        preferred = None
    
    if fallback and fallback not in valid_solvers:
        print(f"⚠️  Warning: {fallback} is not a valid {problem_type} solver. Valid options: {valid_solvers}")
        fallback = None
    
    # Set defaults if not provided
    if not preferred:
        preferred = 'HIGHS' if problem_type == 'MIP' else 'GLOP'
    if not fallback:
        fallback = 'SCIP' if problem_type == 'MIP' else 'HIGHS'
    
    # Try preferred solver
    s = pywraplp.Solver.CreateSolver(preferred)
    if s is not None:
        return s, preferred
    
    # Try fallback solver
    s = pywraplp.Solver.CreateSolver(fallback)
    if s is not None:
        return s, fallback
    
    raise RuntimeError(f'Could not create solver. Tried {preferred} and {fallback}.')