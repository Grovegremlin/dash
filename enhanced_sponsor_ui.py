"""
Enhanced Sponsor Discovery UI Components
Creates UI components for the sponsor trial discovery feature
"""
from dash import html, dcc, dash_table
from typing import List, Dict, Optional
import json


def create_sponsor_discovery_button() -> html.Div:
    """Create the discovery trigger button that appears after search references"""
    return html.Div([
        html.Button([
            html.Span("🔍", style={'margin-right': '8px'}),
            "Discover Missing Trials"
        ],
        id='discover-missing-trials-btn',
        n_clicks=0,
        style={
            'background-color': '#059669',
            'color': 'white',
            'padding': '12px 24px',
            'border': 'none',
            'border-radius': '8px',
            'cursor': 'pointer',
            'font-weight': '600',
            'font-size': '14px',
            'margin': '15px 5px',
            'transition': 'all 0.2s ease',
            'box-shadow': '0 2px 4px rgba(0, 0, 0, 0.1)'
        }),
        html.Button([
            html.Span("📋", style={'margin-right': '8px'}),
            "View Previous Results"
        ],
        id='view-previous-discovery-btn',
        n_clicks=0,
        style={
            'background-color': '#6b7280',
            'color': 'white',
            'padding': '12px 24px',
            'border': 'none',
            'border-radius': '8px',
            'cursor': 'pointer',
            'font-weight': '600',
            'font-size': '14px',
            'margin': '15px 5px',
            'transition': 'all 0.2s ease',
            'box-shadow': '0 2px 4px rgba(0, 0, 0, 0.1)'
        }),
        html.Div([
            html.Small("Use AI to find new trials or view previously discovered results", 
                      style={'color': '#6b7280', 'font-style': 'italic'})
        ])
    ], style={
        'text-align': 'center',
        'padding': '20px',
        'background-color': '#f9fafb',
        'border-radius': '8px',
        'margin': '20px 0'
    })


def create_discovery_progress_display() -> html.Div:
    """Create progress indicator for discovery process"""
    return html.Div([
        html.Div([
            html.Span("🔄", style={'margin-right': '10px', 'font-size': '18px'}),
            html.Span("Discovering trials...", style={'font-weight': '600'})
        ], style={'text-align': 'center', 'margin-bottom': '15px'}),
        
        html.Div([
            html.P("• Searching clinical trial databases", style={'margin': '5px 0'}),
            html.P("• Analyzing sponsor relationships", style={'margin': '5px 0'}),
            html.P("• Filtering relevant MSC studies", style={'margin': '5px 0'}),
            html.P("• Comparing with current data", style={'margin': '5px 0'})
        ], style={'text-align': 'left', 'color': '#6b7280', 'font-size': '14px'})
    ], style={
        'background-color': '#eff6ff',
        'border': '1px solid #bfdbfe',
        'border-radius': '8px',
        'padding': '20px',
        'margin': '20px 0'
    })


def create_discovered_trials_display(discovery_result: Dict) -> html.Div:
    """
    Create display for discovered trials with selection options
    
    Args:
        discovery_result: The result from sponsor trial discovery
        
    Returns:
        html.Div: Complete discovered trials interface
    """
    if discovery_result.get('error'):
        return create_discovery_error_display(discovery_result['error'])
    
    discovered_trials = discovery_result.get('discovered_trials', [])
    
    if not discovered_trials:
        return create_no_trials_found_display(discovery_result)
    
    # Create header with summary
    header = create_discovery_header(discovery_result)
    
    # Create trial selection interface
    trial_cards = []
    for i, trial in enumerate(discovered_trials):
        trial_cards.append(create_trial_selection_card(trial, i))
    
    # Create action buttons
    action_buttons = create_discovery_action_buttons()
    
    return html.Div([
        header,
        html.Div(trial_cards, id='discovered-trials-container'),
        action_buttons,
        html.Div(id='discovery-selection-status')
    ])


