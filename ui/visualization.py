"""
Visualization module for cutting stock patterns.
Creates SVG-based visual representations of cutting patterns to help students
understand how rolls are cut.
"""
from core.data_structures import Pattern, CuttingStockInstance


# Color palette for different product types (color-blind friendly)
COLORS = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#FFA07A', '#98D8C8', '#F7DC6F', '#AE8FD9', '#FF8B94']
WASTE_COLOR = '#E0E0E0'
BORDER_COLOR = '#333333'


def _calculate_utilization(pattern: Pattern, product_lengths: list[int], roll_length: int) -> float:
    """
    Calculate the percentage of the roll that is used.
    
    Args:
        pattern: Pattern object with quantities list
        product_lengths: List of product lengths in cm
        roll_length: Total roll length in cm
        
    Returns:
        Utilization percentage (0-100)
    """
    used_length = sum(pattern.quantities[i] * product_lengths[i] for i in range(len(pattern.quantities)))
    return (used_length / roll_length) * 100 if roll_length > 0 else 0


def create_pattern_svg(pattern: Pattern, product_lengths: list[int], roll_length: int, 
                       width: int = 400, height: int = 60) -> str:
    """
    Create an SVG visualization of a single cutting pattern showing colored segments.
    
    Args:
        pattern: Pattern object with quantities list
        product_lengths: List of product lengths in cm
        roll_length: Total roll length in cm
        width: SVG width in pixels (default 400)
        height: SVG height in pixels (default 60)
        
    Returns:
        SVG string representing the pattern visualization
    """
    # Calculate dimensions
    bar_height = height - 20  # Leave space for labels
    bar_y = 10
    
    # Calculate scale: pixels per cm
    scale = width / roll_length
    
    # Start building SVG
    svg_parts = [f'<svg width="{width}" height="{height}" xmlns="http://www.w3.org/2000/svg">']
    
    # Draw roll border
    svg_parts.append(f'<rect x="0" y="{bar_y}" width="{width}" height="{bar_height}" '
                    f'fill="none" stroke="{BORDER_COLOR}" stroke-width="2"/>')
    
    # Track current position
    current_x = 0
    
    # Draw each product segment
    for product_idx, quantity in enumerate(pattern.quantities):
        if quantity == 0:
            continue
            
        product_length = product_lengths[product_idx]
        color = COLORS[product_idx % len(COLORS)]
        
        # Draw each piece of this product
        for piece in range(quantity):
            segment_width = product_length * scale
            
            # Draw colored rectangle for this piece
            svg_parts.append(
                f'<rect x="{current_x}" y="{bar_y}" width="{segment_width}" height="{bar_height}" '
                f'fill="{color}" stroke="{BORDER_COLOR}" stroke-width="1"/>'
            )
            
            # Add text label if segment is wide enough
            if segment_width > 30:
                text_x = current_x + segment_width / 2
                text_y = bar_y + bar_height / 2
                svg_parts.append(
                    f'<text x="{text_x}" y="{text_y}" text-anchor="middle" '
                    f'dominant-baseline="middle" font-size="12" font-weight="bold" fill="white">'
                    f'P{product_idx + 1}</text>'
                )
            
            current_x += segment_width
    
    # Calculate waste
    used_length = sum(pattern.quantities[i] * product_lengths[i] for i in range(len(pattern.quantities)))
    waste_length = roll_length - used_length
    
    # Draw waste segment if there is any
    if waste_length > 0:
        waste_width = waste_length * scale
        svg_parts.append(
            f'<rect x="{current_x}" y="{bar_y}" width="{waste_width}" height="{bar_height}" '
            f'fill="{WASTE_COLOR}" stroke="{BORDER_COLOR}" stroke-width="1"/>'
        )
        
        # Add waste label if wide enough
        if waste_width > 40:
            text_x = current_x + waste_width / 2
            text_y = bar_y + bar_height / 2
            svg_parts.append(
                f'<text x="{text_x}" y="{text_y}" text-anchor="middle" '
                f'dominant-baseline="middle" font-size="11" fill="#666">'
                f'Avfall</text>'
            )
    
    svg_parts.append('</svg>')
    
    return ''.join(svg_parts)


