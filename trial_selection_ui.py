"""
Trial Selection UI Components
Creates UI components for saving and loading named trial selections
"""
import logging
from dash import html, dcc
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


def create_selection_save_interface() -> html.Div:
    """
    Create the interface for saving current trial selection
    
    Returns:
        html.Div: Save selection interface
    """
    return html.Div([
        html.Div([
            html.H5("💾 Save Current Selection", style={
                'color': '#059669',
                'margin': '0 0 10px 0',
                'font-weight': '600',
                'font-size': '16px'
            }),
            html.P("Save your current trial selection with a custom name for later use.",
                   style={
                       'color': '#6b7280',
                       'font-size': '14px',
                       'margin': '0 0 15px 0',
                       'font-style': 'italic'
                   })
        ]),
        
        html.Div([
            html.Label("Selection Name:", style={
                'font-weight': 'bold',
                'color': '#374151',
                'display': 'block',
                'margin-bottom': '5px'
            }),
            dcc.Input(
                id='selection-name-input',
                type='text',
                placeholder='Enter a name for this selection...',
                style={
                    'width': '100%',
                    'padding': '8px 12px',
                    'border': '1px solid #d1d5db',
                    'border-radius': '6px',
                    'font-size': '14px',
                    'margin-bottom': '10px'
                }
            )
        ]),
        
        html.Div([
            html.Button([
                html.Span("💾", style={'margin-right': '8px'}),
                "Save Selection"
            ],
            id='save-selection-btn',
            n_clicks=0,
            style={
                'background-color': '#059669',
                'color': 'white',
                'padding': '10px 20px',
                'border': 'none',
                'border-radius': '6px',
                'cursor': 'pointer',
                'font-weight': '600',
                'margin-right': '10px'
            }),
            
            html.Div(
                id='save-selection-status',
                style={
                    'display': 'inline-block',
                    'margin-left': '10px',
                    'font-size': '14px'
                }
            )
        ], style={'margin-top': '10px'})
    ], style={
        'background-color': '#f0fdf4',
        'border': '1px solid #bbf7d0',
        'border-radius': '8px',
        'padding': '15px',
        'margin-bottom': '20px'
    })


def create_selection_load_interface(saved_selections: List[Dict]) -> html.Div:
    """
    Create the interface for loading saved trial selections
    
    Args:
        saved_selections: List of saved selection metadata
        
    Returns:
        html.Div: Load selection interface
    """
    if not saved_selections:
        return html.Div([
            html.Div([
                html.H5("📁 Load Saved Selection", style={
                    'color': '#3b82f6',
                    'margin': '0 0 10px 0',
                    'font-weight': '600',
                    'font-size': '16px'
                }),
                html.P("No saved selections available yet.",
                       style={
                           'color': '#6b7280',
                           'font-size': '14px',
                           'margin': '0',
                           'font-style': 'italic'
                       })
            ])
        ], style={
            'background-color': '#f8fafc',
            'border': '1px solid #e2e8f0',
            'border-radius': '8px',
            'padding': '15px',
            'margin-bottom': '20px'
        })
    
    # Create dropdown options from saved selections
    dropdown_options = []
    for selection in saved_selections:
        label_parts = [
            f"📋 {selection['selection_name']}",
            f"({selection['selection_count']} trials)"
        ]
        
        # Add filter context if available
        filter_context = selection.get('filter_context', {})
        if filter_context:
            filter_info = []
            if filter_context.get('cell_source'):
                filter_info.append(f"Cell: {', '.join(filter_context['cell_source'][:2])}")
            if filter_context.get('sponsors'):
                filter_info.append(f"Sponsor: {', '.join(filter_context['sponsors'][:2])}")
            if filter_info:
                label_parts.append(f"[{', '.join(filter_info)}]")
        
        # Add timestamp
        timestamp = selection.get('last_modified', '')
        if timestamp:
            try:
                from datetime import datetime
                dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                formatted_time = dt.strftime('%Y-%m-%d %H:%M')
                label_parts.append(f"- {formatted_time}")
            except:
                pass
        
        dropdown_options.append({
            'label': ' '.join(label_parts),
            'value': selection['selection_name']
        })
    
    return html.Div([
        html.Div([
            html.H5("📁 Load Saved Selection", style={
                'color': '#3b82f6',
                'margin': '0 0 10px 0',
                'font-weight': '600',
                'font-size': '16px'
            }),
            html.P("Choose a previously saved selection to restore.",
                   style={
                       'color': '#6b7280',
                       'font-size': '14px',
                       'margin': '0 0 15px 0',
                       'font-style': 'italic'
                   })
        ]),
        
        html.Div([
            html.Label("Saved Selections:", style={
                'font-weight': 'bold',
                'color': '#374151',
                'display': 'block',
                'margin-bottom': '5px'
            }),
            dcc.Dropdown(
                id='saved-selections-dropdown',
                options=dropdown_options,
                placeholder='Select a saved selection...',
                style={'margin-bottom': '10px'}
            )
        ]),
        
        html.Div([
            html.Button([
                html.Span("📂", style={'margin-right': '8px'}),
                "Load Selection"
            ],
            id='load-selection-btn',
            n_clicks=0,
            style={
                'background-color': '#3b82f6',
                'color': 'white',
                'padding': '10px 20px',
                'border': 'none',
                'border-radius': '6px',
                'cursor': 'pointer',
                'font-weight': '600',
                'margin-right': '10px'
            }),
            
            html.Button([
                html.Span("🗑️", style={'margin-right': '8px'}),
                "Delete Selection"
            ],
            id='delete-selection-btn',
            n_clicks=0,
            style={
                'background-color': '#ef4444',
                'color': 'white',
                'padding': '10px 20px',
                'border': 'none',
                'border-radius': '6px',
                'cursor': 'pointer',
                'font-weight': '600'
            }),
            
            html.Div(
                id='load-selection-status',
                style={
                    'display': 'inline-block',
                    'margin-left': '10px',
                    'font-size': '14px'
                }
            )
        ], style={'margin-top': '10px'})
    ], style={
        'background-color': '#eff6ff',
        'border': '1px solid #bfdbfe',
        'border-radius': '8px',
        'padding': '15px',
        'margin-bottom': '20px'
    })


