"""
Enhanced Sponsor Discovery Callbacks
Handles the callback logic for sponsor trial discovery feature
"""
import logging
from dash import Input, Output, State, no_update, html, ctx, ALL
from sponsor_trial_discovery import sponsor_discovery_service
from trial_data_manager import trial_data_manager
from enhanced_sponsor_ui import (
    create_discovered_trials_display,
    create_discovery_progress_display,
    format_discovery_summary,
    create_previous_results_interface
)
from discovery_results_manager import find_existing_discovery_results, load_discovery_result
from callbacks import utils

logger = logging.getLogger(__name__)


def register_enhanced_sponsor_callbacks(app, df):
    """Register callbacks for enhanced sponsor discovery functionality"""
    
    @app.callback(
        Output('sponsor-discovery-output', 'children'),
        [Input('discover-missing-trials-btn', 'n_clicks'),
         Input('view-previous-discovery-btn', 'n_clicks')],
        [State('sponsor-dropdown', 'value'),
         State('min-enrollment-input', 'value'),
         State('cell-source-dropdown', 'value'),
         State('therapeutic-area-dropdown', 'value'),
         State('region-dropdown', 'value'),
         State('phase-dropdown', 'value'),
         State('status-dropdown', 'value'),
         State('fda-toggle', 'value')],
        prevent_initial_call=True
    )
    def handle_discovery_actions(discover_clicks, view_clicks, sponsors, min_enrollment, 
                               cell_sources, therapeutic_areas, regions, phases, statuses, fda_toggle):
        """Handle both discovery and view previous results actions"""
        ctx_triggered = ctx.triggered
        if not ctx_triggered:
            return no_update
        
        button_id = ctx_triggered[0]['prop_id'].split('.')[0]
        
        # Validate that sponsors are selected
        if not sponsors:
            return html.Div([
                html.Div([
                    html.Span("⚠️ ", style={'margin-right': '10px', 'color': '#f59e0b'}),
                    html.Span("Please select at least one sponsor before proceeding.", 
                             style={'color': '#f59e0b', 'font-weight': 'bold'})
                ])
            ], style={
                'background-color': '#fffbeb',
                'border': '1px solid #fed7aa',
                'border-radius': '8px',
                'padding': '15px',
                'margin': '20px 0'
            })
        
        if button_id == 'discover-missing-trials-btn' and discover_clicks > 0:
            return handle_new_discovery(sponsors, min_enrollment, cell_sources, 
                                      therapeutic_areas, regions, phases, statuses, fda_toggle)
        
        elif button_id == 'view-previous-discovery-btn' and view_clicks > 0:
            return handle_previous_discovery_view(sponsors)
        
        return no_update

    @app.callback(
        Output('selected-previous-result-display', 'children'),
        Input({'type': 'view-previous-result-btn', 'index': ALL}, 'n_clicks'),
        State('sponsor-dropdown', 'value'),
        prevent_initial_call=True
    )
    def handle_view_specific_previous_result(n_clicks_list, sponsors):
        """Handle viewing a specific previous discovery result"""
        # Check which button was clicked
        ctx_triggered = ctx.triggered
        if not ctx_triggered or not any(n_clicks_list):
            return no_update
        
        # Find which button was clicked
        triggered_id = ctx_triggered[0]['prop_id']
        if 'view-previous-result-btn' not in triggered_id:
            return no_update
        
        try:
            # Extract the index from the triggered ID
            import json
            button_info = json.loads(triggered_id.split('.')[0])
            result_index = button_info['index']
            
            # Get the existing results using current sponsors
            if sponsors:
                existing_results = find_existing_discovery_results(sponsors)
                
                if result_index < len(existing_results):
                    selected_result = existing_results[result_index]
                    filepath = selected_result['filepath']
                    
                    # Load the full discovery result
                    discovery_data = load_discovery_result(filepath)
                    
                    if discovery_data:
                        # Store the loaded result for other callbacks
                        utils.current_discovery_result = discovery_data
                        
                        # Create and return the discovery display with all functionality
                        return html.Div([
                            html.H4([
                                html.Span("📋 ", style={'margin-right': '10px'}),
                                "Previous Discovery Result"
                            ], style={'color': '#3b82f6', 'margin-bottom': '15px'}),
                            
                            html.Div([
                                html.Small([
                                    "Loaded from: ",
                                    html.Code(selected_result['filename'], style={
                                        'background-color': '#f1f5f9',
                                        'padding': '2px 6px',
                                        'border-radius': '4px',
                                        'font-size': '12px'
                                    })
                                ], style={'color': '#6b7280', 'margin-bottom': '15px'})
                            ]),
                            
                            create_discovered_trials_display(discovery_data)
                        ])
                    else:
                        return create_error_message("Failed to load the selected discovery result.")
                else:
                    return create_error_message("Invalid result selection.")
            else:
                return create_error_message("No sponsor context available.")
                
        except Exception as e:
            logger.error(f"Error viewing specific previous result: {e}")
            return create_error_message(f"Failed to load result: {str(e)}")

    @app.callback(
        [Output('add-selected-trials-btn', 'disabled'),
         Output('add-selected-trials-btn', 'style'),
         Output('discovery-selection-status', 'children')],
        [Input({'type': 'trial-selection-checkbox', 'index': ALL}, 'value')],
        prevent_initial_call=True
    )
    def update_add_button_state(checkbox_values):
        """Update the add trials button state based on selections"""
        selected_count = 0
        if checkbox_values:
            for values in checkbox_values:
                if values and 'selected' in values:
                    selected_count += 1
        
        button_disabled = selected_count == 0
        button_style = {
            'background-color': '#3b82f6' if not button_disabled else '#9ca3af',
            'color': 'white',
            'border': 'none',
            'padding': '10px 20px',
            'border-radius': '5px',
            'cursor': 'pointer' if not button_disabled else 'not-allowed',
            'margin': '10px 0',
            'width': '100%'
        }
        
        if selected_count == 0:
            status_message = html.Div([
                html.Span("Select trials above to add them to your analysis", 
                         style={'color': '#6b7280', 'font-style': 'italic'})
            ], style={'text-align': 'center', 'margin': '10px 0'})
        else:
            status_message = html.Div([
                html.Span(f"✅ {selected_count} trial{'s' if selected_count != 1 else ''} selected", 
                         style={'color': '#059669', 'font-weight': 'bold'})
            ], style={'text-align': 'center', 'margin': '10px 0'})
        
        return button_disabled, button_style, status_message
    
    @app.callback(
        Output('trial-addition-status', 'children'),
        Input('add-selected-trials-btn', 'n_clicks'),
        State({'type': 'trial-selection-checkbox', 'index': ALL}, 'value'),
        prevent_initial_call=True
    )
    def handle_add_selected_trials(n_clicks, checkbox_values):
        """Handle adding selected trials to the main dataset"""
        if n_clicks == 0:
            return no_update
        
        try:
            # Get the current discovery result
            if not hasattr(utils, 'current_discovery_result') or not utils.current_discovery_result:
                return create_error_message("No discovery results available.")
            
            discovery_result = utils.current_discovery_result
            discovered_trials = discovery_result.get('discovered_trials', [])
            
            # Find selected trials
            selected_trials = []
            for i, values in enumerate(checkbox_values):
                if 'selected' in values and i < len(discovered_trials):
                    selected_trials.append(discovered_trials[i])
            
            if not selected_trials:
                return create_error_message("No trials selected.")
            
            # Process the addition (this would need to integrate with your data management system)
            addition_result = process_trial_additions(selected_trials)
            
            return create_addition_success_message(addition_result)
            
        except Exception as e:
            logger.error(f"Error adding selected trials: {e}")
            return create_error_message(f"Failed to add trials: {str(e)}")