def create_solution_visualization(pattern_usage: list[dict], instance: CuttingStockInstance) -> str:
    """
    Create a comprehensive visualization showing all patterns used in a solution.
    
    Args:
        pattern_usage: List of dicts with keys: 'pattern', 'count', and optionally other fields
        instance: CuttingStockInstance object
        
    Returns:
        HTML string containing all pattern visualizations stacked vertically
    """
    html_parts = ['<div style="display: flex; flex-direction: column; gap: 15px; margin-top: 10px;">']
    
    for idx, pu in enumerate(pattern_usage):
        pattern = pu["pattern"]
        count = pu["count"]
        
        # Skip patterns that aren't used
        if count <= 0:
            continue
        
        # Calculate utilization
        used_length = sum(pattern.quantities[i] * instance.product_lengths[i] 
                         for i in range(len(pattern.quantities)))
        utilization_pct = (used_length / instance.roll_length) * 100
        waste_length = instance.roll_length - used_length
        
        # Create pattern description
        pattern_desc_parts = []
        for i, qty in enumerate(pattern.quantities):
            if qty > 0:
                pattern_desc_parts.append(f"Produkt {i + 1}: {qty}")
        pattern_desc = ", ".join(pattern_desc_parts) if pattern_desc_parts else "Tom"
        
        # Create SVG for this pattern
        svg = create_pattern_svg(pattern, instance.product_lengths, instance.roll_length, 
                                width=500, height=60)
        
        # Build the row HTML
        html_parts.append('<div style="border: 1px solid #ddd; padding: 12px; border-radius: 4px; background: #fafafa;">')
        
        # Pattern info header
        html_parts.append(f'<div style="margin-bottom: 8px; font-weight: 600;">')
        html_parts.append(f'Mønster {idx + 1}: {pattern_desc}')
        html_parts.append('</div>')
        
        # SVG visualization
        html_parts.append('<div style="margin-bottom: 8px;">')
        html_parts.append(svg)
        html_parts.append('</div>')
        
        # Usage info
        html_parts.append('<div style="display: flex; gap: 20px; font-size: 14px; color: #555;">')
        html_parts.append(f'<span><strong>Antall ganger brukt:</strong> {count:.4g}</span>')
        html_parts.append(f'<span><strong>Utnyttelse:</strong> {utilization_pct:.1f}% '
                         f'({used_length}/{instance.roll_length} cm)</span>')
        html_parts.append(f'<span><strong>Avfall:</strong> {waste_length} cm</span>')
        html_parts.append('</div>')
        
        html_parts.append('</div>')
    
    html_parts.append('</div>')
    
    return ''.join(html_parts)


def create_pattern_legend(product_lengths: list[int]) -> str:
    """
    Create a legend showing the color coding for each product type.
    
    Args:
        product_lengths: List of product lengths in cm
        
    Returns:
        HTML string with color legend
    """
    html_parts = ['<div style="display: flex; gap: 15px; flex-wrap: wrap; margin: 10px 0; '
                  'padding: 10px; background: #f5f5f5; border-radius: 4px;">']
    
    for i, length in enumerate(product_lengths):
        color = COLORS[i % len(COLORS)]
        html_parts.append(
            f'<div style="display: flex; align-items: center; gap: 6px;">'
            f'<div style="width: 20px; height: 20px; background: {color}; '
            f'border: 1px solid #333; border-radius: 2px;"></div>'
            f'<span style="font-size: 14px;">Produkt {i + 1} ({length} cm)</span>'
            f'</div>'
        )
    
    # Add waste legend
    html_parts.append(
        f'<div style="display: flex; align-items: center; gap: 6px;">'
        f'<div style="width: 20px; height: 20px; background: {WASTE_COLOR}; '
        f'border: 1px solid #333; border-radius: 2px;"></div>'
        f'<span style="font-size: 14px;">Avfall</span>'
        f'</div>'
    )
    
    html_parts.append('</div>')
    
    return ''.join(html_parts)


def create_convergence_plot(iteration_log: list) -> dict:
    """
    Create data for a line chart showing column generation convergence.
    
    Args:
        iteration_log: List of iteration dicts with 'value' (knapsack objective)
        
    Returns:
        Dict with data for plotting
    """
    if not iteration_log:
        return None
    
    # Extract iteration data
    iterations = list(range(len(iteration_log)))
    reduced_costs = [entry.get('reduced_cost', 0) for entry in iteration_log]
    knapsack_values = [entry.get('value', 0) for entry in iteration_log]
    
    return {
        'iterations': iterations,
        'reduced_costs': reduced_costs,
        'knapsack_values': knapsack_values
    }


