"""
Main PDF Upload Callbacks
Handles the primary PDF upload and processing functionality
"""
from dash import Input, Output, State, no_update, html
from pdf_processor import pdf_processor, decode_pdf_content
from .pdf_utils import validate_pdf_file
import logging

logger = logging.getLogger(__name__)


def register_main_pdf_callbacks(app, df):
    """Register main PDF upload and processing callbacks"""
    
    @app.callback(
        [Output('pdf-upload-status', 'children'),
         Output('pdf-processing-output', 'children')],
        Input('pdf-upload', 'contents'),
        State('pdf-upload', 'filename'),
        prevent_initial_call=True
    )
    def handle_pdf_upload(contents, filename):
        """
        Handle main PDF upload and processing
        
        This is the primary PDF processing endpoint for general document analysis.
        It provides comprehensive text extraction, summarization, and document statistics.
        """
        if contents is None:
            return no_update, no_update
        
        try:
            # Validate file type
            if not validate_pdf_file(filename):
                error_msg = html.Div([
                    html.P("❌ Error: Please upload a PDF file.", 
                           style={'color': '#e74c3c', 'font-weight': 'bold'})
                ])
                return error_msg, no_update
            
            # Show upload status
            upload_status = html.Div([
                html.P(f"📄 Uploaded: {filename}", 
                       style={'color': '#27ae60', 'font-weight': 'bold'}),
                html.P("🔄 Processing... This may take a few moments.", 
                       style={'color': '#3498db', 'font-style': 'italic'})
            ])
            
            # Decode PDF content
            pdf_content = decode_pdf_content(contents)
            
            # Process PDF
            result = pdf_processor.process_pdf(pdf_content, filename)
            
            if result['success']:
                # Success - show results
                processing_output = _create_successful_analysis_output(result)
                final_status = html.Div([
                    html.P(f"✅ Successfully processed: {filename}", 
                           style={'color': '#27ae60', 'font-weight': 'bold'})
                ])
            else:
                # Error in processing
                processing_output = _create_processing_error_output(result)
                final_status = html.Div([
                    html.P(f"❌ Failed to process: {filename}", 
                           style={'color': '#e74c3c', 'font-weight': 'bold'})
                ])
            
            return final_status, processing_output
            
        except Exception as e:
            logger.error(f"Error in main PDF upload: {str(e)}")
            error_output = _create_upload_error_output(filename, str(e))
            error_status = html.Div([
                html.P(f"❌ Error uploading: {filename}", 
                       style={'color': '#e74c3c', 'font-weight': 'bold'})
            ])
            
            return error_status, error_output


def _create_successful_analysis_output(result):
    """Create HTML output for successful PDF analysis"""
    return html.Div([
        html.H3("📋 Document Analysis Results", 
                style={'color': '#2c3e50', 'margin-bottom': '15px'}),
        
        # Document Statistics
        html.Div([
            html.H4("📊 Document Statistics", 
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
            html.H4("🎯 Plain Language Summary", 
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
                    html.H5(f"Section {i+1}:", style={'color': '#2c3e50', 'margin-top': '15px'}),
                    html.P(summary, style={'margin-bottom': '10px', 'text-align': 'justify'})
                ]) for i, summary in enumerate(result['chunk_summaries'])
            ], style={'padding': '10px', 'background-color': '#f8f9fa', 'border-radius': '5px'})
        ], style={'margin-bottom': '20px'}),
        
        # Extracted Text Preview (Collapsible)
        html.Details([
            html.Summary("📝 View Extracted Text Preview", 
                        style={'cursor': 'pointer', 'font-weight': 'bold', 'color': '#3498db'}),
            html.Div([
                html.P(result['extracted_text'], 
                       style={
                           'font-family': 'monospace', 
                           'font-size': '12px', 
                           'background-color': '#f8f9fa', 
                           'padding': '10px', 
                           'border-radius': '5px', 
                           'white-space': 'pre-wrap'
                       })
            ])
        ])
    ])


def _create_processing_error_output(result):
    """Create HTML output for processing errors"""
    return html.Div([
        html.H3("❌ Processing Error", 
                style={'color': '#e74c3c', 'margin-bottom': '15px'}),
        html.P(f"Error: {result['error']}", 
               style={
                   'color': '#e74c3c', 
                   'background-color': '#fdf2f2', 
                   'padding': '10px', 
                   'border-radius': '5px'
               })
    ])


def _create_upload_error_output(filename, error):
    """Create HTML output for upload errors"""
    return html.Div([
        html.H3("❌ Upload Error", 
                style={'color': '#e74c3c', 'margin-bottom': '15px'}),
        html.P(f"Error: {error}", 
               style={
                   'color': '#e74c3c', 
                   'background-color': '#fdf2f2', 
                   'padding': '10px', 
                   'border-radius': '5px'
               })
    ])
