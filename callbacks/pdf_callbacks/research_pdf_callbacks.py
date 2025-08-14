"""
Research PDF Callbacks
Handles PDF processing in the Research tab with specialized analysis types
"""
from dash import Input, Output, State, no_update, html, ctx, MATCH, dcc
from pdf_processor import pdf_processor, decode_pdf_content
from pdf_analysis_manager import (
    perform_basic_analysis_with_save,
    perform_assertions_analysis_with_save,
    perform_stats_extraction_with_save
)
from .pdf_utils import get_nct_id_from_citation_index, validate_pdf_file
from .analysis_output_generators import (
    create_basic_analysis_output,
    create_assertions_analysis_output,
    create_stats_extraction_output,
    create_chart_analysis_output
)
import logging
import json

logger = logging.getLogger(__name__)


def register_research_pdf_callbacks(app, df):
    """Register research tab PDF processing callbacks"""
    
    @app.callback(
        [Output({'type': 'research-pdf-status', 'index': MATCH}, 'children'),
         Output({'type': 'research-analyze-button-container', 'index': MATCH}, 'style')],
        Input({'type': 'research-pdf-upload', 'index': MATCH}, 'contents'),
        State({'type': 'research-pdf-upload', 'index': MATCH}, 'filename'),
        prevent_initial_call=True
    )
    def handle_research_pdf_upload(contents, filename):
        """
        Handle PDF uploads in the Research tab
        
        This callback processes PDF uploads and prepares them for specialized
        research analysis (basic analysis, assertions, statistics extraction).
        """
        if not contents:
            return no_update, {'display': 'none'}
        
        if not pdf_processor:
            error_msg = html.Div([
                html.P("❌ PDF processing service not available. Please check your configuration.", 
                       style={'color': '#e74c3c', 'font-weight': 'bold'})
            ])
            return error_msg, {'display': 'none'}
        
        try:
            # Validate file type
            if not validate_pdf_file(filename):
                error_msg = html.Div([
                    html.P("❌ Error: Please upload a PDF file.", 
                           style={'color': '#e74c3c', 'font-weight': 'bold'})
                ])
                return error_msg, {'display': 'none'}
            
            # Show upload status and reveal analyze button
            upload_status = html.Div([
                html.P(f"📄 Uploaded: {filename}", 
                       style={'color': '#27ae60', 'font-weight': 'bold'}),
                html.P("Ready for analysis. Click 'Analyze PDF' button below.", 
                       style={'color': '#3498db', 'font-style': 'italic'})
            ])
            
            return upload_status, {'display': 'block'}
            
        except Exception as e:
            logger.error(f"Error in research PDF upload: {str(e)}")
            error_msg = html.Div([
                html.P(f"❌ Unexpected error: {str(e)}", 
                       style={'color': '#e74c3c', 'font-weight': 'bold'})
            ])
            return error_msg, {'display': 'none'}

    @app.callback(
        Output({'type': 'research-pdf-output', 'index': MATCH}, 'children'),
        [Input({'type': 'research-basic-analysis-button', 'index': MATCH}, 'n_clicks'),
         Input({'type': 'research-assertions-button', 'index': MATCH}, 'n_clicks'),
         Input({'type': 'research-extract-stats-button', 'index': MATCH}, 'n_clicks'),
         Input({'type': 'research-chart-analysis-button', 'index': MATCH}, 'n_clicks')],
        State({'type': 'research-pdf-upload', 'index': MATCH}, 'contents'),
        State({'type': 'research-pdf-upload', 'index': MATCH}, 'filename'),
        State({'type': 'research-basic-analysis-button', 'index': MATCH}, 'id'),
        prevent_initial_call=True
    )
    def handle_research_pdf_analysis(basic_clicks, assertions_clicks, extract_stats_clicks, chart_clicks, contents, filename, button_id):
        """
        Handle PDF analysis when any research button is clicked and save results to JSON
        
        This callback coordinates between three types of analysis:
        1. Basic Analysis - Text extraction and summarization
        2. Assertions Analysis - Detection of claims and statements
        3. Statistics Extraction - Table and data extraction using Document AI
        """
        if not contents:
            return no_update
        
        # Get NCT ID from citation index
        citation_index = button_id['index']
        nct_id = get_nct_id_from_citation_index(citation_index)
        
        # Determine which button was clicked
        triggered = ctx.triggered
        logger.info(f"Research PDF analysis triggered for NCT {nct_id}")
        
        if not triggered:
            logger.info("No trigger detected")
            return no_update
            
        triggered_id = triggered[0]['prop_id'].split('.')[0] if triggered else None
        logger.info(f"Triggered ID: {triggered_id}")
        
        if not triggered_id:
            logger.info("No triggered ID found")
            return no_update
            
        # Determine analysis type
        analysis_type = _determine_analysis_type(triggered_id)
        if not analysis_type:
            logger.info(f"No recognized button type detected in triggered_id: {triggered_id}")
            return no_update
        
        if not pdf_processor:
            return html.Div([
                html.P("❌ PDF processing service not available. Please check your configuration.", 
                       style={'color': '#e74c3c', 'font-weight': 'bold'})
            ])
        
        try:
            # Decode PDF content
            pdf_content = decode_pdf_content(contents)
            
            # Route to appropriate analysis
            if analysis_type == 'basic':
                return _handle_basic_analysis(pdf_content, filename, nct_id)
            elif analysis_type == 'assertions':
                return _handle_assertions_analysis(pdf_content, filename, nct_id)
            elif analysis_type == 'stats':
                return _handle_stats_extraction(pdf_content, filename, nct_id)
            elif analysis_type == 'chart':
                return _handle_chart_analysis(pdf_content, filename, nct_id)
                
        except Exception as e:
            logger.error(f"Exception in PDF analysis: {str(e)}", exc_info=True)
            return html.Div([
                html.H4("❌ Analysis Failed", style={'color': '#e74c3c', 'margin-bottom': '15px'}),
                html.P(f"Error: {str(e)}", style={'color': '#e74c3c'})
            ])

    @app.callback(
        Output({'type': 'chart-save-status', 'index': MATCH}, 'children'),
        Input({'type': 'save-chart-analysis-button', 'index': MATCH}, 'n_clicks'),
        State({'type': 'chart-json-input', 'index': MATCH}, 'value'),
        State({'type': 'save-chart-analysis-button', 'index': MATCH}, 'id'),
        prevent_initial_call=True
    )
    def handle_chart_analysis_save(n_clicks, json_input, button_id):
        """Handle saving chart analysis JSON results"""
        if n_clicks == 0 or not json_input:
            return no_update
        
        try:
            # Get NCT ID from button ID
            nct_id = button_id['index']
            
            # Parse and validate JSON
            import json
            try:
                chart_data = json.loads(json_input)
            except json.JSONDecodeError as e:
                return html.Div([
                    html.P("❌ Invalid JSON format", style={'color': '#e74c3c', 'font-weight': 'bold'}),
                    html.P(f"Error: {str(e)}", style={'color': '#e74c3c', 'font-size': '12px'})
                ])
            
            # Save the chart analysis
            from pdf_analysis_manager import pdf_analysis_manager
            from datetime import datetime
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            clean_nct_id = nct_id.replace('NCT', '').replace('/', '').replace('\\', '')
            output_filename = f"{clean_nct_id}_chart_analysis_{timestamp}.json"
            PROJECT_ROOT = os.getenv("MSC_PROJECT_ROOT", os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
            PDF_ANALYSIS_DIR = os.getenv("PDF_ANALYSIS_OUTPUT_DIR", os.path.join(PROJECT_ROOT, "pdf_analysis_output"))
            output_path = os.path.join(PDF_ANALYSIS_DIR, output_filename)
            
            # Create standardized output structure
            output_data = {
                "analysis_metadata": {
                    "nct_id": nct_id,
                    "analysis_type": "chart_analysis",
                    "analysis_timestamp": timestamp,
                    "source": "manual_input_workflow"
                },
                "chart_analysis": {
                    "workflow_steps": [
                        "Step 1: Automatic chart extraction from PDF",
                        "Step 2: Manual JSON standardization via LLM",
                        "Step 3: Data preservation and storage"
                    ],
                    "data": chart_data
                }
            }
            
            # Save to file
            import os
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(output_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Chart analysis saved to: {output_path}")
            
            return html.Div([
                html.P("✅ Chart analysis saved successfully!", 
                       style={'color': '#10b981', 'font-weight': 'bold'}),
                html.P(f"Saved to: {output_filename}", 
                       style={'color': '#6b7280', 'font-size': '12px'})
            ])
            
        except Exception as e:
            logger.error(f"Error saving chart analysis: {str(e)}")
            return html.Div([
                html.P("❌ Error saving chart analysis", 
                       style={'color': '#e74c3c', 'font-weight': 'bold'}),
                html.P(f"Error: {str(e)}", 
                       style={'color': '#e74c3c', 'font-size': '12px'})
            ])


def _determine_analysis_type(triggered_id):
    """Determine the type of analysis based on triggered button ID"""
    if 'basic-analysis-button' in triggered_id:
        return 'basic'
    elif 'assertions-button' in triggered_id:
        return 'assertions'
    elif 'extract-stats-button' in triggered_id:
        return 'stats'
    elif 'chart-analysis-button' in triggered_id:
        return 'chart'
    return None


def _handle_basic_analysis(pdf_content, filename, nct_id):
    """Handle basic PDF analysis"""
    logger.info(f"Performing basic analysis for {nct_id}")
    
    try:
        result, output_path = perform_basic_analysis_with_save(pdf_content, filename, nct_id)
        
        if result['success']:
            return create_basic_analysis_output(result, nct_id, output_path)
        else:
            return html.Div([
                html.H4("❌ Analysis Failed", style={'color': '#e74c3c', 'margin-bottom': '15px'}),
                html.P(f"Error: {result['error']}", style={'color': '#e74c3c'})
            ])
    except Exception as e:
        logger.error(f"Error in basic analysis: {str(e)}")
        raise


def _handle_assertions_analysis(pdf_content, filename, nct_id):
    """Handle assertions analysis"""
    logger.info(f"Performing assertions analysis for {nct_id}")
    
    try:
        assertions, output_path = perform_assertions_analysis_with_save(pdf_content, filename, nct_id)
        logger.info(f"Assertions analysis completed. Found {len(assertions)} assertions")
        
        return create_assertions_analysis_output(assertions, nct_id, output_path, filename)
    except Exception as e:
        logger.error(f"Error in assertions analysis: {str(e)}")
        raise


def _handle_stats_extraction(pdf_content, filename, nct_id):
    """Handle statistics extraction using Document AI"""
    logger.info(f"Performing stats extraction for {nct_id}")
    
    try:
        extracted_tables, tables_json, output_path = perform_stats_extraction_with_save(pdf_content, filename, nct_id)
        logger.info(f"Stats extraction completed. Found {len(extracted_tables)} tables")
        
        return create_stats_extraction_output(extracted_tables, tables_json, nct_id, output_path, filename)
        
    except Exception as docai_error:
        logger.error(f"Document AI processing failed: {str(docai_error)}", exc_info=True)
        return html.Div([
            html.H4("❌ Document AI Extraction Failed", style={'color': '#e74c3c', 'margin-bottom': '15px'}),
            html.P(f"Error: {str(docai_error)}", style={'color': '#e74c3c', 'margin-bottom': '10px'}),
            html.P("Please check your Google Cloud Document AI configuration.", 
                   style={'color': '#6b7280', 'font-style': 'italic'})
        ])


def _handle_chart_analysis(pdf_content, filename, nct_id):
    """Handle chart analysis workflow for extracting and analyzing charts from PDFs"""
    logger.info(f"Performing chart analysis for {nct_id}")
    
    try:
        # Read the prompt content from the markdown file
        PROJECT_ROOT = os.getenv("MSC_PROJECT_ROOT", os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
        DOCUMENTS_DIR = os.path.join(PROJECT_ROOT, "documents")
        prompt_path = os.path.join(DOCUMENTS_DIR, "prompt_for_llm.md")
        with open(prompt_path, 'r', encoding='utf-8') as f:
            prompt_content = f.read()
        
        # Parse the content into sections
        sections = {}
        current_step = None
        content_lines = prompt_content.split('\n')
        
        for line in content_lines:
            if line.startswith('STEP '):
                current_step = line.strip()
                sections[current_step] = []
            elif current_step:
                sections[current_step].append(line)
        
        # Create the output interface
        return html.Div([
            html.H4("📊 Chart Analysis Workflow", style={'color': '#8b5cf6', 'margin-bottom': '20px'}),
            html.P("Follow this 5-step workflow to extract and analyze charts from your PDF:", 
                   style={'color': '#6b7280', 'margin-bottom': '25px', 'font-style': 'italic'}),
            
            # Step 1: Creating directories and overview
            html.Details([
                html.Summary("📁 STEP 1: Creating directories and overview", 
                            style={'cursor': 'pointer', 'font-weight': 'bold', 'color': '#8b5cf6', 'font-size': '16px', 'margin-bottom': '10px'}),
                html.Div([
                    _create_step_content(sections.get('STEP 1 : Creating directories and overview', []))
                ], style={'margin-left': '20px', 'margin-top': '15px'})
            ], style={'margin-bottom': '20px', 'border': '1px solid #e2e8f0', 'border-radius': '8px', 'padding': '15px'}),
            
            # Step 2: Automatic cutting of the plots with chatgpt
            html.Details([
                html.Summary("🤖 STEP 2: Automatic cutting of the plots with ChatGPT", 
                            style={'cursor': 'pointer', 'font-weight': 'bold', 'color': '#8b5cf6', 'font-size': '16px', 'margin-bottom': '10px'}),
                html.Div([
                    _create_step_content(sections.get('STEP 2 : Automatic cutting of the plots with chatgpt', []))
                ], style={'margin-left': '20px', 'margin-top': '15px'})
            ], style={'margin-bottom': '20px', 'border': '1px solid #e2e8f0', 'border-radius': '8px', 'padding': '15px'}),
            
            # Step 3: Paste in the PDF
            html.Details([
                html.Summary("📎 STEP 3: Paste in the PDF", 
                            style={'cursor': 'pointer', 'font-weight': 'bold', 'color': '#8b5cf6', 'font-size': '16px', 'margin-bottom': '10px'}),
                html.Div([
                    _create_step_content(sections.get('STEP 3 : Paste in the PDF', []))
                ], style={'margin-left': '20px', 'margin-top': '15px'})
            ], style={'margin-bottom': '20px', 'border': '1px solid #e2e8f0', 'border-radius': '8px', 'padding': '15px'}),
            
            # Step 4: Figure analysis by chat gpt
            html.Details([
                html.Summary("🔍 STEP 4: Figure analysis by ChatGPT", 
                            style={'cursor': 'pointer', 'font-weight': 'bold', 'color': '#8b5cf6', 'font-size': '16px', 'margin-bottom': '10px'}),
                html.Div([
                    _create_step_content(sections.get('STEP 4 : Figure analysis by chat gpt', []))
                ], style={'margin-left': '20px', 'margin-top': '15px'})
            ], style={'margin-bottom': '20px', 'border': '1px solid #e2e8f0', 'border-radius': '8px', 'padding': '15px'}),
            
            # Step 5: Paste in the output json (Save section)
            html.Details([
                html.Summary("💾 STEP 5: Paste in the output JSON", 
                            style={'cursor': 'pointer', 'font-weight': 'bold', 'color': '#8b5cf6', 'font-size': '16px', 'margin-bottom': '10px'}),
                html.Div([
                    _create_step_content(sections.get('STEP 5 : Paste in the output json', [])),
                    html.Hr(style={'margin': '20px 0', 'border': '1px solid #e5e7eb'}),
                    html.H6("📝 Save Your Results:", style={'color': '#6b46c1', 'margin-bottom': '15px'}),
                    html.P("Paste the JSON output from Step 4 here to save it with your NCT ID:", 
                           style={'margin-bottom': '15px', 'color': '#374151'}),
                    dcc.Textarea(
                        id={'type': 'chart-json-input', 'index': nct_id},
                        placeholder='Paste the standardized JSON output from your chart analysis here...',
                        style={
                            'width': '100%',
                            'height': '200px',
                            'font-family': 'monospace',
                            'font-size': '12px',
                            'border': '1px solid #d1d5db',
                            'border-radius': '6px',
                            'padding': '10px',
                            'resize': 'vertical'
                        }
                    ),
                    html.Button(
                        'Save Chart Analysis',
                        id={'type': 'save-chart-analysis-button', 'index': nct_id},
                        n_clicks=0,
                        style={
                            'background-color': '#8b5cf6',
                            'color': 'white',
                            'padding': '12px 24px',
                            'border': 'none',
                            'border-radius': '6px',
                            'cursor': 'pointer',
                            'font-weight': '600',
                            'margin-top': '15px',
                            'margin-right': '10px'
                        }
                    ),
                    html.Div(id={'type': 'chart-save-status', 'index': nct_id}, 
                            style={'margin-top': '15px'})
                ], style={'margin-left': '20px', 'margin-top': '15px'})
            ], style={'margin-bottom': '20px', 'border': '1px solid #e2e8f0', 'border-radius': '8px', 'padding': '15px'})
        ])
    
    except Exception as e:
        logger.error(f"Error in chart analysis: {str(e)}")
        return html.Div([
            html.H4("❌ Chart Analysis Setup Failed", style={'color': '#e74c3c', 'margin-bottom': '15px'}),
            html.P(f"Error: {str(e)}", style={'color': '#e74c3c'})
        ])


def _create_step_content(content_lines):
    """Create formatted content for a step, distinguishing between instructions and prompts"""
    if not content_lines:
        return html.P("Content not available", style={'color': '#6b7280', 'font-style': 'italic'})
    
    elements = []
    current_section = []
    section_type = None
    in_example = False
    in_prompt = False
    
    for line in content_lines:
        line = line.strip()
        
        if line.startswith('<instruction>'):
            # Save previous section
            if current_section and section_type:
                elements.append(_format_section(current_section, section_type, in_example))
            current_section = []
            section_type = 'instruction'
            in_example = False
            in_prompt = False
            continue
        elif line.startswith('<prompt>'):
            # Save previous section
            if current_section and section_type:
                elements.append(_format_section(current_section, section_type, in_example))
            current_section = []
            section_type = 'prompt'
            in_example = False
            in_prompt = True
            continue
        elif line.startswith('<example>'):
            in_example = True
            continue
        elif line.endswith('<example>'):
            in_example = False
            continue
        elif line.endswith('<instruction>') or line.endswith('<prompt>'):
            continue
        elif line == '':
            if current_section:
                current_section.append('')
            continue
        else:
            current_section.append(line)
    
    # Add final section (only if it has meaningful content)
    if current_section and section_type:
        # Check if the section has any non-empty content
        content_text = '\n'.join(current_section).strip()
        if content_text:  # Only add if there's actual content
            elements.append(_format_section(current_section, section_type, in_example))
    
    return html.Div(elements)


def _format_section(content, section_type, in_example=False):
    """Format a section based on its type"""
    content_text = '\n'.join(content).strip()
    
    if not content_text:
        return html.Div()
    
    if section_type == 'instruction':
        return html.Div([
            html.H6("📋 Instructions:", style={'color': '#059669', 'margin-bottom': '10px', 'font-size': '14px'}),
            html.Div(
                content_text,
                style={
                    'background-color': '#ecfdf5',
                    'border': '1px solid #a7f3d0',
                    'padding': '15px',
                    'border-radius': '6px',
                    'white-space': 'pre-wrap',
                    'font-size': '13px',
                    'line-height': '1.5',
                    'color': '#065f46'
                }
            )
        ], style={'margin-bottom': '20px'})
    
    elif section_type == 'prompt':
        return html.Div([
            html.H6("💬 Prompt for ChatGPT:", style={'color': '#dc2626', 'margin-bottom': '10px', 'font-size': '14px'}),
            html.Div(
                content_text,
                style={
                    'background-color': '#fef2f2',
                    'border': '1px solid #fecaca',
                    'padding': '15px',
                    'border-radius': '6px',
                    'white-space': 'pre-wrap',
                    'font-family': 'monospace',
                    'font-size': '12px',
                    'line-height': '1.4',
                    'color': '#991b1b'
                }
            ),
            html.Button(
                "📋 Copy Prompt",
                id={'type': 'copy-prompt-btn', 'index': hash(content_text)},
                style={
                    'background-color': '#dc2626',
                    'color': 'white',
                    'border': 'none',
                    'padding': '6px 12px',
                    'border-radius': '4px',
                    'font-size': '12px',
                    'cursor': 'pointer',
                    'margin-top': '10px'
                }
            )
        ], style={'margin-bottom': '20px'})
    
    else:
        return html.Div(
            content_text,
            style={
                'background-color': '#f8fafc',
                'border': '1px solid #e2e8f0',
                'padding': '15px',
                'border-radius': '6px',
                'white-space': 'pre-wrap',
                'font-size': '13px',
                'line-height': '1.4',
                'color': '#374151'
            }
        )
