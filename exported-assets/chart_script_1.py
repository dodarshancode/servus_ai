import plotly.graph_objects as go
import pandas as pd

# Manufacturer data from the provided JSON
manufacturers_data = {
    "KUKA": 8, 
    "SIEMENS": 18, 
    "DEHN - ST": 15, 
    "SENSOPART": 6, 
    "TOPEX": 2, 
    "Loftware": 1, 
    "DEHN-ST": 3, 
    "DEHN - PT": 4, 
    "Universal Robots": 1, 
    "DEHN - REZ": 5
}

# Create abbreviated manufacturer names to fit 15-character limit
manufacturer_mapping = {
    "KUKA": "KUKA",
    "SIEMENS": "SIEMENS", 
    "DEHN - ST": "DEHN - ST",
    "SENSOPART": "SENSOPART",
    "TOPEX": "TOPEX",
    "Loftware": "Loftware",
    "DEHN-ST": "DEHN-ST",
    "DEHN - PT": "DEHN - PT",
    "Universal Robots": "Univ Robots",
    "DEHN - REZ": "DEHN - REZ"
}

# Convert to lists for pie chart
manufacturers = []
counts = []
colors = ['#1FB8CD', '#DB4545', '#2E8B57', '#5D878F', '#D2BA4C', '#B4413C', '#964325', '#944454', '#13343B', '#DB4545']

for i, (original_name, count) in enumerate(manufacturers_data.items()):
    abbreviated_name = manufacturer_mapping[original_name]
    manufacturers.append(abbreviated_name)
    counts.append(count)

# Create pie chart
fig = go.Figure()

fig.add_trace(go.Pie(
    labels=manufacturers,
    values=counts,
    marker_colors=colors[:len(manufacturers)],
    hovertemplate='<b>%{label}</b><br>Count: %{value}<br>Percentage: %{percent}<extra></extra>',
    textinfo='label+percent'
))

fig.update_layout(
    title="Manufacturer Distribution",
    uniformtext_minsize=14, 
    uniformtext_mode='hide'
)

fig.write_image("manufacturer_chart.png")