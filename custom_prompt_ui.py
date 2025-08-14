"""
Custom Prompt UI Components
Creates UI components for the custom prompt interface
"""
import os
from dash import html, dcc
from typing import List, Dict, Optional


def create_custom_prompt_interface(citation_id: int, stats_data: Optional[Dict] = None, 
                                 chart_data_list: Optional[List[Dict]] = None) -> html.Div:
    """
    Create the custom prompt interface UI
    
    Args:
        citation_id: The citation index for unique component IDs
        stats_data: Loaded stats extraction data
        chart_data_list: List of loaded chart analysis data
        
    Returns:
        html.Div: Complete custom prompt interface
    """
    # Extract options for dropdowns (reuse from assertion testing)
    # Import here to avoid circular import
    try:
        from assertion_testing_utils import extract_table_options, extract_figure_options
    except ImportError:
        # Fallback if imports fail
        def extract_table_options(data):
            return []
        def extract_figure_options(data):
            return []
    
    table_options = []
    if stats_data:
        table_options = extract_table_options(stats_data)
    
    figure_options = []
    if chart_data_list:
        for i, chart_data in enumerate(chart_data_list):
            chart_options = extract_figure_options(chart_data)
            # Prefix with chart index to make unique
            for option in chart_options:
                option['value'] = f"chart_{i}_{option['value']}"
                option['label'] = f"Chart {i+1}: {option['label']}"
            figure_options.extend(chart_options)
    
    # Check if we have any data to work with
    if not table_options and not figure_options:
        return html.Div([
            html.P("⚠️ No tables or figures available. Please load stats extraction or chart analysis files first.",
                   style={'color': '#f59e0b', 'font-style': 'italic'})
        ])
    
    return html.Div([
        # Header and instructions
        html.Div([
            html.H6("🤖 Custom Prompt Analysis", style={
                'color': '#1e40af', 
                'margin-bottom': '10px',
                'font-weight': '600'
            }),
            html.P([
                "Ask your own questions about the selected tables and figures. ",
                "Select the data you want to analyze and enter your custom prompt below."
            ], style={
                'color': '#374151',
                'font-size': '14px',
                'line-height': '1.5',
                'margin-bottom': '20px'
            })
        ]),
        
        # Data selection section
        html.Div([
            html.H6("📊 Select Data to Analyze", style={
                'color': '#374151', 
                'margin-bottom': '15px',
                'font-weight': '600'
            }),
            
            # Table selection - Always create dropdown for callback consistency
            html.Div([
                html.Label("Select Tables:", style={
                    'font-weight': '600',
                    'color': '#374151' if table_options else '#6b7280',
                    'margin-bottom': '8px',
                    'display': 'block'
                }),
                dcc.Dropdown(
                    id={'type': 'custom-prompt-table-select', 'index': citation_id},
                    options=table_options,
                    value=[],
                    multi=True,
                    placeholder="Select tables to analyze..." if table_options else "No tables available",
                    disabled=not table_options,
                    style={'margin-bottom': '15px'}
                ),
                html.P("No tables available from loaded analysis files", 
                       style={
                           'color': '#6b7280', 
                           'font-style': 'italic', 
                           'margin-bottom': '0px',
                           'display': 'block' if not table_options else 'none'
                       })
            ]),
            
            # Figure selection - Always create dropdown for callback consistency
            html.Div([
                html.Label("Select Figures:", style={
                    'font-weight': '600',
                    'color': '#374151' if figure_options else '#6b7280',
                    'margin-bottom': '8px',
                    'display': 'block'
                }),
                dcc.Dropdown(
                    id={'type': 'custom-prompt-figure-select', 'index': citation_id},
                    options=figure_options,
                    value=[],
                    multi=True,
                    placeholder="Select figures to analyze..." if figure_options else "No figures available",
                    disabled=not figure_options,
                    style={'margin-bottom': '15px'}
                ),
                html.P("No figures available from loaded analysis files", 
                       style={
                           'color': '#6b7280', 
                           'font-style': 'italic', 
                           'margin-bottom': '5px',
                           'display': 'block' if not figure_options else 'none'
                       })
            ])
        ], style={
            'background-color': '#f9fafb',
            'border': '1px solid #e5e7eb',
            'border-radius': '6px',
            'padding': '15px',
            'margin-bottom': '20px'
        }),
        
        # Custom prompt input section
        html.Div([
            html.H6("✍️ Enter Your Question", style={
                'color': '#374151', 
                'margin-bottom': '15px',
                'font-weight': '600'
            }),
            
            dcc.Textarea(
                id={'type': 'custom-prompt-input', 'index': citation_id},
                placeholder="Enter your custom question about the selected tables and figures...\n\nExample questions:\n• What are the primary outcome measures in the selected tables?\n• How do the efficacy results compare across different patient groups?\n• What statistical significance levels are reported in the data?",
                style={
                    'width': '100%',
                    'height': '120px',
                    'padding': '12px',
                    'border': '1px solid #d1d5db',
                    'border-radius': '6px',
                    'font-family': 'Inter, sans-serif',
                    'font-size': '14px',
                    'line-height': '1.5',
                    'resize': 'vertical'
                },
                value=""
            )
        ], style={
            'background-color': '#f9fafb',
            'border': '1px solid #e5e7eb',
            'border-radius': '6px',
            'padding': '15px',
            'margin-bottom': '20px'
        }),
        
        # Action buttons section
        html.Div([
            html.Button([
                html.Span("🚀", style={'margin-right': '8px'}),
                "Run Custom Analysis"
            ],
            id={'type': 'run-custom-prompt-btn', 'index': citation_id},
            n_clicks=0,
            disabled=True,  # Initially disabled
            style={
                'background-color': '#3b82f6',
                'color': 'white',
                'padding': '12px 24px',
                'border': 'none',
                'border-radius': '6px',
                'cursor': 'pointer',
                'font-weight': '600',
                'font-size': '14px',
                'margin-right': '15px',
                'transition': 'all 0.2s ease'
            }),
            
            html.Button([
                html.Span("📚", style={'margin-right': '8px'}),
                "View Previous Results"
            ],
            id={'type': 'view-custom-prompt-history-btn', 'index': citation_id},
            n_clicks=0,
            style={
                'background-color': '#6b7280',
                'color': 'white',
                'padding': '12px 24px',
                'border': 'none',
                'border-radius': '6px',
                'cursor': 'pointer',
                'font-weight': '600',
                'font-size': '14px',
                'transition': 'all 0.2s ease'
            })
        ], style={'text-align': 'center', 'margin-bottom': '20px'}),
        
        # Status and results area
        html.Div(id={'type': 'custom-prompt-status', 'index': citation_id}, children=[], 
                 style={'margin-bottom': '20px'}),
        
        # Results display area
        html.Div(id={'type': 'custom-prompt-results', 'index': citation_id}, children=[], 
                 style={'margin-top': '20px'})
        
    ], style={
        'border': '2px solid #e5e7eb',
        'border-radius': '8px',
        'padding': '20px',
        'background-color': '#ffffff'
    })


