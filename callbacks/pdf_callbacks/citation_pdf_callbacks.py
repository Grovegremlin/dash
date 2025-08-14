"""
Citation PDF Callbacks
Handles PDF processing for individual citations
"""
from dash import Input, Output, State, no_update, html, MATCH
from pdf_processor import pdf_processor, decode_pdf_content
from .pdf_utils import validate_pdf_file
import logging

logger = logging.getLogger(__name__)


def register_citation_pdf_callbacks(app, df):
    """Register per-citation PDF processing callbacks"""
    
    @app.callback(
        [Output({'type': 'pdf-upload-status', 'index': MATCH}, 'children'),
         Output({'type': 'analyze-button-container', 'index': MATCH}, 'style')],
        Input({'type': 'pdf-upload', 'index': MATCH}, 'contents'),
        State({'type': 'pdf-upload', 'index': MATCH}, 'filename'),
        prevent_initial_call=True
    )
    def handle_citation_pdf_upload(contents, filename):
        """
        Handle per-citation PDF upload
        
        This callback processes PDF uploads for individual citations,
        preparing them for basic document analysis.
        """
        if contents is None:
            return no_update, {'display': 'none'}
        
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
            logger.error(f"Error in citation PDF upload: {str(e)}")
            error_status = html.Div([
                html.P(f"❌ Error uploading: {filename}", 
                       style={'color': '#e74c3c', 'font-weight': 'bold'}),
                html.P(f"Error: {str(e)}", 
                       style={'color': '#e74c3c', 'font-size': '12px'})
            ])
            
            return error_status, {'display': 'none'}

    @app.callback(
        Output({'type': 'pdf-analysis-results', 'index': MATCH}, 'children'),
        Input({'type': 'analyze-pdf-button', 'index': MATCH}, 'n_clicks'),
        State({'type': 'pdf-upload', 'index': MATCH}, 'contents'),
        State({'type': 'pdf-upload', 'index': MATCH}, 'filename'),
        prevent_initial_call=True
    )
    def handle_citation_pdf_analysis(n_clicks, contents, filename):
        """
        Handle per-citation PDF analysis
        
        This callback performs basic document analysis for individual citations,
        providing text extraction, summarization, and document statistics.
        """
        if n_clicks == 0 or contents is None:
            return no_update
        
        try:
            # Decode PDF content
            pdf_content = decode_pdf_content(contents)
            
            # Process PDF
            result = pdf_processor.process_pdf(pdf_content, filename)
            
            if result['success']:
                # Success - show results
                return _create_citation_analysis_output(result)
            else:
                # Error in processing
                return _create_citation_error_output(result)
            
        except Exception as e:
            logger.error(f"Error in citation PDF analysis: {str(e)}")
            return _create_citation_exception_output(str(e))


def _create_citation_analysis_output(result):
    """Create HTML output for successful citation PDF analysis"""
    return html.Div([
        html.H4("📋 Document Analysis Results", 
                style={'color': '#2c3e50', 'margin-bottom': '15px'}),
        
        # Document Statistics
        html.Div([
            html.H5("📊 Document Statistics", 
                    style={'color': '#34495e', 'margin-bottom': '10px'}),
            html.P(f"• Text length: {result['text_length']:,} characters"),
            html.P(f"• Processed in {result['num_chunks']} chunks"),
            html.P(f"• File: {result['filename']}")
        ], style={
            'background-color': '#f8f9fa', 
            'padding': '15px', 
            'border-radius': '5px', 
            'margin-bottom': '20px'
        }),
        
        # Plain Language Summary
        html.Div([
            html.H5("🎯 Plain Language Summary", 
                    style={'color': '#34495e', 'margin-bottom': '15px'}),
            html.Div([
                html.P(result['final_summary'], 
                       style={'line-height': '1.6', 'text-align': 'justify'})
            ], style={
                'background-color': '#ffffff', 
                'padding': '20px', 
                'border-radius': '5px', 
                'border': '1px solid #ddd', 
                'margin-bottom': '20px'
            })
        ]),
        
        # Section Summaries (Collapsible)
        html.Details([
            html.Summary("📖 View Individual Section Summaries", 
                        style={'cursor': 'pointer', 'font-weight': 'bold', 'color': '#3498db'}),
            html.Div([
                html.Div([
                    html.H6(f"Section {i+1}:", style={'color': '#2c3e50', 'margin-top': '15px'}),
                    html.P(summary, style={'margin-bottom': '10px', 'text-align': 'justify'})
                ]) for i, summary in enumerate(result['chunk_summaries'])
            ], style={'padding': '10px', 'background-color': '#f8f9fa', 'border-radius': '5px'})
        ], style={'margin-bottom': '20px'}),
        
        # Extracted Text Preview (Collapsible)
        html.Details([
            html.Summary("📝 View Extracted Text Preview", 
                        style={'cursor': 'pointer', 'font-weight': 'bold', 'color': '#3498db'}),
            html.Div([
                html.P(
                    result['extracted_text'][:1000] + "..." if len(result['extracted_text']) > 1000 else result['extracted_text'], 
                    style={
                        'font-family': 'monospace', 
                        'font-size': '12px', 
                        'background-color': '#f8f9fa', 
                        'padding': '10px', 
                        'border-radius': '5px', 
                        'white-space': 'pre-wrap'
                    }
                )
            ])
        ])
    ])


def _create_citation_error_output(result):
    """Create HTML output for citation processing errors"""
    return html.Div([
        html.H4("❌ Processing Error", 
                style={'color': '#e74c3c', 'margin-bottom': '15px'}),
        html.P(f"Error: {result['error']}", 
               style={
                   'color': '#e74c3c', 
                   'background-color': '#fdf2f2', 
                   'padding': '10px', 
                   'border-radius': '5px'
               })
    ])


def _create_citation_exception_output(error):
    """Create HTML output for citation analysis exceptions"""
    return html.Div([
        html.H4("❌ Analysis Error", 
                style={'color': '#e74c3c', 'margin-bottom': '15px'}),
        html.P(f"Error: {error}", 
               style={
                   'color': '#e74c3c', 
                   'background-color': '#fdf2f2', 
                   'padding': '10px', 
                   'border-radius': '5px'
               })
    ])