def handle_new_discovery(sponsors, min_enrollment, cell_sources, therapeutic_areas, 
                        regions, phases, statuses, fda_toggle):
    """Handle new discovery process"""
    try:
        # Get current trials from stored state
        current_trials = []
        if hasattr(utils, 'current_trials_info') and utils.current_trials_info:
            current_trials = [trial['trial_data'] for trial in utils.current_trials_info]
        
        # Show progress display first
        progress_display = create_discovery_progress_display()
        
        # Perform the discovery
        filters = {
            'min_enrollment': min_enrollment,
            'cell_sources': cell_sources,
            'therapeutic_areas': therapeutic_areas,
            'regions': regions,
            'phases': phases,
            'statuses': statuses,
            'fda_regulated_only': bool(fda_toggle)
        }
        
        discovery_result = sponsor_discovery_service.discover_missing_trials(
            sponsor_names=sponsors,
            current_trials=current_trials,
            filters=filters
        )
        
        if discovery_result and discovery_result.get('discovered_trials'):
            # Store the result for other callbacks to access
            utils.current_discovery_result = discovery_result
            
            # Create and return the discovery display
            return create_discovered_trials_display(discovery_result)
        else:
            return html.Div([
                html.Div([
                    html.Span("ℹ️ ", style={'margin-right': '10px', 'color': '#3b82f6'}),
                    html.Span("No new trials found matching your criteria.", 
                             style={'color': '#3b82f6', 'font-weight': 'bold'})
                ])
            ], style={
                'background-color': '#eff6ff',
                'border': '1px solid #bfdbfe',
                'border-radius': '8px',
                'padding': '15px',
                'margin': '20px 0'
            })
    
    except Exception as e:
        logger.error(f"Discovery error: {e}")
        return html.Div([
            html.Div([
                html.Span("❌ ", style={'margin-right': '10px', 'color': '#dc2626'}),
                html.Span(f"Discovery failed: {str(e)}", 
                         style={'color': '#dc2626', 'font-weight': 'bold'})
            ])
        ], style={
            'background-color': '#fef2f2',
            'border': '1px solid #fecaca',
            'border-radius': '8px',
            'padding': '15px',
            'margin': '20px 0'
        })


