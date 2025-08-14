"""
Assertion Testing UI Components
Creates UI components for the assertion testing interface
"""
from dash import html, dcc
from typing import List, Dict, Optional


def get_assertion_type_color(assertion_type: str) -> str:
    """Get color for assertion type badge"""
    colors = {
        'efficacy': '#059669',    # Green
        'mechanism': '#3b82f6',  # Blue  
        'safety': '#dc2626',     # Red
        'unknown': '#6b7280'     # Gray
    }
    return colors.get(assertion_type.lower(), colors['unknown'])


def create_assertion_testing_interface(citation_id: int, assertions_data: Optional[Dict] = None, 
                                     stats_data: Optional[Dict] = None, 
                                     chart_data_list: Optional[List[Dict]] = None) -> html.Div:
    """
    Create the assertion testing interface UI
    
    Args:
        citation_id: The citation index for unique component IDs
        assertions_data: Loaded assertions analysis data
        stats_data: Loaded stats extraction data
        chart_data_list: List of loaded chart analysis data
        
    Returns:
        html.Div: Complete assertion testing interface
    """
    if not assertions_data:
        return html.Div([
            html.P("⚠️ No assertions data available. Please load assertions analysis first.",
                   style={'color': '#f59e0b', 'font-style': 'italic'})
        ])
    
    # Extract options for dropdowns
    from assertion_testing_utils import extract_assertion_options, extract_table_options, extract_figure_options
    
    assertion_options = extract_assertion_options(assertions_data)
    
    table_options = []
    if stats_data:
        table_options = extract_table_options(stats_data)
    
    figure_options = []
    if chart_data_list:
        for i, chart_data in enumerate(chart_data_list):
            chart_options = extract_figure_options(chart_data)
            # Add chart file index to values to distinguish between multiple chart files
            for option in chart_options:
                option['value'] = f"chart_{i}_{option['value']}"
                option['chart_index'] = i
            figure_options.extend(chart_options)
    
    return html.Div([
        html.Hr(style={'margin': '30px 0', 'border': '2px solid #e5e7eb'}),
        
        html.Div([
            html.Div([
                html.Span("🧪", style={'font-size': '24px', 'margin-right': '12px'}),
                html.Span("Test Assertions Against Data", 
                         style={'font-size': '24px', 'font-weight': 'bold', 'color': '#1f2937'})
            ], style={'display': 'flex', 'align-items': 'center', 'margin-bottom': '15px'}),
            
            html.P([
                "Select one assertion and one or more tables/figures to test whether the data ",
                html.Strong("supports"), ", ", html.Strong("contradicts"), ", or is ",
                html.Strong("not relevant"), " to the assertion using AI analysis."
            ], style={
                'color': '#6b7280', 
                'margin-bottom': '25px', 
                'font-size': '15px',
                'line-height': '1.5',
                'text-align': 'center'
            })
        ], style={
            'background-color': '#f8fafc',
            'padding': '25px',
            'border-radius': '12px',
            'border': '1px solid #e2e8f0',
            'margin-bottom': '25px',
            'text-align': 'center'
        }),
        
        # Assertion selection
        html.Div([
            html.H5("1. Select Assertion to Test", 
                    style={'color': '#374151', 'margin-bottom': '15px', 'font-weight': 'bold'}),
            html.P("Choose one assertion from the analysis to test against your selected data:",
                   style={'color': '#6b7280', 'margin-bottom': '10px', 'font-size': '14px'}),
            dcc.Dropdown(
                id={'type': 'assertion-select', 'index': citation_id},
                options=[{
                    'label': html.Div([
                        html.Div(f"[{opt['type'].upper()}]", 
                                style={
                                    'display': 'inline-block',
                                    'background-color': get_assertion_type_color(opt['type']),
                                    'color': 'white',
                                    'padding': '2px 8px',
                                    'border-radius': '12px',
                                    'font-size': '11px',
                                    'font-weight': 'bold',
                                    'margin-right': '8px',
                                    'margin-bottom': '4px'
                                }),
                        html.Div(opt['full_text'], 
                                style={
                                    'display': 'inline',
                                    'line-height': '1.4',
                                    'font-size': '13px'
                                })
                    ], style={
                        'padding': '8px 0',
                        'line-height': '1.5'
                    }),
                    'value': opt['value']
                } for opt in assertion_options],
                placeholder="Choose an assertion to test...",
                style={
                    'margin-bottom': '20px',
                    'font-size': '13px'
                },
                clearable=False,
                optionHeight=80  # Increase height to accommodate multi-line text
            )
        ], style={
            'background-color': '#ffffff',
            'padding': '20px',
            'border-radius': '8px',
            'border': '1px solid #e5e7eb',
            'margin-bottom': '20px'
        }),
        
        # Data selection section
        html.Div([
            html.H5("2. Select Data to Test Against", 
                    style={'color': '#374151', 'margin-bottom': '15px', 'font-weight': 'bold'}),
            html.P("Choose one or more tables and/or figures to test your assertion against:",
                   style={'color': '#6b7280', 'margin-bottom': '15px', 'font-size': '14px'}),
            
            # Tables section
            html.Div([
                html.Div([
                    html.Span("📊", style={'font-size': '18px', 'margin-right': '8px', 'opacity': '1' if table_options else '0.5'}),
                    html.Span("Tables (Stats Extraction)", 
                             style={'font-weight': 'bold', 'font-size': '16px', 
                                   'color': '#374151' if table_options else '#9ca3af'})
                ], style={'display': 'flex', 'align-items': 'center', 'margin-bottom': '10px'}),
                
                # Always render the dropdown to avoid callback errors
                dcc.Dropdown(
                    id={'type': 'table-select', 'index': citation_id},
                    options=[{'label': opt['label'], 'value': opt['value']} for opt in table_options] if table_options else [],
                    placeholder="Select tables to test..." if table_options else "No tables available",
                    disabled=len(table_options) == 0,
                    multi=True,
                    style={'margin-bottom': '20px', 'font-size': '13px'}
                ),
                
                # Show message when no data available
                html.P("No table data available", 
                       style={'color': '#9ca3af', 'font-style': 'italic', 'margin-bottom': '0px', 'margin-left': '0px',
                             'display': 'block' if not table_options else 'none'})
            ], style={
                'background-color': '#f8fafc' if table_options else '#f9fafb',
                'padding': '15px',
                'border-radius': '6px',
                'border': '1px solid #e2e8f0' if table_options else '1px solid #e5e7eb',
                'margin-bottom': '15px'
            }),
            
            # Figures section  
            html.Div([
                html.Div([
                    html.Span("📈", style={'font-size': '18px', 'margin-right': '8px', 'opacity': '1' if figure_options else '0.5'}),
                    html.Span("Figures/Charts (Chart Analysis)", 
                             style={'font-weight': 'bold', 'font-size': '16px', 
                                   'color': '#374151' if figure_options else '#9ca3af'})
                ], style={'display': 'flex', 'align-items': 'center', 'margin-bottom': '10px'}),
                
                # Always render the dropdown to avoid callback errors
                dcc.Dropdown(
                    id={'type': 'figure-select', 'index': citation_id},
                    options=[{'label': opt['label'], 'value': opt['value']} for opt in figure_options] if figure_options else [],
                    placeholder="Select figures/charts to test..." if figure_options else "No figures available",
                    disabled=len(figure_options) == 0,
                    multi=True,
                    style={'margin-bottom': '20px', 'font-size': '13px'}
                ),
                
                # Show message when no data available
                html.P("No figure data available", 
                       style={'color': '#9ca3af', 'font-style': 'italic', 'margin-bottom': '0px', 'margin-left': '0px',
                             'display': 'block' if not figure_options else 'none'})
            ], style={
                'background-color': '#f8fafc' if figure_options else '#f9fafb',
                'padding': '15px',
                'border-radius': '6px',
                'border': '1px solid #e2e8f0' if figure_options else '1px solid #e5e7eb'
            })
        ], style={
            'background-color': '#ffffff',
            'padding': '20px',
            'border-radius': '8px',
            'border': '1px solid #e5e7eb',
            'margin-bottom': '20px'
        }),
        
        # Verbosity option
        html.Div([
            html.H5("3. Choose Analysis Verbosity", 
                    style={'color': '#374151', 'margin-bottom': '15px', 'font-weight': 'bold'}),
            html.P("Select the level of detail for the AI analysis:",
                   style={'color': '#6b7280', 'margin-bottom': '15px', 'font-size': '14px'}),
            dcc.RadioItems(
                id={'type': 'verbosity-select', 'index': citation_id},
                options=[
                    {
                        'label': html.Div([
                            html.Div("🔍 Standard Analysis", 
                                    style={'font-weight': 'bold', 'margin-bottom': '4px'}),
                            html.Div("Quick, focused analysis using concise prompts", 
                                    style={'font-size': '12px', 'color': '#6b7280'})
                        ]),
                        'value': False
                    },
                    {
                        'label': html.Div([
                            html.Div("🔬 Detailed Analysis", 
                                    style={'font-weight': 'bold', 'margin-bottom': '4px'}),
                            html.Div("Comprehensive analysis using detailed prompts with more context", 
                                    style={'font-size': '12px', 'color': '#6b7280'})
                        ]),
                        'value': True
                    }
                ],
                value=False,  # Default to standard analysis
                style={'margin-bottom': '20px'},
                labelStyle={
                    'display': 'block',
                    'margin-bottom': '15px',
                    'padding': '12px',
                    'border': '1px solid #e5e7eb',
                    'border-radius': '6px',
                    'background-color': '#f8fafc',
                    'cursor': 'pointer'
                }
            )
        ], style={
            'background-color': '#ffffff',
            'padding': '20px',
            'border-radius': '8px',
            'border': '1px solid #e5e7eb',
            'margin-bottom': '20px'
        }),
        
        # Test button and view previous results
        html.Div([
            # Buttons container
            html.Div([
                html.Button(
                    [
                        html.Span("🧪", style={'margin-right': '8px', 'font-size': '16px'}),
                        html.Span("Test Assertion", style={'font-weight': '600'})
                    ],
                    id={'type': 'test-assertion-button', 'index': citation_id},
                    n_clicks=0,
                    disabled=True,  # Will be enabled via callback when selections are made
                    style={
                        'background-color': '#3b82f6',
                        'color': 'white',
                        'padding': '14px 28px',
                        'border': 'none',
                        'border-radius': '8px',
                        'cursor': 'pointer',
                        'font-size': '16px',
                        'margin-right': '15px',
                        'opacity': '0.6',  # Initial disabled appearance
                        'transition': 'all 0.2s ease',
                        'display': 'flex',
                        'align-items': 'center',
                        'justify-content': 'center'
                    }
                ),
                html.Button(
                    [
                        html.Span("📋", style={'margin-right': '8px', 'font-size': '16px'}),
                        html.Span("View Previous Results", style={'font-weight': '600'})
                    ],
                    id={'type': 'view-previous-results-button', 'index': citation_id},
                    n_clicks=0,
                    style={
                        'background-color': '#10b981',
                        'color': 'white',
                        'padding': '14px 28px',
                        'border': 'none',
                        'border-radius': '8px',
                        'cursor': 'pointer',
                        'font-size': '16px',
                        'margin-bottom': '20px',
                        'transition': 'all 0.2s ease',
                        'display': 'flex',
                        'align-items': 'center',
                        'justify-content': 'center'
                    }
                )
            ], style={
                'display': 'flex',
                'align-items': 'center',
                'margin-bottom': '15px',
                'flex-wrap': 'wrap',
                'gap': '10px'
            }),
            html.P("Select an assertion and at least one data source to enable testing",
                   style={
                       'color': '#6b7280',
                       'font-size': '13px',
                       'text-align': 'center',
                       'margin': '0',
                       'font-style': 'italic'
                   })
        ], style={'text-align': 'center', 'margin-bottom': '25px'}),
        
        # Previous results section (initially hidden)
        html.Div([
            html.H5("📋 Previous Testing Results", 
                    style={'color': '#374151', 'margin-bottom': '15px', 'font-weight': 'bold'}),
            html.P("View previously saved assertion testing results for this study:",
                   style={'color': '#6b7280', 'margin-bottom': '15px', 'font-size': '14px'}),
            dcc.Dropdown(
                id={'type': 'previous-results-dropdown', 'index': citation_id},
                placeholder="Select a previous test to view...",
                style={'margin-bottom': '15px', 'font-size': '13px'}
            ),
            html.Div(
                id={'type': 'previous-results-display', 'index': citation_id},
                style={'margin-top': '15px'}
            )
        ], 
        id={'type': 'previous-results-section', 'index': citation_id},
        style={
            'background-color': '#ffffff',
            'padding': '20px',
            'border-radius': '8px',
            'border': '1px solid #e5e7eb',
            'margin-bottom': '20px',
            'display': 'none'  # Initially hidden
        }),
        
        # Status and results
        html.Div(id={'type': 'assertion-test-status', 'index': citation_id}, 
                 style={'margin-bottom': '15px', 'text-align': 'center'}),
        
        html.Div(id={'type': 'assertion-test-results', 'index': citation_id})
        
    ], style={
        'background-color': '#ffffff',
        'padding': '25px',
        'border-radius': '12px',
        'border': '1px solid #e2e8f0',
        'margin-top': '20px',
        'box-shadow': '0 1px 3px 0 rgba(0, 0, 0, 0.1), 0 1px 2px 0 rgba(0, 0, 0, 0.06)'
    })


