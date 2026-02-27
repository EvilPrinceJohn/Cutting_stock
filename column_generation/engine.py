from models.master_model import MasterProblem
from models.subproblem import solve_knapsack


class ColumnGenerationEngine:

    def __init__(self, instance, initial_patterns, mip_preferred=None, mip_fallback=None,
                 lp_preferred=None, lp_fallback=None, verbose=False):
        """
        Initialize column generation engine.
        
        Args:
            instance: CuttingStockInstance with problem data
            initial_patterns: List of Pattern objects to start with
            mip_preferred: Preferred MIP solver for pricing subproblem
            mip_fallback: Fallback MIP solver for pricing
            lp_preferred: Preferred LP solver for master problem
            lp_fallback: Fallback LP solver for master
            verbose: If True, enable detailed solver output
        """
        self.instance = instance
        self.patterns = list(initial_patterns)  # Make a copy to avoid modifying original
        self.initial_pattern_count = len(initial_patterns)
        self.mip_preferred = mip_preferred
        self.mip_fallback = mip_fallback
        self.lp_preferred = lp_preferred
        self.lp_fallback = lp_fallback
        self.verbose = verbose

    def run(self):
        iteration_log = []
        master = None

        while True:
            master = MasterProblem(self.instance, self.patterns,
                                  self.lp_preferred, self.lp_fallback, self.verbose)
            master.solve()

            duals = master.get_duals()

            result = solve_knapsack(self.instance, duals,
                                   self.mip_preferred, self.mip_fallback, self.verbose)
            value = result["value"]
            pattern = result["pattern"]

            reduced_cost = 1 - value

            iteration_log.append({
                "duals": duals,
                "value": value,
                "reduced_cost": reduced_cost,
                "pattern": pattern
            })

            if reduced_cost >= -1e-6:
                break

            self.patterns.append(pattern)

        # Get final solution details
        final_objective = master.solver.Objective().Value()
        pattern_usage = []
        for p_idx, var in enumerate(master.x):
            count = var.solution_value()
            if count > 1e-6:
                pattern_usage.append({
                    "pattern": self.patterns[p_idx],
                    "count": count
                })

        return {
            "log": iteration_log,
            "final_objective": final_objective,
            "pattern_usage": pattern_usage,
            "total_patterns": len(self.patterns),
            "initial_pattern_count": self.initial_pattern_count
        }


class InteractiveColumnGeneration:
    """
    Interactive column generation engine that allows stepping through iterations
    one at a time for pedagogical purposes.
    """

    def __init__(self, instance, initial_patterns, mip_preferred=None, mip_fallback=None,
                 lp_preferred=None, lp_fallback=None, verbose=False):
        """
        Initialize interactive column generation.
        
        Args:
            instance: CuttingStockInstance with problem data
            initial_patterns: List of Pattern objects to start with
            mip_preferred: Preferred MIP solver for pricing subproblem
            mip_fallback: Fallback MIP solver for pricing
            lp_preferred: Preferred LP solver for master problem
            lp_fallback: Fallback LP solver for master
            verbose: If True, enable detailed solver output
        """
        self.instance = instance
        self.patterns = list(initial_patterns)  # Make a copy
        self.iteration = 0
        self.master = None
        self.is_complete = False
        self.log = []
        self.current_solution = None
        self.mip_preferred = mip_preferred
        self.mip_fallback = mip_fallback
        self.lp_preferred = lp_preferred
        self.lp_fallback = lp_fallback
        self.verbose = verbose

    def step(self):
        """
        Execute one iteration of column generation.
        
        Returns:
            dict with iteration information including:
                - iteration: current iteration number
                - duals: dual values from master problem
                - knapsack_value: objective of pricing problem
                - reduced_cost: 1 - knapsack_value
                - pattern: new pattern (or None if optimal)
                - master_objective: current master objective value
                - pattern_usage: list of dicts with pattern and count
                - is_complete: whether algorithm has finished
        """
        if self.is_complete:
            print("⚠️  Algoritmen er allerede ferdig.")
            return {
                "iteration": self.iteration,
                "is_complete": True,
                "message": "Algoritmen er allerede ferdig."
            }

        print(f"\n{'='*60}")
        print(f"🔄 Iterasjon {self.iteration}")
        print(f"{'='*60}")
        print(f"Antall mønstre i master: {len(self.patterns)}")

        # Solve master problem
        print("🔍 Løser master problem...")
        self.master = MasterProblem(self.instance, self.patterns,
                                    self.lp_preferred, self.lp_fallback, self.verbose)
        self.master.solve()

        # Get master objective value
        master_objective = self.master.solver.Objective().Value()
        print(f"✓ Master objektiv: {master_objective:.4f} ruller")

        # Get current solution (pattern usage)
        pattern_usage = []
        for p_idx, var in enumerate(self.master.x):
            count = var.solution_value()
            if count > 1e-6:  # Only include patterns that are used
                pattern_usage.append({
                    "pattern": self.patterns[p_idx],
                    "count": count
                })
        self.current_solution = pattern_usage
        print(f"  Antall mønstre brukt: {len(pattern_usage)}")

        # Get dual values
        duals = self.master.get_duals()
        print(f"📊 Dualverdier: {[f'{d:.4f}' for d in duals]}")

        # Solve pricing subproblem
        print("💰 Løser pricing subproblem (knapsack)...")
        result = solve_knapsack(self.instance, duals,
                               self.mip_preferred, self.mip_fallback, self.verbose)
        knapsack_value = result["value"]
        new_pattern = result["pattern"]
        print(f"✓ Knapsack verdi: {knapsack_value:.6f}")

        # Calculate reduced cost
        reduced_cost = 1 - knapsack_value
        print(f"📉 Reduced cost: {reduced_cost:.6f}")

        # Create iteration log entry
        iteration_info = {
            "iteration": self.iteration,
            "duals": duals,
            "knapsack_value": knapsack_value,
            "reduced_cost": reduced_cost,
            "pattern": new_pattern,
            "master_objective": master_objective,
            "pattern_usage": pattern_usage,
            "is_complete": False
        }

        # Add to log
        self.log.append(iteration_info)

        # Check stopping criterion
        if reduced_cost >= -1e-6:
            self.is_complete = True
            iteration_info["is_complete"] = True
            print("🎉 OPTIMAL! Reduced cost ≥ 0, stopper.")
            return iteration_info

        # Add new pattern and prepare for next iteration
        print(f"➕ Legger til nytt mønster: {new_pattern.quantities}")
        self.patterns.append(new_pattern)
        self.iteration += 1

        return iteration_info

    def get_current_state(self):
        """
        Get current state of the algorithm.
        
        Returns:
            dict with current state information
        """
        return {
            "iteration": self.iteration,
            "num_patterns": len(self.patterns),
            "is_complete": self.is_complete,
            "current_solution": self.current_solution
        }

    def get_full_log(self):
        """
        Return complete iteration log.
        
        Returns:
            list of iteration dicts
        """
        return self.log