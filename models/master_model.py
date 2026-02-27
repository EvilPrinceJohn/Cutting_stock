from ortools.linear_solver import pywraplp
from core.solver_utils import create_solver


class MasterProblem:

    def __init__(self, instance, patterns, preferred_solver=None, fallback_solver=None, verbose=False):
        """
        Initialize master problem for column generation.
        
        Args:
            instance: CuttingStockInstance with problem data
            patterns: List of Pattern objects
            preferred_solver: Preferred LP solver name (e.g., 'GLOP', 'HIGHS')
            fallback_solver: Fallback LP solver if preferred is unavailable
            verbose: If True, enable detailed solver output
        """
        self.instance = instance
        self.patterns = patterns
        self.verbose = verbose
        
        # Create LP solver
        self.solver, solver_name = create_solver(preferred_solver, fallback_solver, 'LP')
        
        # Enable/disable verbose solver output
        if verbose:
            self.solver.EnableOutput()
        
        self._build()

    def _build(self):
        self.x = []

        for p in range(len(self.patterns)):
            self.x.append(self.solver.NumVar(0, self.solver.infinity(), f'x_{p}'))

        self.constraints = []
        for i in range(len(self.instance.product_lengths)):
            c = self.solver.Add(
                sum(self.patterns[p].quantities[i] * self.x[p]
                    for p in range(len(self.patterns)))
                >= self.instance.demands[i]
            )
            self.constraints.append(c)

        self.solver.Minimize(sum(self.x))

    def solve(self):
        return self.solver.Solve()

    def get_duals(self):
        return [c.dual_value() for c in self.constraints]

    def add_pattern(self, pattern):
        """
        Add a new pattern and rebuild the model.
        
        Args:
            pattern: Pattern object to add
        """
        self.patterns.append(pattern)
        # Rebuild for simplicity - recreate solver with same settings
        self.solver, _ = create_solver(None, None, 'LP')  # Uses defaults
        
        # Enable verbose solver output if it was enabled before
        if self.verbose:
            self.solver.EnableOutput()
        
        self._build()