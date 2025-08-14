"""
Advanced Analysis UI Components
Creates UI components for displaying and managing advanced trial analysis results
"""
import os
from dash import html, dcc
from typing import List, Dict, Optional


def create_advanced_analysis_interface(nct_id: str, existing_analyses: List[Dict] = None) -> html.Div:
    """Create the advanced analysis interface with run/select options"""
    
    if not existing_analyses:
        # No existing analyses - show only run button
        return html.Div([
            html.H4("🔬 Advanced Trial Analysis", 
                    style={'color': '#7c3aed', 'margin-bottom': '15px', 'font-weight': 'bold'}),
            html.P("Run comprehensive analysis to extract trial design details and results using AI with grounding.",
                   style={'color': '#6b7280', 'margin-bottom': '15px', 'font-size': '14px'}),
            html.Button(
                "Run New Analysis",
                id={'type': 'run-advanced-analysis-btn', 'index': nct_id},
                n_clicks=0,
                style={
                    'background-color': '#7c3aed',
                    'color': 'white',
                    'padding': '12px 24px',
                    'border': 'none',
                    'border-radius': '6px',
                    'cursor': 'pointer',
                    'font-weight': '600',
                    'width': '100%',
                    'margin-bottom': '15px'
                }
            ),
            html.Div(
                id={'type': 'advanced-analysis-output', 'index': nct_id},
                style={'margin-top': '15px'}
            )
        ], style={
            'padding': '20px',
            'background-color': '#faf5ff',
            'border-radius': '8px',
            'border': '1px solid #e9d5ff',
            'margin-bottom': '20px'
        })
    
    # Has existing analyses - show both options
    return html.Div([
        html.H4("🔬 Advanced Trial Analysis", 
                style={'color': '#7c3aed', 'margin-bottom': '15px', 'font-weight': 'bold'}),
        html.P("Run new comprehensive analysis or select from previous results.",
               style={'color': '#6b7280', 'margin-bottom': '15px', 'font-size': '14px'}),
        
        # Action buttons
        html.Div([
            html.Button(
                "Run New Analysis",
                id={'type': 'run-advanced-analysis-btn', 'index': nct_id},
                n_clicks=0,
                style={
                    'background-color': '#7c3aed',
                    'color': 'white',
                    'padding': '10px 20px',
                    'border': 'none',
                    'border-radius': '6px',
                    'cursor': 'pointer',
                    'font-weight': '600',
                    'margin-right': '10px',
                    'margin-bottom': '10px'
                }
            ),
            html.Button(
                "Select Previous Analysis",
                id={'type': 'show-previous-analysis-btn', 'index': nct_id},
                n_clicks=0,
                style={
                    'background-color': '#6b7280',
                    'color': 'white',
                    'padding': '10px 20px',
                    'border': 'none',
                    'border-radius': '6px',
                    'cursor': 'pointer',
                    'font-weight': '600',
                    'margin-bottom': '10px'
                }
            )
        ], style={'margin-bottom': '15px'}),
        
        # Previous analysis selection (initially hidden)
        html.Div([
            html.Label("Select Previous Analysis:", 
                      style={'font-weight': '600', 'margin-bottom': '8px', 'display': 'block'}),
            dcc.Dropdown(
                id={'type': 'previous-analysis-dropdown', 'index': nct_id},
                options=[{
                    'label': f"{analysis['formatted_timestamp']} ({analysis['total_facts']} facts)",
                    'value': analysis['filepath']
                } for analysis in existing_analyses],
                placeholder="Choose a previous analysis...",
                style={'margin-bottom': '10px'}
            ),
            html.Button(
                "Load Selected Analysis",
                id={'type': 'load-previous-analysis-btn', 'index': nct_id},
                n_clicks=0,
                style={
                    'background-color': '#059669',
                    'color': 'white',
                    'padding': '8px 16px',
                    'border': 'none',
                    'border-radius': '6px',
                    'cursor': 'pointer',
                    'font-weight': '600',
                    'width': '100%'
                }
            )
        ], id={'type': 'previous-analysis-section', 'index': nct_id}, 
           style={'display': 'none', 'margin-bottom': '15px'}),
        
        # Output area
        html.Div(
            id={'type': 'advanced-analysis-output', 'index': nct_id},
            style={'margin-top': '15px'}
        )
        
    ], style={
        'padding': '20px',
        'background-color': '#faf5ff',
        'border-radius': '8px',
        'border': '1px solid #e9d5ff',
        'margin-bottom': '20px'
    })