def create_custom_prompt_results_display(results: Dict, filepath: str) -> html.Div:
    """
    Create display for custom prompt analysis results
    
    Args:
        results: The custom prompt analysis results
        filepath: Path where results were saved
        
    Returns:
        html.Div: Formatted results display
    """
    if not results.get('success', False):
        return create_custom_prompt_error_display(results.get('error', 'Unknown error'))
    
    user_prompt = results.get('user_prompt', '')
    response = results.get('response', '')
    selected_tables = results.get('selected_tables', [])
    selected_figures = results.get('selected_figures', [])
    timestamp = results.get('timestamp', '')
    
    return html.Div([
        # Save confirmation
        html.Div([
            html.Div([
                html.Span("✅ ", style={'color': '#059669', 'font-size': '16px'}),
                html.Span("Custom Analysis Completed and Saved", 
                         style={'color': '#059669', 'font-weight': 'bold', 'font-size': '14px'})
            ], style={'margin-bottom': '5px'}),
            html.Div([
                html.Span(f"📁 Saved to: {os.path.basename(filepath)}", 
                         style={'color': '#6b7280', 'font-size': '12px', 'margin-right': '15px'}),
                html.Span(f"🕒 {format_timestamp_for_display(timestamp)}", 
                         style={'color': '#6b7280', 'font-size': '12px'})
            ])
        ], style={
            'background-color': '#f0fdf4',
            'border': '1px solid #bbf7d0',
            'border-radius': '6px',
            'padding': '10px',
            'margin-bottom': '20px'
        }),
        
        # User's question
        html.Div([
            html.H6("❓ Your Question", style={
                'color': '#1f2937',
                'margin-bottom': '10px',
                'font-weight': '600'
            }),
            html.Div([
                html.P(user_prompt, style={
                    'color': '#374151',
                    'font-size': '14px',
                    'line-height': '1.6',
                    'margin': '0',
                    'padding': '12px',
                    'background-color': '#f3f4f6',
                    'border-radius': '6px',
                    'border-left': '4px solid #3b82f6'
                })
            ])
        ], style={'margin-bottom': '20px'}),
        
        # Data analyzed summary
        html.Div([
            html.H6("📊 Data Analyzed", style={
                'color': '#1f2937',
                'margin-bottom': '10px',
                'font-weight': '600'
            }),
            html.Div([
                html.Span(f"📋 {len(selected_tables)} table(s)", 
                         style={'color': '#6b7280', 'margin-right': '20px'}),
                html.Span(f"📈 {len(selected_figures)} figure(s)", 
                         style={'color': '#6b7280'})
            ])
        ], style={'margin-bottom': '20px'}),
        
        # AI Response
        html.Div([
            html.H6("🤖 AI Analysis", style={
                'color': '#1f2937',
                'margin-bottom': '15px',
                'font-weight': '600'
            }),
            html.Div([
                # Format the response with proper line breaks
                html.Div([
                    html.P(paragraph, style={
                        'margin-bottom': '12px',
                        'line-height': '1.6'
                    }) for paragraph in response.split('\n\n') if paragraph.strip()
                ] if response else [html.P("No response generated", style={'font-style': 'italic'})],
                style={
                    'color': '#374151',
                    'font-size': '14px',
                    'padding': '15px',
                    'background-color': '#f9fafb',
                    'border': '1px solid #e5e7eb',
                    'border-radius': '6px'
                })
            ])
        ], style={'margin-bottom': '20px'}),
        
        # Raw JSON section (collapsible)
        html.Details([
            html.Summary("🔍 View Raw Results JSON", style={
                'cursor': 'pointer',
                'font-weight': '600',
                'color': '#6b7280',
                'margin-bottom': '10px'
            }),
            html.Pre(
                json.dumps(results, indent=2),
                style={
                    'background-color': '#f3f4f6',
                    'padding': '15px',
                    'border-radius': '6px',
                    'overflow-x': 'auto',
                    'font-size': '12px',
                    'color': '#374151',
                    'max-height': '400px',
                    'overflow-y': 'auto'
                }
            )
        ])
        
    ])


