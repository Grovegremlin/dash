"""
Pre-existing Analysis Callbacks
Handles loading of previously generated PDF analysis results instead of running new analysis
"""
from dash import Input, Output, State, no_update, html, ctx, MATCH, dcc
from preexisting_analysis_utils import load_preexisting_analysis
from callbacks.pdf_callbacks.analysis_output_generators import (
    create_assertions_analysis_output,
    create_stats_extraction_output,
    create_chart_analysis_output
)
from assertion_testing_ui import create_assertion_testing_interface
from assertion_testing_callbacks import register_assertion_testing_callbacks
from custom_prompt_callbacks import register_custom_prompt_callbacks
from callbacks import utils
from typing import Dict, List, Optional
import logging
import json
import os

logger = logging.getLogger(__name__)


def register_preexisting_analysis_callbacks(app, df):
    """Register callbacks for loading pre-existing analysis results"""
    
    # Register assertion testing callbacks
    register_assertion_testing_callbacks(app, df)
    
    # Register custom prompt callbacks
    register_custom_prompt_callbacks(app, df)
    
    @app.callback(
        [Output({'type': 'preexisting-status', 'index': MATCH}, 'children'),
         Output({'type': 'preexisting-analysis-output', 'index': MATCH}, 'children')],
        Input({'type': 'load-preexisting-button', 'index': MATCH}, 'n_clicks'),
        [State({'type': 'preexisting-assertions-dropdown', 'index': MATCH}, 'value'),
         State({'type': 'preexisting-stats-dropdown', 'index': MATCH}, 'value'),
         State({'type': 'preexisting-chart-dropdown', 'index': MATCH}, 'value'),
         State({'type': 'load-preexisting-button', 'index': MATCH}, 'id')],
        prevent_initial_call=True
    )
    def handle_load_preexisting_analysis(n_clicks, assertions_path, stats_path, chart_paths, button_id):
        """
        Handle loading of pre-existing analysis results
        
        Args:
            n_clicks: Number of button clicks
            assertions_path: Path to selected assertions analysis file
            stats_path: Path to selected stats extraction file
            chart_paths: List of paths to selected chart analysis files
            button_id: Button ID containing citation index
            
        Returns:
            Tuple of (status_message, analysis_output)
        """
        if n_clicks == 0:
            return no_update, no_update
        
        # Get citation index and NCT ID from current citations
        citation_index = button_id['index']
        nct_id = get_nct_id_from_citation_index(citation_index)
        
        # Check if at least one analysis type is selected
        if not any([assertions_path, stats_path, chart_paths]):
            status_msg = html.Div([
                html.P("⚠️ Please select at least one pre-existing analysis to load.", 
                       style={'color': '#f59e0b', 'font-weight': 'bold'})
            ])
            return status_msg, no_update
        
        try:
            # Load and display selected analyses
            output_components = []
            loaded_analyses = []
            
            # Initialize variables
            assertions_data = None
            stats_data = None
            chart_data_list = []
            
            # Load assertions analysis
            if assertions_path:
                assertions_data = load_preexisting_analysis(assertions_path)
                if assertions_data:
                    assertions_list = assertions_data.get('assertions', [])
                    nct_id = assertions_data.get('analysis_metadata', {}).get('nct_id', nct_id)
                    filename = assertions_data.get('analysis_metadata', {}).get('pdf_filename', 'Unknown')
                    
                    output_components.append(
                        create_assertions_analysis_output(
                            assertions_list, 
                            nct_id, 
                            assertions_path, 
                            filename
                        )
                    )
                    loaded_analyses.append("Assertions")
                else:
                    logger.error(f"Failed to load assertions analysis from {assertions_path}")
            
            # Load stats extraction analysis
            if stats_path:
                stats_data = load_preexisting_analysis(stats_path)
                if stats_data:
                    # The JSON structure uses "tables" as the key, not "extracted_tables"
                    extracted_tables = stats_data.get('tables', [])
                    tables_json = stats_data.get('tables', [])
                    nct_id = stats_data.get('analysis_metadata', {}).get('nct_id', nct_id)
                    filename = stats_data.get('analysis_metadata', {}).get('pdf_filename', 'Unknown')
                    
                    output_components.append(
                        create_stats_extraction_output(
                            extracted_tables,
                            tables_json,
                            nct_id,
                            stats_path,
                            filename
                        )
                    )
                    loaded_analyses.append("Stats Extraction")
                else:
                    logger.error(f"Failed to load stats extraction from {stats_path}")
            
            # Load chart analysis (can be multiple)
            if chart_paths:
                for chart_path in chart_paths:
                    chart_data = load_preexisting_analysis(chart_path)
                    if chart_data:
                        chart_nct_id = chart_data.get('analysis_metadata', {}).get('nct_id', nct_id)
                        
                        output_components.append(
                            create_chart_analysis_output(
                                chart_data,
                                chart_nct_id,
                                chart_path
                            )
                        )
                        # Add to chart_data_list for assertion testing
                        chart_data_list.append(chart_data)
                    else:
                        logger.error(f"Failed to load chart analysis from {chart_path}")
                
                if chart_paths:
                    loaded_analyses.append(f"Chart Analysis ({len(chart_paths)} files)")
            
            # Create status message
            if loaded_analyses:
                status_msg = html.Div([
                    html.P(f"✅ Successfully loaded: {', '.join(loaded_analyses)}", 
                           style={'color': '#059669', 'font-weight': 'bold'})
                ])
                
                # Create dropdown for loaded analysis results only
                citation_index = button_id['index']
                results_dropdown = _create_analysis_results_dropdown(citation_index, output_components, loaded_analyses)
                
                # Return only the results dropdown
                combined_output = html.Div([results_dropdown], style={'margin-top': '20px'})
                
                return status_msg, combined_output
            else:
                status_msg = html.Div([
                    html.P("❌ Failed to load any analysis files. Please check the file paths.", 
                           style={'color': '#dc2626', 'font-weight': 'bold'})
                ])
                return status_msg, no_update
            
        except Exception as e:
            logger.error(f"Exception in loading pre-existing analysis: {str(e)}", exc_info=True)
            status_msg = html.Div([
                html.P(f"❌ Error loading analysis: {str(e)}", 
                       style={'color': '#dc2626', 'font-weight': 'bold'})
            ])
            return status_msg, no_update

    @app.callback(
        [Output({'type': 'analysis-results-content-area', 'index': MATCH}, 'children'),
         Output({'type': 'analysis-results-content-area', 'index': MATCH}, 'style')],
        Input({'type': 'analysis-results-dropdown', 'index': MATCH}, 'value'),
        [State({'type': 'preexisting-assertions-dropdown', 'index': MATCH}, 'value'),
         State({'type': 'preexisting-stats-dropdown', 'index': MATCH}, 'value'),
         State({'type': 'preexisting-chart-dropdown', 'index': MATCH}, 'value'),
         State({'type': 'analysis-results-dropdown', 'index': MATCH}, 'id')],
        prevent_initial_call=True
    )
    def handle_analysis_results_selection(selected_result, assertions_path, stats_path, chart_paths, dropdown_id):
        """
        Handle the analysis results dropdown selection and show the selected result
        """
        if not selected_result:
            return no_update, {'display': 'none'}
        
        citation_index = dropdown_id['index']
        nct_id = get_nct_id_from_citation_index(citation_index)
        
        try:
            if selected_result == 'assertions' and assertions_path:
                assertions_data = load_preexisting_analysis(assertions_path)
                if assertions_data:
                    assertions_list = assertions_data.get('assertions', [])
                    filename = assertions_data.get('analysis_metadata', {}).get('pdf_filename', 'Unknown')
                    
                    content = create_assertions_analysis_output(
                        assertions_list, 
                        nct_id, 
                        assertions_path, 
                        filename
                    )
                    return content, {'display': 'block', 'margin-top': '15px'}
                    
            elif selected_result == 'stats' and stats_path:
                stats_data = load_preexisting_analysis(stats_path)
                if stats_data:
                    extracted_tables = stats_data.get('tables', [])
                    tables_json = stats_data.get('tables', [])
                    filename = stats_data.get('analysis_metadata', {}).get('pdf_filename', 'Unknown')
                    
                    content = create_stats_extraction_output(
                        extracted_tables,
                        tables_json,
                        nct_id,
                        stats_path,
                        filename
                    )
                    return content, {'display': 'block', 'margin-top': '15px'}
                    
            elif selected_result.startswith('chart_') and chart_paths:
                # Extract chart index from 'chart_0', 'chart_1', etc.
                chart_index = int(selected_result.split('_')[1])
                if chart_index < len(chart_paths):
                    chart_path = chart_paths[chart_index]
                    chart_data = load_preexisting_analysis(chart_path)
                    if chart_data:
                        content = create_chart_analysis_output(
                            chart_data,
                            nct_id,
                            chart_path
                        )
                        return content, {'display': 'block', 'margin-top': '15px'}
                        
        except Exception as e:
            logger.error(f"Error loading analysis result {selected_result}: {str(e)}")
            return html.Div([
                html.P(f"❌ Error loading {selected_result}: {str(e)}", 
                       style={'color': '#dc2626', 'font-weight': 'bold'})
            ]), {'display': 'block', 'margin-top': '15px'}
        
        return html.Div([
            html.P(f"❌ Could not load {selected_result}", 
                   style={'color': '#dc2626', 'font-weight': 'bold'})
        ]), {'display': 'block', 'margin-top': '15px'}

    @app.callback(
        [Output({'type': 'standalone-action-content', 'index': MATCH}, 'children'),
         Output({'type': 'standalone-action-content', 'index': MATCH}, 'style')],
        Input({'type': 'standalone-action-dropdown', 'index': MATCH}, 'value'),
        [State({'type': 'preexisting-assertions-dropdown', 'index': MATCH}, 'value'),
         State({'type': 'preexisting-stats-dropdown', 'index': MATCH}, 'value'),
         State({'type': 'preexisting-chart-dropdown', 'index': MATCH}, 'value'),
         State({'type': 'standalone-action-dropdown', 'index': MATCH}, 'id')],
        prevent_initial_call=True
    )
    def handle_standalone_action_selection(selected_action, assertions_path, stats_path, chart_paths, dropdown_id):
        """
        Handle the standalone action dropdown selection and populate the content area
        """
        if not selected_action:
            return no_update, {'display': 'none'}
        
        citation_index = dropdown_id['index']
        
        if selected_action == 'test_assertions':
            # Load analysis data for assertion testing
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
            
            if assertions_data:
                # Create the assertion testing interface with informational header
                content = html.Div([
                    # Informational header
                    html.Div([
                        html.H6("ℹ️ Assertion Testing Information", style={
                            'color': '#1e40af', 
                            'margin-bottom': '10px',
                            'font-weight': '600'
                        }),
                        html.P([
                            "This feature tests research assertions against data from loaded analysis files. ",
                            html.Strong("You must first select and load analysis files from the 'Use Pre-existing Analysis' section above."),
                            html.Br(),
                            html.Br(),
                            "📋 ",
                            html.Strong("Recommendations:"),
                            html.Br(),
                            "• Load ",
                            html.Strong("Assertions Analysis"),
                            " (required for testing)",
                            html.Br(),
                            "• Load ",
                            html.Strong("all available Stats Extraction"),
                            " files (provides tables for testing)",
                            html.Br(),
                            "• Load ",
                            html.Strong("all available Chart Analysis"),
                            " files (provides figures for testing)",
                            html.Br(),
                            "• Avoid duplicate files from the same PDF to prevent redundant testing"
                        ], style={
                            'color': '#374151',
                            'font-size': '14px',
                            'line-height': '1.5',
                            'margin': '0'
                        })
                    ], style={
                        'background-color': '#eff6ff',
                        'border': '1px solid #bfdbfe',
                        'border-radius': '6px',
                        'padding': '15px',
                        'margin-bottom': '20px'
                    }),
                    
                    # The actual assertion testing interface
                    create_assertion_testing_interface(
                        citation_index, assertions_data, stats_data, chart_data_list
                    )
                ])
                return content, {'display': 'block', 'margin-top': '15px'}
            else:
                return html.Div([
                    html.Div([
                        html.H6("⚠️ Setup Required", style={
                            'color': '#dc2626', 
                            'margin-bottom': '10px',
                            'font-weight': '600'
                        }),
                        html.P([
                            "To use Assertion Testing, you must first load analysis files using the ",
                            html.Strong("'Use Pre-existing Analysis'"),
                            " section above.",
                            html.Br(),
                            html.Br(),
                            "📋 ",
                            html.Strong("Required steps:"),
                            html.Br(),
                            "1. Select an ",
                            html.Strong("Assertions Analysis"),
                            " file (required)",
                            html.Br(),
                            "2. Select ",
                            html.Strong("Stats Extraction"),
                            " files (recommended - provides tables)",
                            html.Br(),
                            "3. Select ",
                            html.Strong("Chart Analysis"),
                            " files (recommended - provides figures)",
                            html.Br(),
                            "4. Click ",
                            html.Strong("'Load Pre-existing Analysis'"),
                            html.Br(),
                            "5. Return here to test assertions against the loaded data"
                        ], style={
                            'color': '#374151',
                            'font-size': '14px',
                            'line-height': '1.5',
                            'margin': '0'
                        })
                    ], style={
                        'background-color': '#fef2f2',
                        'border': '1px solid #fecaca',
                        'border-radius': '6px',
                        'padding': '15px'
                    })
                ]), {'display': 'block', 'margin-top': '15px'}
                
        elif selected_action == 'upload_pdf':
            content = _create_pdf_upload_interface(citation_index)
            return content, {'display': 'block', 'margin-top': '15px'}
            
        elif selected_action == 'generate_summary':
            content = _create_summary_interface(citation_index)
            return content, {'display': 'block', 'margin-top': '15px'}
            
        elif selected_action == 'custom_prompt':
            # Load analysis data for custom prompt
            stats_data = None
            chart_data_list = []
            
            if stats_path:
                stats_data = load_preexisting_analysis(stats_path)
            if chart_paths:
                for chart_path in chart_paths:
                    chart_data = load_preexisting_analysis(chart_path)
                    if chart_data:
                        chart_data_list.append(chart_data)
            
            # Create the custom prompt interface
            from custom_prompt_ui import create_custom_prompt_interface
            content = create_custom_prompt_interface(citation_index, stats_data, chart_data_list)
            return content, {'display': 'block', 'margin-top': '15px'}
        
        return no_update, {'display': 'none'}


