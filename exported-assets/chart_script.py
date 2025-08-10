import plotly.graph_objects as go
import numpy as np

# Define component positions in a more logical flow layout
components = {
    "Problem Input": {"x": 1, "y": 4, "color": "#1FB8CD", "tech": "Flask/Web"},
    "Knowledge Base": {"x": 4, "y": 4, "color": "#DB4545", "tech": "JSON/CSV"}, 
    "ASP Engine": {"x": 2.5, "y": 2.5, "color": "#2E8B57", "tech": "Clingo/ASP"},
    "Recommendation Engine": {"x": 2.5, "y": 1, "color": "#5D878F", "tech": "Multi-criteria"},
    "Output Interface": {"x": 1, "y": 1, "color": "#D2BA4C", "tech": "UI/Visual"}
}

# Connection data with labels
connections = [
    {"from": "Problem Input", "to": "ASP Engine", "label": "Problem Spec", "path": [(1, 4), (2.5, 2.5)]},
    {"from": "Knowledge Base", "to": "ASP Engine", "label": "Facts/Rules", "path": [(4, 4), (2.5, 2.5)]},
    {"from": "ASP Engine", "to": "Recommendation Engine", "label": "Valid Config", "path": [(2.5, 2.5), (2.5, 1)]},
    {"from": "Recommendation Engine", "to": "Output Interface", "label": "Solutions", "path": [(2.5, 1), (1, 1)]},
    {"from": "Output Interface", "to": "Problem Input", "label": "Feedback", "path": [(1, 1), (1, 4)]}
]

fig = go.Figure()

# Add connection arrows
for conn in connections:
    path = conn["path"]
    x_coords = [p[0] for p in path]
    y_coords = [p[1] for p in path]
    
    # Add arrow line
    fig.add_trace(go.Scatter(
        x=x_coords, y=y_coords,
        mode='lines',
        line=dict(color='#13343B', width=2),
        showlegend=False,
        hoverinfo='skip'
    ))
    
    # Add arrowhead
    if len(path) >= 2:
        x0, y0 = path[-2]
        x1, y1 = path[-1]
        
        # Calculate arrow direction
        dx, dy = x1 - x0, y1 - y0
        length = np.sqrt(dx**2 + dy**2)
        if length > 0:
            dx_norm, dy_norm = dx/length, dy/length
            
            # Arrow head points
            arrow_len = 0.15
            arrow_x = [x1, x1 - arrow_len*dx_norm + 0.05*dy_norm, x1 - arrow_len*dx_norm - 0.05*dy_norm, x1]
            arrow_y = [y1, y1 - arrow_len*dy_norm - 0.05*dx_norm, y1 - arrow_len*dy_norm + 0.05*dx_norm, y1]
            
            fig.add_trace(go.Scatter(
                x=arrow_x, y=arrow_y,
                fill='toself',
                fillcolor='#13343B',
                line=dict(color='#13343B', width=1),
                mode='lines',
                showlegend=False,
                hoverinfo='skip'
            ))
    
    # Add connection label at midpoint
    mid_x = sum(x_coords) / len(x_coords)
    mid_y = sum(y_coords) / len(y_coords)
    
    fig.add_trace(go.Scatter(
        x=[mid_x], y=[mid_y],
        mode='text',
        text=conn["label"],
        textfont=dict(size=8, color='#13343B'),
        showlegend=False,
        hoverinfo='skip'
    ))

# Add rectangular component boxes
for name, props in components.items():
    # Shortened names for display
    short_names = {
        "Problem Input": "Input Module",
        "Knowledge Base": "Knowledge DB",
        "ASP Engine": "ASP Engine", 
        "Recommendation Engine": "Recommend Eng",
        "Output Interface": "Output UI"
    }
    
    x, y = props["x"], props["y"]
    
    # Add rectangle background
    fig.add_shape(
        type="rect",
        x0=x-0.4, y0=y-0.25, x1=x+0.4, y1=y+0.25,
        fillcolor=props["color"],
        line=dict(color='#13343B', width=2)
    )
    
    # Add component name
    fig.add_trace(go.Scatter(
        x=[x], y=[y+0.05],
        mode='text',
        text=short_names[name],
        textfont=dict(size=11, color='white'),
        showlegend=False,
        hoverinfo='skip'
    ))
    
    # Add technology label
    fig.add_trace(go.Scatter(
        x=[x], y=[y-0.1],
        mode='text', 
        text=props["tech"],
        textfont=dict(size=9, color='white'),
        showlegend=False,
        hoverinfo='skip'
    ))

# Update layout
fig.update_layout(
    title="DEHN Engineering Assistant Architecture",
    xaxis=dict(showgrid=False, showticklabels=False, zeroline=False),
    yaxis=dict(showgrid=False, showticklabels=False, zeroline=False),
    plot_bgcolor='white',
    showlegend=False
)

fig.update_xaxes(range=[0, 5])
fig.update_yaxes(range=[0, 5])

fig.write_image("dehn_architecture_diagram.png")