def create_custom_prompt_history_display(history_results: List[Dict], citation_id: int) -> html.Div:
    """
    Create display for custom prompt history with inline details
    
    Args:
        history_results: List of previous custom prompt results
        citation_id: The citation index for unique component IDs
        
    Returns:
        html.Div: Formatted history display
    """
    if not history_results:
        return html.Div([
            html.H6("📚 Previous Custom Prompt Results", style={
                'color': '#1f2937',
                'margin-bottom': '15px',
                'font-weight': '600'
            }),
            html.P("No previous custom prompt results found for this trial.",
                   style={'color': '#6b7280', 'font-style': 'italic'})
        ])
    
    history_cards = []
    for i, result in enumerate(history_results):
        timestamp = format_timestamp_for_display(result.get('timestamp', ''))
        user_prompt = result.get('user_prompt', 'No question recorded')
        full_user_prompt = result.get('full_user_prompt', user_prompt)
        tables_count = result.get('selected_tables_count', 0)
        figures_count = result.get('selected_figures_count', 0)
        success = result.get('success', False)
        filepath = result.get('filepath', '')
        
        # Load the full results to show inline
        try:
            if filepath and os.path.exists(filepath):
                full_results = load_custom_prompt_results(filepath)
                response = full_results.get('response', 'No response recorded') if full_results else 'Could not load response'
            else:
                response = 'Results file not found'
        except:
            response = 'Error loading response'
        
        card = html.Div([
            html.Div([
                html.Div([
                    html.Strong(f"#{i+1} - {timestamp}", style={'color': '#1f2937'}),
                    html.Span(
                        "✅" if success else "❌", 
                        style={'float': 'right', 'font-size': '16px'}
                    )
                ], style={'margin-bottom': '8px'}),
                
                # User's question
                html.Div([
                    html.Strong("Question:", style={'color': '#374151', 'margin-bottom': '5px', 'display': 'block'}),
                    html.P(full_user_prompt, style={
                        'color': '#374151',
                        'font-size': '14px',
                        'margin-bottom': '10px',
                        'line-height': '1.4',
                        'padding': '8px',
                        'background-color': '#f3f4f6',
                        'border-radius': '4px',
                        'border-left': '3px solid #3b82f6'
                    })
                ]),
                
                html.Div([
                    html.Span(f"📋 {tables_count} tables", 
                             style={'color': '#6b7280', 'font-size': '12px', 'margin-right': '15px'}),
                    html.Span(f"📈 {figures_count} figures", 
                             style={'color': '#6b7280', 'font-size': '12px'})
                ], style={'margin-bottom': '10px'}),
                
                # AI Response
                html.Div([
                    html.Strong("AI Response:", style={'color': '#374151', 'margin-bottom': '5px', 'display': 'block'}),
                    html.Div([
                        html.P(paragraph, style={
                            'margin-bottom': '8px',
                            'line-height': '1.5'
                        }) for paragraph in response.split('\n\n') if paragraph.strip()
                    ] if response else [html.P("No response", style={'font-style': 'italic'})],
                    style={
                        'color': '#374151',
                        'font-size': '13px',
                        'padding': '10px',
                        'background-color': '#f9fafb',
                        'border': '1px solid #e5e7eb',
                        'border-radius': '4px',
                        'max-height': '200px',
                        'overflow-y': 'auto'
                    })
                ])
            ])
        ], style={
            'border': '1px solid #e5e7eb',
            'border-radius': '6px',
            'padding': '15px',
            'margin-bottom': '15px',
            'background-color': '#ffffff'
        })
        
        history_cards.append(card)
    
    return html.Div([
        html.H6("📚 Previous Custom Prompt Results", style={
            'color': '#1f2937',
            'margin-bottom': '15px',
            'font-weight': '600'
        }),
        html.Div(history_cards)
    ])


