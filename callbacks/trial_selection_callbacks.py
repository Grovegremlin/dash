"""
Trial Selection Callbacks
Handles the interactive logic for saving and loading named trial selections
"""
import logging
from dash import Input, Output, State, no_update, html, ctx, ALL, callback
from dash.exceptions import PreventUpdate
from typing import Dict, List, Optional
from trial_selection_manager import selection_manager
from trial_selection_ui import (
    create_selection_save_interface,
    create_selection_load_interface,
    create_save_confirmation,
    create_load_confirmation
)
from . import utils

logger = logging.getLogger(__name__)


def register_trial_selection_callbacks(app, df):
    """Register callbacks for trial selection functionality"""
    
    # Save selection callback
    @app.callback(
        [Output('save-selection-status', 'children'),
         Output('selection-name-input', 'value')],
        Input('save-selection-btn', 'n_clicks'),
        [State('selection-name-input', 'value'),
         State({'type': 'trial-checkbox', 'index': ALL}, 'value'),
         State({'type': 'trial-checkbox', 'index': ALL}, 'id'),
         State('cell-source-dropdown', 'value'),
         State('therapeutic-area-dropdown', 'value'),
         State('region-dropdown', 'value'),
         State('phase-dropdown', 'value'),
         State('status-dropdown', 'value'),
         State('sponsor-dropdown', 'value'),
         State('min-enrollment-input', 'value')],
        prevent_initial_call=True
    )
    def save_trial_selection(n_clicks, selection_name, checkbox_values, checkbox_ids,
                           cell_source, therapeutic_area, region, phase, status, 
                           sponsors, min_enrollment):
        """Handle saving of trial selection"""
        if not n_clicks:
            raise PreventUpdate
        
        # Validate selection name
        if not selection_name or not selection_name.strip():
            return create_save_confirmation("", False, 0, "Please enter a selection name"), no_update
        
        selection_name = selection_name.strip()
        
        # Get selected trial IDs
        selected_trial_ids = []
        for i, checkbox_value in enumerate(checkbox_values):
            if checkbox_value:  # If checkbox is checked
                trial_id = checkbox_ids[i]['index']
                selected_trial_ids.append(trial_id)
        
        if not selected_trial_ids:
            return create_save_confirmation(selection_name, False, 0, 
                                          "No trials selected to save"), no_update
        
        # Check if selection name already exists
        if selection_manager.selection_exists(selection_name):
            # Get a unique name
            unique_name = selection_manager.get_valid_selection_name(selection_name)
            if unique_name != selection_name:
                return create_save_confirmation(selection_name, False, 0, 
                                              f"Name already exists. Try '{unique_name}' instead"), no_update
        
        # Create filter context for reference
        filter_context = {
            'cell_source': cell_source or [],
            'therapeutic_area': therapeutic_area or [],
            'region': region or [],
            'phase': phase or [],
            'status': status or [],
            'sponsors': sponsors or [],
            'min_enrollment': min_enrollment
        }
        
        # Save the selection
        success = selection_manager.save_selection(
            selection_name, 
            selected_trial_ids, 
            filter_context
        )
        
        if success:
            # Clear the input field on successful save
            return (create_save_confirmation(selection_name, True, len(selected_trial_ids)), 
                    "")
        else:
            return (create_save_confirmation(selection_name, False, 0, 
                                           "Error saving selection"), 
                    no_update)
    
    # Load selection callback
    @app.callback(
        [Output({'type': 'trial-checkbox', 'index': ALL}, 'value', allow_duplicate=True),
         Output('load-selection-status', 'children'),
         Output('trial-selection-management', 'children', allow_duplicate=True)],  # Add allow_duplicate
        Input('load-selection-btn', 'n_clicks'),
        [State('saved-selections-dropdown', 'value'),
         State({'type': 'trial-checkbox', 'index': ALL}, 'id')],
        prevent_initial_call=True
    )
    def load_trial_selection(n_clicks, selected_name, checkbox_ids):
        """Handle loading of trial selection"""
        if not n_clicks or not selected_name:
            raise PreventUpdate
        
        # Load the selection
        selection_data = selection_manager.load_selection(selected_name)
        
        if not selection_data:
            status = create_load_confirmation(selected_name, False, 0, 
                                            "Failed to load selection")
            # Return updated management interface
            from trial_selection_ui import create_selection_management_interface
            return no_update, status, create_selection_management_interface()
        
        selected_trial_ids = selection_data.get('selected_trial_ids', [])
        
        # Update checkboxes to match the loaded selection
        new_checkbox_values = []
        matched_count = 0
        
        for checkbox_id in checkbox_ids:
            trial_id = checkbox_id['index']
            if trial_id in selected_trial_ids:
                new_checkbox_values.append([trial_id])  # Check this trial
                matched_count += 1
            else:
                new_checkbox_values.append([])  # Uncheck this trial
        
        # Create status message
        total_saved = len(selected_trial_ids)
        if matched_count == total_saved:
            status = create_load_confirmation(selected_name, True, matched_count)
        else:
            status = create_load_confirmation(
                selected_name, True, matched_count,
                f"Loaded {matched_count} of {total_saved} trials (some may not be in current filter)"
            )
        
        # Return updated management interface
        from trial_selection_ui import create_selection_management_interface
        return new_checkbox_values, status, create_selection_management_interface()
    
    # Delete selection callback
    @app.callback(
        Output('trial-selection-management', 'children', allow_duplicate=True),
        Input('delete-selection-btn', 'n_clicks'),
        State('saved-selections-dropdown', 'value'),
        prevent_initial_call=True
    )
    def delete_trial_selection(n_clicks, selected_name):
        """Handle deletion of trial selection"""
        if not n_clicks or not selected_name:
            raise PreventUpdate
        
        # Delete the selection
        success = selection_manager.delete_selection(selected_name)
        
        # Return updated management interface (which will show the deletion result)
        from trial_selection_ui import create_selection_management_interface
        return create_selection_management_interface()
    
    # Refresh management interface after save
    @app.callback(
        Output('trial-selection-management', 'children', allow_duplicate=True),
        Input('save-selection-status', 'children'),
        prevent_initial_call=True
    )
    def refresh_management_interface_after_save(save_status):
        """Refresh management interface after a save operation"""
        if save_status:
            from trial_selection_ui import create_selection_management_interface
            return create_selection_management_interface()
        return no_update
