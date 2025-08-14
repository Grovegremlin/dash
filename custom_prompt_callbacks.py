"""
Custom Prompt Callbacks
Handles the interactive logic for custom prompt analysis
"""
import logging
from dash import Input, Output, State, no_update, html, ctx, MATCH, callback
from typing import List, Dict, Optional
from custom_prompt_utils import (
    run_custom_prompt_analysis, save_custom_prompt_results,
    get_custom_prompt_results_for_nct, load_custom_prompt_results
)
from custom_prompt_ui import (
    create_custom_prompt_results_display, create_custom_prompt_history_display,
    create_custom_prompt_progress_display, create_custom_prompt_error_display
)
from preexisting_analysis_utils import load_preexisting_analysis

logger = logging.getLogger(__name__)


def register_custom_prompt_callbacks(app, df):
    """Register callbacks for custom prompt functionality"""
    
    @app.callback(
        [Output({'type': 'run-custom-prompt-btn', 'index': MATCH}, 'disabled'),
         Output({'type': 'run-custom-prompt-btn', 'index': MATCH}, 'style')],
        [Input({'type': 'custom-prompt-table-select', 'index': MATCH}, 'value'),
         Input({'type': 'custom-prompt-figure-select', 'index': MATCH}, 'value'),
         Input({'type': 'custom-prompt-input', 'index': MATCH}, 'value')],
        prevent_initial_call=True
    )
    def update_run_button_state(selected_tables, selected_figures, user_prompt):
        """Enable/disable the run button based on selections and input"""
        # Check if we have data selected and a prompt (handle None values)
        has_data = ((selected_tables and len(selected_tables) > 0) or 
                   (selected_figures and len(selected_figures) > 0))
        has_prompt = user_prompt and str(user_prompt).strip()
        
        is_enabled = has_data and has_prompt
        
        button_style = {
            'background-color': '#3b82f6' if is_enabled else '#d1d5db',
            'color': 'white',
            'padding': '12px 24px',
            'border': 'none',
            'border-radius': '6px',
            'cursor': 'pointer' if is_enabled else 'not-allowed',
            'font-weight': '600',
            'font-size': '14px',
            'margin-right': '15px',
            'transition': 'all 0.2s ease'
        }
        
        return not is_enabled, button_style
    
    @app.callback(
        [Output({'type': 'custom-prompt-status', 'index': MATCH}, 'children'),
         Output({'type': 'custom-prompt-results', 'index': MATCH}, 'children')],
        Input({'type': 'run-custom-prompt-btn', 'index': MATCH}, 'n_clicks'),
        [State({'type': 'custom-prompt-table-select', 'index': MATCH}, 'value'),
         State({'type': 'custom-prompt-figure-select', 'index': MATCH}, 'value'),
         State({'type': 'custom-prompt-input', 'index': MATCH}, 'value'),
         State({'type': 'preexisting-assertions-dropdown', 'index': MATCH}, 'value'),
         State({'type': 'preexisting-stats-dropdown', 'index': MATCH}, 'value'),
         State({'type': 'preexisting-chart-dropdown', 'index': MATCH}, 'value'),
         State({'type': 'run-custom-prompt-btn', 'index': MATCH}, 'id')],
        prevent_initial_call=True
    )
    def run_custom_prompt(n_clicks, selected_tables, selected_figures, user_prompt,
                         assertions_path, stats_path, chart_paths, button_id):
        """Run custom prompt analysis"""
        if not n_clicks:
            return no_update, no_update
        
        citation_index = button_id['index']
        nct_id = get_nct_id_from_citation_index(citation_index)
        
        # Show progress
        progress_display = create_custom_prompt_progress_display()
        
        try:
            # Load the analysis data
            stats_data = None
            chart_data_list = []
            
            if stats_path:
                stats_data = load_preexisting_analysis(stats_path)
            if chart_paths:
                for chart_path in chart_paths:
                    chart_data = load_preexisting_analysis(chart_path)
                    if chart_data:
                        chart_data_list.append(chart_data)
            
            # Run the custom prompt analysis (handle None values)
            results = run_custom_prompt_analysis(
                user_prompt, 
                selected_tables or [], 
                selected_figures or [],
                stats_data, 
                chart_data_list
            )
            
            if results.get('success', False):
                # Save the results
                output_path = save_custom_prompt_results(
                    nct_id, results, assertions_path, stats_path, chart_paths
                )
                
                # Create success display
                results_display = create_custom_prompt_results_display(results, output_path)
                success_status = html.Div([
                    html.Span("✅ Analysis completed successfully!", 
                             style={'color': '#059669', 'font-weight': 'bold'})
                ])
                
                return success_status, results_display
            else:
                # Show error
                error_display = create_custom_prompt_error_display(results.get('error', 'Unknown error'))
                error_status = html.Div([
                    html.Span("❌ Analysis failed", 
                             style={'color': '#dc2626', 'font-weight': 'bold'})
                ])
                
                return error_status, error_display
                
        except Exception as e:
            logger.error(f"Error running custom prompt analysis: {e}")
            error_display = create_custom_prompt_error_display(str(e))
            error_status = html.Div([
                html.Span("❌ Analysis failed", 
                         style={'color': '#dc2626', 'font-weight': 'bold'})
            ])
            
            return error_status, error_display
    
    @app.callback(
        Output({'type': 'custom-prompt-results', 'index': MATCH}, 'children', allow_duplicate=True),
        Input({'type': 'view-custom-prompt-history-btn', 'index': MATCH}, 'n_clicks'),
        State({'type': 'view-custom-prompt-history-btn', 'index': MATCH}, 'id'),
        prevent_initial_call=True
    )
    def view_custom_prompt_history(n_clicks, button_id):
        """View previous custom prompt results"""
        if not n_clicks:
            return no_update
        
        citation_index = button_id['index']
        nct_id = get_nct_id_from_citation_index(citation_index)
        
        try:
            # Get previous results
            history_results = get_custom_prompt_results_for_nct(nct_id)
            
            # Create history display
            history_display = create_custom_prompt_history_display(history_results, citation_index)
            
            return history_display
            
        except Exception as e:
            logger.error(f"Error loading custom prompt history: {e}")
            return create_custom_prompt_error_display(f"Error loading history: {str(e)}")
    
def get_nct_id_from_citation_index(citation_index: int) -> str:
    """
    Helper function to extract NCT ID from citation index using current_citations
    """
    try:
        # Import here to avoid circular import
        from callbacks.utils import current_citations
        
        if current_citations and len(current_citations) > citation_index:
            citation = current_citations[citation_index]
            return citation.get('NCT ID', 'Unknown')
        return 'Unknown'
    except (IndexError, AttributeError, KeyError, ImportError):
        return 'Unknown'
