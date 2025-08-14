"""
Assertion Testing Callbacks
Handles the interactive logic for testing assertions against tables and figures
"""
from dash import Input, Output, State, no_update, html, ctx, MATCH, callback
import logging
from typing import List, Dict, Optional
from assertion_testing_utils import (
    extract_assertion_options, extract_table_options, extract_figure_options,
    test_assertion_against_table, test_assertion_against_figure,
    save_assertion_testing_results, get_assertion_testing_results_for_nct,
    load_assertion_testing_results, check_existing_results_for_combination
)
from assertion_testing_ui import create_test_results_display, create_previous_results_display
from preexisting_analysis_utils import load_preexisting_analysis
from callbacks.utils import current_citations

logger = logging.getLogger(__name__)


def get_nct_id_from_analysis_files(assertions_path: str = None, stats_path: str = None, chart_paths: list = None) -> str:
    """
    Extract NCT ID from loaded analysis files by checking their metadata
    
    Args:
        assertions_path: Path to assertions analysis file
        stats_path: Path to stats extraction file  
        chart_paths: List of paths to chart analysis files
        
    Returns:
        str: The NCT ID found in the files, or 'unknown' if not found
    """
    # Try to extract NCT ID from any of the analysis files
    file_paths = []
    if assertions_path:
        file_paths.append(assertions_path)
    if stats_path:
        file_paths.append(stats_path)
    if chart_paths:
        file_paths.extend(chart_paths)
    
    for file_path in file_paths:
        try:
            data = load_preexisting_analysis(file_path)
            if data:
                # Check various possible keys for NCT ID
                for key in ['nct_id', 'nctId', 'NCT ID', 'nct', 'trial_id']:
                    if key in data and data[key] and data[key] != 'unknown':
                        nct_id = str(data[key])
                        # Clean up the NCT ID if it doesn't start with NCT
                        if not nct_id.upper().startswith('NCT'):
                            nct_id = f"NCT{nct_id.zfill(8)}"
                        return nct_id
                
                # Check in analysis_metadata if it exists
                metadata = data.get('analysis_metadata', {})
                for key in ['nct_id', 'nctId', 'NCT ID', 'nct', 'trial_id']:
                    if key in metadata and metadata[key] and metadata[key] != 'unknown':
                        nct_id = str(metadata[key])
                        if not nct_id.upper().startswith('NCT'):
                            nct_id = f"NCT{nct_id.zfill(8)}"
                        return nct_id
                        
                # Try to extract from filename if possible
                import os
                filename = os.path.basename(file_path)
                # Pattern: NNNNNNNN_type_timestamp.json
                if '_' in filename:
                    parts = filename.split('_')
                    if len(parts) >= 2 and parts[0].isdigit() and len(parts[0]) >= 6:
                        return f"NCT{parts[0].zfill(8)}"
                        
        except Exception as e:
            logger.warning(f"Error extracting NCT ID from {file_path}: {e}")
            continue
    
    return 'unknown'


def get_nct_id_from_citation_index(citation_index: int) -> str:
    """
    Helper function to extract NCT ID from citation index using current_citations
    """
    try:
        if current_citations and citation_index < len(current_citations):
            return current_citations[citation_index].get('NCT ID', 'unknown')
        return 'unknown'
    except (IndexError, AttributeError, KeyError):
        return 'unknown'