def create_discovery_header(discovery_result: Dict) -> html.Div:
    """Create header section with discovery summary"""
    total_discovered = discovery_result.get('total_discovered', 0)
    sponsors_searched = discovery_result.get('sponsors_searched', [])
    current_count = discovery_result.get('current_trials_count', 0)
    output_path = discovery_result.get('output_path', '')
    
    return html.Div([
        html.H3([
            html.Span("🎯 ", style={'margin-right': '10px'}),
            f"Found {total_discovered} Potentially Missing Trials"
        ], style={'color': '#059669', 'margin-bottom': '15px'}),
        
        html.Div([
            html.Div([
                html.Strong("Sponsors searched: "),
                html.Span(", ".join(sponsors_searched))
            ], style={'margin-bottom': '8px'}),
            
            html.Div([
                html.Strong("Current trials displayed: "),
                html.Span(str(current_count))
            ], style={'margin-bottom': '8px'}),
            
            html.Div([
                html.Strong("New trials discovered: "),
                html.Span(str(total_discovered), style={'color': '#059669', 'font-weight': 'bold'})
            ], style={'margin-bottom': '8px'}),
            
            # Add export information
            html.Div([
                html.Strong("Results saved to: "),
                html.Span(output_path.split('/')[-1] if output_path else 'Not available', 
                         style={'color': '#6b7280', 'font-family': 'monospace'})
            ]) if output_path else html.Div()
        ], style={
            'background-color': '#f0fdf4',
            'padding': '15px',
            'border-radius': '6px',
            'border': '1px solid #bbf7d0',
            'margin-bottom': '20px'
        })
    ])


def create_trial_selection_card(trial: Dict, index: int) -> html.Div:
    """
    Create a card for a single discovered trial with selection checkbox
    
    Args:
        trial: Trial information dictionary
        index: Trial index for unique IDs
        
    Returns:
        html.Div: Trial selection card
    """
    # Extract key information
    nct_id = trial.get('nct_id', 'Not Available')
    title = trial.get('title', 'Title not provided')
    sponsor = trial.get('sponsor', 'Unknown sponsor')
    phase = trial.get('phase', 'Phase not specified')
    status = trial.get('status', 'Status unknown')
    intervention = trial.get('intervention', 'Not specified')
    indication = trial.get('indication', 'Not specified')
    enrollment = trial.get('enrollment', 'Not specified')
    relevance = trial.get('relevance', 'No relevance information provided')
    
    # Determine card styling based on data completeness
    has_nct_id = nct_id and nct_id.lower() not in ['not available', 'not found', 'unknown']
    card_border_color = '#059669' if has_nct_id else '#f59e0b'
    
    return html.Div([
        html.Div([
            # Selection checkbox
            html.Div([
                dcc.Checklist(
                    id={'type': 'trial-selection-checkbox', 'index': index},
                    options=[{'label': '', 'value': 'selected'}],
                    value=[],
                    style={'margin': '0'}
                )
            ], style={'display': 'inline-block', 'margin-right': '15px', 'vertical-align': 'top'}),
            
            # Trial content
            html.Div([
                # Header with NCT ID and title
                html.Div([
                    html.H4([
                        html.Span(f"NCT ID: {nct_id}", 
                                style={'color': '#059669' if has_nct_id else '#f59e0b', 
                                      'font-weight': 'bold'}),
                        html.Span(" | ", style={'color': '#6b7280', 'margin': '0 8px'}),
                        html.Span(f"Phase: {phase}", style={'color': '#3b82f6'})
                    ], style={'margin-bottom': '10px', 'font-size': '16px'}),
                    
                    html.H5(title, style={
                        'color': '#1f2937',
                        'margin-bottom': '15px',
                        'line-height': '1.4'
                    })
                ]),
                
                # Key details grid
                html.Div([
                    create_detail_item("Sponsor", sponsor),
                    create_detail_item("Status", status),
                    create_detail_item("Intervention", intervention),
                    create_detail_item("Indication", indication),
                    create_detail_item("Enrollment", enrollment)
                ], style={
                    'display': 'grid',
                    'grid-template-columns': 'repeat(auto-fit, minmax(200px, 1fr))',
                    'gap': '10px',
                    'margin-bottom': '15px'
                }),
                
                # Relevance section
                html.Div([
                    html.Strong("Why this trial is relevant:", style={'color': '#374151'}),
                    html.P(relevance, style={
                        'margin-top': '5px',
                        'color': '#6b7280',
                        'font-style': 'italic',
                        'line-height': '1.5'
                    })
                ])
            ], style={'flex': '1'})
        ], style={'display': 'flex', 'align-items': 'flex-start'})
    ], style={
        'border': f'2px solid {card_border_color}',
        'border-radius': '8px',
        'padding': '20px',
        'margin-bottom': '15px',
        'background-color': '#ffffff',
        'box-shadow': '0 2px 4px rgba(0, 0, 0, 0.1)',
        'transition': 'all 0.2s ease'
    })


def create_detail_item(label: str, value: str) -> html.Div:
    """Create a detail item for the trial card"""
    return html.Div([
        html.Strong(f"{label}: ", style={'color': '#374151'}),
        html.Span(value, style={'color': '#6b7280'})
    ], style={'margin-bottom': '5px'})