def create_custom_prompt_progress_display() -> html.Div:
    """Create progress indicator for custom prompt analysis"""
    return html.Div([
        html.Div([
            html.Div([
                html.Span("⏳", style={'margin-right': '10px', 'font-size': '16px'}),
                html.Span("Running custom analysis...", style={'font-weight': '600'})
            ], style={'margin-bottom': '10px'}),
            html.P("This may take a few moments depending on the complexity of your question and the amount of data.",
                   style={'color': '#6b7280', 'font-size': '14px', 'margin': '0'})
        ])
    ], style={
        'background-color': '#fef3c7',
        'border': '1px solid #f59e0b',
        'border-radius': '6px',
        'padding': '15px',
        'text-align': 'center'
    })


def create_custom_prompt_error_display(error_message: str) -> html.Div:
    """Create error display for custom prompt analysis"""
    return html.Div([
        html.Div([
            html.Span("❌", style={'margin-right': '10px', 'font-size': '16px'}),
            html.Span("Analysis Failed", style={'font-weight': '600', 'color': '#dc2626'})
        ], style={'margin-bottom': '10px'}),
        html.P(f"Error: {error_message}",
               style={'color': '#7f1d1d', 'font-size': '14px', 'margin': '0'})
    ], style={
        'background-color': '#fef2f2',
        'border': '1px solid #f87171',
        'border-radius': '6px',
        'padding': '15px'
    })


def format_timestamp_for_display(timestamp_str: str) -> str:
    """Format timestamp for user-friendly display"""
    try:
        from datetime import datetime
        dt = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
        return dt.strftime("%Y-%m-%d %H:%M")
    except:
        return timestamp_str


# Import at module level to avoid circular imports
import json
import os

def load_custom_prompt_results(filepath: str):
    """Load custom prompt results from file (simplified version for UI)"""
    try:
        with open(filepath, 'r') as f:
            return json.load(f)
    except:
        return None