def register_assertion_testing_callbacks(app, df):
    """Register callbacks for assertion testing functionality"""
    
    @app.callback(
        [Output({'type': 'test-assertion-button', 'index': MATCH}, 'disabled'),
         Output({'type': 'test-assertion-button', 'index': MATCH}, 'style')],
        [Input({'type': 'assertion-select', 'index': MATCH}, 'value'),
         Input({'type': 'table-select', 'index': MATCH}, 'value'),
         Input({'type': 'figure-select', 'index': MATCH}, 'value')],
        prevent_initial_call=True
    )
    def update_test_button_state(assertion_value, table_values, figure_values):
        """Enable/disable test button based on selections"""
        
        # Check if assertion is selected and at least one data source is selected
        assertion_selected = assertion_value is not None
        data_selected = (table_values and len(table_values) > 0) or (figure_values and len(figure_values) > 0)
        
        button_enabled = assertion_selected and data_selected
        
        button_style = {
            'background-color': '#3b82f6' if button_enabled else '#9ca3af',
            'color': 'white',
            'padding': '14px 28px',
            'border': 'none',
            'border-radius': '8px',
            'cursor': 'pointer' if button_enabled else 'not-allowed',
            'font-weight': '600',
            'font-size': '16px',
            'margin-right': '15px',
            'opacity': '1' if button_enabled else '0.6',
            'transition': 'all 0.2s ease',
            'display': 'flex',
            'align-items': 'center',
            'justify-content': 'center'
        }
        
        return not button_enabled, button_style

    @app.callback(
        [Output({'type': 'previous-results-section', 'index': MATCH}, 'style'),
         Output({'type': 'previous-results-dropdown', 'index': MATCH}, 'options')],
        Input({'type': 'view-previous-results-button', 'index': MATCH}, 'n_clicks'),
        [State({'type': 'assertion-select', 'index': MATCH}, 'value'),
         State({'type': 'preexisting-assertions-dropdown', 'index': MATCH}, 'value'),
         State({'type': 'preexisting-stats-dropdown', 'index': MATCH}, 'value'),
         State({'type': 'preexisting-chart-dropdown', 'index': MATCH}, 'value'),
         State({'type': 'view-previous-results-button', 'index': MATCH}, 'id')],
        prevent_initial_call=True
    )
    def handle_view_previous_results(n_clicks, selected_assertion_index, assertions_path, stats_path, chart_paths, button_id):
        """Handle viewing previous results button click - filtered by selected assertion"""
        if n_clicks == 0:
            return no_update, no_update
        
        try:
            # Get the currently selected assertion text for filtering
            selected_assertion_text = None
            if selected_assertion_index is not None and assertions_path:
                assertions_data = load_preexisting_analysis(assertions_path)
                if assertions_data:
                    assertions = assertions_data.get('assertions', [])
                    if selected_assertion_index < len(assertions):
                        selected_assertion_text = assertions[selected_assertion_index].get('text', '').strip()
            
            # First try to get NCT ID from loaded analysis files
            nct_id = get_nct_id_from_analysis_files(assertions_path, stats_path, chart_paths)
            
            # If that fails, fall back to citation index method
            if nct_id == 'unknown':
                citation_index = button_id['index']
                nct_id = get_nct_id_from_citation_index(citation_index)
            
            # Get previous results for this NCT ID
            all_previous_results = get_assertion_testing_results_for_nct(nct_id)
            
            # Filter results to only show those matching the selected assertion
            filtered_results = []
            if selected_assertion_text:
                # Normalize the selected assertion text for comparison
                selected_normalized = selected_assertion_text.lower().strip()
                logger.info(f"Filtering with selected assertion: {selected_assertion_text[:100]}...")
                
                for result in all_previous_results:
                    # Get the assertion text from the result and normalize it
                    result_assertion_text = result.get('assertion_text', '').strip()
                    result_normalized = result_assertion_text.lower().strip()
                    
                    # Check if this is a match using multiple criteria
                    exact_match = selected_normalized == result_normalized
                    
                    # Handle truncated text by removing "..." and checking
                    selected_clean = selected_normalized.replace("...", "").strip()
                    result_clean = result_normalized.replace("...", "").strip()
                    
                    substring_match = (selected_clean in result_clean or 
                                     result_clean in selected_clean or
                                     selected_normalized in result_normalized or 
                                     result_normalized in selected_normalized)
                    
                    # For very short assertions, be more strict
                    if len(selected_normalized) < 50:
                        is_match = exact_match or (substring_match and len(result_normalized) < 100)
                    else:
                        # For longer assertions, allow more flexible matching
                        # Split into words and check for significant overlap
                        selected_words = set(w for w in selected_clean.split() if w and w != "...")
                        result_words = set(w for w in result_clean.split() if w and w != "...")
                        
                        # Calculate word overlap percentage
                        if selected_words and result_words:
                            intersection = selected_words.intersection(result_words)
                            union = selected_words.union(result_words)
                            overlap_percentage = len(intersection) / len(union) if union else 0
                            
                            # More lenient matching for truncated text
                            min_overlap = min(len(selected_words), len(result_words))
                            coverage_percentage = len(intersection) / min_overlap if min_overlap > 0 else 0
                            
                            word_overlap_match = overlap_percentage > 0.6 or coverage_percentage > 0.8
                        else:
                            word_overlap_match = False
                        
                        is_match = exact_match or substring_match or word_overlap_match
                    
                    if is_match:
                        logger.info(f"Match found: {result['summary']}")
                        filtered_results.append(result)
                
                logger.info(f"Filtered {len(all_previous_results)} results down to {len(filtered_results)} matches")
            else:
                # If no assertion is selected, show all results
                filtered_results = all_previous_results
                logger.info(f"No assertion selected, showing all {len(filtered_results)} results")
            
            # Create dropdown options
            dropdown_options = []
            if filtered_results:
                for result in filtered_results:
                    dropdown_options.append({
                        'label': f"{result['summary']} - {result['timestamp']}",
                        'value': result['filepath'] + (f"|{result['test_index']}" if 'test_index' in result else "")
                    })
            elif selected_assertion_text and all_previous_results:
                # No matches found for current assertion, but there are other results
                dropdown_options.append({
                    'label': f"No tests found for current assertion (showing {len(all_previous_results)} other tests)",
                    'value': 'no_matches_info',
                    'disabled': True
                })
                # Add an option to show all results anyway
                dropdown_options.append({
                    'label': f"📋 Show all {len(all_previous_results)} tests for this study",
                    'value': 'show_all_results'
                })
            elif not all_previous_results:
                dropdown_options.append({
                    'label': "No previous test results found for this study",
                    'value': 'no_results_info',
                    'disabled': True
                })
            
            # Show the section
            section_style = {
                'background-color': '#ffffff',
                'padding': '20px',
                'border-radius': '8px',
                'border': '1px solid #e5e7eb',
                'margin-bottom': '20px',
                'display': 'block'
            }
            
            return section_style, dropdown_options
            
        except Exception as e:
            logger.error(f"Error loading previous results: {e}")
            return no_update, []

    @app.callback(
        Output({'type': 'previous-results-display', 'index': MATCH}, 'children'),
        Input({'type': 'previous-results-dropdown', 'index': MATCH}, 'value'),
        [State({'type': 'assertion-select', 'index': MATCH}, 'value'),
         State({'type': 'preexisting-assertions-dropdown', 'index': MATCH}, 'value')],
        prevent_initial_call=True
    )
    def display_previous_result(selected_value, selected_assertion_index, assertions_path):
        """Display selected previous result"""
        if not selected_value:
            return no_update
        
        # Handle special cases
        if selected_value == 'show_all_results':
            # User wants to see all results, trigger a new callback to show all
            try:
                # Get NCT ID and load all results
                nct_id = get_nct_id_from_analysis_files(assertions_path, None, None)
                if nct_id == 'unknown':
                    return html.Div([
                        html.P("❌ Could not determine study ID to load all results",
                               style={'color': '#dc2626', 'text-align': 'center'})
                    ])
                
                all_results = get_assertion_testing_results_for_nct(nct_id)
                if not all_results:
                    return html.Div([
                        html.P("❌ No previous results found for this study",
                               style={'color': '#dc2626', 'text-align': 'center'})
                    ])
                
                # Create a summary display of all results
                results_list = []
                for i, result in enumerate(all_results):
                    results_list.append(
                        html.Div([
                            html.H6(f"Test {i+1}: {result['summary']}", 
                                    style={'color': '#374151', 'margin-bottom': '5px'}),
                            html.P(f"📅 {result['timestamp']} | 🎯 {result.get('assertion_display_text', result.get('assertion_text', 'Unknown assertion'))}", 
                                   style={'color': '#6b7280', 'font-size': '12px', 'margin-bottom': '10px'})
                        ], style={
                            'padding': '10px',
                            'border': '1px solid #e5e7eb',
                            'border-radius': '6px',
                            'margin-bottom': '10px',
                            'background-color': '#f9fafb'
                        })
                    )
                
                return html.Div([
                    html.H5(f"📋 All Test Results for This Study ({len(all_results)} total)", 
                            style={'color': '#374151', 'margin-bottom': '15px'}),
                    html.P("Showing all previous assertion tests. Select a specific assertion above to filter results.", 
                           style={'color': '#6b7280', 'margin-bottom': '15px', 'font-style': 'italic'}),
                    html.Div(results_list)
                ])
                
            except Exception as e:
                return html.Div([
                    html.P(f"❌ Error loading all results: {str(e)}",
                           style={'color': '#dc2626', 'text-align': 'center'})
                ])
        
        elif selected_value in ['no_matches_info', 'no_results_info']:
            return html.Div([
                html.P("ℹ️ Select an option from the dropdown above to view results",
                       style={'color': '#6b7280', 'text-align': 'center', 'font-style': 'italic'})
            ])
        
        try:
            # Parse the value to extract filepath and test index
            if "|" in selected_value:
                filepath, test_index_str = selected_value.split("|")
                test_index = int(test_index_str)
            else:
                filepath = selected_value
                test_index = None
            
            # Load the testing data
            testing_data = load_assertion_testing_results(filepath, test_index)
            if testing_data:
                # Get the current assertion text for context
                current_assertion_text = None
                if selected_assertion_index is not None and assertions_path:
                    assertions_data = load_preexisting_analysis(assertions_path)
                    if assertions_data:
                        assertions = assertions_data.get('assertions', [])
                        if selected_assertion_index < len(assertions):
                            current_assertion_text = assertions[selected_assertion_index].get('text', '')
                
                return create_previous_results_display(testing_data, current_assertion_text)
            else:
                return html.Div([
                    html.P("❌ Could not load the selected test results",
                           style={'color': '#dc2626', 'text-align': 'center'})
                ])
        except Exception as e:
            logger.error(f"Error displaying previous result: {e}")
            return html.Div([
                html.P(f"❌ Error loading results: {str(e)}",
                       style={'color': '#dc2626', 'text-align': 'center'})
            ])
    
    
    @app.callback(
        [Output({'type': 'assertion-test-status', 'index': MATCH}, 'children'),
         Output({'type': 'assertion-test-results', 'index': MATCH}, 'children')],
        Input({'type': 'test-assertion-button', 'index': MATCH}, 'n_clicks'),
        [State({'type': 'assertion-select', 'index': MATCH}, 'value'),
         State({'type': 'table-select', 'index': MATCH}, 'value'),
         State({'type': 'figure-select', 'index': MATCH}, 'value'),
         State({'type': 'verbosity-select', 'index': MATCH}, 'value'),
         State({'type': 'preexisting-assertions-dropdown', 'index': MATCH}, 'value'),
         State({'type': 'preexisting-stats-dropdown', 'index': MATCH}, 'value'),
         State({'type': 'preexisting-chart-dropdown', 'index': MATCH}, 'value'),
         State({'type': 'test-assertion-button', 'index': MATCH}, 'id')],
        prevent_initial_call=True
    )
    def handle_assertion_testing(n_clicks, assertion_index, table_values, figure_values, verbose,
                                assertions_path, stats_path, chart_paths, button_id):
        """
        Handle the assertion testing process
        """
        if n_clicks == 0:
            return no_update, no_update
        
        # Validate inputs
        if assertion_index is None:
            return create_error_status("Please select an assertion to test"), no_update
        
        if not table_values and not figure_values:
            return create_error_status("Please select at least one table or figure to test"), no_update
        
        try:
            # Load the analysis data
            assertions_data = None
            stats_data = None
            chart_data_list = []
            
            if assertions_path:
                assertions_data = load_preexisting_analysis(assertions_path)
            
            if stats_path:
                stats_data = load_preexisting_analysis(stats_path)
            
            if chart_paths:
                for chart_path in chart_paths:
                    chart_data = load_preexisting_analysis(chart_path)
                    if chart_data:
                        chart_data_list.append(chart_data)
            
            if not assertions_data:
                return create_error_status("Could not load assertions data"), no_update
            
            # Get the selected assertion
            assertions = assertions_data.get('assertions', [])
            if assertion_index >= len(assertions):
                return create_error_status("Selected assertion not found"), no_update
            
            selected_assertion = assertions[assertion_index]
            # Add full text to assertion for testing
            selected_assertion['full_text'] = selected_assertion.get('text', '')
            
            # Prepare for testing
            test_results = []
            total_tests = len(table_values or []) + len(figure_values or [])
            current_test = 0
            
            # Create status message
            verbosity_text = "detailed" if verbose else "standard"
            status_msg = create_progress_status(f"Testing assertion against {total_tests} data sources using {verbosity_text} analysis...")
            
            # Test against tables
            if table_values and stats_data:
                table_options = extract_table_options(stats_data)
                
                for table_value in table_values:
                    current_test += 1
                    
                    # Find the table data
                    table_index = int(table_value.replace('table_', ''))
                    if table_index < len(table_options):
                        table_option = table_options[table_index]
                        table_data = table_option['data']
                        table_metadata = {
                            'table_id': table_option['table_id'],
                            'caption': table_option['caption'],
                            'page': table_option['page']
                        }
                        
                        # Test the assertion
                        result = test_assertion_against_table(selected_assertion, table_data, table_metadata, verbose)
                        test_results.append(result)
            
            # Test against figures
            if figure_values and chart_data_list:
                for figure_value in figure_values:
                    current_test += 1
                    
                    # Parse the figure value to get chart index and panel/figure
                    parts = figure_value.split('_')
                    if len(parts) >= 3:  # chart_X_panel_Y or chart_X_figure_main
                        chart_index = int(parts[1])
                        figure_part = '_'.join(parts[2:])  # panel_Y or figure_main
                        
                        if chart_index < len(chart_data_list):
                            chart_data = chart_data_list[chart_index]
                            figure_options = extract_figure_options(chart_data)
                            
                            # Find the matching figure option
                            for fig_option in figure_options:
                                if fig_option['value'] == figure_part:
                                    figure_data = fig_option['data']
                                    figure_metadata = {
                                        'figure_label': fig_option['figure_label'],
                                        'panel_label': fig_option['panel_label'],
                                        'caption': fig_option['caption'],
                                        'description': fig_option['description']
                                    }
                                    
                                    # Test the assertion
                                    result = test_assertion_against_figure(selected_assertion, figure_data, figure_metadata, verbose)
                                    test_results.append(result)
                                    break
            
            # Create results display
            if test_results:
                # Try to save the results
                try:
                    # First try to get NCT ID from loaded analysis files
                    nct_id = get_nct_id_from_analysis_files(assertions_path, stats_path, chart_paths)
                    
                    # If that fails, fall back to citation index method
                    if nct_id == 'unknown':
                        citation_index = button_id['index']
                        nct_id = get_nct_id_from_citation_index(citation_index)
                    
                    # Save the testing results (now returns list of file paths)
                    saved_files = save_assertion_testing_results(
                        nct_id=nct_id,
                        test_results=test_results,
                        assertion_data=selected_assertion,
                        selected_tables=table_values,
                        selected_figures=figure_values
                    )
                    
                    results_display = create_test_results_display(test_results)
                    file_count = len(saved_files)
                    success_status = create_success_status(f"✅ Completed testing against {len(test_results)} data sources. Results saved as {file_count} individual files.")
                    
                except Exception as save_error:
                    logger.error(f"Error saving results: {save_error}")
                    results_display = create_test_results_display(test_results)
                    success_status = create_success_status(f"✅ Completed testing against {len(test_results)} data sources. (Warning: Could not save results)")
                
                return success_status, results_display
            else:
                return create_error_status("No tests were performed"), no_update
            
        except Exception as e:
            logger.error(f"Error in assertion testing: {str(e)}", exc_info=True)
            return create_error_status(f"Testing failed: {str(e)}"), no_update


def create_error_status(message: str) -> html.Div:
    """Create an error status message"""
    return html.Div([
        html.P(f"❌ {message}", 
               style={'color': '#dc2626', 'font-weight': 'bold'})
    ])


def create_success_status(message: str) -> html.Div:
    """Create a success status message"""
    return html.Div([
        html.P(message, 
               style={'color': '#059669', 'font-weight': 'bold'})
    ])


def create_progress_status(message: str) -> html.Div:
    """Create a progress status message"""
    return html.Div([
        html.P(f"⏳ {message}", 
               style={'color': '#3b82f6', 'font-weight': 'bold'})
    ])
