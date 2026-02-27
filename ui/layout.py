from nicegui import ui
from ui.input_panel import InputPanel
from ui.results_panel import ResultsPanel
from core.data_structures import CuttingStockInstance, Pattern
from models.natural_model import solve_natural
from models.static_master import solve_static_master
from column_generation.engine import ColumnGenerationEngine, InteractiveColumnGeneration
from core.pattern_utils import validate_patterns


# Global state for interactive column generation
cg_engine_instance = None


def create_layout():
    # Enhanced header with styling
    with ui.card().classes('w-full').style('background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px;'):
        ui.label("🔪 Cutting Stock Demo – Column Generation").classes('text-3xl font-bold')
        ui.markdown("**Pedagogisk verktøy for å lære kolonnegenerering i skjæreproblemet**").classes('text-lg')
        ui.label("Skriv inn rull-lengde, produktlengder og etterspørsel. Velg løsemetode.").classes('text-sm opacity-90')

    with ui.row().classes('w-full items-stretch gap-4'):
        input_panel = InputPanel()
        results_panel = ResultsPanel()

    def build_instance():
        data = input_panel.get_instance_data()
        instance = CuttingStockInstance(
            roll_length=data["roll_length"],
            product_lengths=data["product_lengths"],
            demands=data["demands"],
        )
        return instance

    def on_run_natural_mip():
        results_panel.clear()
        
        # Validate inputs
        is_valid, error_msg = input_panel.validate_inputs()
        if not is_valid:
            results_panel.show_error(error_msg)
            return
        
        instance = build_instance()
        
        # Get solver configuration
        mip_main, mip_backup = input_panel.get_mip_solvers()
        verbose = input_panel.get_solver_verbose()
        max_rolls = input_panel.get_max_rolls()
        
        res = solve_natural(instance, integer=True,
                          preferred_solver=mip_main,
                          fallback_solver=mip_backup,
                          verbose=verbose,
                          max_rolls=max_rolls)
        results_panel.show_natural_solution(instance, res, title="Naturlig modell (MIP)")

    def on_run_natural_lp():
        results_panel.clear()
        
        # Validate inputs
        is_valid, error_msg = input_panel.validate_inputs()
        if not is_valid:
            results_panel.show_error(error_msg)
            return
        
        instance = build_instance()
        
        # Get solver configuration
        lp_main, lp_backup = input_panel.get_lp_solvers()
        verbose = input_panel.get_solver_verbose()
        max_rolls = input_panel.get_max_rolls()
        
        res = solve_natural(instance, integer=False,
                          preferred_solver=lp_main,
                          fallback_solver=lp_backup,
                          verbose=verbose,
                          max_rolls=max_rolls)
        results_panel.show_natural_solution(instance, res, title="Naturlig modell (LP-relaksasjon)")

    def on_run_static_master_int():
        """
        Statisk mønster-master med heltall: brukeren angir mønstre.
        """
        results_panel.clear()
        
        try:
            # Validate instance data first
            is_valid, error_msg = input_panel.validate_inputs()
            if not is_valid:
                results_panel.show_error(error_msg)
                return
            
            # Get instance data
            instance = build_instance()
            
            # Validate patterns
            is_valid, error_msg = input_panel.validate_patterns_input(instance)
            if not is_valid:
                results_panel.show_error(error_msg)
                return
            
            # Get user-provided patterns (we know they're valid now)
            patterns = input_panel.get_user_patterns()
            
            # Get solver configuration
            mip_main, mip_backup = input_panel.get_mip_solvers()
            verbose = input_panel.get_solver_verbose()
            
            # Solve the static master problem with integer variables
            res = solve_static_master(instance, patterns, integer=True,
                                     preferred_solver=mip_main,
                                     fallback_solver=mip_backup,
                                     verbose=verbose)
            
            # Display results
            results_panel.show_static_solution(instance, patterns, res, title="Statisk master (heltall)")
            
        except Exception as e:
            results_panel.show_error(f"Feil under kjøring av statisk master:\n{str(e)}")

    def on_run_column_generation():
        """Run column generation to completion (batch mode)."""
        results_panel.clear()
        
        # Validate instance data
        is_valid, error_msg = input_panel.validate_inputs()
        if not is_valid:
            results_panel.show_error(error_msg)
            return
        
        instance = build_instance()
        
        # Get initial patterns
        initial_patterns = input_panel.get_initial_patterns(instance)
        
        # If using user patterns, validate them
        if input_panel.start_mode.value == "user":
            is_valid, error_msg = validate_patterns(
                initial_patterns,
                len(instance.product_lengths),
                instance.product_lengths,
                instance.roll_length
            )
            if not is_valid:
                results_panel.show_error(error_msg)
                return
        
        # Get solver configuration
        mip_main, mip_backup = input_panel.get_mip_solvers()
        lp_main, lp_backup = input_panel.get_lp_solvers()
        verbose = input_panel.get_solver_verbose()
        
        engine = ColumnGenerationEngine(instance, initial_patterns,
                                       mip_preferred=mip_main,
                                       mip_fallback=mip_backup,
                                       lp_preferred=lp_main,
                                       lp_fallback=lp_backup,
                                       verbose=verbose)

        result = engine.run()
        results_panel.show_cg_log(instance, initial_patterns=initial_patterns, result=result)

    def on_start_interactive_cg():
        """Initialize interactive column generation mode."""
        global cg_engine_instance
        
        results_panel.clear()
        
        # Validate instance data
        is_valid, error_msg = input_panel.validate_inputs()
        if not is_valid:
            results_panel.show_error(error_msg)
            return
        
        instance = build_instance()
        initial_patterns = input_panel.get_initial_patterns(instance)
        
        # If using user patterns, validate them
        if input_panel.start_mode.value == "user":
            is_valid, error_msg = validate_patterns(
                initial_patterns,
                len(instance.product_lengths),
                instance.product_lengths,
                instance.roll_length
            )
            if not is_valid:
                results_panel.show_error(error_msg)
                return
        
        # Get solver configuration
        mip_main, mip_backup = input_panel.get_mip_solvers()
        lp_main, lp_backup = input_panel.get_lp_solvers()
        verbose = input_panel.get_solver_verbose()
        
        # Create new interactive engine
        cg_engine_instance = InteractiveColumnGeneration(instance, initial_patterns,
                                                         mip_preferred=mip_main,
                                                         mip_fallback=mip_backup,
                                                         lp_preferred=lp_main,
                                                         lp_fallback=lp_backup,
                                                         verbose=verbose)
        
        # Show initial state
        results_panel.show_cg_interactive_start(instance, initial_patterns)
        
        # Enable interactive buttons
        btn_next_iteration.set_enabled(True)
        btn_run_to_completion.set_enabled(True)
        btn_start_interactive.set_text("↻ Restart interaktiv CG")

    def on_next_iteration():
        """Execute one iteration of column generation."""
        global cg_engine_instance
        
        if cg_engine_instance is None:
            results_panel.show_message("Feil: Ingen aktiv kolonnegenerering. Klikk 'Start interaktiv CG' først.")
            return
        
        if cg_engine_instance.is_complete:
            results_panel.show_message("Algoritmen er allerede ferdig. Klikk 'Restart' for å starte på nytt.")
            return
        
        # Execute one step
        iteration_result = cg_engine_instance.step()
        
        # Update display with current iteration
        results_panel.show_cg_current_state(cg_engine_instance.instance, iteration_result)
        
        # If complete, disable the next iteration button
        if iteration_result["is_complete"]:
            btn_next_iteration.set_enabled(False)
            btn_run_to_completion.set_enabled(False)

    def on_run_to_completion():
        """Run all remaining iterations to completion."""
        global cg_engine_instance
        
        if cg_engine_instance is None:
            results_panel.show_message("Feil: Ingen aktiv kolonnegenerering. Klikk 'Start interaktiv CG' først.")
            return
        
        if cg_engine_instance.is_complete:
            results_panel.show_message("Algoritmen er allerede ferdig.")
            return
        
        # Get initial pattern count before running
        initial_pattern_count = len(cg_engine_instance.patterns) - cg_engine_instance.iteration
        
        # Run remaining iterations
        iteration_count = 0
        while not cg_engine_instance.is_complete:
            cg_engine_instance.step()
            iteration_count += 1
            # Safety check to prevent infinite loops
            if iteration_count > 1000:
                results_panel.show_message("Stoppet etter 1000 iterasjoner (sikkerhetsgrense).")
                break
        
        # Get final state
        state = cg_engine_instance.get_current_state()
        
        # Build result dict compatible with show_cg_log
        result = {
            "log": cg_engine_instance.get_full_log(),
            "final_objective": cg_engine_instance.log[-1]["master_objective"] if cg_engine_instance.log else 0,
            "pattern_usage": state["current_solution"],
            "total_patterns": state["num_patterns"]
        }
        
        # Get initial patterns (reconstruct from beginning of pattern list)
        initial_patterns = cg_engine_instance.patterns[:initial_pattern_count]
        
        # Show complete log
        results_panel.show_cg_log(
            cg_engine_instance.instance,
            initial_patterns=initial_patterns,
            result=result
        )
        
        # Disable buttons
        btn_next_iteration.set_enabled(False)
        btn_run_to_completion.set_enabled(False)

    # Main method buttons with enhanced styling
    ui.label("Løsemetoder").classes('text-xl font-bold mt-4 mb-2')
    with ui.card().classes('w-full').style('background: #f5f5f5; padding: 15px;'):
        with ui.row().classes('w-full gap-2'):
            ui.button("1️⃣ Naturlig modell (heltall)", on_click=on_run_natural_mip).props('color=primary size=lg').classes('flex-1')
            ui.button("2️⃣ Naturlig modell (LP)", on_click=on_run_natural_lp).props('color=info size=lg').classes('flex-1')
        with ui.row().classes('w-full gap-2 mt-2'):
            ui.button("3️⃣ Statisk master (heltall)", on_click=on_run_static_master_int).props('color=secondary size=lg').classes('flex-1')
            ui.button("4️⃣ Kolonnegenerering (komplett)", on_click=on_run_column_generation).props('color=positive size=lg').classes('flex-1')

    ui.separator().classes('my-4')
    
    # Interactive column generation controls with enhanced styling
    ui.label("Interaktiv kolonnegenerering (steg-for-steg)").classes('text-xl font-bold mb-2')
    with ui.card().classes('w-full').style('background: #E8F5E9; padding: 15px; border: 2px solid #4CAF50;'):
        with ui.row().classes('w-full gap-2'):
            btn_start_interactive = ui.button("🎓 Start interaktiv CG", on_click=on_start_interactive_cg).props('color=positive size=lg').classes('flex-1')
            btn_next_iteration = ui.button("→ Neste iterasjon", on_click=on_next_iteration).props('color=secondary size=md').classes('flex-1')
            btn_run_to_completion = ui.button("⏩ Kjør til slutt", on_click=on_run_to_completion).props('color=warning size=md').classes('flex-1')
    
    # Initially disable step buttons
    btn_next_iteration.set_enabled(False)
    btn_run_to_completion.set_enabled(False)

    ui.separator().classes('my-4')
    
    # Help section with better styling
    with ui.expansion("💡 Tips og hjelpeinformasjon", value=False).classes('w-full').style('background: #FFF3E0;'):
        ui.markdown("""
        **Kolonnegenerering:**
        - Start med 'enkle mønstre' (kun én produkttype per rull) for å se hvordan algoritmen forbedrer løsningen
        - Algoritmen finner optimale mønstre iterativt ved å løse et master-problem og et pricing-subproblem
        
        **Interaktiv modus:**
        - Klikk 'Start interaktiv CG' for å initialisere
        - Bruk 'Neste iterasjon' for å gå gjennom algoritmen steg-for-steg
        - Bruk 'Kjør til slutt' for å fullføre resten av iterasjonene automatisk
        
        **Løser-konfigurasjon:**
        - Åpne 'Konfigurasjon' seksjon i input-panelet for å velge løsere
        - MIP-løsere brukes for heltallsmodeller og pricing-subproblem
        - LP-løsere brukes for LP-relaksering og master-problem
        """).classes('text-sm')