def create_discovery_action_buttons() -> html.Div:
    """Create action buttons for the discovery interface"""
    return html.Div([
        html.Button([
            html.Span("✅ ", style={'margin-right': '8px'}),
            "Add Selected Trials"
        ],
        id='add-selected-trials-btn',
        n_clicks=0,
        disabled=True,
        style={
            'background-color': '#059669',
            'color': 'white',
            'padding': '12px 24px',
            'border': 'none',
            'border-radius': '8px',
            'cursor': 'pointer',
            'font-weight': '600',
            'font-size': '14px',
            'transition': 'all 0.2s ease',
            'box-shadow': '0 2px 4px rgba(0, 0, 0, 0.1)'
        })
    ], style={
        'text-align': 'center',
        'margin': '30px 0',
        'padding': '20px',
        'background-color': '#f9fafb',
        'border-radius': '8px'
    })


def create_no_trials_found_display(discovery_result: Dict) -> html.Div:
    """Create display when no trials are discovered"""
    sponsors_searched = discovery_result.get('sponsors_searched', [])
    
    return html.Div([
        html.Div([
            html.Span("🔍", style={'font-size': '48px', 'display': 'block', 'margin-bottom': '15px'}),
            html.H3("No Additional Trials Found", style={'color': '#6b7280', 'margin-bottom': '15px'}),
            html.P([
                "The AI search did not find any additional Phase 2+ MSC trials for the selected sponsors (",
                html.Strong(", ".join(sponsors_searched)),
                ") that aren't already in your current results."
            ], style={'color': '#6b7280', 'line-height': '1.6'}),
            html.P("This could mean:", style={'margin-top': '20px', 'font-weight': 'bold'}),
            html.Ul([
                html.Li("Your current search is comprehensive"),
                html.Li("The sponsors may not have additional relevant trials"),
                html.Li("Additional trials may be in different phases or therapeutic areas")
            ], style={'color': '#6b7280', 'text-align': 'left'})
        ], style={'text-align': 'center'})
    ], style={
        'background-color': '#f9fafb',
        'border': '1px solid #e5e7eb',
        'border-radius': '8px',
        'padding': '40px',
        'margin': '20px 0'
    })


def create_discovery_error_display(error_message: str) -> html.Div:
    """Create error display for discovery failures"""
    return html.Div([
        html.Div([
            html.Span("❌", style={'font-size': '48px', 'display': 'block', 'margin-bottom': '15px'}),
            html.H3("Discovery Error", style={'color': '#dc2626', 'margin-bottom': '15px'}),
            html.P("An error occurred while searching for additional trials:", 
                  style={'color': '#6b7280', 'margin-bottom': '10px'}),
            html.Code(error_message, style={
                'background-color': '#fef2f2',
                'padding': '10px',
                'border-radius': '4px',
                'color': '#dc2626',
                'display': 'block',
                'margin': '10px 0'
            }),
            html.P("Please try again or contact support if the issue persists.", 
                  style={'color': '#6b7280', 'margin-top': '15px'})
        ], style={'text-align': 'center'})
    ], style={
        'background-color': '#fef2f2',
        'border': '1px solid #fecaca',
        'border-radius': '8px',
        'padding': '40px',
        'margin': '20px 0'
    })


def format_discovery_summary(discovery_result: Dict) -> html.Div:
    """Create a summary of the discovery process for display"""
    return html.Div([
        html.H4("Discovery Summary", style={'margin-bottom': '15px'}),
        html.Div([
            html.P(f"Searched for trials by: {', '.join(discovery_result.get('sponsors_searched', []))}"),
            html.P(f"Current trials in view: {discovery_result.get('current_trials_count', 0)}"),
            html.P(f"New trials discovered: {discovery_result.get('total_discovered', 0)}"),
            html.P(f"Search completed: {discovery_result.get('timestamp', 'Unknown')}")
        ], style={'color': '#6b7280'})
    ], style={
        'background-color': '#f0fdf4',
        'padding': '15px',
        'border-radius': '6px',
        'border': '1px solid #bbf7d0',
        'margin': '15px 0'
    })


