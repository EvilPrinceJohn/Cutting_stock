from nicegui import ui
from ui.layout import create_layout

create_layout()

# Set a very long reconnect timeout to handle long-running optimizations
# This prevents the frontend from disconnecting during complex problem solving
ui.run(title='Cutting Stock – Column Generation Demo', reconnect_timeout=300.0)