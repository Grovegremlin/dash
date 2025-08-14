"""
Notes Callbacks
Handles the interactive logic for trial notes functionality
"""
from dash import Input, Output, State, no_update, html, ctx, MATCH, callback
from dash.exceptions import PreventUpdate
from typing import Dict, Optional
import logging
from notes_manager import notes_manager
from notes_ui import format_notes_for_display, create_notes_save_confirmation

logger = logging.getLogger(__name__)


def register_notes_callbacks(app, df):
    """Register callbacks for notes functionality"""
    
    # Update preview callback
    @app.callback(
        Output({'type': 'notes-preview', 'index': MATCH}, 'children'),
        Input({'type': 'notes-textarea', 'index': MATCH}, 'value'),
        prevent_initial_call=True
    )
    def update_notes_preview(notes_content):
        """Update the formatted preview of notes"""
        if notes_content is None:
            notes_content = ""
        
        return format_notes_for_display(notes_content)
    
    # Manual save button callback
    @app.callback(
        Output({'type': 'notes-save-status', 'index': MATCH}, 'children'),
        Input({'type': 'notes-save-button', 'index': MATCH}, 'n_clicks'),
        [State({'type': 'notes-textarea', 'index': MATCH}, 'value'),
         State({'type': 'notes-save-button', 'index': MATCH}, 'id')],
        prevent_initial_call=True
    )
    def manual_save_notes(n_clicks, notes_content, button_id):
        """Handle manual save button click"""
        if not n_clicks or not button_id or 'index' not in button_id:
            raise PreventUpdate
        
        nct_id = button_id['index']
        
        # Handle empty or None content
        if notes_content is None:
            notes_content = ""
        
        try:
            # Save the notes
            success = notes_manager.save_notes(nct_id, notes_content)
            
            if success:
                return html.Span([
                    html.Span("✅", style={'margin-right': '3px'}),
                    "Notes saved successfully"
                ], style={'color': '#10b981', 'font-weight': 'bold'})
            else:
                return html.Span([
                    html.Span("❌", style={'margin-right': '3px'}),
                    "Failed to save notes"
                ], style={'color': '#ef4444', 'font-weight': 'bold'})
                
        except Exception as e:
            logger.error(f"Error manually saving notes for {nct_id}: {e}")
            return html.Span([
                html.Span("❌", style={'margin-right': '3px'}),
                "Error saving notes"
            ], style={'color': '#ef4444', 'font-weight': 'bold'})
    
    # Clear notes callback
    @app.callback(
        [Output({'type': 'notes-textarea', 'index': MATCH}, 'value'),
         Output({'type': 'notes-save-status', 'index': MATCH}, 'children', allow_duplicate=True)],
        Input({'type': 'notes-clear-button', 'index': MATCH}, 'n_clicks'),
        State({'type': 'notes-clear-button', 'index': MATCH}, 'id'),
        prevent_initial_call=True
    )
    def clear_notes(n_clicks, button_id):
        """Handle clear notes button click"""
        if not n_clicks or not button_id or 'index' not in button_id:
            raise PreventUpdate
        
        nct_id = button_id['index']
        
        try:
            # Clear the notes by saving empty content
            success = notes_manager.save_notes(nct_id, "")
            
            if success:
                status_message = html.Span([
                    html.Span("🗑️", style={'margin-right': '3px'}),
                    "Notes cleared"
                ], style={'color': '#f59e0b', 'font-weight': 'bold'})
            else:
                status_message = html.Span([
                    html.Span("❌", style={'margin-right': '3px'}),
                    "Failed to clear notes"
                ], style={'color': '#ef4444', 'font-weight': 'bold'})
            
            return "", status_message
                
        except Exception as e:
            logger.error(f"Error clearing notes for {nct_id}: {e}")
            error_message = html.Span([
                html.Span("❌", style={'margin-right': '3px'}),
                "Error clearing notes"
            ], style={'color': '#ef4444', 'font-weight': 'bold'})
            return no_update, error_message
    
    # Formatting button callbacks
    @app.callback(
        Output({'type': 'notes-textarea', 'index': MATCH}, 'value', allow_duplicate=True),
        [Input({'type': 'notes-format-bold', 'index': MATCH}, 'n_clicks'),
         Input({'type': 'notes-format-italic', 'index': MATCH}, 'n_clicks'),
         Input({'type': 'notes-format-underline', 'index': MATCH}, 'n_clicks'),
         Input({'type': 'notes-format-bullet', 'index': MATCH}, 'n_clicks'),
         Input({'type': 'notes-format-indent', 'index': MATCH}, 'n_clicks')],
        State({'type': 'notes-textarea', 'index': MATCH}, 'value'),
        prevent_initial_call=True
    )
    def handle_formatting_buttons(bold_clicks, italic_clicks, underline_clicks, 
                                bullet_clicks, indent_clicks, current_value):
        """Handle formatting button clicks"""
        if not ctx.triggered:
            raise PreventUpdate
        
        button_id = ctx.triggered[0]['prop_id']
        
        if current_value is None:
            current_value = ""
        
        # Determine which button was clicked
        if 'notes-format-bold' in button_id:
            return current_value + "**bold text**"
        elif 'notes-format-italic' in button_id:
            return current_value + "*italic text*"
        elif 'notes-format-underline' in button_id:
            return current_value + "__underlined text__"
        elif 'notes-format-bullet' in button_id:
            return current_value + "\n• "
        elif 'notes-format-indent' in button_id:
            return current_value + "\n    "
        
        raise PreventUpdate


def load_existing_notes(nct_id: str) -> Dict:
    """Load existing notes for a trial"""
    try:
        return notes_manager.load_notes(nct_id)
    except Exception as e:
        logger.error(f"Error loading notes for {nct_id}: {e}")
        return {
            "nct_id": nct_id,
            "notes_content": "",
            "created_timestamp": "",
            "last_modified": "",
            "version": "1.0"
        }