def create_previous_results_interface(existing_results: List[Dict]) -> html.Div:
    """
    Create interface for viewing previous discovery results
    
    Args:
        existing_results: List of existing discovery result metadata
        
    Returns:
        html.Div: Previous results interface
    """
    if not existing_results:
        return create_no_previous_results_display()
    
    # Create header
    header = html.Div([
        html.H3([
            html.Span("📋 ", style={'margin-right': '10px'}),
            f"Found {len(existing_results)} Previous Discovery Session{'s' if len(existing_results) != 1 else ''}"
        ], style={'color': '#3b82f6', 'margin-bottom': '15px'}),
        
        html.P("Select a previous discovery session to view its results:", 
               style={'color': '#6b7280', 'margin-bottom': '20px'})
    ])
    
    # Create result cards
    result_cards = []
    for i, result in enumerate(existing_results):
        result_cards.append(create_previous_result_card(result, i))
    
    return html.Div([
        header,
        html.Div(result_cards, id='previous-results-container'),
        html.Div(id='selected-previous-result-display')
    ])


def create_previous_result_card(result: Dict, index: int) -> html.Div:
    """
    Create a card for a previous discovery result
    
    Args:
        result: Previous result metadata
        index: Result index for unique IDs
        
    Returns:
        html.Div: Previous result card
    """
    from discovery_results_manager import format_timestamp_for_display, get_filters_summary
    
    timestamp = format_timestamp_for_display(result.get('timestamp', ''))
    sponsors = ', '.join(result.get('sponsors_searched', []))
    total_discovered = result.get('total_discovered', 0)
    current_count = result.get('current_trials_count', 0)
    filters_summary = get_filters_summary(result.get('filters_applied', {}))
    preview = result.get('preview', 'No preview available')
    
    return html.Div([
        html.Div([
            # Header with timestamp and sponsors
            html.Div([
                html.H4([
                    html.Span("🕒 ", style={'margin-right': '8px'}),
                    timestamp
                ], style={'color': '#1f2937', 'margin-bottom': '8px'}),
                
                html.Div([
                    html.Strong("Sponsors: "),
                    html.Span(sponsors, style={'color': '#3b82f6'})
                ], style={'margin-bottom': '8px'}),
                
                html.Div([
                    html.Strong("Results: "),
                    html.Span(f"{total_discovered} discovered", 
                             style={'color': '#059669' if total_discovered > 0 else '#6b7280'}),
                    html.Span(f" (from {current_count} current)", 
                             style={'color': '#6b7280', 'margin-left': '5px'})
                ], style={'margin-bottom': '8px'})
            ]),
            
            # Filters summary
            html.Div([
                html.Strong("Filters: "),
                html.Span(filters_summary, style={'color': '#6b7280', 'font-size': '14px'})
            ], style={'margin-bottom': '10px'}),
            
            # Preview
            html.Div([
                html.Strong("Preview: "),
                html.P(preview, style={
                    'color': '#6b7280', 
                    'font-style': 'italic',
                    'margin': '5px 0 0 0',
                    'line-height': '1.4'
                })
            ], style={'margin-bottom': '15px'}),
            
            # Action button
            html.Button([
                html.Span("👁️ ", style={'margin-right': '8px'}),
                "View This Result"
            ],
            id={'type': 'view-previous-result-btn', 'index': index},
            n_clicks=0,
            style={
                'background-color': '#3b82f6',
                'color': 'white',
                'padding': '8px 16px',
                'border': 'none',
                'border-radius': '6px',
                'cursor': 'pointer',
                'font-weight': '600',
                'font-size': '14px',
                'transition': 'all 0.2s ease'
            })
        ])
    ], style={
        'border': '1px solid #e5e7eb',
        'border-radius': '8px',
        'padding': '20px',
        'margin-bottom': '15px',
        'background-color': '#ffffff',
        'box-shadow': '0 1px 3px rgba(0, 0, 0, 0.1)',
        'transition': 'all 0.2s ease'
    })


def create_no_previous_results_display() -> html.Div:
    """Create display when no previous results are found"""
    return html.Div([
        html.Div([
            html.Span("📭", style={'font-size': '48px', 'display': 'block', 'margin-bottom': '15px'}),
            html.H3("No Previous Discovery Results", style={'color': '#6b7280', 'margin-bottom': '15px'}),
            html.P("No previous discovery sessions found for the current sponsor selection.", 
                   style={'color': '#6b7280', 'line-height': '1.6'}),
            html.P("Run a new discovery to generate results.", 
                   style={'color': '#6b7280', 'margin-top': '10px'})
        ], style={'text-align': 'center'})
    ], style={
        'background-color': '#f9fafb',
        'border': '1px solid #e5e7eb',
        'border-radius': '8px',
        'padding': '40px',
        'margin': '20px 0'
    })