def handle_previous_discovery_view(sponsors):
    """Handle viewing previous discovery results"""
    try:
        # Find existing discovery results for the selected sponsors
        existing_results = find_existing_discovery_results(sponsors)
        
        # Create and return the previous results interface
        return create_previous_results_interface(existing_results)
        
    except Exception as e:
        logger.error(f"Error loading previous discovery results: {e}")
        return html.Div([
            html.Div([
                html.Span("❌ ", style={'margin-right': '10px', 'color': '#dc2626'}),
                html.Span(f"Failed to load previous results: {str(e)}", 
                         style={'color': '#dc2626', 'font-weight': 'bold'})
            ])
        ], style={
            'background-color': '#fef2f2',
            'border': '1px solid #fecaca',
            'border-radius': '8px',
            'padding': '15px',
            'margin': '20px 0'
        })


def process_trial_additions(selected_trials: list) -> dict:
    """
    Process the addition of selected trials to the main dataset
    Uses trial_data_manager to properly enrich and save trials
    """
    try:
        # Use the trial data manager to add trials with full enrichment
        result = trial_data_manager.add_trials_to_database(selected_trials)
        
        # Log the results
        if result['success']:
            logger.info(f"Successfully added {result['trials_added']} trials to database")
            if result.get('duplicate_trials'):
                logger.info(f"Skipped {len(result['duplicate_trials'])} duplicate trials: {result['duplicate_trials']}")
            if result.get('failed_trials'):
                logger.warning(f"Failed to add {len(result['failed_trials'])} trials: {result['failed_trials']}")
        else:
            logger.error(f"Trial addition failed: {result.get('error')}")
        
        return result
        
    except Exception as e:
        logger.error(f"Error in process_trial_additions: {e}")
        return {
            'success': False,
            'trials_added': 0,
            'error': str(e),
            'message': f'Failed to add trials: {str(e)}'
        }