def create_test_results_display(test_results: List[Dict]) -> html.Div:
    """
    Create the display for assertion test results
    
    Args:
        test_results: List of test result dictionaries
        
    Returns:
        html.Div: Formatted test results display
    """
    if not test_results:
        return html.Div()
    
    results_components = []
    
    # Group results by assertion
    for result in test_results:
        if not result.get('success'):
            # Handle error case
            error_component = create_error_result_display(result)
            results_components.append(error_component)
            continue
        
        # Create successful result display
        success_component = create_success_result_display(result)
        results_components.append(success_component)
    
    return html.Div([
        html.H4("🔬 Assertion Test Results", 
                style={'color': '#1f2937', 'margin-bottom': '20px', 'font-weight': 'bold'}),
        html.Div(results_components)
    ])


def create_success_result_display(result: Dict) -> html.Div:
    """Create display component for a successful test result"""
    
    test_result = result.get('result', {})
    assertion = result.get('assertion', {})
    verbose = result.get('verbose', False)
    
    # Determine if this is a table or figure result
    table_metadata = result.get('table_metadata')
    figure_metadata = result.get('figure_metadata')
    
    # Get result details
    outcome = test_result.get('result', 'NOT_RELEVANT')
    confidence = test_result.get('confidence', 'MEDIUM')
    reasoning = test_result.get('reasoning', 'No reasoning provided')
    key_data_points = test_result.get('key_data_points', [])
    limitations = test_result.get('limitations', '')
    
    # Style based on outcome
    outcome_styles = {
        'SUPPORTS': {'color': '#059669', 'background': '#ecfdf5', 'border': '1px solid #10b981'},
        'CONTRADICTS': {'color': '#dc2626', 'background': '#fef2f2', 'border': '1px solid #ef4444'},
        'NOT_RELEVANT': {'color': '#6b7280', 'background': '#f9fafb', 'border': '1px solid #9ca3af'}
    }
    
    style = outcome_styles.get(outcome, outcome_styles['NOT_RELEVANT'])
    
    # Create data source info
    if table_metadata:
        data_source = f"📊 Table: {table_metadata.get('table_id', 'Unknown')} (Page {table_metadata.get('page', '?')})"
        caption = table_metadata.get('caption', 'No caption')
    elif figure_metadata:
        figure_label = figure_metadata.get('figure_label', 'Unknown Figure')
        panel_label = figure_metadata.get('panel_label')
        panel_info = f" - Panel {panel_label}" if panel_label else ""
        data_source = f"📈 Figure: {figure_label}{panel_info}"
        caption = figure_metadata.get('caption', 'No caption')
    else:
        data_source = "Unknown data source"
        caption = ""
    
    # Create assertion info
    assertion_text = assertion.get('full_text', assertion.get('text', 'Unknown assertion'))
    assertion_type = assertion.get('type', 'unknown')
    
    return html.Div([
        # Header with outcome and verbosity indicator
        html.Div([
            html.Div([
                html.H5(f"🎯 {outcome}", 
                        style={'color': style['color'], 'margin-bottom': '5px', 'font-weight': 'bold'}),
                html.P(f"Confidence: {confidence}", 
                       style={'color': style['color'], 'font-size': '14px', 'margin-bottom': '10px'})
            ], style={'flex': '1'}),
            html.Div([
                html.Span(
                    "🔬 Detailed" if verbose else "🔍 Standard",
                    style={
                        'background-color': '#3b82f6' if verbose else '#6b7280',
                        'color': 'white',
                        'padding': '4px 8px',
                        'border-radius': '12px',
                        'font-size': '11px',
                        'font-weight': 'bold'
                    }
                )
            ])
        ], style={'display': 'flex', 'justify-content': 'space-between', 'align-items': 'flex-start'}),
        
        # Assertion being tested
        html.Div([
            html.H6("Assertion Tested:", style={'margin-bottom': '5px', 'color': '#374151'}),
            html.P(f"[{assertion_type.upper()}] {assertion_text}", 
                   style={'font-style': 'italic', 'margin-bottom': '10px', 'color': '#6b7280'})
        ]),
        
        # Data source
        html.Div([
            html.H6("Data Source:", style={'margin-bottom': '5px', 'color': '#374151'}),
            html.P(data_source, style={'margin-bottom': '5px', 'font-weight': 'bold'}),
            html.P(f"Caption: {caption}", 
                   style={'font-size': '12px', 'color': '#6b7280', 'margin-bottom': '10px'})
        ]),
        
        # Reasoning
        html.Div([
            html.H6("Analysis:", style={'margin-bottom': '5px', 'color': '#374151'}),
            html.P(reasoning, style={'margin-bottom': '10px'})
        ]),
        
        # Key data points
        html.Div([
            html.H6("Key Data Points:", style={'margin-bottom': '5px', 'color': '#374151'}),
            html.Ul([
                html.Li(point, style={'margin-bottom': '3px'}) 
                for point in key_data_points
            ] if key_data_points else [html.Li("None specified")])
        ]) if key_data_points else html.Div(),
        
        # Limitations
        html.Div([
            html.H6("Limitations:", style={'margin-bottom': '5px', 'color': '#374151'}),
            html.P(limitations if limitations else "None specified", 
                   style={'font-size': '12px', 'color': '#6b7280'})
        ]) if limitations else html.Div()
        
    ], style={
        'background-color': style['background'],
        'border': style['border'],
        'border-radius': '8px',
        'padding': '15px',
        'margin-bottom': '15px'
    })