def create_analysis_results_display(analysis_data: Dict, filepath: str) -> html.Div:
    """Create display for analysis results"""
    
    metadata = analysis_data.get('metadata', {})
    design_facts = analysis_data.get('design', [])
    results_facts = analysis_data.get('results', [])
    nct_id = analysis_data.get('study_id', 'Unknown')
    
    # Create save confirmation section
    save_section = html.Div([
        html.Div([
            html.Span("✅ ", style={'color': '#059669', 'font-size': '16px'}),
            html.Span(f"Advanced Analysis Complete for {nct_id}", 
                     style={'color': '#059669', 'font-weight': 'bold', 'font-size': '14px'})
        ], style={'margin-bottom': '5px'}),
        html.Div([
            html.Span(f"📁 Saved to: {os.path.basename(filepath)}", 
                     style={'color': '#6b7280', 'font-size': '12px', 'margin-right': '15px'}),
            html.Span(f"🤖 Model: {metadata.get('model_used', 'Unknown')}", 
                     style={'color': '#6b7280', 'font-size': '12px'})
        ])
    ], style={
        'background-color': '#f0fdf4',
        'border': '1px solid #bbf7d0',
        'border-radius': '6px',
        'padding': '10px',
        'margin-bottom': '20px'
    })
    
    # Create summary section
    summary_section = html.Div([
        html.H5("📊 Analysis Summary", style={'color': '#7c3aed', 'margin-bottom': '10px'}),
        html.Div([
            html.Div([
                html.Span("🔬 Design Facts: ", style={'font-weight': 'bold'}),
                html.Span(f"{len(design_facts)}", style={'color': '#3b82f6'})
            ], style={'margin-bottom': '5px'}),
            html.Div([
                html.Span("📈 Results Facts: ", style={'font-weight': 'bold'}),
                html.Span(f"{len(results_facts)}", style={'color': '#f59e0b'})
            ], style={'margin-bottom': '5px'}),
            html.Div([
                html.Span("📅 Analysis Date: ", style={'font-weight': 'bold'}),
                html.Span(metadata.get('timestamp', 'Unknown')[:19].replace('T', ' '), 
                         style={'color': '#6b7280'})
            ])
        ])
    ], style={
        'background-color': '#f8fafc',
        'padding': '15px',
        'border-radius': '6px',
        'margin-bottom': '20px'
    })
    
    # Create design facts section
    design_section = html.Div([
        html.H5("🔬 Trial Design", style={'color': '#3b82f6', 'margin-bottom': '15px'}),
        create_facts_list(design_facts) if design_facts else html.P(
            "No design facts extracted (confidence ≥ 0.80)", 
            style={'color': '#6b7280', 'font-style': 'italic'}
        )
    ], style={'margin-bottom': '20px'})
    
    # Create results facts section
    results_section = html.Div([
        html.H5("📈 Trial Results", style={'color': '#f59e0b', 'margin-bottom': '15px'}),
        create_results_list(results_facts) if results_facts else html.P(
            "No results facts extracted (confidence ≥ 0.80)", 
            style={'color': '#6b7280', 'font-style': 'italic'}
        )
    ], style={'margin-bottom': '20px'})
    
    # Create raw JSON section
    raw_section = create_raw_json_section(analysis_data)
    
    return html.Div([
        save_section,
        summary_section,
        design_section,
        results_section,
        raw_section
    ])


def create_facts_list(facts: List[Dict]) -> html.Div:
    """Create formatted list of design facts"""
    fact_items = []
    
    for fact in facts:
        field = fact.get('field', 'Unknown Field')
        value = fact.get('value', 'No value')
        confidence = fact.get('confidence', 0.0)
        source_id = fact.get('source_id', 'Unknown')
        
        # Create confidence indicator
        confidence_color = '#059669' if confidence >= 0.90 else '#f59e0b' if confidence >= 0.85 else '#ef4444'
        
        fact_item = html.Div([
            html.Div([
                html.Span(f"{field}: ", style={'font-weight': 'bold', 'color': '#374151'}),
                html.Span(value, style={'color': '#6b7280'})
            ], style={'margin-bottom': '5px'}),
            html.Div([
                html.Span(f"Confidence: {confidence:.2f}", 
                         style={'font-size': '12px', 'color': confidence_color, 'margin-right': '10px'}),
                html.Span(f"Source: {source_id}", 
                         style={'font-size': '12px', 'color': '#9ca3af'})
            ])
        ], style={
            'background-color': '#ffffff',
            'padding': '12px',
            'border-radius': '6px',
            'border': '1px solid #e5e7eb',
            'margin-bottom': '10px'
        })
        fact_items.append(fact_item)
    
    return html.Div(fact_items)


