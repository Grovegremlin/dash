"""
Reference search and citation callbacks for MSC Clinical Trials Dashboard
"""
from dash import Input, Output, State, no_update, MATCH, html, ALL, ctx
from data_filters import filter_dataframe, filter_by_sponsors
from references_search import (
    get_trials_with_references, 
    format_trials_list, 
    format_trial_details,
    extract_doi, 
    create_citation_details,
    construct_scihub_url
)
from trial_selection_ui import create_selection_management_interface
from . import utils


def register_reference_callbacks(app, df):
    """Register all reference-related callbacks"""
    
    @app.callback(
        Output('sponsor-dropdown', 'options'),
        Input('sponsor-dropdown', 'id')
    )
    def populate_sponsor_options(_):
        """Populate sponsor dropdown with available options"""
        from data_filters import get_sponsor_options
        return get_sponsor_options(df)
    
    @app.callback(
        Output('references-output', 'children'),
        Input('search-references-btn', 'n_clicks'),
        State('sponsor-dropdown', 'value'),
        State('min-enrollment-input', 'value'),
        State('cell-source-dropdown', 'value'),
        State('therapeutic-area-dropdown', 'value'),
        State('region-dropdown', 'value'),
        State('phase-dropdown', 'value'),
        State('status-dropdown', 'value'),
        State('fda-toggle', 'value')
    )
    def handle_search_references(n_clicks, sponsors, min_enrollment, cell_sources, therapeutic_areas, regions, phases, statuses, fda_toggle):
        """Handle reference search based on filtered data and selected sponsors"""
        if n_clicks == 0:
            return ""
        
        # First apply general filters
        df_filtered = filter_dataframe(df, min_enrollment, cell_sources, therapeutic_areas, regions, phases, statuses, fda_toggle)
        
        # Then apply sponsor filtering
        df_filtered = filter_by_sponsors(df_filtered, sponsors)
        
        trials_info = get_trials_with_references(df_filtered)
        utils.current_trials_info = trials_info  # Store globally for other callbacks
        utils.current_filtered_df = df_filtered  # Store filtered dataframe
        utils.current_sponsors = sponsors  # Store current sponsors for discovery
        
        # Create the main output with discovery button if sponsors are selected
        from enhanced_sponsor_ui import create_sponsor_discovery_button
        output_components = [format_trials_list(trials_info)]
        
        # Add discovery button if sponsors are selected
        if sponsors:
            output_components.extend([
                create_sponsor_discovery_button(),
                html.Div(id='sponsor-discovery-output'),
                html.Div(id='trial-addition-status')
            ])
        
        return html.Div(output_components)

    @app.callback(
        Output({'type': 'trial-details', 'index': MATCH}, 'children'),
        Output({'type': 'trial-details', 'index': MATCH}, 'style'),
        Input({'type': 'trial-button', 'index': MATCH}, 'n_clicks'),
        State({'type': 'trial-button', 'index': MATCH}, 'id'),
        prevent_initial_call=True
    )
    def handle_trial_click(n_clicks, button_id):
        """Handle individual trial click to show detailed references and tools"""
        if n_clicks == 0:
            return no_update, no_update
        
        nct_id = button_id['index']
        
        # Find the trial data from stored trials info
        trial_data = None
        for trial in utils.current_trials_info:
            if trial['nctId'] == nct_id:
                trial_data = trial['trial_data']
                break
        
        if not trial_data:
            return html.Div("Trial data not found"), {'display': 'block'}
        
        # Get references for this trial and update current_citations for other callbacks
        from references_search import get_trial_references
        citations = get_trial_references(trial_data)
        utils.current_citations = citations  # Update global state for other callbacks
        
        # Format detailed view
        detailed_view = format_trial_details(trial_data)
        
        return detailed_view, {'display': 'block'}

    @app.callback(
        Output({'type': 'trial-details', 'index': MATCH}, 'children', allow_duplicate=True),
        Output({'type': 'trial-details', 'index': MATCH}, 'style', allow_duplicate=True),
        Input({'type': 'trial-button-no-refs', 'index': MATCH}, 'n_clicks'),
        State({'type': 'trial-button-no-refs', 'index': MATCH}, 'id'),
        prevent_initial_call=True
    )
    def handle_trial_click_no_refs(n_clicks, button_id):
        """Handle trial click for trials without references to show analysis tools"""
        if n_clicks == 0:
            return no_update, no_update
        
        nct_id = button_id['index']
        
        # Find the trial data from stored trials info
        trial_data = None
        for trial in utils.current_trials_info:
            if trial['nctId'] == nct_id:
                trial_data = trial['trial_data']
                break
        
        if not trial_data:
            return html.Div("Trial data not found"), {'display': 'block'}
        
        # Set current_citations to empty for trials without references
        utils.current_citations = []
        
        # Format detailed view for trials without references
        from references_search import format_trial_details_no_refs
        detailed_view = format_trial_details_no_refs(trial_data)
        
        return detailed_view, {'display': 'block'}

    @app.callback(
        Output({'type': 'citation-details', 'index': MATCH}, 'children'),
        Output({'type': 'citation-details', 'index': MATCH}, 'style'),
        Input({'type': 'citation-button', 'index': MATCH}, 'n_clicks'),
        State({'type': 'citation-button', 'index': MATCH}, 'children'),
        State({'type': 'citation-button', 'index': MATCH}, 'id'),
        prevent_initial_call=True
    )
    def handle_citation_click(n_clicks, citation_text, button_id):
        """Handle individual citation click to show details"""
        if n_clicks == 0:
            return no_update, no_update
        
        citation_id = button_id['index']
        
        # Extract DOI from citation
        doi = extract_doi(citation_text)
        
        if not doi:
            return create_citation_details(
                citation_id=citation_id,
                citation_text=citation_text,
                scihub_url=None,
                error_message="Sorry, no DOI found in this citation."
            ), {'display': 'block'}
        
        # Generate Sci-Hub URL
        scihub_url = construct_scihub_url(doi)
        
        return create_citation_details(
            citation_id=citation_id,
            citation_text=citation_text,
            scihub_url=scihub_url
        ), {'display': 'block'}

    @app.callback(
        [Output({'type': 'pdf-viewer-iframe', 'index': MATCH}, 'src'),
         Output({'type': 'pdf-viewer-status', 'index': MATCH}, 'children')],
        Input({'type': 'pdf-viewer-upload', 'index': MATCH}, 'contents'),
        State({'type': 'pdf-viewer-upload', 'index': MATCH}, 'filename'),
        prevent_initial_call=True
    )
    def update_pdf_viewer(contents, filename):
        """Handle PDF upload and update the iframe viewer"""
        if contents is None:
            return no_update, no_update
        
        try:
            # Validate that it's a PDF file
            if not filename or not filename.lower().endswith('.pdf'):
                error_message = html.Div([
                    html.P("❌ Please upload a valid PDF file.", 
                           style={
                               'color': '#dc2626', 
                               'font-weight': 'bold',
                               'margin': '0',
                               'font-size': '14px'
                           })
                ])
                return no_update, error_message
            
            # Create success status message with file info
            file_size_mb = len(contents) * 3 / 4 / 1024 / 1024  # Rough estimate for base64
            status_message = html.Div([
                html.Div([
                    html.Span("✅ ", style={'color': '#059669', 'font-size': '16px'}),
                    html.Span(f"PDF loaded: {filename}", 
                             style={'color': '#059669', 'font-weight': 'bold', 'font-size': '14px'})
                ], style={'margin-bottom': '5px'}),
                html.Div([
                    html.Span(f"📏 Size: ~{file_size_mb:.1f} MB", 
                             style={'color': '#6b7280', 'font-size': '12px', 'margin-right': '15px'}),
                    html.Span("🔍 Use browser controls to zoom and navigate", 
                             style={'color': '#6b7280', 'font-size': '12px'})
                ])
            ], style={
                'background-color': '#f0fdf4',
                'border': '1px solid #bbf7d0',
                'border-radius': '6px',
                'padding': '10px',
                'text-align': 'left'
            })
            
            # Return the data URL for the iframe (PDF will be displayed in browser's PDF viewer)
            return contents, status_message
            
        except Exception as e:
            error_message = html.Div([
                html.P(f"❌ Error loading PDF: {str(e)}", 
                       style={
                           'color': '#dc2626', 
                           'font-weight': 'bold',
                           'margin': '0',
                           'font-size': '14px'
                       })
            ], style={
                'background-color': '#fef2f2',
                'border': '1px solid #fecaca',
                'border-radius': '6px',
                'padding': '10px'
            })
            return no_update, error_message

    @app.callback(
        [Output({'type': 'pdf-viewer-container', 'index': MATCH}, 'style'),
         Output({'type': 'trial-details-container', 'index': MATCH}, 'style'),
         Output({'type': 'main-content-area', 'index': MATCH}, 'style'),
         Output({'type': 'toggle-pdf-viewer', 'index': MATCH}, 'children')],
        Input({'type': 'toggle-pdf-viewer', 'index': MATCH}, 'n_clicks'),
        prevent_initial_call=True
    )
    def toggle_pdf_viewer(n_clicks):
        """Toggle the PDF viewer visibility"""
        if n_clicks % 2 == 1:  # Odd clicks = show PDF viewer
            pdf_container_style = {
                'height': '90vh',
                'display': 'block',
                'width': '50%',
                'flex': '1'  # Allow flexible growth
            }
            trial_details_style = {
                'height': '90vh',
                'overflow': 'hidden',
                'width': '50%',
                'flex': '1',  # Allow flexible growth
                'display': 'flex',  # Make trial details also use flexbox
                'flex-direction': 'column'  # Stack content vertically
            }
            main_content_style = {
                'display': 'flex', 
                'flex-direction': 'row', 
                'gap': '20px',
                'height': '90vh',
                'max-height': '90vh',
                'width': '100%'  # Ensure full width
            }
            button_text = [
                html.Span("👁️", style={'margin-right': '8px'}),
                "Hide PDF Viewer"
            ]
        else:  # Even clicks = hide PDF viewer
            pdf_container_style = {
                'height': '90vh',
                'display': 'none'
            }
            trial_details_style = {
                'height': '90vh',
                'overflow': 'hidden',
                'width': '100%',  # Full width when PDF viewer is hidden
                'display': 'flex',  # Maintain flexbox
                'flex-direction': 'column'  # Stack content vertically
            }
            main_content_style = {
                'display': 'block',
                'height': '90vh',
                'max-height': '90vh',
                'width': '100%'  # Ensure full width
            }
            button_text = [
                html.Span("📄", style={'margin-right': '8px'}),
                "Show PDF Viewer"
            ]
        
        return pdf_container_style, trial_details_style, main_content_style, button_text

    @app.callback(
        [Output({'type': 'notes-section-container', 'index': MATCH}, 'style'),
         Output({'type': 'toggle-notes-section', 'index': MATCH}, 'children')],
        Input({'type': 'toggle-notes-section', 'index': MATCH}, 'n_clicks'),
        prevent_initial_call=True
    )
    def toggle_notes_section(n_clicks):
        """Toggle the notes section visibility"""
        if n_clicks % 2 == 1:  # Odd clicks = show notes section
            notes_container_style = {
                'display': 'block'
            }
            button_text = [
                html.Span("📝", style={'margin-right': '8px'}),
                "Hide Notes"
            ]
        else:  # Even clicks = hide notes section
            notes_container_style = {
                'display': 'none'
            }
            button_text = [
                html.Span("📝", style={'margin-right': '8px'}),
                "Show Notes"
            ]
        
        return notes_container_style, button_text

    # Trial Selection Callbacks
    @app.callback(
        Output({'type': 'trial-checkbox', 'index': ALL}, 'value'),
        [Input('select-all-trials-btn', 'n_clicks'),
         Input('select-none-trials-btn', 'n_clicks')],
        [State({'type': 'trial-checkbox', 'index': ALL}, 'id')],
        prevent_initial_call=True
    )
    def handle_select_all_none(select_all_clicks, select_none_clicks, checkbox_ids):
        """Handle select all/none buttons for trial checkboxes"""
        if not ctx.triggered:
            return [no_update] * len(checkbox_ids)
        
        trigger_id = ctx.triggered[0]['prop_id'].split('.')[0]
        
        if trigger_id == 'select-all-trials-btn':
            # Select all trials
            return [[checkbox['index']] for checkbox in checkbox_ids]
        elif trigger_id == 'select-none-trials-btn':
            # Deselect all trials
            return [[]] * len(checkbox_ids)
        
        return [no_update] * len(checkbox_ids)

    @app.callback(
        [Output('selection-status', 'children'),
         Output('hide-non-selected-btn', 'children'),
         Output('hide-non-selected-btn', 'style'),
         Output('trials-container', 'style')],
        [Input({'type': 'trial-checkbox', 'index': ALL}, 'value'),
         Input('hide-non-selected-btn', 'n_clicks')],
        [State('hide-non-selected-btn', 'children'),
         State({'type': 'trial-checkbox', 'index': ALL}, 'id')],
        prevent_initial_call=True
    )
    def handle_selection_status_and_filter(checkbox_values, hide_btn_clicks, current_button_text, checkbox_ids):
        """Update selection status and handle hide/show filtering"""
        if not ctx.triggered:
            return no_update, no_update, no_update, no_update
        
        # Count selected trials
        selected_count = sum(1 for value in checkbox_values if value)
        total_count = len(checkbox_values)
        
        status_text = f"{selected_count} of {total_count} trials selected"
        
        # Check if hide button was clicked
        trigger_id = ctx.triggered[0]['prop_id'].split('.')[0]
        
        if trigger_id == 'hide-non-selected-btn':
            # Toggle between hide and show modes
            if isinstance(current_button_text, str):
                current_text = current_button_text
            elif isinstance(current_button_text, list):
                current_text = ''.join([str(item) for item in current_button_text if isinstance(item, str)])
            else:
                current_text = "Hide Non-Selected"
            
            if "Hide" in current_text:
                new_button_text = "Show All Trials"
                new_button_style = {
                    'background-color': '#10b981',
                    'color': 'white',
                    'padding': '8px 16px',
                    'border': 'none',
                    'border-radius': '6px',
                    'cursor': 'pointer',
                    'font-weight': '600'
                }
                # Store hide mode state in utils for other callbacks
                utils.hide_non_selected = True
            else:
                new_button_text = "Hide Non-Selected"
                new_button_style = {
                    'background-color': '#3b82f6',
                    'color': 'white',
                    'padding': '8px 16px',
                    'border': 'none',
                    'border-radius': '6px',
                    'cursor': 'pointer',
                    'font-weight': '600'
                }
                # Store show mode state in utils for other callbacks
                utils.hide_non_selected = False
            
            # Also store selected trials for visibility callback
            utils.selected_trials = set()
            for i, checkbox_value in enumerate(checkbox_values):
                if checkbox_value and i < len(checkbox_ids):
                    utils.selected_trials.add(checkbox_ids[i]['index'])
            
            return status_text, new_button_text, new_button_style, no_update
        
        # Just update status, keep button unchanged
        current_style = {
            'background-color': '#3b82f6',
            'color': 'white',
            'padding': '8px 16px',
            'border': 'none',
            'border-radius': '6px',
            'cursor': 'pointer',
            'font-weight': '600'
        }
        
        # Update selected trials in utils for visibility callback
        utils.selected_trials = set()
        for i, checkbox_value in enumerate(checkbox_values):
            if checkbox_value and i < len(checkbox_ids):
                utils.selected_trials.add(checkbox_ids[i]['index'])
        
        return status_text, no_update, current_style, no_update

    @app.callback(
        Output({'type': 'trial-card', 'index': MATCH}, 'style'),
        [Input('hide-non-selected-btn', 'n_clicks'),
         Input({'type': 'trial-checkbox', 'index': MATCH}, 'value')],
        [State({'type': 'trial-card', 'index': MATCH}, 'id')],
        prevent_initial_call=True
    )
    def handle_trial_visibility(hide_btn_clicks, checkbox_value, card_id):
        """Handle showing/hiding individual trial based on selection"""
        if not ctx.triggered:
            return no_update
        
        trial_nct_id = card_id['index']
        
        # Check if this trial is selected
        is_selected = trial_nct_id in (checkbox_value if checkbox_value else [])
        
        # Get hide mode state from utils (set by the main status callback)
        is_hide_mode = getattr(utils, 'hide_non_selected', False)
        
        # Get trial info to determine if it has references (for border color)
        has_references = False
        if utils.current_trials_info:
            for trial in utils.current_trials_info:
                if trial['nctId'] == trial_nct_id:
                    has_references = trial['has_references']
                    break
        
        base_style = {
            'border': '1px solid' + (' #10b981' if has_references else ' #d1d5db'),
            'background-color': '#ffffff' if has_references else '#f9fafb',
            'padding': '20px',
            'margin': '15px 0',
            'border-radius': '8px',
            'box-shadow': '0 2px 4px rgba(0, 0, 0, 0.1)',
            'transition': 'box-shadow 0.2s ease-in-out'
        }
        
        # Apply visibility based on selection and mode
        if is_hide_mode and not is_selected:
            base_style['display'] = 'none'
        else:
            base_style['display'] = 'block'
        
        return base_style

    # Trial Selection Management Interface
    @app.callback(
        Output('trial-selection-management', 'children'),
        Input('references-output', 'children'),
        prevent_initial_call=True
    )
    def populate_trial_selection_management(references_output):
        """Populate the trial selection management interface when references are loaded"""
        if not references_output:
            return html.Div()
        
        return create_selection_management_interface()