def create_objective_comparison_chart(results: dict) -> str:
    """
    Create a bar chart comparing objective values across different methods.
    
    Args:
        results: Dict with keys like 'natural_mip', 'natural_lp', 'static_master',
                'cg_lp', 'cg_heuristic', each containing 'objective' value
        
    Returns:
        HTML string with plotly bar chart
    """
    if not results:
        return "<p>Ingen resultater å sammenligne ennå. Kjør ulike løsemetoder først.</p>"
    
    # Extract available results
    methods = []
    objectives = []
    colors = []
    
    method_config = {
        'natural_mip': ('Naturlig MIP', '#2196F3'),
        'natural_lp': ('Naturlig LP', '#64B5F6'),
        'static_master': ('Statisk Master', '#9C27B0'),
        'cg_lp': ('CG LP-optimal', '#4CAF50'),
        'cg_heuristic': ('CG Heuristikk', '#8BC34A')
    }
    
    for key, (label, color) in method_config.items():
        if key in results and results[key] is not None:
            methods.append(label)
            objectives.append(results[key])
            colors.append(color)
    
    if not methods:
        return "<p>Ingen resultater å sammenligne ennå.</p>"
    
    html = f"""
    <div id="objective-comparison" style="width: 100%; height: 400px;"></div>
    <script src="https://cdn.plot.ly/plotly-2.26.0.min.js"></script>
    <script>
        var methods = {methods};
        var objectives = {objectives};
        var colors = {colors};
        
        var trace = {{
            x: methods,
            y: objectives,
            type: 'bar',
            marker: {{
                color: colors,
                line: {{color: '#333', width: 2}}
            }},
            text: objectives.map(v => v.toFixed(2)),
            textposition: 'auto',
            hovertemplate: '<b>%{{x}}</b><br>Objektiv: %{{y:.2f}} ruller<extra></extra>'
        }};
        
        var layout = {{
            title: 'Sammenligning av Objektive Verdier',
            xaxis: {{
                title: 'Løsemetode',
                tickangle: -45
            }},
            yaxis: {{
                title: 'Antall Ruller',
                gridcolor: '#e0e0e0'
            }},
            plot_bgcolor: '#fafafa',
            margin: {{b: 120}}
        }};
        
        Plotly.newPlot('objective-comparison', [trace], layout, {{responsive: true}});
    </script>
    """
    
    return html


