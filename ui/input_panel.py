from nicegui import ui
from typing import List, Tuple, Optional
from core.data_structures import Pattern, CuttingStockInstance
from core.pattern_utils import validate_instance, validate_patterns


class InputPanel:

    def __init__(self):
        with ui.card().classes('w-1/2').style('border: 2px solid #2196F3; box-shadow: 0 4px 6px rgba(0,0,0,0.1);'):
            ui.label("📋 Input").classes('text-xl font-bold text-blue-700')

            # Problem definition section
            with ui.card().classes('w-full bg-blue-50').style('border: 1px solid #90CAF9;'):
                ui.label("Problem definisjon").classes('text-base font-semibold text-blue-900')
                
                self.roll_length = ui.number(label='Rull-lengde (cm)', value=390, min=1, step=1).props('outlined')

                self.n_products = ui.number(label='Antall produkter', value=3, min=1, step=1).props('outlined')
                ui.button("Oppdater produkt-tabell", on_click=self._rebuild_product_table).props('color=primary size=sm')

            ui.separator()
            ui.label("Produkter").classes('font-semibold text-base')
            self.products_container = ui.column().classes('w-full')
            self.product_rows = []  # list of dicts: {len_input, demand_input}

            ui.separator()
            ui.label("Mønstre").classes('font-semibold text-base')
            ui.markdown(
                "Skriv mønstre som kommaseparert liste, ett mønster per linje.\n"
                "Eksempel for 3 produkter: `2,0,1` betyr 2 av produkt 1, 0 av produkt 2, 1 av produkt 3."
            ).classes('text-sm text-gray-600')
            self.pattern_text = ui.textarea(label='Mønstre (valgfritt)', placeholder='2,0,1\n0,3,0', value='').props('outlined')

            ui.separator()
            ui.label("Kolonnegenerering – startkolonner").classes('font-semibold text-base')
            self.start_mode = ui.select(
                label="Startkolonner",
                options={
                    "auto_simple": "Auto: enkle mønstre (én produkttype per rull)",
                    "user": "Bruk mønstrene jeg skrev inn over",
                },
                value="auto_simple",
            ).props('outlined')

            # Configuration section (collapsible)
            ui.separator()
            with ui.expansion("⚙️ Konfigurasjon (løser-innstillinger)", value=False).classes('w-full').style('border: 1px solid #FFC107; background: #FFF9C4;'):
                ui.label("Løservalg").classes('font-semibold text-base')
                
                # MIP Solvers
                with ui.row().classes('w-full gap-2'):
                    self.mip_main = ui.select(
                        label='Hoved-MIP-løser',
                        options=['GUROBI', 'SCIP', 'HIGHS'],
                        value='HIGHS'
                    ).props('outlined').classes('flex-1')
                    
                    self.mip_backup = ui.select(
                        label='Reserve-MIP-løser',
                        options=['GUROBI', 'SCIP', 'HIGHS'],
                        value='SCIP'
                    ).props('outlined').classes('flex-1')
                
                # LP Solvers
                with ui.row().classes('w-full gap-2'):
                    self.lp_main = ui.select(
                        label='Hoved-LP-løser',
                        options=['GUROBI', 'SCIP', 'GLOP', 'HIGHS'],
                        value='GLOP'
                    ).props('outlined').classes('flex-1')
                    
                    self.lp_backup = ui.select(
                        label='Reserve-LP-løser',
                        options=['GUROBI', 'SCIP', 'GLOP', 'HIGHS'],
                        value='HIGHS'
                    ).props('outlined').classes('flex-1')
                
                ui.separator()
                
                # Verbose toggle
                self.verbose = ui.checkbox('Vis løser-utgang (verbose)', value=False).classes('text-sm')
                ui.label("Aktiverer detaljert utskrift fra løseren (kan gi mye output)").classes('text-xs text-gray-500')
                
                ui.separator()
                
                # Max rolls for natural model
                self.max_rolls = ui.number(
                    label='Max antall ruller (naturlig modell)',
                    value=None,
                    min=1,
                    step=1
                ).props('outlined clearable')
                ui.label("La stå tomt for å bruke summen av etterspørsler som øvre grense").classes('text-xs text-gray-500')

            self._rebuild_product_table()

    def _rebuild_product_table(self):
        self.products_container.clear()
        self.product_rows.clear()

        n = int(self.n_products.value or 1)
        with self.products_container:
            for i in range(n):
                with ui.row().classes('w-full'):
                    l_in = ui.number(label=f'Lengde produkt {i+1} (cm)', value=50, min=1, step=1).props('outlined').classes('w-1/2')
                    d_in = ui.number(label=f'Etterspørsel {i+1}', value=10, min=0, step=1).props('outlined').classes('w-1/2')
                    self.product_rows.append({"len": l_in, "dem": d_in})

    def get_instance_data(self):
        roll_length = int(self.roll_length.value)
        product_lengths = [int(r["len"].value) for r in self.product_rows]
        demands = [int(r["dem"].value) for r in self.product_rows]
        return {"roll_length": roll_length, "product_lengths": product_lengths, "demands": demands}

    def _parse_patterns_text(self, n_products: int) -> List[Pattern]:
        raw = (self.pattern_text.value or "").strip()
        if not raw:
            return []
        patterns = []
        for line in raw.splitlines():
            line = line.strip()
            if not line:
                continue
            parts = [p.strip() for p in line.split(",")]
            if len(parts) != n_products:
                # ignore malformed lines for now (we can add validation later)
                continue
            try:
                q = [int(x) for x in parts]
            except ValueError:
                continue
            if all(v == 0 for v in q):
                continue
            patterns.append(Pattern(q))
        return patterns

    def get_user_patterns(self) -> List[Pattern]:
        n = int(self.n_products.value or 1)
        return self._parse_patterns_text(n)

    def get_initial_patterns(self, instance: CuttingStockInstance) -> List[Pattern]:
        if self.start_mode.value == "user":
            pats = self.get_user_patterns()
            if pats:
                return pats
            # fallback hvis bruker ikke skrev noe fornuftig
        return self._auto_simple_patterns(instance)

    def _auto_simple_patterns(self, instance: CuttingStockInstance) -> List[Pattern]:
        pats = []
        for i, li in enumerate(instance.product_lengths):
            qty = [0] * len(instance.product_lengths)
            qty[i] = instance.roll_length // li  # så mange som får plass
            if qty[i] > 0:
                pats.append(Pattern(qty))
        # Hvis alt er for stort (burde ikke skje), legg inn null (men da feiler master)
        return pats
    
    def validate_inputs(self) -> Tuple[bool, Optional[str]]:
        """
        Validate current input values before solving.
        
        Returns:
            Tuple (is_valid, error_message):
            - If valid: (True, None)
            - If invalid: (False, "Norwegian error message")
        """
        try:
            data = self.get_instance_data()
            return validate_instance(
                data["roll_length"],
                data["product_lengths"],
                data["demands"]
            )
        except Exception as e:
            return (False, f"Feil ved lesing av input: {str(e)}")
    
    def validate_patterns_input(self, instance: CuttingStockInstance) -> Tuple[bool, Optional[str]]:
        """
        Validate user-entered patterns against the instance.
        
        Args:
            instance: CuttingStockInstance object to validate patterns against
        
        Returns:
            Tuple (is_valid, error_message):
            - If valid: (True, None)
            - If invalid: (False, "Norwegian error message")
        """
        try:
            # Parse patterns from text input
            patterns = self.get_user_patterns()
            
            # Use validate_patterns from pattern_utils
            return validate_patterns(
                patterns,
                len(instance.product_lengths),
                instance.product_lengths,
                instance.roll_length
            )
        except Exception as e:
            return (False, f"Feil ved validering av mønstre: {str(e)}")
    
    def get_mip_solvers(self) -> Tuple[str, str]:
        """
        Get MIP solver configuration.
        
        Returns:
            Tuple of (main_solver, backup_solver)
        """
        return (self.mip_main.value, self.mip_backup.value)
    
    def get_lp_solvers(self) -> Tuple[str, str]:
        """
        Get LP solver configuration.
        
        Returns:
            Tuple of (main_solver, backup_solver)
        """
        return (self.lp_main.value, self.lp_backup.value)
    
    def get_solver_verbose(self) -> bool:
        """
        Get solver verbose output setting.
        
        Returns:
            Boolean indicating whether to show solver output
        """
        return self.verbose.value
    
    def get_max_rolls(self) -> Optional[int]:
        """
        Get maximum number of rolls for natural model.
        
        Returns:
            Integer max rolls, or None to use sum of demands
        """
        if self.max_rolls.value is None or self.max_rolls.value == '':
            return None
        return int(self.max_rolls.value)