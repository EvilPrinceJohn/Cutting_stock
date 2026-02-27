from nicegui import ui
from ortools.linear_solver import pywraplp
from core.data_structures import CuttingStockInstance, Pattern
from ui.visualization import (create_pattern_svg, create_solution_visualization, create_pattern_legend,
                              create_convergence_plot, create_waste_analysis, create_demand_satisfaction_check)


class ResultsPanel:

    def __init__(self):
        self.card = ui.card().classes('w-1/2').style('border: 2px solid #4CAF50; box-shadow: 0 4px 6px rgba(0,0,0,0.1);')
        with self.card:
            ui.label("📊 Resultater").classes('text-xl font-bold text-green-700')
            self.container = ui.column().classes('w-full')

    def clear(self):
        self.container.clear()

    def show_message(self, msg: str):
        with self.container:
            ui.markdown(f"```\n{msg}\n```")
    
    def show_error(self, msg: str):
        """Display error message with red styling."""
        with self.container:
            with ui.card().classes('bg-red-100 border-2 border-red-400'):
                ui.label('❌ Feil').classes('text-red-700 font-bold text-lg')
                ui.label(msg).classes('text-red-700')

    def _status_text(self, status: int) -> str:
        m = {
            pywraplp.Solver.OPTIMAL: "OPTIMAL",
            pywraplp.Solver.FEASIBLE: "FEASIBLE",
            pywraplp.Solver.INFEASIBLE: "INFEASIBLE",
            pywraplp.Solver.UNBOUNDED: "UNBOUNDED",
            pywraplp.Solver.ABNORMAL: "ABNORMAL",
            pywraplp.Solver.NOT_SOLVED: "NOT_SOLVED",
        }
        return m.get(status, str(status))

    def show_natural_solution(self, instance: CuttingStockInstance, res: dict, title: str):
        with self.container:
            ui.label(title).classes('text-base font-semibold')
            ui.label(f"Solver: {res['solver']}")
            ui.label(f"Status: {self._status_text(res['status'])}")
            if res["objective"] is not None:
                ui.label(f"Mål (antall ruller): {res['objective']:.4g}")

            if not res["used_rolls"]:
                ui.label("Ingen ruller brukt / ingen løsning å vise.")
                return

            ui.separator()
            
            # Check if this is LP with fractional values
            is_fractional = res.get("is_integer", True) == False
            
            if is_fractional:
                ui.label("Brukte ruller (LP-løsning med fraksjonelle verdier)").classes('font-semibold')
                ui.markdown("**OBS:** LP-relaksasjon kan gi fraksjonelle verdier. For praktisk bruk, bruk heltallsversjonen.")
                
                # Calculate heuristic solution by rounding up fractional y values
                heuristic_rolls = sum(1 if rr['y'] > 1e-6 else 0 for rr in res["used_rolls"])
                ui.label(f"Heuristisk løsning (rund opp fraksjonelle y til 1): {heuristic_rolls} ruller").classes('text-blue-600 font-semibold')
            else:
                ui.label("Brukte ruller").classes('font-semibold')

            rows = []
            for rr in res["used_rolls"]:
                if is_fractional:
                    # Format fractional values nicely
                    cuts_str = "[" + ", ".join([f"{c:.3f}" for c in rr["cuts"]]) + "]"
                    rest = instance.roll_length - rr['used_len']
                    justert_rest = instance.roll_length * rr['y']  # Total roll length used (fractionally)
                    rows.append({
                        "rull": rr["roll"],
                        "rull_verdi": f"{rr['y']:.4f}",
                        "kutt": cuts_str,
                        "brukt": f"{rr['used_len']:.2f}",
                        "rest": f"{rest:.2f}",
                        "justert_rest": f"{justert_rest:.2f}",
                    })
                else:
                    # Integer values
                    rest = instance.roll_length - rr['used_len']
                    rows.append({
                        "rull": rr["roll"],
                        "rull_verdi": str(rr["y"]),
                        "kutt": str(rr["cuts"]),
                        "brukt": f"{rr['used_len']:.0f}",
                        "rest": f"{rest:.0f}",
                    })

            if is_fractional:
                ui.table(
                    columns=[
                        {"name": "rull", "label": "Rull ID", "field": "rull"},
                        {"name": "y", "label": "y (rullbruk)", "field": "rull_verdi"},
                        {"name": "cuts", "label": "Kutt (antall per produkt)", "field": "kutt"},
                        {"name": "used", "label": "Brukt (cm)", "field": "brukt"},
                        {"name": "rest", "label": "Rest (cm)", "field": "rest"},
                        {"name": "justert_rest", "label": "Justert rullengde (lengde×y)", "field": "justert_rest"},
                    ],
                    rows=rows,
                    row_key="rull",
                ).classes('w-full')
            else:
                ui.table(
                    columns=[
                        {"name": "rull", "label": "Rull", "field": "rull"},
                        {"name": "cuts", "label": "Kutt", "field": "kutt"},
                        {"name": "used", "label": "Brukt", "field": "brukt"},
                        {"name": "rest", "label": "Rest", "field": "rest"},
                    ],
                    rows=rows,
                    row_key="rull",
                ).classes('w-full')
            
            # Add visual patterns section
            ui.separator()
            with ui.expansion("Visuelle mønstre", value=True).classes('w-full'):
                # Create legend
                legend_html = create_pattern_legend(instance.product_lengths)
                ui.html(legend_html, sanitize=False)
                
                # Group rolls by their cutting pattern
                from collections import defaultdict
                pattern_groups = defaultdict(list)
                
                for rr in res["used_rolls"]:
                    if is_fractional:
                        # For fractional, use tuple of rounded values for grouping
                        cuts_tuple = tuple([round(c, 3) for c in rr["cuts"]])
                    else:
                        cuts_tuple = tuple(rr["cuts"])
                    pattern_groups[cuts_tuple].append(rr)
                
                # Create pattern objects and prepare for visualization
                pattern_usage = []
                for idx, (cuts_tuple, rolls) in enumerate(pattern_groups.items()):
                    if is_fractional:
                        # For LP, show fractional usage
                        pattern = Pattern(quantities=[int(round(c)) for c in cuts_tuple])
                        total_usage = sum(rr["y"] for rr in rolls)
                        pattern_usage.append({
                            "pattern": pattern,
                            "count": total_usage
                        })
                    else:
                        pattern = Pattern(quantities=list(cuts_tuple))
                        pattern_usage.append({
                            "pattern": pattern,
                            "count": len(rolls)
                        })
                
                # Create and display visualization
                viz_html = create_solution_visualization(pattern_usage, instance)
                ui.html(viz_html, sanitize=False)
            
            # Add waste analysis and demand satisfaction (collapsible)
            ui.separator()
            with ui.expansion("♻️ Avfallsanalyse", value=False).classes('w-full'):
                waste_html = create_waste_analysis(pattern_usage, instance)
                ui.html(waste_html, sanitize=False)
            
            ui.separator()
            with ui.expansion("✓ Etterspørsel-sjekk", value=False).classes('w-full'):
                demand_html = create_demand_satisfaction_check(pattern_usage, instance)
                ui.html(demand_html, sanitize=False)

    def show_cg_log(self, instance: CuttingStockInstance, initial_patterns: list[Pattern], result: dict):
        with self.container:
            with ui.card().classes('w-full').style('background: linear-gradient(135deg, #e8f5e9 0%, #c8e6c9 100%); padding: 15px;'):
                ui.label("🔄 Kolonnegenerering (LP master + knapsack pricing)").classes('text-xl font-bold text-green-800')
            
            # Show summary at top with enhanced styling
            ui.separator()
            with ui.card().classes('w-full').style('background: #E8F5E9; border-left: 5px solid #4CAF50; padding: 15px;'):
                ui.label("📋 Oppsummering").classes('text-lg font-bold text-green-800')
                ui.label(f"**Optimal LP-verdi: {result['final_objective']:.4f} ruller**").classes('text-2xl font-bold text-green-600')
                
                # Calculate heuristic solution (round up all pattern usage)
                import math
                heuristic_rolls = sum(math.ceil(pu['count']) for pu in result['pattern_usage'])
                ui.label(f"Heuristisk løsning (rund opp mønsterbruk): {heuristic_rolls} ruller").classes('text-xl font-semibold text-blue-600')
                
                initial_count = result.get('initial_pattern_count', len(initial_patterns))
                
                with ui.row().classes('w-full gap-4 mt-2'):
                    with ui.card().style('background: white; padding: 10px; flex: 1;'):
                        ui.label("Startkolonner").classes('text-sm text-gray-600')
                        ui.label(str(initial_count)).classes('text-2xl font-bold text-blue-600')
                    
                    with ui.card().style('background: white; padding: 10px; flex: 1;'):
                        ui.label("Nye kolonner").classes('text-sm text-gray-600')
                        ui.label(str(result['total_patterns'] - initial_count)).classes('text-2xl font-bold text-purple-600')
                    
                    with ui.card().style('background: white; padding: 10px; flex: 1;'):
                        ui.label("Totalt kolonner").classes('text-sm text-gray-600')
                        ui.label(str(result['total_patterns'])).classes('text-2xl font-bold text-indigo-600')
                    
                    with ui.card().style('background: white; padding: 10px; flex: 1;'):
                        ui.label("Iterasjoner").classes('text-sm text-gray-600')
                        ui.label(str(len(result['log']))).classes('text-2xl font-bold text-orange-600')
            
            # Add convergence plot
            ui.separator()
            ui.label("📈 Konvergensplott").classes('text-lg font-semibold')
            plot_data = create_convergence_plot(result['log'])
            if plot_data:
                # Create a simple table showing convergence
                conv_rows = []
                for i, (rc, kv) in enumerate(zip(plot_data['reduced_costs'], plot_data['knapsack_values'])):
                    conv_rows.append({
                        "iter": i,
                        "reduced_cost": f"{rc:.6f}",
                        "knapsack": f"{kv:.6f}",
                        "status": "✓ Optimal" if rc >= -1e-6 else "→ Fortsetter"
                    })
                
                ui.table(
                    columns=[
                        {"name": "iter", "label": "Iterasjon", "field": "iter"},
                        {"name": "reduced_cost", "label": "Reduced Cost", "field": "reduced_cost"},
                        {"name": "knapsack", "label": "Knapsack Verdi", "field": "knapsack"},
                        {"name": "status", "label": "Status", "field": "status"},
                    ],
                    rows=conv_rows,
                    row_key="iter",
                ).classes('w-full')
                
                # Add simple visual indicator
                ui.markdown(f"""
                **Konvergens:** Algoritmen konvergerte på {len(plot_data['iterations'])} iterasjoner.
                
                - **Reduced cost** starter negativt og går mot 0
                - Når reduced cost ≥ 0, er løsningen optimal
                - **Knapsack verdi** viser hvor mye dualene gir i pricing-problemet
                """)
            
            # Add waste analysis (collapsible, default collapsed)
            ui.separator()
            with ui.expansion("♻️ Avfallsanalyse", value=False).classes('w-full'):
                waste_html = create_waste_analysis(result['pattern_usage'], instance)
                ui.html(waste_html, sanitize=False)
            
            # Add demand satisfaction check (collapsible)
            ui.separator()
            with ui.expansion("✓ Etterspørsel-sjekk", value=False).classes('w-full'):
                demand_html = create_demand_satisfaction_check(result['pattern_usage'], instance)
                ui.html(demand_html, sanitize=False)
            
            # Show legend for pattern visualization
            legend_html = create_pattern_legend(instance.product_lengths)
            ui.html(legend_html, sanitize=False)
            
            ui.separator()
            
            # Show final solution pattern usage (collapsible)
            with ui.expansion("📦 Sluttløsning - mønsterbruk", value=True).classes('w-full'):
                pattern_usage = result['pattern_usage']
                if pattern_usage:
                    rows = []
                    for idx, pu in enumerate(pattern_usage):
                        pattern_desc_parts = []
                        for i, qty in enumerate(pu["pattern"].quantities):
                            if qty > 0:
                                pattern_desc_parts.append(f"P{i+1}: {qty}")
                        pattern_desc = ", ".join(pattern_desc_parts) if pattern_desc_parts else "Tom"
                        
                        rows.append({
                            "mønster": pattern_desc,
                            "antall": f"{pu['count']:.4f}"
                        })
                    
                    ui.table(
                        columns=[
                            {"name": "pattern", "label": "Mønster", "field": "mønster"},
                            {"name": "count", "label": "Antall ganger brukt", "field": "antall"},
                        ],
                        rows=rows,
                        row_key="mønster",
                    ).classes('w-full')
                    
                    # Visual representation of final solution
                    ui.label("Visuell representasjon av sluttløsning:").classes('font-semibold mt-2')
                    viz_html = create_solution_visualization(pattern_usage, instance)
                    ui.html(viz_html, sanitize=False)
            
            ui.separator()
            with ui.expansion("📋 Iterasjonsdetaljer", value=True).classes('w-full'):
                for it, entry in enumerate(result['log']):
                    duals = entry["duals"]
                    value = entry["value"]
                    rc = entry["reduced_cost"]
                    pat = entry["pattern"]
                    
                    # Check if this is the final optimal iteration
                    is_optimal = rc >= -1e-6

                    with ui.expansion(f"Iterasjon {it}{' - OPTIMAL' if is_optimal else ''}", value=(it == 0 or is_optimal)).classes('w-full'):
                        ui.label("Dualer (per etterspørselsrestriksjon)").classes('font-semibold')
                        ui.markdown("```\n" + ", ".join([f"{d:.4g}" for d in duals]) + "\n```")

                        ui.label("Pricing (knapsack)").classes('font-semibold')
                        ui.label(f"Knapsack verdi (sum dual*antall): {value:.6g}")
                        ui.label(f"Reduced cost = 1 - value: {rc:.6g}")

                        if is_optimal:
                            ui.markdown("### 🎉 Optimal løsning funnet!")
                            ui.markdown(f"**Reduced cost ≥ 0** ({rc:.6g}), ingen kolonne med negativ reduced cost.")
                            ui.markdown("Mønsteret fra pricing ble **ikke lagt til** (ville ikke forbedre løsningen).")
                        elif pat is not None:
                            ui.label(f"Nytt mønster lagt til: {pat.quantities}").classes('text-blue-600 font-semibold')
                            used_len = sum(instance.product_lengths[i] * pat.quantities[i] for i in range(len(pat.quantities)))
                            ui.label(f"Brukt lengde: {used_len} / {instance.roll_length} cm (rest {instance.roll_length - used_len} cm)")
                            
                            # Add visual representation of the pattern
                            ui.label("Visuell representasjon:").classes('font-semibold mt-2')
                            pattern_svg = create_pattern_svg(pat, instance.product_lengths, instance.roll_length,
                                                            width=400, height=50)
                            ui.html(pattern_svg, sanitize=False)
                        else:
                            ui.label("⚠ Ingen mønster funnet / pricing feilet.")

            ui.separator()
            ui.label("Stoppekriterium").classes('font-semibold')
            ui.markdown("Stopper når reduced cost ≥ 0 (ingen kolonne med negativ reduced cost).")

    def show_static_solution(self, instance: CuttingStockInstance, patterns: list[Pattern], res: dict, title: str):
        """Display results from static pattern-based master problem."""
        with self.container:
            ui.label(title).classes('text-base font-semibold')
            ui.label(f"Solver: {res['solver']}")
            ui.label(f"Status: {self._status_text(res['status'])}")
            
            if res["objective"] is not None:
                ui.label(f"Mål (antall ruller): {res['objective']:.4g}")
            
            if not res["pattern_usage"]:
                ui.label("Ingen mønstre brukt / ingen løsning å vise.")
                return
            
            ui.separator()
            ui.label("Mønsterbruk").classes('font-semibold')
            
            rows = []
            for pu in res["pattern_usage"]:
                # Format pattern composition: "Produkt 1: 2, Produkt 2: 1"
                pattern_desc_parts = []
                for i, qty in enumerate(pu["pattern"].quantities):
                    if qty > 0:
                        pattern_desc_parts.append(f"Produkt {i+1}: {qty}")
                
                pattern_desc = ", ".join(pattern_desc_parts) if pattern_desc_parts else "Tom"
                
                # Calculate utilization percentage
                utilization_pct = (pu["utilization"] / instance.roll_length) * 100
                
                rows.append({
                    "mønster_id": pu["pattern_id"],
                    "sammensetning": pattern_desc,
                    "antall": f"{pu['count']:.4g}",
                    "utnyttelse": f"{utilization_pct:.1f}% ({pu['utilization']}/{instance.roll_length} cm)",
                })
            
            ui.table(
                columns=[
                    {"name": "id", "label": "Mønster ID", "field": "mønster_id"},
                    {"name": "comp", "label": "Sammensetning", "field": "sammensetning"},
                    {"name": "count", "label": "Antall ganger brukt", "field": "antall"},
                    {"name": "util", "label": "Utnyttelse", "field": "utnyttelse"},
                ],
                rows=rows,
                row_key="mønster_id",
            ).classes('w-full')
            
            # Add visual patterns section
            ui.separator()
            with ui.expansion("Visuelle mønstre", value=True).classes('w-full'):
                # Create legend
                legend_html = create_pattern_legend(instance.product_lengths)
                ui.html(legend_html, sanitize=False)
                
                # Create and display visualization
                viz_html = create_solution_visualization(res["pattern_usage"], instance)
                ui.html(viz_html, sanitize=False)
            
            # Add waste analysis and demand satisfaction (collapsible)
            ui.separator()
            with ui.expansion("♻️ Avfallsanalyse", value=False).classes('w-full'):
                waste_html = create_waste_analysis(res["pattern_usage"], instance)
                ui.html(waste_html, sanitize=False)
            
            ui.separator()
            with ui.expansion("✓ Etterspørsel-sjekk", value=False).classes('w-full'):
                demand_html = create_demand_satisfaction_check(res["pattern_usage"], instance)
                ui.html(demand_html, sanitize=False)

    def show_cg_interactive_start(self, instance: CuttingStockInstance, initial_patterns: list):
        """
        Display initial setup for interactive column generation.
        
        Args:
            instance: The cutting stock problem instance
            initial_patterns: List of Pattern objects to start with
        """
        with self.container:
            ui.label("🎓 Interaktiv kolonnegenerering").classes('text-lg font-semibold')
            ui.markdown("Klikk **'Neste iterasjon'** for å kjøre én iterasjon om gangen.")
            
            ui.separator()
            ui.label(f"Startkolonner: {len(initial_patterns)}").classes('font-semibold')
            
            # Show legend for pattern visualization
            legend_html = create_pattern_legend(instance.product_lengths)
            ui.html(legend_html, sanitize=False)
            
            # Display initial patterns with visualizations
            with ui.expansion("Innlastede startmønstre", value=True).classes('w-full'):
                for idx, pattern in enumerate(initial_patterns):
                    ui.label(f"Mønster {idx}: {pattern.quantities}").classes('font-semibold')
                    used_len = sum(instance.product_lengths[i] * pattern.quantities[i]
                                  for i in range(len(pattern.quantities)))
                    ui.label(f"Brukt lengde: {used_len} / {instance.roll_length} cm "
                            f"(rest {instance.roll_length - used_len} cm)")
                    
                    # Visual representation
                    pattern_svg = create_pattern_svg(pattern, instance.product_lengths,
                                                    instance.roll_length, width=400, height=50)
                    ui.html(pattern_svg, sanitize=False)
                    
                    if idx < len(initial_patterns) - 1:
                        ui.separator()
            
            ui.separator()
            ui.markdown("**Klar til å starte!** Algoritmen vil løse master-problemet, finne dualverdier, "
                       "løse pricing-subproblemet (knapsack), og bestemme om et nytt mønster skal legges til.")

    def show_cg_current_state(self, instance: CuttingStockInstance, iteration_result: dict):
        """
        Display the current state of one column generation iteration.
        
        Args:
            instance: The cutting stock problem instance
            iteration_result: Dict with iteration information from InteractiveColumnGeneration.step()
        """
        with self.container:
            iteration = iteration_result["iteration"]
            is_complete = iteration_result["is_complete"]
            
            # Header
            if is_complete:
                ui.label(f"✓ Iterasjon {iteration} – OPTIMAL LØSNING FUNNET!").classes('text-lg font-semibold text-green-600')
            else:
                ui.label(f"Iterasjon {iteration}").classes('text-lg font-semibold')
            
            ui.separator()
            
            # Master problem solution
            ui.label("Master-problem løsning").classes('text-base font-semibold')
            ui.label(f"Objektiv (antall ruller): {iteration_result['master_objective']:.4f}")
            
            # Current pattern usage
            pattern_usage = iteration_result["pattern_usage"]
            if pattern_usage:
                ui.label("Mønsterbruk (LP-løsning):").classes('font-semibold mt-2')
                
                rows = []
                for idx, pu in enumerate(pattern_usage):
                    pattern_desc_parts = []
                    for i, qty in enumerate(pu["pattern"].quantities):
                        if qty > 0:
                            pattern_desc_parts.append(f"P{i+1}: {qty}")
                    pattern_desc = ", ".join(pattern_desc_parts) if pattern_desc_parts else "Tom"
                    
                    rows.append({
                        "mønster": pattern_desc,
                        "antall": f"{pu['count']:.4f}"
                    })
                
                ui.table(
                    columns=[
                        {"name": "pattern", "label": "Mønster", "field": "mønster"},
                        {"name": "count", "label": "Antall ganger brukt", "field": "antall"},
                    ],
                    rows=rows,
                    row_key="mønster",
                ).classes('w-full')
                
                # Visual representation of solution
                ui.label("Visuell representasjon:").classes('font-semibold mt-2')
                viz_html = create_solution_visualization(pattern_usage, instance)
                ui.html(viz_html, sanitize=False)
            
            ui.separator()
            
            # Pricing subproblem results
            ui.label("Pricing subproblem (knapsack)").classes('text-base font-semibold')
            
            duals = iteration_result["duals"]
            ui.label("Dualverdier (per etterspørselsrestriksjon):").classes('font-semibold')
            duals_str = ", ".join([f"{d:.4f}" for d in duals])
            ui.markdown(f"```\n{duals_str}\n```")
            
            ui.label(f"Knapsack verdi (sum dual × antall): {iteration_result['knapsack_value']:.6f}")
            ui.label(f"Reduced cost = 1 - verdi: {iteration_result['reduced_cost']:.6f}")
            
            # New pattern or optimality
            if is_complete:
                ui.separator()
                with ui.card().classes('w-full').style('background: #E8F5E9; border-left: 5px solid #4CAF50; padding: 15px;'):
                    ui.markdown("### 🎉 Optimal løsning funnet!")
                    ui.markdown("**Stoppekriterium oppfylt:** Reduced cost ≥ 0, ingen kolonne med negativ reduced cost.")
                    ui.markdown(f"**Optimal verdi (LP):** {iteration_result['master_objective']:.4f} ruller")
                    
                    # Calculate heuristic solution
                    import math
                    heuristic_rolls = sum(math.ceil(pu['count']) for pu in pattern_usage)
                    ui.markdown(f"**Heuristisk løsning (rund opp):** {heuristic_rolls} ruller")
                
                # Add waste analysis (collapsible)
                ui.separator()
                with ui.expansion("♻️ Avfallsanalyse", value=False).classes('w-full'):
                    waste_html = create_waste_analysis(pattern_usage, instance)
                    ui.html(waste_html, sanitize=False)
                
                # Add demand satisfaction check (collapsible)
                ui.separator()
                with ui.expansion("✓ Etterspørsel-sjekk", value=False).classes('w-full'):
                    demand_html = create_demand_satisfaction_check(pattern_usage, instance)
                    ui.html(demand_html, sanitize=False)
            else:
                # Show new pattern that will be added
                new_pattern = iteration_result["pattern"]
                if new_pattern is not None:
                    ui.separator()
                    ui.label("Nytt mønster å legge til:").classes('text-base font-semibold text-blue-600')
                    ui.label(f"Sammensetning: {new_pattern.quantities}")
                    
                    used_len = sum(instance.product_lengths[i] * new_pattern.quantities[i]
                                  for i in range(len(new_pattern.quantities)))
                    ui.label(f"Brukt lengde: {used_len} / {instance.roll_length} cm "
                            f"(rest {instance.roll_length - used_len} cm)")
                    
                    # Visual representation
                    ui.label("Visuell representasjon:").classes('font-semibold mt-2')
                    pattern_svg = create_pattern_svg(new_pattern, instance.product_lengths,
                                                    instance.roll_length, width=400, height=50)
                    ui.html(pattern_svg, sanitize=False)
                    
                    ui.markdown("→ Dette mønsteret vil bli lagt til før neste iterasjon.")
                else:
                    ui.label("⚠ Ingen nytt mønster funnet (pricing feilet).")
            
            ui.separator()