def get_nct_id_from_citation_index(citation_index: int) -> str:
    """
    Helper function to extract NCT ID from citation index using current_citations
    """
    try:
        if utils.current_citations and len(utils.current_citations) > citation_index:
            citation = utils.current_citations[citation_index]
            return citation.get('NCT ID', 'Unknown')
        return 'Unknown'
    except (IndexError, AttributeError, KeyError):
        return 'Unknown'


def _create_analysis_results_dropdown(citation_index: int, output_components: List, loaded_analyses: List[str]) -> html.Div:
    """
    Create a dropdown to view loaded analysis results
    
    Args:
        citation_index: The citation index for unique component IDs
        output_components: List of generated output components (not used in new approach)
        loaded_analyses: List of analysis types that were loaded
        
    Returns:
        html.Div: Dropdown for viewing analysis results
    """
    # Create dropdown options based on what was loaded
    options = []
    
    if "Assertions" in loaded_analyses:
        options.append({'label': '🔍 Assertions Analysis Results', 'value': 'assertions'})
    
    if "Stats Extraction" in loaded_analyses:
        options.append({'label': '📊 Document AI Table Extraction', 'value': 'stats'})
    
    # Handle chart analysis (can be multiple files)
    chart_analyses = [analysis for analysis in loaded_analyses if analysis.startswith("Chart Analysis")]
    if chart_analyses:
        # Extract number from string like "Chart Analysis (2 files)"
        for analysis in chart_analyses:
            if "(" in analysis and "files)" in analysis:
                # Extract number of files
                try:
                    files_text = analysis.split("(")[1].split(" files)")[0]
                    num_files = int(files_text)
                    
                    if num_files == 1:
                        options.append({'label': '📈 Chart Analysis Workflow Complete', 'value': 'chart_0'})
                    else:
                        for i in range(num_files):
                            options.append({'label': f'📈 Chart Analysis Workflow Complete #{i+1}', 'value': f'chart_{i}'})
                except (ValueError, IndexError):
                    # Fallback if parsing fails
                    options.append({'label': '📈 Chart Analysis Workflow Complete', 'value': 'chart_0'})
            else:
                # Fallback if format is unexpected
                options.append({'label': '📈 Chart Analysis Workflow Complete', 'value': 'chart_0'})
    
    if not options:
        return html.Div()  # Return empty div if no analysis loaded
    
    return html.Div([
        html.H6("📋 View Analysis Results", style={
            'color': '#1f2937', 
            'margin-bottom': '15px',
            'font-weight': '600'
        }),
        
        html.P("Select which analysis result you want to view:", 
               style={
                   'color': '#6b7280',
                   'font-style': 'italic',
                   'margin-bottom': '15px',
                   'font-size': '14px'
               }),
        
        # Analysis results selection dropdown
        dcc.Dropdown(
            id={'type': 'analysis-results-dropdown', 'index': citation_index},
            options=options,
            placeholder="Select an analysis result to view...",
            style={'margin-bottom': '20px'}
        ),
        
        # Content area that will show the selected analysis result
        html.Div(id={'type': 'analysis-results-content-area', 'index': citation_index}, 
                style={'display': 'none'})
        
    ], style={
        'margin-bottom': '20px',
        'padding': '20px',
        'background-color': '#f0f9ff',
        'border-radius': '8px',
        'border': '1px solid #bae6fd'
    })