def create_previous_results_display(testing_data: Dict, current_assertion_text: Optional[str] = None) -> html.Div:
    """
    Create a display for previous assertion testing results
    
    Args:
        testing_data: The loaded testing data from JSON file
        current_assertion_text: The currently selected assertion text for comparison
        
    Returns:
        html.Div: Display component for previous results
    """
    if not testing_data:
        return html.Div([
            html.P("❌ Could not load testing data", style={'color': '#dc2626'})
        ])
    
    # Helper function to check if assertions match
    def assertions_match(tested_assertion: str, current_assertion: str) -> bool:
        if not current_assertion:
            return False
        tested_normalized = tested_assertion.strip().lower()
        current_normalized = current_assertion.strip().lower()
        return (tested_normalized in current_normalized or 
                current_normalized in tested_normalized or
                tested_normalized == current_normalized)
    
    # Check if this is the new individual format or old combined format
    if 'data_source' in testing_data and 'test_result' in testing_data:
        # New individual format
        assertion = testing_data.get('assertion', {})
        test_result = testing_data.get('test_result', {})
        summary = testing_data.get('summary', {})
        timestamp = testing_data.get('timestamp', 'Unknown')
        data_source = testing_data.get('data_source', {})
        
        # Check if this assertion matches the currently selected one
        assertion_text = assertion.get('text', '')
        is_current_assertion = assertions_match(assertion_text, current_assertion_text or '')
        
        # Format timestamp for display
        try:
            from datetime import datetime
            # Handle new timestamp format with index
            base_timestamp = timestamp.split('_')[0] + '_' + timestamp.split('_')[1]
            dt = datetime.strptime(base_timestamp, "%Y%m%d_%H%M%S")
            formatted_timestamp = dt.strftime("%B %d, %Y at %I:%M %p")
        except:
            formatted_timestamp = timestamp
        
        # Format data source info
        if data_source.get('type') == 'table':
            data_source_display = f"📊 Table: {data_source.get('table_id', 'Unknown')}"
            caption = data_source.get('caption', 'No caption')
        elif data_source.get('type') == 'figure':
            figure_label = data_source.get('figure_label', 'Unknown')
            panel_label = data_source.get('panel_label')
            data_source_display = f"📈 Figure: {figure_label}" + (f" - Panel {panel_label}" if panel_label else "")
            caption = data_source.get('caption', 'No caption')
        else:
            data_source_display = "❓ Unknown data source"
            caption = "No caption"
        
        # Header style with highlighting for current assertion
        header_style = {
            'background-color': '#e0f2fe' if is_current_assertion else '#f8fafc',
            'padding': '15px',
            'border-radius': '8px',
            'border': '2px solid #0891b2' if is_current_assertion else '1px solid #e2e8f0',
            'margin-bottom': '20px'
        }
        
        return html.Div([
            # Header with test information
            html.Div([
                html.H5([
                    "🔍 Previous Test Result",
                    html.Span(" (Current Assertion)", style={'color': '#0891b2', 'font-weight': 'bold'}) if is_current_assertion else ""
                ], style={'color': '#1f2937', 'margin-bottom': '15px', 'font-weight': 'bold'}),
                html.Div([
                    html.P(f"📅 Tested on: {formatted_timestamp}", 
                           style={'margin-bottom': '5px', 'color': '#6b7280', 'font-size': '14px'}),
                    html.P(f"🎯 Result: {summary.get('result', 'UNKNOWN')} (Confidence: {summary.get('confidence', 'UNKNOWN')})", 
                           style={'margin-bottom': '5px', 'color': '#374151', 'font-weight': 'bold'}),
                    html.P(f"📊 Data Source: {data_source_display}", 
                           style={'margin-bottom': '10px', 'color': '#6b7280', 'font-size': '14px'})
                ])
            ], style=header_style),
            
            # Tested assertion
            html.Div([
                html.H6([
                    "Tested Assertion:",
                    html.Span(" (Currently Selected)", style={'color': '#0891b2', 'font-weight': 'normal', 'font-size': '12px'}) if is_current_assertion else ""
                ], style={'color': '#374151', 'margin-bottom': '10px', 'font-weight': 'bold'}),
                html.Div([
                    html.Div(f"[{assertion.get('type', 'unknown').upper()}]", 
                            style={
                                'display': 'inline-block',
                                'background-color': get_assertion_type_color(assertion.get('type', 'unknown')),
                                'color': 'white',
                                'padding': '3px 10px',
                                'border-radius': '12px',
                                'font-size': '12px',
                                'font-weight': 'bold',
                                'margin-bottom': '8px'
                            }),
                    html.P(assertion.get('text', 'Unknown assertion'), 
                           style={'margin': '8px 0', 'line-height': '1.5', 'font-size': '14px', 
                                  'font-weight': 'bold' if is_current_assertion else 'normal',
                                  'color': '#0891b2' if is_current_assertion else 'inherit'})
                ])
            ], style={
                'background-color': '#f0f9ff' if is_current_assertion else '#ffffff',
                'padding': '15px',
                'border-radius': '6px',
                'border': '2px solid #0891b2' if is_current_assertion else '1px solid #e5e7eb',
                'margin-bottom': '20px'
            }),
            
            # Data source tested
            html.Div([
                html.H6("Data Source Tested:", style={'color': '#374151', 'margin-bottom': '10px', 'font-weight': 'bold'}),
                html.Div([
                    html.P(data_source_display, style={'margin-bottom': '5px', 'font-weight': 'bold'}),
                    html.P(f"Caption: {caption}", 
                           style={'font-size': '12px', 'color': '#6b7280', 'margin-bottom': '10px'})
                ])
            ], style={
                'background-color': '#ffffff',
                'padding': '15px',
                'border-radius': '6px',
                'border': '1px solid #e5e7eb',
                'margin-bottom': '20px'
            }),
            
            # Test result
            html.Div([
                html.H6("Test Result:", style={'color': '#374151', 'margin-bottom': '15px', 'font-weight': 'bold'}),
                html.Div([
                    create_success_result_display(test_result) if test_result.get('success', False) 
                    else create_error_result_display(test_result)
                ])
            ], style={
                'background-color': '#ffffff',
                'padding': '15px',
                'border-radius': '6px',
                'border': '1px solid #e5e7eb'
            })
        ], style={'margin-top': '20px'})
    
    else:
        # Old combined format - fallback to original display
        assertion = testing_data.get('assertion', {})
        test_results = testing_data.get('test_results', [])
        summary = testing_data.get('summary', {})
        timestamp = testing_data.get('timestamp', 'Unknown')
        selected_tables = testing_data.get('selected_tables', [])
        selected_figures = testing_data.get('selected_figures', [])
        
        # Check if this assertion matches the currently selected one
        assertion_text = assertion.get('text', '')
        is_current_assertion = assertions_match(assertion_text, current_assertion_text or '')
        
        # Format timestamp for display
        try:
            from datetime import datetime
            dt = datetime.strptime(timestamp, "%Y%m%d_%H%M%S")
            formatted_timestamp = dt.strftime("%B %d, %Y at %I:%M %p")
        except:
            formatted_timestamp = timestamp
        
        # Header style with highlighting for current assertion
        header_style = {
            'background-color': '#e0f2fe' if is_current_assertion else '#f8fafc',
            'padding': '15px',
            'border-radius': '8px',
            'border': '2px solid #0891b2' if is_current_assertion else '1px solid #e2e8f0',
            'margin-bottom': '20px'
        }
        
        return html.Div([
            # Header with test information
            html.Div([
                html.H5([
                    "🔍 Previous Test Results (Combined)",
                    html.Span(" (Current Assertion)", style={'color': '#0891b2', 'font-weight': 'bold'}) if is_current_assertion else ""
                ], style={'color': '#1f2937', 'margin-bottom': '15px', 'font-weight': 'bold'}),
                html.Div([
                    html.P(f"📅 Tested on: {formatted_timestamp}", 
                           style={'margin-bottom': '5px', 'color': '#6b7280', 'font-size': '14px'}),
                    html.P(f"🎯 Total Tests: {summary.get('total_tests', 0)}", 
                           style={'margin-bottom': '5px', 'color': '#374151', 'font-weight': 'bold'}),
                    html.P(f"✅ Supports: {summary.get('supports_count', 0)} | ❌ Contradicts: {summary.get('contradicts_count', 0)} | ➖ Not Relevant: {summary.get('not_relevant_count', 0)}", 
                           style={'margin-bottom': '10px', 'color': '#6b7280', 'font-size': '14px'})
                ])
            ], style=header_style),
            
            # Tested assertion
            html.Div([
                html.H6([
                    "Tested Assertion:",
                    html.Span(" (Currently Selected)", style={'color': '#0891b2', 'font-weight': 'normal', 'font-size': '12px'}) if is_current_assertion else ""
                ], style={'color': '#374151', 'margin-bottom': '10px', 'font-weight': 'bold'}),
                html.Div([
                    html.Div(f"[{assertion.get('type', 'unknown').upper()}]", 
                            style={
                                'display': 'inline-block',
                                'background-color': get_assertion_type_color(assertion.get('type', 'unknown')),
                                'color': 'white',
                                'padding': '3px 10px',
                                'border-radius': '12px',
                                'font-size': '12px',
                                'font-weight': 'bold',
                                'margin-bottom': '8px'
                            }),
                    html.P(assertion.get('text', 'Unknown assertion'), 
                           style={'margin': '8px 0', 'line-height': '1.5', 'font-size': '14px',
                                  'font-weight': 'bold' if is_current_assertion else 'normal',
                                  'color': '#0891b2' if is_current_assertion else 'inherit'})
                ])
            ], style={
                'background-color': '#f0f9ff' if is_current_assertion else '#ffffff',
                'padding': '15px',
                'border-radius': '6px',
                'border': '2px solid #0891b2' if is_current_assertion else '1px solid #e5e7eb',
                'margin-bottom': '20px'
            }),
            
            # Data sources tested
            html.Div([
                html.H6("Data Sources Tested:", style={'color': '#374151', 'margin-bottom': '10px', 'font-weight': 'bold'}),
                html.Div([
                    html.Div([
                        html.Span("📊 Tables: ", style={'font-weight': 'bold'}),
                        html.Span(f"{len(selected_tables)} selected" if selected_tables else "None")
                    ], style={'margin-bottom': '5px'}) if selected_tables or not selected_figures else html.Div(),
                    html.Div([
                        html.Span("📈 Figures: ", style={'font-weight': 'bold'}),
                        html.Span(f"{len(selected_figures)} selected" if selected_figures else "None")
                    ], style={'margin-bottom': '10px'}) if selected_figures or not selected_tables else html.Div()
                ])
            ], style={
                'background-color': '#ffffff',
                'padding': '15px',
                'border-radius': '6px',
                'border': '1px solid #e5e7eb',
                'margin-bottom': '20px'
            }),
            
            # Test results
            html.Div([
                html.H6("Test Results:", style={'color': '#374151', 'margin-bottom': '15px', 'font-weight': 'bold'}),
                html.Div([
                    create_success_result_display(result) if result.get('success', False) 
                    else create_error_result_display(result)
                    for result in test_results
                ])
            ], style={
                'background-color': '#ffffff',
                'padding': '15px',
                'border-radius': '6px',
                'border': '1px solid #e5e7eb'
            })
        ], style={'margin-top': '20px'})


def create_error_result_display(result: Dict) -> html.Div:
    """Create display component for a failed test result"""
    
    error = result.get('error', 'Unknown error')
    
    return html.Div([
        html.H5("❌ Test Failed", 
                style={'color': '#dc2626', 'margin-bottom': '10px', 'font-weight': 'bold'}),
        html.P(f"Error: {error}", 
               style={'color': '#6b7280'})
    ], style={
        'background-color': '#fef2f2',
        'border': '1px solid #ef4444',
        'border-radius': '6px',
        'padding': '15px',
        'margin-bottom': '15px'
    })
