from typing import Any

import plotly.express as px  # type: ignore
import plotly.graph_objects as go  # type: ignore

# Color Palette variables matching our design system
COLOR_PRIMARY = "#173B32"
COLOR_SECONDARY = "#496B5C"
COLOR_ACCENT = "#B8D36A"
COLOR_SAGE = "#A8B7AE"
COLOR_NEUTRAL = "#F5F3EE"
COLOR_GRAPHITE = "#171717"
COLOR_WARNING = "#C08A2A"
COLOR_ERROR = "#B64A42"

def plot_score_distribution(scores: list[float]) -> Any:
    if not scores:
        return None
    fig = px.histogram(
        x=scores, 
        nbins=10, 
        range_x=[0, 100],
        color_discrete_sequence=[COLOR_SECONDARY],
        labels={"x": "Compatibility Score", "y": "Candidates"}
    )
    fig.update_layout(
        margin=dict(l=20, r=20, t=20, b=20),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter", size=13, color=COLOR_GRAPHITE),
        bargap=0.1
    )
    fig.update_xaxes(showgrid=True, gridcolor="#D9D7D1")
    fig.update_yaxes(showgrid=True, gridcolor="#D9D7D1")
    return fig

def plot_eligibility_funnel(analyzed: int, processed: int, eligible: int) -> Any:
    if analyzed == 0:
        return None
    fig = go.Figure(go.Funnel(
        y=["Analyzed", "Processed", "Eligible"],
        x=[analyzed, processed, eligible],
        textinfo="value+percent initial",
        marker={"color": [COLOR_SAGE, COLOR_SECONDARY, COLOR_PRIMARY]}
    ))
    fig.update_layout(
        margin=dict(l=20, r=20, t=20, b=20),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter", size=13, color=COLOR_GRAPHITE),
        showlegend=False
    )
    return fig

def plot_dimension_radar(dimensions: dict[str, float]) -> Any:
    if not dimensions:
        return None

    labels = list(dimensions.keys())
    values = list(dimensions.values())

    # Close the loop
    labels.append(labels[0])
    values.append(values[0])

    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=values,
        theta=labels,
        fill='toself',
        fillcolor='rgba(23, 59, 50, 0.2)',
        line=dict(color=COLOR_PRIMARY, width=2),
        marker=dict(color=COLOR_PRIMARY, size=6)
    ))

    fig.update_layout(
        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[0, 100],
                gridcolor="#D9D7D1",
                tickfont=dict(color=COLOR_SAGE)
            ),
            angularaxis=dict(
                gridcolor="#D9D7D1",
                linecolor="#D9D7D1"
            ),
            bgcolor="rgba(0,0,0,0)"
        ),
        margin=dict(l=40, r=40, t=40, b=40),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter", size=13, color=COLOR_GRAPHITE),
        showlegend=False
    )
    return fig

def plot_skill_coverage_bar(matched: int, partial: int, missing: int) -> Any:
    total = matched + partial + missing
    if total == 0:
        return None

    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=['Skills'], x=[matched], name='Matched', orientation='h',
        marker=dict(color=COLOR_PRIMARY)
    ))
    fig.add_trace(go.Bar(
        y=['Skills'], x=[partial], name='Partial', orientation='h',
        marker=dict(color=COLOR_WARNING)
    ))
    fig.add_trace(go.Bar(
        y=['Skills'], x=[missing], name='Missing', orientation='h',
        marker=dict(color=COLOR_ERROR)
    ))

    fig.update_layout(
        barmode='stack',
        height=120,
        margin=dict(l=10, r=10, t=30, b=10),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter", size=13, color=COLOR_GRAPHITE),
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    fig.update_xaxes(showgrid=False, zeroline=False, showticklabels=False)
    fig.update_yaxes(showgrid=False, zeroline=False, showticklabels=False)
    return fig

def plot_dimension_bar(dimensions: dict[str, float]) -> Any:
    if not dimensions:
        return None
        
    labels = list(dimensions.keys())
    values = list(dimensions.values())
    
    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=labels, x=values, orientation='h',
        marker=dict(color=COLOR_PRIMARY)
    ))
    
    fig.update_layout(
        margin=dict(l=20, r=20, t=20, b=20),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter", size=13, color=COLOR_GRAPHITE),
        showlegend=False
    )
    fig.update_xaxes(showgrid=True, gridcolor="#D9D7D1", range=[0, 100])
    fig.update_yaxes(showgrid=False)
    return fig