def _create_pdf_upload_interface(citation_index: int) -> html.Div:
    """
    Create the PDF upload interface
    
    Args:
        citation_index: The citation index for unique component IDs
        
    Returns:
        html.Div: PDF upload interface
    """
    return html.Div([
        html.H6("📤 Upload New PDF for Analysis", style={
            'color': '#3b82f6', 
            'margin-bottom': '10px',
            'font-weight': '600'
        }),
        html.P("Click the citation and if the webpage is not 404, download the paper and then upload to here, then we can dive into the paper", 
               style={
                   'color': '#6b7280',
                   'font-style': 'italic',
                   'margin-bottom': '12px',
                   'font-size': '14px',
                   'line-height': '1.4'
               }),
        html.Label("Upload PDF for Analysis:", style={
            'font-weight': 'bold', 
            'color': '#374151',
            'display': 'block',
            'margin-bottom': '8px'
        }),
        dcc.Upload(
            id={'type': 'research-pdf-upload', 'index': citation_index},
            children=html.Div([
                html.I(className='fa fa-upload', style={'margin-right': '8px'}),
                'Upload PDF for Analysis'
            ]),
            style={
                'width': '100%',
                'height': '60px',
                'lineHeight': '60px',
                'borderWidth': '2px',
                'borderStyle': 'dashed',
                'borderRadius': '6px',
                'textAlign': 'center',
                'margin': '10px 0',
                'background-color': '#f8fafc',
                'border-color': '#3b82f6',
                'color': '#3b82f6',
                'cursor': 'pointer'
            },
            multiple=False,
            accept='.pdf'
        ),
        html.Div(id={'type': 'research-pdf-status', 'index': citation_index}, 
                style={'margin-top': '10px', 'text-align': 'center'}),
        # Analysis buttons (initially hidden)
        html.Div([
            html.Button(
                'Basic Analysis',
                id={'type': 'research-basic-analysis-button', 'index': citation_index},
                n_clicks=0,
                style={
                    'background-color': '#10b981',
                    'color': 'white',
                    'padding': '12px 24px',
                    'border': 'none',
                    'border-radius': '6px',
                    'cursor': 'pointer',
                    'font-weight': '600',
                    'margin-top': '10px',
                    'margin-right': '10px'
                }
            ),
            html.Button(
                'Assertions',
                id={'type': 'research-assertions-button', 'index': citation_index},
                n_clicks=0,
                style={
                    'background-color': '#3b82f6',
                    'color': 'white',
                    'padding': '12px 24px',
                    'border': 'none',
                    'border-radius': '6px',
                    'cursor': 'pointer',
                    'font-weight': '600',
                    'margin-top': '10px',
                    'margin-right': '10px'
                }
            ),
            html.Button(
                'Extract Stats',
                id={'type': 'research-extract-stats-button', 'index': citation_index},
                n_clicks=0,
                style={
                    'background-color': '#f59e0b',
                    'color': 'white',
                    'padding': '12px 24px',
                    'border': 'none',
                    'border-radius': '6px',
                    'cursor': 'pointer',
                    'font-weight': '600',
                    'margin-top': '10px',
                    'margin-right': '10px'
                }
            ),
            html.Button(
                'Chart Analysis',
                id={'type': 'research-chart-analysis-button', 'index': citation_index},
                n_clicks=0,
                style={
                    'background-color': '#8b5cf6',
                    'color': 'white',
                    'padding': '12px 24px',
                    'border': 'none',
                    'border-radius': '6px',
                    'cursor': 'pointer',
                    'font-weight': '600',
                    'margin-top': '10px'
                }
            )
        ], id={'type': 'research-analyze-button-container', 'index': citation_index}, 
           style={'display': 'none', 'text-align': 'center'}),
        html.Div(id={'type': 'research-pdf-output', 'index': citation_index}, 
                style={
                    'margin-top': '15px',
                    'display': 'block',
                    'visibility': 'visible',
                    'min-height': '20px'
                })
    ], style={
        'padding': '15px',
        'background-color': '#f8fafc',
        'border-radius': '6px',
        'border': '1px solid #e2e8f0'
    })


