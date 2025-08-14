"""
Advanced Analysis Callbacks
Handles the interactive logic for running and viewing advanced trial analysis
"""
import os
from dash import Input, Output, State, no_update, html, ctx, MATCH, callback
from typing import Dict, Optional
from advanced_analysis import advanced_analysis_manager, format_analysis_for_display
from advanced_analysis_ui import (
    create_advanced_analysis_interface, create_analysis_results_display,
    create_progress_indicator, create_error_display
)
from callbacks.utils import current_trials_info
import logging

logger = logging.getLogger(__name__)


def register_advanced_analysis_callbacks(app, df):
    """Register callbacks for advanced analysis functionality"""
    
    @app.callback(
        [Output({'type': 'advanced-analysis-container', 'index': MATCH}, 'children'),
         Output({'type': 'advanced-analysis-container', 'index': MATCH}, 'style')],
        Input({'type': 'advanced-analysis-button', 'index': MATCH}, 'n_clicks'),
        State({'type': 'advanced-analysis-button', 'index': MATCH}, 'id'),
        prevent_initial_call=True
    )
    def show_advanced_analysis_interface(n_clicks, button_id):
        """Handle advanced analysis button click to show analysis interface"""
        if n_clicks == 0:
            return no_update, no_update
        
        nct_id = button_id['index']
        
        # Get existing analyses for this NCT ID
        existing_analyses = advanced_analysis_manager.get_existing_analyses(nct_id)
        
        # Create and return the analysis interface
        interface = create_advanced_analysis_interface(nct_id, existing_analyses)
        
        content = html.Div([
            html.H3(f"Advanced Analysis for {nct_id}", 
                    style={'color': '#1f2937', 'margin-bottom': '20px', 'font-weight': 'bold'}),
            interface
        ], style={'padding': '20px'})
        
        return content, {'display': 'block', 'margin-top': '20px'}
    
    @app.callback(
        Output({'type': 'advanced-analysis-output', 'index': MATCH}, 'children'),
        Input({'type': 'run-advanced-analysis-btn', 'index': MATCH}, 'n_clicks'),
        State({'type': 'run-advanced-analysis-btn', 'index': MATCH}, 'id'),
        prevent_initial_call=True
    )
    def run_advanced_analysis(n_clicks, button_id):
        """Handle running new advanced analysis"""
        if n_clicks == 0:
            return no_update
        
        nct_id = button_id['index']
        
        try:
            # Find trial data from the main dataframe first
            trial_data = get_trial_data_by_nct_id_from_df(nct_id, df)
            
            # If not found in main df, try current_trials_info as fallback
            if not trial_data:
                for trial in current_trials_info:
                    if trial['nctId'] == nct_id:
                        trial_data = trial['trial_data']
                        break
            
            if not trial_data:
                return create_error_display(f"Trial data not found for {nct_id}. Please try searching for references first.")
            
            # Run analysis
            analysis_result, filepath = advanced_analysis_manager.run_analysis(nct_id, trial_data)
            
            # Format and return results
            return create_analysis_results_display(analysis_result, filepath)
            
        except Exception as e:
            logger.error(f"Error running advanced analysis for {nct_id}: {e}")
            return create_error_display(str(e))
    
    @app.callback(
        Output({'type': 'previous-analysis-section', 'index': MATCH}, 'style'),
        Input({'type': 'show-previous-analysis-btn', 'index': MATCH}, 'n_clicks'),
        prevent_initial_call=True
    )
    def toggle_previous_analysis_section(n_clicks):
        """Toggle visibility of previous analysis selection section"""
        if n_clicks == 0:
            return {'display': 'none', 'margin-bottom': '15px'}
        
        # Toggle between visible and hidden
        if n_clicks % 2 == 1:
            return {'display': 'block', 'margin-bottom': '15px'}
        else:
            return {'display': 'none', 'margin-bottom': '15px'}
    
    @app.callback(
        Output({'type': 'advanced-analysis-output', 'index': MATCH}, 'children', allow_duplicate=True),
        Input({'type': 'load-previous-analysis-btn', 'index': MATCH}, 'n_clicks'),
        [State({'type': 'previous-analysis-dropdown', 'index': MATCH}, 'value'),
         State({'type': 'load-previous-analysis-btn', 'index': MATCH}, 'id')],
        prevent_initial_call=True
    )
    def load_previous_analysis(n_clicks, selected_filepath, button_id):
        """Handle loading previous analysis results"""
        if n_clicks == 0 or not selected_filepath:
            return no_update
        
        nct_id = button_id['index']
        
        try:
            # Load the selected analysis
            analysis_data = advanced_analysis_manager.load_analysis(selected_filepath)
            
            if not analysis_data:
                return create_error_display(f"Could not load analysis from {selected_filepath}")
            
            # Format and return results
            return create_analysis_results_display(analysis_data, selected_filepath)
            
        except Exception as e:
            logger.error(f"Error loading previous analysis for {nct_id}: {e}")
            return create_error_display(str(e))


def get_trial_data_by_nct_id(nct_id: str) -> Optional[Dict]:
    """Helper function to get trial data by NCT ID from current trials info"""
    for trial in current_trials_info:
        if trial['nctId'] == nct_id:
            return trial['trial_data']
    return None


def get_trial_data_by_nct_id_from_df(nct_id: str, df) -> Optional[Dict]:
    """Helper function to get trial data by NCT ID directly from main dataframe"""
    try:
        import pandas as pd
        import numpy as np
        
        # Find the trial row in the dataframe using .loc for safety
        mask = df['nctId'] == nct_id
        trial_rows = df.loc[mask]
        
        if len(trial_rows) == 0:
            logger.warning(f"Trial {nct_id} not found in dataframe")
            return None
        
        # Convert the first (and should be only) row to dict
        trial_data = trial_rows.iloc[0].to_dict()
        
        # Convert any NaN values to None for JSON compatibility
        cleaned_data = {}
        for key, value in trial_data.items():
            # Handle different data types properly
            if value is None:
                cleaned_data[key] = None
            elif isinstance(value, (list, dict)):
                # Keep lists and dicts as-is
                cleaned_data[key] = value
            elif isinstance(value, str):
                # Keep strings as-is
                cleaned_data[key] = value
            elif pd.isna(value):
                # Only check for NaN on scalar values
                cleaned_data[key] = None
            else:
                cleaned_data[key] = value
        
        return cleaned_data
        
    except Exception as e:
        logger.error(f"Error getting trial data for {nct_id} from dataframe: {e}")
        return None
