"""
AI analysis callbacks for MSC Clinical Trials Dashboard
"""
import json
import logging
import os
from datetime import datetime
from dash import Input, Output, State, no_update, html, ctx, MATCH
from analyze_studies import (
    create_product_identification_prompt,
    create_compact_regulatory_prompt,
    create_concise_summary_prompt,
    create_regulatory_review_prompt
)
from .utils import clean_trial_data_for_json, gemini_service
from . import utils

logger = logging.getLogger(__name__)

# Output directory for regulatory review results
PROJECT_ROOT = os.getenv("MSC_PROJECT_ROOT", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REGULATORY_OUTPUT_DIR = os.getenv("PDF_ANALYSIS_OUTPUT_DIR", os.path.join(PROJECT_ROOT, "pdf_analysis_output"))


def save_regulatory_review_results(nct_id: str, verbosity: str, analysis_result: str) -> str:
    """Save regulatory review results to JSON file"""
    try:
        # Ensure output directory exists
        os.makedirs(REGULATORY_OUTPUT_DIR, exist_ok=True)
        
        # Generate filename
        timestamp = datetime.now().isoformat()
        clean_nct_id = nct_id.replace('NCT', '').replace('/', '').replace('\\', '')
        filename = f"{clean_nct_id}_regulatory_review_{timestamp.replace(':', '-')}.json"
        filepath = os.path.join(REGULATORY_OUTPUT_DIR, filename)
        
        # Create the results data structure
        results_data = {
            "analysis_metadata": {
                "nct_id": nct_id,
                "analysis_type": "regulatory_review",
                "verbosity_level": verbosity,
                "analysis_timestamp": timestamp,
                "analysis_version": "1.0"
            },
            "regulatory_review": {
                "raw_analysis": analysis_result,
                "verbosity_level": verbosity,
                "sections_detected": detect_sections_in_analysis(analysis_result)
            }
        }
        
        # Save to file
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(results_data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Regulatory review results saved to: {filepath}")
        return filepath
        
    except Exception as e:
        logger.error(f"Error saving regulatory review results: {e}")
        return None


def detect_sections_in_analysis(analysis_text: str) -> dict:
    """Detect and extract sections from the regulatory analysis"""
    sections = {
        "tl_dr": None,
        "regulator_table": None,
        "design_weaknesses": None,
        "timeline": None,
        "citations": None
    }
    
    try:
        lines = analysis_text.split('\n')
        current_section = None
        section_content = []
        
        # Enhanced keywords to identify sections
        section_patterns = {
            "tl_dr": [
                "tl;dr", "tldr", "fast tl;dr", "summary", "1.*tl;dr", "1.*fast.*tl",
                "executive summary", "quick summary"
            ],
            "regulator_table": [
                "regulator-source table", "regulator table", "2.*table", "source table",
                "agency.*table", "regulatory sources", "2.*regulator"
            ],
            "design_weaknesses": [
                "design weaknesses", "3.*weaknesses", "3.*design", "methodological concerns",
                "study limitations", "weaknesses highlighted", "concerns raised"
            ],
            "timeline": [
                "timeline", "4.*timeline", "consequences timeline", "regulatory consequences",
                "chronological", "4.*consequences", "regulatory actions"
            ],
            "citations": [
                "citation list", "5.*citations", "5.*citation", "references", "documents used",
                "5.*list", "primary documents", "sources cited"
            ]
        }
        
        for i, line in enumerate(lines):
            line_lower = line.lower().strip()
            
            # Skip empty lines
            if not line_lower:
                if current_section:
                    section_content.append(line)
                continue
            
            # Check if this line starts a new section
            section_found = False
            for section_key, patterns in section_patterns.items():
                for pattern in patterns:
                    if pattern in line_lower:
                        # Additional check for numbered sections or clear headers
                        if (line.strip().startswith(('1.', '2.', '3.', '4.', '5.', '*', '##', '#', '**')) or
                            len(line.strip()) < 100 and any(word in line_lower for word in ['table', 'timeline', 'list', 'weaknesses', 'tl;dr'])):
                            
                            # Save previous section if exists
                            if current_section and section_content:
                                sections[current_section] = '\n'.join(section_content).strip()
                            
                            # Start new section
                            current_section = section_key
                            section_content = [line]
                            section_found = True
                            break
                if section_found:
                    break
            
            if not section_found:
                # Continue current section
                if current_section:
                    section_content.append(line)
                elif not current_section and any(keyword in line_lower for keyword in ['tl;dr', 'summary', 'for clinical trial']):
                    # Start with TL;DR if we haven't started any section yet
                    current_section = 'tl_dr'
                    section_content = [line]
        
        # Save last section
        if current_section and section_content:
            sections[current_section] = '\n'.join(section_content).strip()
            
        # Post-process to clean up sections
        for key, content in sections.items():
            if content and len(content.strip()) < 10:  # Too short to be meaningful
                sections[key] = None
            
    except Exception as e:
        logger.error(f"Error detecting sections: {e}")
    
    return sections


def format_table_content(content: str) -> html.Div:
    """Attempt to format table content if it looks like a table"""
    try:
        lines = [line.strip() for line in content.split('\n') if line.strip()]
        
        # Check if content looks like a table (has | or multiple columns)
        table_like = any('|' in line for line in lines[:5])  # Check first 5 lines
        
        if table_like:
            # Try to parse as a table
            table_rows = []
            header_row = None
            
            for line in lines:
                if '|' in line:
                    # Split by | and clean up
                    cells = [cell.strip() for cell in line.split('|') if cell.strip()]
                    if cells:
                        if not header_row and any(word in line.lower() for word in ['agency', 'year', 'document', 'classification']):
                            header_row = cells
                        else:
                            table_rows.append(cells)
            
            if header_row and table_rows:
                # Create HTML table
                table_header = html.Thead([
                    html.Tr([html.Th(cell, style={'background-color': '#f8fafc', 'border': '1px solid #e2e8f0', 'padding': '8px'}) for cell in header_row])
                ])
                
                table_body = html.Tbody([
                    html.Tr([
                        html.Td(cell, style={'border': '1px solid #e2e8f0', 'padding': '8px'}) 
                        for cell in row
                    ]) for row in table_rows
                ])
                
                return html.Div([
                    html.Table([table_header, table_body], style={
                        'width': '100%',
                        'border-collapse': 'collapse',
                        'margin': '10px 0'
                    }),
                    html.Details([
                        html.Summary("View Original Format", style={'color': '#6b7280', 'font-size': '12px', 'margin-top': '10px'}),
                        html.Pre(content, style={'font-size': '12px', 'color': '#6b7280', 'margin-top': '5px'})
                    ])
                ])
        
        # Not a table, check if it's a list
        if any(line.strip().startswith(('•', '-', '*', '1.', '2.', '3.')) for line in lines):
            formatted_lines = []
            for line in lines:
                if line.strip().startswith(('•', '-', '*')):
                    formatted_lines.append(html.Li(line.strip()[1:].strip()))
                elif any(line.strip().startswith(f'{i}.') for i in range(1, 20)):
                    formatted_lines.append(html.Li(line.strip()[2:].strip()))
                else:
                    formatted_lines.append(html.P(line, style={'margin': '5px 0'}))
            
            return html.Div([
                html.Ul(formatted_lines, style={'padding-left': '20px'}),
                html.Details([
                    html.Summary("View Original Format", style={'color': '#6b7280', 'font-size': '12px', 'margin-top': '10px'}),
                    html.Pre(content, style={'font-size': '12px', 'color': '#6b7280', 'margin-top': '5px'})
                ])
            ])
    
    except Exception as e:
        logger.error(f"Error formatting table content: {e}")
    
    # Return as plain text if formatting fails
    return html.Pre(content, style={
        'white-space': 'pre-wrap',
        'line-height': '1.6',
        'font-size': '14px'
    })


def format_regulatory_analysis_output(analysis_result: str, sections: dict, nct_id: str, verbosity: str, output_path: str):
    """Format the regulatory analysis output with improved UI sections"""
    
    # Create section components
    section_components = []
    
    # Add save confirmation
    save_confirmation = html.Div([
        html.Div([
            html.Span("✅ ", style={'color': '#059669', 'font-size': '16px'}),
            html.Span(f"Regulatory Review Saved for {nct_id}", 
                     style={'color': '#059669', 'font-weight': 'bold', 'font-size': '14px'})
        ], style={'margin-bottom': '5px'}),
        html.Div([
            html.Span(f"📁 Saved to: {os.path.basename(output_path)}", 
                     style={'color': '#6b7280', 'font-size': '12px', 'margin-right': '15px'}),
            html.Span(f"📊 Verbosity: {verbosity.title()}", 
                     style={'color': '#6b7280', 'font-size': '12px'})
        ])
    ], style={
        'background-color': '#f0fdf4',
        'border': '1px solid #bbf7d0',
        'border-radius': '6px',
        'padding': '10px',
        'margin-bottom': '20px'
    })
    
    section_components.append(save_confirmation)
    
    # Process each section if detected
    if sections.get("tl_dr"):
        section_components.append(create_section_component(
            "📋 Fast TL;DR", sections["tl_dr"], "#3b82f6", "#eff6ff"
        ))
    
    if sections.get("regulator_table"):
        section_components.append(create_section_component(
            "📊 Regulator-Source Table", sections["regulator_table"], "#f59e0b", "#fffbeb"
        ))
    
    if sections.get("design_weaknesses"):
        section_components.append(create_section_component(
            "⚠️ Design Weaknesses", sections["design_weaknesses"], "#ef4444", "#fef2f2"
        ))
    
    if sections.get("timeline"):
        section_components.append(create_section_component(
            "⏱️ Regulatory Consequences Timeline", sections["timeline"], "#8b5cf6", "#faf5ff"
        ))
    
    if sections.get("citations"):
        section_components.append(create_section_component(
            "📚 Citation List", sections["citations"], "#06b6d4", "#f0f9ff"
        ))
    
    # If no sections were detected, show the raw analysis
    if not any(sections.values()):
        section_components.append(create_section_component(
            "🏛️ Complete Regulatory Review", analysis_result, "#7c3aed", "#faf5ff"
        ))
    
    # Add raw data section
    raw_data_section = html.Div([
        html.Details([
            html.Summary("🔍 View Raw Analysis Data", 
                        style={'font-weight': 'bold', 'color': '#6b7280', 'cursor': 'pointer', 'margin-bottom': '10px'}),
            html.Pre(analysis_result, 
                    style={'background-color': '#f8fafc', 'padding': '15px', 
                          'border': '1px solid #e2e8f0', 'border-radius': '5px',
                          'white-space': 'pre-wrap', 'font-family': 'monospace',
                          'max-height': '400px', 'overflow-y': 'auto',
                          'font-size': '12px', 'line-height': '1.4'})
        ])
    ], style={'margin-top': '20px'})
    
    section_components.append(raw_data_section)
    
    return html.Div(section_components)


def create_section_component(title: str, content: str, color: str, bg_color: str):
    """Create a formatted section component with enhanced formatting"""
    
    # Determine if this is a table section for special formatting
    is_table_section = "table" in title.lower()
    
    # Format content based on type
    if is_table_section:
        formatted_content = format_table_content(content)
    else:
        # For other sections, check if it's a list and format accordingly
        formatted_content = format_table_content(content)  # This function handles lists too
    
    return html.Div([
        html.H6(title, style={
            'color': color,
            'margin-bottom': '15px',
            'font-weight': '600',
            'font-size': '16px',
            'border-bottom': f'2px solid {color}40',
            'padding-bottom': '5px'
        }),
        html.Div(formatted_content, style={
            'background-color': '#ffffff',
            'padding': '15px',
            'border': f'1px solid {color}20',
            'border-radius': '6px',
            'box-shadow': '0 1px 3px rgba(0, 0, 0, 0.1)'
        })
    ], style={
        'margin-bottom': '25px',
        'padding': '20px',
        'background-color': bg_color,
        'border-radius': '8px',
        'border': f'1px solid {color}30'
    })


def register_analysis_callbacks(app, df):
    """Register all AI analysis callbacks"""
    
    @app.callback(
        Output({'type': 'product-id-output', 'index': MATCH}, 'children'),
        Output({'type': 'product-id-output', 'index': MATCH}, 'style'),
        Input({'type': 'product-id-button', 'index': MATCH}, 'n_clicks'),
        prevent_initial_call=True
    )
    def handle_product_identification(n_clicks):
        """Handle product identification analysis for a specific trial"""
        if n_clicks == 0:
            return no_update, no_update
        
        if not gemini_service:
            return html.Div([
                html.P("❌ Gemini service not available. Please check your API key configuration.", 
                       style={'color': '#e74c3c'})
            ]), {'display': 'block'}
        
        try:
            # Find the trial data for this citation
            button_id = ctx.triggered[0]['prop_id'].split('.')[0]
            citation_index = json.loads(button_id)['index']
            
            # Get the trial data from the stored citations
            trial_data = None
            for citation in utils.current_citations:
                if citation['id'] == citation_index:
                    trial_data = citation['trial_data']
                    break
            
            if not trial_data:
                return html.Div([
                    html.P("❌ Trial data not found for this citation. Please search for references first.", 
                           style={'color': '#e74c3c'})
                ]), {'display': 'block'}
            
            # Clean trial data for JSON serialization
            cleaned_trial_data = clean_trial_data_for_json(trial_data)
            
            # Create the prompt and get the analysis
            prompt = create_product_identification_prompt(cleaned_trial_data)
            result = gemini_service.analyze_with_grounding(prompt)
            
            # Check if the LLM returned nothing or an empty result
            if not result or result.strip() == "" or result.strip().lower() in ["none", "null", "n/a", "na"]:
                return html.Div([
                    html.H5("🔍 Product Identification Results", 
                            style={'color': '#2980b9', 'margin-bottom': '10px'}),
                    html.P("No product found or more digging required 🕵️‍♂️", 
                          style={'background-color': '#fff3cd', 'padding': '15px', 
                                'border': '1px solid #ffc107', 'border-radius': '5px',
                                'color': '#856404', 'font-style': 'italic',
                                'text-align': 'center'})
                ]), {'display': 'block'}
            
            return html.Div([
                html.H5("🔍 Product Identification Results", 
                        style={'color': '#2980b9', 'margin-bottom': '10px'}),
                html.Pre(result, 
                        style={'background-color': '#ffffff', 'padding': '15px', 
                              'border': '1px solid #ddd', 'border-radius': '5px',
                              'white-space': 'pre-wrap', 'font-family': 'monospace',
                              'max-height': '300px', 'overflow-y': 'auto'})
            ]), {'display': 'block'}
            
        except Exception as e:
            return html.Div([
                html.P(f"❌ Error in product identification: {str(e)}", 
                       style={'color': '#e74c3c'})
            ]), {'display': 'block'}

    @app.callback(
        Output({'type': 'regulatory-output', 'index': MATCH}, 'children'),
        Output({'type': 'regulatory-output', 'index': MATCH}, 'style'),
        Input({'type': 'regulatory-button', 'index': MATCH}, 'n_clicks'),
        State({'type': 'product-info-input', 'index': MATCH}, 'value'),
        prevent_initial_call=True
    )
    def handle_regulatory_analysis(n_clicks, product_info_json):
        """Handle regulatory analysis for a specific trial with product information"""
        if n_clicks == 0:
            return no_update, no_update
        
        if not gemini_service:
            return html.Div([
                html.P("❌ Gemini service not available. Please check your API key configuration.", 
                       style={'color': '#e74c3c'})
            ]), {'display': 'block'}
        
        if not product_info_json or product_info_json.strip() == '':
            return html.Div([
                html.P("❌ Please paste the product information JSON first.", 
                       style={'color': '#e74c3c'})
            ]), {'display': 'block'}
        
        try:
            # Parse the product info JSON
            product_info = json.loads(product_info_json)
            
            # Find the trial data for this citation
            button_id = ctx.triggered[0]['prop_id'].split('.')[0]
            citation_index = json.loads(button_id)['index']
            
            # Get the trial data from the stored citations
            trial_data = None
            for citation in utils.current_citations:
                if citation['id'] == citation_index:
                    trial_data = citation['trial_data']
                    break
            
            if not trial_data:
                return html.Div([
                    html.P("❌ Trial data not found for this citation. Please search for references first.", 
                           style={'color': '#e74c3c'})
                ]), {'display': 'block'}
            
            # Clean trial data for JSON serialization
            cleaned_trial_data = clean_trial_data_for_json(trial_data)
            
            # Create the prompt and get the analysis
            prompt = create_compact_regulatory_prompt(cleaned_trial_data, product_info)
            result = gemini_service.analyze_with_grounding(prompt)
            
            return html.Div([
                html.H5("📋 Regulatory Analysis Results", 
                        style={'color': '#e67e22', 'margin-bottom': '10px'}),
                html.Pre(result, 
                        style={'background-color': '#ffffff', 'padding': '15px', 
                              'border': '1px solid #ddd', 'border-radius': '5px',
                              'white-space': 'pre-wrap', 'font-family': 'monospace',
                              'max-height': '300px', 'overflow-y': 'auto'})
            ]), {'display': 'block'}
            
        except json.JSONDecodeError:
            return html.Div([
                html.P("❌ Invalid JSON format. Please check your input.", 
                       style={'color': '#e74c3c'})
            ]), {'display': 'block'}
        except Exception as e:
            return html.Div([
                html.P(f"❌ Error in regulatory analysis: {str(e)}", 
                       style={'color': '#e74c3c'})
            ]), {'display': 'block'}

    @app.callback(
        Output({'type': 'concise-summary-output', 'index': MATCH}, 'children'),
        Output({'type': 'concise-summary-output', 'index': MATCH}, 'style'),
        Input({'type': 'concise-summary-btn', 'index': MATCH}, 'n_clicks'),
        prevent_initial_call=True
    )
    def handle_concise_summary(n_clicks):
        """Handle concise summary generation for a specific trial"""
        if n_clicks == 0:
            return no_update, no_update
        
        if not gemini_service:
            return html.Div([
                html.P("❌ Gemini service not available. Please check your API key configuration.", 
                       style={'color': '#e74c3c'})
            ]), {'display': 'block'}
        
        try:
            # Get the citation index from the callback context
            button_id = ctx.triggered[0]['prop_id'].split('.')[0]
            citation_index = json.loads(button_id)['index']
            
            # Find the corresponding citation and extract trial_data
            trial_data = None
            for citation in utils.current_citations:
                if citation['id'] == citation_index:
                    trial_data = citation['trial_data']
                    break
            
            if not trial_data:
                return html.Div([
                    html.P("❌ Trial data not found for this citation. Please search for references first.", 
                           style={'color': '#e74c3c'})
                ]), {'display': 'block'}
            
            # Clean trial data for JSON serialization
            cleaned_trial_data = clean_trial_data_for_json(trial_data)
            
            # Create the concise summary prompt
            prompt = create_concise_summary_prompt(cleaned_trial_data)
            logger.info(f"Concise summary prompt: {prompt}")
            
            # Generate the summary using Gemini
            summary = gemini_service.analyze_with_grounding(prompt)
            
            return html.Div([
                html.H6("📋 Concise Summary", style={
                    'color': '#10b981',
                    'margin-bottom': '10px',
                    'font-weight': '600'
                }),
                html.P(summary, style={
                    'background-color': '#ffffff',
                    'padding': '15px',
                    'border': '1px solid #bbf7d0',
                    'border-radius': '5px',
                    'white-space': 'pre-wrap',
                    'line-height': '1.6'
                })
            ]), {'display': 'block'}
            
        except Exception as e:
            return html.Div([
                html.P(f"❌ Error generating concise summary: {str(e)}", 
                       style={'color': '#e74c3c'})
            ]), {'display': 'block'}

    @app.callback(
        Output({'type': 'regulatory-review-output', 'index': MATCH}, 'children'),
        Output({'type': 'regulatory-review-output', 'index': MATCH}, 'style'),
        Input({'type': 'regulatory-review-button', 'index': MATCH}, 'n_clicks'),
        State({'type': 'verbosity-dropdown', 'index': MATCH}, 'value'),
        prevent_initial_call=True
    )
    def handle_regulatory_review(n_clicks, verbosity):
        """Handle comprehensive regulatory review analysis for a specific trial"""
        if n_clicks == 0:
            return no_update, no_update
        
        if not gemini_service:
            return html.Div([
                html.P("❌ Gemini service not available. Please check your API key configuration.", 
                       style={'color': '#e74c3c'})
            ]), {'display': 'block'}
        
        try:
            # Find the trial data for this citation
            button_id = ctx.triggered[0]['prop_id'].split('.')[0]
            citation_index = json.loads(button_id)['index']
            
            # Get the trial data from the stored citations
            trial_data = None
            nct_id = None
            for citation in utils.current_citations:
                if citation['id'] == citation_index:
                    trial_data = citation['trial_data']
                    nct_id = citation.get('NCT ID') or trial_data.get('nctId')
                    break
            
            if not trial_data or not nct_id:
                return html.Div([
                    html.P("❌ Trial data or NCT ID not found for this citation. Please search for references first.", 
                           style={'color': '#e74c3c'})
                ]), {'display': 'block'}
            
            # Create the regulatory review prompt with verbosity setting
            prompt = create_regulatory_review_prompt(nct_id, verbosity or 'medium')
            
            # Generate the analysis using Gemini 2.5 Pro with grounding
            result = gemini_service.analyze_regulatory_with_grounding(prompt)
            
            # Check if the LLM returned nothing or an empty result
            if not result or result.strip() == "" or result.strip().lower() in ["none", "null", "n/a", "na"]:
                return html.Div([
                    html.H5("🏛️ Regulatory Review Results", 
                            style={'color': '#7c3aed', 'margin-bottom': '10px'}),
                    html.P("No regulatory commentary found for this trial 🕵️‍♂️", 
                          style={'background-color': '#fff3cd', 'padding': '15px', 
                                'border': '1px solid #ffc107', 'border-radius': '5px',
                                'color': '#856404', 'font-style': 'italic',
                                'text-align': 'center'})
                ]), {'display': 'block'}
            
            # Save the results to JSON file
            output_path = save_regulatory_review_results(nct_id, verbosity or 'medium', result)
            
            # Detect sections in the analysis
            sections = detect_sections_in_analysis(result)
            
            # Format the output with enhanced UI
            formatted_output = format_regulatory_analysis_output(
                result, sections, nct_id, verbosity or 'medium', output_path or 'Not saved'
            )
            
            return formatted_output, {'display': 'block'}
            
        except Exception as e:
            logger.error(f"Error in regulatory review analysis: {e}")
            return html.Div([
                html.P(f"❌ Error in regulatory review analysis: {str(e)}", 
                       style={'color': '#e74c3c'})
            ]), {'display': 'block'}