def create_results_list(results: List[Dict]) -> html.Div:
    """Create formatted list of results facts"""
    result_items = []
    
    for result in results:
        endpoint = result.get('endpoint', 'Unknown Endpoint')
        value = result.get('value', 'No value')
        statistic = result.get('statistic', '')
        p_value = result.get('p_value', '')
        confidence = result.get('confidence', 0.0)
        source_id = result.get('source_id', 'Unknown')
        
        # Create confidence indicator
        confidence_color = '#059669' if confidence >= 0.90 else '#f59e0b' if confidence >= 0.85 else '#ef4444'
        
        result_item = html.Div([
            html.Div([
                html.Span(f"{endpoint}: ", style={'font-weight': 'bold', 'color': '#374151'}),
                html.Span(value, style={'color': '#6b7280'})
            ], style={'margin-bottom': '5px'}),
            html.Div([
                html.Span(f"Statistic: {statistic}", 
                         style={'font-size': '13px', 'color': '#374151', 'margin-right': '10px'}) if statistic else None,
                html.Span(f"P-value: {p_value}", 
                         style={'font-size': '13px', 'color': '#374151', 'margin-right': '10px'}) if p_value else None
            ], style={'margin-bottom': '5px'}) if statistic or p_value else None,
            html.Div([
                html.Span(f"Confidence: {confidence:.2f}", 
                         style={'font-size': '12px', 'color': confidence_color, 'margin-right': '10px'}),
                html.Span(f"Source: {source_id}", 
                         style={'font-size': '12px', 'color': '#9ca3af'})
            ])
        ], style={
            'background-color': '#ffffff',
            'padding': '12px',
            'border-radius': '6px',
            'border': '1px solid #e5e7eb',
            'margin-bottom': '10px'
        })
        result_items.append(result_item)
    
    return html.Div(result_items)


def create_raw_json_section(analysis_data: Dict) -> html.Div:
    """Create collapsible raw JSON section"""
    import json
    
    return html.Div([
        html.Details([
            html.Summary("📋 View Raw JSON Output", style={
                'cursor': 'pointer',
                'font-weight': '600',
                'color': '#7c3aed',
                'margin-bottom': '10px'
            }),
            html.Pre(
                json.dumps(analysis_data, indent=2),
                style={
                    'background-color': '#f8fafc',
                    'padding': '15px',
                    'border-radius': '6px',
                    'overflow-x': 'auto',
                    'font-size': '12px',
                    'line-height': '1.4',
                    'white-space': 'pre-wrap',
                    'border': '1px solid #e2e8f0'
                }
            )
        ])
    ], style={'margin-top': '20px'})


def create_progress_indicator() -> html.Div:
    """Create progress indicator for analysis"""
    return html.Div([
        html.Div([
            html.Span("⚡ ", style={'color': '#7c3aed', 'font-size': '16px'}),
            html.Span("Running Advanced Analysis...", 
                     style={'color': '#7c3aed', 'font-weight': 'bold'})
        ], style={'margin-bottom': '8px'}),
        html.Div("Using Gemini 2.0 Flash with grounding to extract trial design and results data", 
                style={'color': '#6b7280', 'font-size': '12px'})
    ], style={
        'background-color': '#faf5ff',
        'border': '1px solid #e9d5ff',
        'border-radius': '6px',
        'padding': '15px',
        'text-align': 'center',
        'margin': '20px 0'
    })


def create_error_display(error_message: str) -> html.Div:
    """Create error display for failed analysis"""
    return html.Div([
        html.Div([
            html.Span("❌ ", style={'color': '#dc2626', 'font-size': '16px'}),
            html.Span("Analysis Failed", 
                     style={'color': '#dc2626', 'font-weight': 'bold'})
        ], style={'margin-bottom': '8px'}),
        html.Div(f"Error: {error_message}", 
                style={'color': '#6b7280', 'font-size': '12px'})
    ], style={
        'background-color': '#fef2f2',
        'border': '1px solid #fecaca',
        'border-radius': '6px',
        'padding': '15px',
        'margin': '20px 0'
    })