def create_selection_management_interface() -> html.Div:
    """
    Create the complete selection management interface
    
    Returns:
        html.Div: Complete selection management interface
    """
    # Get saved selections to populate the load interface
    try:
        from trial_selection_manager import selection_manager
        saved_selections = selection_manager.get_all_selections()
    except Exception as e:
        saved_selections = []
    
    return html.Div([
        html.Div([
            html.H4("🎯 Trial Selection Management", style={
                'color': '#1f2937',
                'margin': '0 0 5px 0',
                'font-weight': 'bold',
                'font-size': '18px'
            }),
            html.P("Save your current trial selection or load a previously saved one. "
                   "Selections include the filter context for reference.",
                   style={
                       'color': '#6b7280',
                       'font-size': '14px',
                       'margin': '0 0 15px 0'
                   })
        ]),
        
        # Save interface (always populated)
        create_selection_save_interface(),
        
        # Load interface (populated with current selections)
        create_selection_load_interface(saved_selections)
        
    ], style={
        'background-color': '#fafafa',
        'border': '1px solid #e5e7eb',
        'border-radius': '8px',
        'padding': '20px',
        'margin-bottom': '20px'
    })


def create_save_confirmation(selection_name: str, success: bool = True, 
                           trial_count: int = 0, message: str = None) -> html.Div:
    """
    Create save confirmation message
    
    Args:
        selection_name: Name of the selection
        success: Whether save was successful
        trial_count: Number of trials saved
        message: Custom message
        
    Returns:
        html.Div: Confirmation message
    """
    if success:
        icon = "✅"
        color = "#059669"
        text = message or f"Selection '{selection_name}' saved successfully! ({trial_count} trials)"
    else:
        icon = "❌"
        color = "#ef4444"
        text = message or f"Failed to save selection '{selection_name}'"
    
    return html.Div([
        html.Span(icon, style={'margin-right': '8px'}),
        html.Span(text)
    ], style={
        'color': color,
        'font-weight': '600'
    })


def create_load_confirmation(selection_name: str, success: bool = True, 
                           trial_count: int = 0, message: str = None) -> html.Div:
    """
    Create load confirmation message
    
    Args:
        selection_name: Name of the selection
        success: Whether load was successful
        trial_count: Number of trials loaded
        message: Custom message
        
    Returns:
        html.Div: Confirmation message
    """
    if success:
        icon = "✅"
        color = "#3b82f6"
        text = message or f"Selection '{selection_name}' loaded successfully! ({trial_count} trials selected)"
    else:
        icon = "❌"
        color = "#ef4444"
        text = message or f"Failed to load selection '{selection_name}'"
    
    return html.Div([
        html.Span(icon, style={'margin-right': '8px'}),
        html.Span(text)
    ], style={
        'color': color,
        'font-weight': '600'
    })