def create_addition_success_message(addition_result: dict) -> html.Div:
    """Create success message display with detailed results"""
    if not addition_result.get('success'):
        return create_error_message(addition_result.get('message', 'Unknown error occurred'))
    
    trials_added = addition_result.get('trials_added', 0)
    duplicate_trials = addition_result.get('duplicate_trials', [])
    failed_trials = addition_result.get('failed_trials', [])
    added_nct_ids = addition_result.get('added_nct_ids', [])
    
    content = [
        html.Span("✅ ", style={'margin-right': '10px', 'color': '#059669'}),
        html.Span(addition_result.get('message', 'Trials added successfully'), 
                 style={'color': '#059669', 'font-weight': 'bold'})
    ]
    
    # Add details about what was processed
    details = []
    if trials_added > 0:
        details.append(html.Div([
            html.Strong("✅ Added trials: ", style={'color': '#059669'}),
            html.Span(f"{trials_added} trial{'s' if trials_added != 1 else ''}")
        ], style={'margin': '5px 0'}))
        
        if added_nct_ids:
            details.append(html.Div([
                html.Small("NCT IDs: " + ", ".join(added_nct_ids), 
                          style={'color': '#6b7280', 'font-style': 'italic'})
            ]))
    
    if duplicate_trials:
        details.append(html.Div([
            html.Strong("⚠️ Skipped duplicates: ", style={'color': '#f59e0b'}),
            html.Span(f"{len(duplicate_trials)} trial{'s' if len(duplicate_trials) != 1 else ''}")
        ], style={'margin': '5px 0'}))
        
        details.append(html.Div([
            html.Small("Duplicate NCT IDs: " + ", ".join(duplicate_trials), 
                      style={'color': '#6b7280', 'font-style': 'italic'})
        ]))
    
    if failed_trials:
        details.append(html.Div([
            html.Strong("❌ Failed to add: ", style={'color': '#dc2626'}),
            html.Span(f"{len(failed_trials)} trial{'s' if len(failed_trials) != 1 else ''}")
        ], style={'margin': '5px 0'}))
        
        details.append(html.Div([
            html.Small("Failed NCT IDs: " + ", ".join(failed_trials), 
                      style={'color': '#6b7280', 'font-style': 'italic'})
        ]))
    
    # Add note about enrichment
    if trials_added > 0:
        details.append(html.Div([
            html.Hr(style={'margin': '10px 0', 'border-color': '#e5e7eb'}),
            html.Div([
                html.Strong("🤖 AI Enrichment Applied:", style={'color': '#3b82f6'}),
                html.Ul([
                    html.Li("Cell source classification"),
                    html.Li("Therapeutic area categorization"),
                    html.Li("Autologous/allogeneic determination"),
                    html.Li("Product identification"),
                    html.Li("Additional trial details via web search")
                ], style={'margin': '5px 0', 'padding-left': '20px'})
            ])
        ], style={'margin-top': '10px'}))
    
    return html.Div([
        html.Div(content),
        html.Div(details, style={'margin-top': '10px'})
    ], style={
        'background-color': '#f0fdf4',
        'border': '1px solid #bbf7d0',
        'border-radius': '8px',
        'padding': '20px',
        'margin': '20px 0'
    })


def create_error_message(message: str) -> html.Div:
    """Create error message display"""
    return html.Div([
        html.Span("❌ ", style={'margin-right': '10px', 'color': '#dc2626'}),
        html.Span(message, style={'color': '#dc2626', 'font-weight': 'bold'})
    ], style={
        'background-color': '#fef2f2',
        'border': '1px solid #fecaca',
        'border-radius': '8px',
        'padding': '15px',
        'margin': '15px 0'
    })