def create_waste_analysis(pattern_usage: list, instance) -> str:
    """
    Create waste analysis visualization showing efficiency metrics.
    
    Args:
        pattern_usage: List of dicts with 'pattern' and 'count'
        instance: CuttingStockInstance
        
    Returns:
        HTML string with waste statistics and charts
    """
    if not pattern_usage:
        return "<p>Ingen mønstre å analysere.</p>"
    
    total_rolls = sum(pu['count'] for pu in pattern_usage)
    total_waste = 0
    total_used = 0
    pattern_wastes = []
    
    for pu in pattern_usage:
        pattern = pu['pattern']
        count = pu['count']
        
        used_length = sum(pattern.quantities[i] * instance.product_lengths[i]
                         for i in range(len(pattern.quantities)))
        waste = instance.roll_length - used_length
        
        total_waste += waste * count
        total_used += used_length * count
        pattern_wastes.append({
            'pattern': str(pattern.quantities),
            'waste': waste,
            'utilization': (used_length / instance.roll_length) * 100
        })
    
    avg_utilization = (total_used / (total_rolls * instance.roll_length)) * 100 if total_rolls > 0 else 0
    
    # Create HTML with statistics
    html_parts = ['<div style="padding: 15px; background: #f9f9f9; border-radius: 8px;">']
    html_parts.append('<h3 style="margin-top: 0;">📊 Avfallsanalyse</h3>')
    
    # Summary statistics
    html_parts.append('<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin-bottom: 20px;">')
    
    stats = [
        ('Totalt antall ruller', f'{total_rolls:.2f}'),
        ('Totalt avfall', f'{total_waste:.0f} cm'),
        ('Gjennomsnittlig utnyttelse', f'{avg_utilization:.1f}%'),
        ('Totalt brukt lengde', f'{total_used:.0f} cm')
    ]
    
    for label, value in stats:
        html_parts.append(f'''
        <div style="background: white; padding: 12px; border-radius: 4px; border-left: 4px solid #2196F3;">
            <div style="font-size: 12px; color: #666; margin-bottom: 4px;">{label}</div>
            <div style="font-size: 20px; font-weight: bold; color: #333;">{value}</div>
        </div>
        ''')
    
    html_parts.append('</div>')
    
    # Per-pattern waste table
    html_parts.append('<h4>Avfall per mønster:</h4>')
    html_parts.append('<table style="width: 100%; border-collapse: collapse; background: white;">')
    html_parts.append('<tr style="background: #2196F3; color: white;">')
    html_parts.append('<th style="padding: 10px; text-align: left;">Mønster</th>')
    html_parts.append('<th style="padding: 10px; text-align: right;">Avfall (cm)</th>')
    html_parts.append('<th style="padding: 10px; text-align: right;">Utnyttelse (%)</th>')
    html_parts.append('</tr>')
    
    for pw in pattern_wastes:
        util_color = '#4CAF50' if pw['utilization'] >= 80 else '#FF9800' if pw['utilization'] >= 60 else '#F44336'
        html_parts.append(f'<tr style="border-bottom: 1px solid #ddd;">')
        html_parts.append(f'<td style="padding: 8px;">{pw["pattern"]}</td>')
        html_parts.append(f'<td style="padding: 8px; text-align: right;">{pw["waste"]:.0f}</td>')
        html_parts.append(f'<td style="padding: 8px; text-align: right; color: {util_color}; font-weight: bold;">{pw["utilization"]:.1f}%</td>')
        html_parts.append('</tr>')
    
    html_parts.append('</table>')
    html_parts.append('</div>')
    
    return ''.join(html_parts)


def create_demand_satisfaction_check(pattern_usage: list, instance) -> str:
    """
    Create a visual display showing which demands are satisfied.
    
    Args:
        pattern_usage: List of dicts with 'pattern' and 'count'
        instance: CuttingStockInstance
        
    Returns:
        HTML string showing demand satisfaction status
    """
    if not pattern_usage:
        return "<p>Ingen løsning å sjekke.</p>"
    
    n_products = len(instance.product_lengths)
    produced = [0] * n_products
    
    # Calculate total production for each product
    for pu in pattern_usage:
        pattern = pu['pattern']
        count = pu['count']
        for i in range(n_products):
            produced[i] += pattern.quantities[i] * count
    
    # Create HTML
    html_parts = ['<div style="padding: 15px; background: #f0f8ff; border-radius: 8px;">']
    html_parts.append('<h3 style="margin-top: 0;">✓ Etterspørsel-sjekk</h3>')
    html_parts.append('<div style="display: flex; flex-direction: column; gap: 10px;">')
    
    for i in range(n_products):
        demand = instance.demands[i]
        prod = produced[i]
        satisfied = prod >= demand
        oversupply = prod - demand
        
        if satisfied and oversupply < 0.01:  # Exactly met (within tolerance)
            icon = '✅'
            color = '#4CAF50'
            status = 'Eksakt oppfylt'
        elif satisfied:
            icon = '⚠️'
            color = '#FF9800'
            status = f'Over-produsert (+{oversupply:.2f})'
        else:
            icon = '❌'
            color = '#F44336'
            status = f'Under-produsert ({oversupply:.2f})'
        
        html_parts.append(f'''
        <div style="background: white; padding: 12px; border-radius: 4px; border-left: 4px solid {color}; display: flex; align-items: center; gap: 10px;">
            <span style="font-size: 24px;">{icon}</span>
            <div style="flex: 1;">
                <div style="font-weight: bold;">Produkt {i+1} ({instance.product_lengths[i]} cm)</div>
                <div style="font-size: 14px; color: #666;">
                    Etterspørsel: {demand} | Produsert: {prod:.2f} | Status: <span style="color: {color}; font-weight: bold;">{status}</span>
                </div>
            </div>
        </div>
        ''')
    
    html_parts.append('</div>')
    html_parts.append('</div>')
    
    return ''.join(html_parts)