def _create_summary_interface(citation_index: int) -> html.Div:
    """
    Create the concise summary interface
    
    Args:
        citation_index: The citation index for unique component IDs
        
    Returns:
        html.Div: Summary generation interface
    """
    return html.Div([
        html.H6("📋 Generate Concise Summary", style={
            'color': '#10b981', 
            'margin-bottom': '10px',
            'font-weight': '600'
        }),
        html.P("Generate a concise summary of the trial information:", 
               style={
                   'color': '#6b7280',
                   'font-style': 'italic',
                   'margin-bottom': '15px',
                   'font-size': '14px'
               }),
        html.Button(
            'Generate Concise Summary',
            id={'type': 'concise-summary-btn', 'index': citation_index},
            n_clicks=0,
            style={
                'padding': '12px 24px',
                'background-color': '#10b981',
                'color': 'white',
                'border': 'none',
                'border-radius': '6px',
                'cursor': 'pointer',
                'font-size': '14px',
                'font-weight': '600',
                'width': '100%',
                'margin-bottom': '15px'
            }
        ),
        html.Div(
            id={'type': 'concise-summary-output', 'index': citation_index},
            style={
                'margin-top': '15px',
                'padding': '15px',
                'background-color': '#f0fdf4',
                'border-radius': '6px',
                'border': '1px solid #bbf7d0',
                'display': 'none'  # Initially hidden
            }
        )
    ], style={
        'padding': '15px',
        'background-color': '#f0fdf4',
        'border-radius': '6px',
        'border': '1px solid #bbf7d0'
    })
