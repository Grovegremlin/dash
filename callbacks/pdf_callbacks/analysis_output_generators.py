"""
Analysis Output Generators
Creates HTML output components for different types of PDF analysis results
"""
from dash import html
import json
import logging

logger = logging.getLogger(__name__)


def create_basic_analysis_output(result, nct_id, output_path):
    """
    Create HTML output for basic PDF analysis results
    
    Args:
        result: Analysis result dictionary
        nct_id: NCT ID for the study
        output_path: Path where results were saved
        
    Returns:
        dash.html.Div: Complete HTML output component
    """
    return html.Div([
        # JSON Save Confirmation
        _create_save_confirmation_section(nct_id, output_path, "Analysis Results Saved"),
        
        html.H4("📋 Basic Document Analysis Results", 
                style={'color': '#2c3e50', 'margin-bottom': '15px'}),
        
        # Document Statistics
        _create_document_statistics_section(result),
        
        # Plain Language Summary
        _create_summary_section(result),
        
        # Extracted Text Preview
        _create_text_preview_section(result),
        
        # Section Summaries
        _create_section_summaries_section(result)
    ])


def create_assertions_analysis_output(assertions, nct_id, output_path, filename):
    """
    Create HTML output for assertions analysis results
    
    Args:
        assertions: List of detected assertions
        nct_id: NCT ID for the study
        output_path: Path where results were saved
        filename: Name of the analyzed file
        
    Returns:
        dash.html.Div: Complete HTML output component
    """
    # Get section breakdown info
    sections_found = set(assertion.get('section', 'UNKNOWN') for assertion in assertions)
    sections_text = ", ".join(sorted(sections_found)) if sections_found else "None"
    
    results_container = [
        # JSON Save Confirmation
        _create_save_confirmation_section(nct_id, output_path, "Assertions Analysis Saved"),
        
        html.H4("🔍 Assertions Analysis Results", 
                style={'color': '#2c3e50', 'margin-bottom': '15px'}),
        
        # Analysis Summary
        html.Div([
            html.P(f"📄 Document: {filename}", 
                   style={'font-weight': 'bold', 'margin-bottom': '5px'}),
            html.P(f"🎯 Assertions Found: {len(assertions)}", 
                   style={'margin-bottom': '5px', 'font-weight': 'bold', 'color': '#f59e0b' if assertions else '#6b7280'}),
            html.P(f"📖 Sections Analyzed: {sections_text}", 
                   style={'margin-bottom': '10px', 'font-size': '12px', 'color': '#6b7280'}),
            html.P("ℹ️ Analysis focused on RESULTS, DISCUSSION, and CONCLUSION sections, plus sentences near tables/figures", 
                   style={'font-size': '11px', 'color': '#8b5cf6', 'font-style': 'italic'})
        ], style={'background-color': '#f8fafc', 'padding': '10px', 'border-radius': '6px', 'margin-bottom': '15px'}),
        
        # Raw JSON section
        _create_raw_json_section(assertions, "View Raw JSON Output")
    ]
    
    if assertions:
        # Add assertions list
        results_container.extend([
            html.H5("📋 Detected Assertions", style={'color': '#f59e0b', 'margin-bottom': '15px'}),
            _create_assertions_list(assertions)
        ])
    else:
        # No assertions found
        results_container.append(
            html.Div([
                html.P("No strong assertions, causal claims, or definitive statements were detected.", 
                       style={'color': '#6b7280', 'font-style': 'italic'})
            ], style={'background-color': '#f8fafc', 'padding': '15px', 'border-radius': '6px'})
        )
    
    return html.Div(results_container, style={'margin-top': '20px'})


def create_stats_extraction_output(extracted_tables, tables_json, nct_id, output_path, filename):
    """
    Create HTML output for statistics extraction results
    
    Args:
        extracted_tables: List of extracted table objects
        tables_json: JSON representation of tables
        nct_id: NCT ID for the study
        output_path: Path where results were saved
        filename: Name of the analyzed file
        
    Returns:
        dash.html.Div: Complete HTML output component
    """
    results_container = [
        # JSON Save Confirmation
        _create_save_confirmation_section(nct_id, output_path, "Statistics Extraction Saved"),
        
        html.H4("📊 Document AI Table Extraction", 
                style={'color': '#2c3e50', 'margin-bottom': '15px'}),
        
        # Extraction Summary
        html.Div([
            html.P(f"📄 Document: {filename}", 
                   style={'font-weight': 'bold', 'margin-bottom': '5px'}),
            html.P(f"📊 Tables Found: {len(extracted_tables)}", 
                   style={'margin-bottom': '5px', 'font-weight': 'bold', 'color': '#f59e0b'}),
            html.P("ℹ️ Table extraction using Google Document AI", 
                   style={'font-size': '11px', 'color': '#8b5cf6', 'font-style': 'italic'})
        ], style={'background-color': '#f8fafc', 'padding': '10px', 'border-radius': '6px', 'margin-bottom': '15px'})
    ]
    
    if extracted_tables:
        # Display each table
        for i, table in enumerate(extracted_tables):
            table_section = _create_table_display_section(table, tables_json[i], i)
            results_container.append(table_section)
        
        # Add summary JSON section for all tables
        results_container.append(_create_raw_json_section(tables_json, "View All Tables JSON"))
    else:
        # No tables found
        results_container.append(
            html.Div([
                html.P("No tables could be extracted from the PDF using Document AI.", 
                       style={'color': '#6b7280', 'font-style': 'italic'})
            ], style={'background-color': '#f8fafc', 'padding': '15px', 'border-radius': '6px'})
        )
    
    return html.Div(results_container, style={'margin-top': '20px'})


def _create_save_confirmation_section(nct_id, output_path, title):
    """Create the JSON save confirmation section"""
    return html.Div([
        html.H4(f"💾 {title}", 
                style={'color': '#10b981', 'margin-bottom': '10px'}),
        html.P([
            html.Span("NCT ID: ", style={'font-weight': 'bold'}),
            html.Span(nct_id, style={'color': '#3b82f6', 'font-weight': 'bold'}),
            html.Br(),
            html.Span("Saved to: ", style={'font-weight': 'bold'}),
            html.Span(output_path, style={'font-family': 'monospace', 'font-size': '12px', 'color': '#6b7280'})
        ], style={'margin-bottom': '15px'})
    ], style={
        'background-color': '#ecfdf5', 
        'border': '1px solid #10b981', 
        'border-radius': '6px', 
        'padding': '15px', 
        'margin-bottom': '20px'
    })


def _create_document_statistics_section(result):
    """Create the document statistics section"""
    return html.Div([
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
    })


def _create_summary_section(result):
    """Create the plain language summary section"""
    return html.Div([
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
    ])


def _create_text_preview_section(result):
    """Create the extracted text preview section"""
    return html.Details([
        html.Summary("📝 View Extracted Text Preview", 
                    style={'cursor': 'pointer', 'font-weight': 'bold', 'color': '#3498db'}),
        html.Div([
            html.P(
                result['extracted_text'][:1000] + "..." if len(result['extracted_text']) > 1000 else result['extracted_text'], 
                style={
                    'font-family': 'monospace', 
                    'font-size': '12px', 
                    'line-height': '1.4', 
                    'white-space': 'pre-wrap'
                }
            )
        ], style={
            'padding': '10px', 
            'background-color': '#f8f9fa', 
            'border-radius': '5px', 
            'border': '1px solid #ddd', 
            'margin-bottom': '20px'
        })
    ])


def _create_section_summaries_section(result):
    """Create the section summaries section"""
    return html.Details([
        html.Summary("📖 View Individual Section Summaries", 
                    style={'cursor': 'pointer', 'font-weight': 'bold', 'color': '#3498db'}),
        html.Div([
            html.Div([
                html.H6(f"Section {i+1}:", style={'color': '#2c3e50', 'margin-top': '15px'}),
                html.P(summary, style={'margin-bottom': '10px', 'text-align': 'justify'})
            ]) for i, summary in enumerate(result['chunk_summaries'])
        ], style={'padding': '10px', 'background-color': '#f8f9fa', 'border-radius': '5px'})
    ])


def _create_raw_json_section(data, title):
    """Create a collapsible raw JSON section"""
    return html.Details([
        html.Summary(f"🔍 {title}", 
                    style={'cursor': 'pointer', 'font-weight': 'bold', 'color': '#3498db', 'margin-bottom': '10px'}),
        html.Pre(
            json.dumps(data, indent=2),
            style={
                'background-color': '#f8f9fa',
                'border': '1px solid #dee2e6',
                'border-radius': '6px',
                'padding': '15px',
                'font-family': 'monospace',
                'font-size': '12px',
                'overflow-x': 'auto',
                'white-space': 'pre-wrap',
                'margin-bottom': '15px'
            }
        )
    ])


def _create_assertions_list(assertions):
    """Create a list of detected assertions"""
    assertion_items = []
    for i, assertion in enumerate(assertions, 1):
        section_info = assertion.get('section', 'UNKNOWN')
        assertion_items.append(
            html.Div([
                html.Div([
                    html.H6(f"Assertion {i}", style={
                        'color': '#f59e0b', 
                        'margin-bottom': '5px',
                        'font-weight': 'bold',
                        'display': 'inline-block'
                    }),
                    html.Span(f"[{section_info}]", style={
                        'background-color': '#3b82f6',
                        'color': 'white',
                        'padding': '2px 8px',
                        'border-radius': '12px',
                        'font-size': '10px',
                        'font-weight': 'bold',
                        'margin-left': '10px'
                    })
                ], style={'margin-bottom': '8px'}),
                html.P(assertion.get('text', 'N/A'), style={'margin-bottom': '5px', 'line-height': '1.5'}),
                html.P(f"Type: {assertion.get('type', 'N/A')}", style={
                    'font-size': '12px',
                    'color': '#6b7280',
                    'font-style': 'italic'
                })
            ], style={
                'background-color': '#fffbeb',
                'border': '1px solid #fbbf24',
                'border-radius': '6px',
                'padding': '12px',
                'margin-bottom': '10px'
            })
        )
    
    return html.Div(assertion_items, style={'max-height': '400px', 'overflow-y': 'auto'})


def _create_table_display_section(table, table_json, index):
    """Create a display section for an individual table"""
    # Handle both object attributes and dictionary keys for compatibility
    # with both newly generated and pre-existing analysis data
    
    def get_value(obj, key, default=None):
        """Get value from object attribute or dictionary key"""
        if hasattr(obj, key):
            return getattr(obj, key, default)
        elif isinstance(obj, dict):
            return obj.get(key, default)
        else:
            return default
    
    table_id = get_value(table, 'table_id', f'Table {index+1}')
    page = get_value(table, 'page', 'Unknown')
    caption = get_value(table, 'caption', 'No caption')
    
    # For rows, handle both raw_rows (object) and rows (dict)
    raw_rows = get_value(table, 'raw_rows') or get_value(table, 'rows', [])
    columns = get_value(table, 'columns', [])
    
    # Calculate dimensions
    if raw_rows:
        num_rows = len(raw_rows)
        num_cols = len(raw_rows[0]) if raw_rows else len(columns) if columns else 0
    else:
        num_rows = 0
        num_cols = len(columns) if columns else 0
    
    return html.Div([
        html.H5(f"📋 {table_id}", 
               style={'color': '#f59e0b', 'margin-bottom': '10px'}),
        
        # Table metadata
        html.Div([
            html.P(f"Page: {page}", style={'margin': '0 0 5px 0', 'font-size': '12px', 'color': '#6b7280'}),
            html.P(f"Caption: {caption}", style={'margin': '0 0 10px 0', 'font-size': '12px', 'color': '#6b7280'}),
            html.P(f"Dimensions: {num_rows} rows × {num_cols} columns", 
                  style={'margin': '0 0 10px 0', 'font-size': '12px', 'color': '#6b7280'})
        ]),
        
        # Table data display
        html.Div([
            html.H6("📊 Table Data:", style={'color': '#374151', 'margin-bottom': '8px'}),
            _create_table_content_display(table, raw_rows, columns)
        ]),
        
        # JSON view (collapsible)
        html.Details([
            html.Summary("🔍 View Raw JSON", style={
                'cursor': 'pointer',
                'color': '#3b82f6',
                'font-weight': '600',
                'margin': '10px 0'
            }),
            html.Pre(
                json.dumps(table_json, indent=2),
                style={
                    'background-color': '#f8f9fa',
                    'border': '1px solid #dee2e6',
                    'border-radius': '4px',
                    'padding': '10px',
                    'font-family': 'monospace',
                    'font-size': '10px',
                    'max-height': '300px',
                    'overflow': 'auto',
                    'white-space': 'pre'
                }
            )
        ])
    ], style={
        'border': '1px solid #e2e8f0',
        'border-radius': '6px',
        'padding': '15px',
        'margin-bottom': '15px',
        'background-color': '#fefefe'
    })


def _create_table_content_display(table, raw_rows, columns):
    """Create the content display for table data"""
    # Try to use dataframe if available (for newly generated analysis)
    if hasattr(table, 'dataframe') and table.dataframe is not None:
        try:
            return html.Pre(
                table.dataframe.to_string(index=False, max_rows=20),
                style={
                    'background-color': '#f8f9fa',
                    'border': '1px solid #dee2e6',
                    'border-radius': '4px',
                    'padding': '10px',
                    'font-family': 'monospace',
                    'font-size': '11px',
                    'overflow-x': 'auto',
                    'white-space': 'pre',
                    'margin': '0'
                }
            )
        except:
            pass
    
    # Fallback: create table from raw data (for pre-existing analysis)
    if raw_rows:
        # Create HTML table
        table_rows = []
        
        # Add header if columns exist
        if columns and len(columns) > 0:
            header_cells = [html.Th(str(col), style={'border': '1px solid #ddd', 'padding': '8px', 'background-color': '#f5f5f5'}) for col in columns]
            table_rows.append(html.Tr(header_cells))
        
        # Add data rows (limit to first 20 for display)
        for i, row in enumerate(raw_rows[:20]):
            if isinstance(row, list):
                cells = [html.Td(str(cell), style={'border': '1px solid #ddd', 'padding': '8px'}) for cell in row]
                table_rows.append(html.Tr(cells))
        
        if len(raw_rows) > 20:
            table_rows.append(html.Tr([
                html.Td(f"... and {len(raw_rows) - 20} more rows", 
                       style={'border': '1px solid #ddd', 'padding': '8px', 'font-style': 'italic', 'color': '#6b7280'},
                       colSpan=len(columns) if columns else 1)
            ]))
        
        return html.Table(
            table_rows,
            style={
                'border-collapse': 'collapse',
                'width': '100%',
                'font-size': '11px',
                'max-height': '400px',
                'overflow': 'auto',
                'display': 'block'
            }
        )
    
    # If no data available
    return html.P("No table data available", style={'color': '#6b7280', 'font-style': 'italic'})


def create_chart_analysis_output(chart_data, nct_id, output_path):
    """
    Create HTML output for chart analysis results
    
    Args:
        chart_data: Chart analysis data dictionary
        nct_id: NCT ID for the study  
        output_path: Path where results were saved
        
    Returns:
        Dash HTML components for displaying chart analysis results
    """
    
    return html.Div([
        # Success header
        html.H4("✅ Chart Analysis Workflow Complete", 
                style={'color': '#8b5cf6', 'margin-bottom': '20px'}),
        
        # Summary section
        html.Div([
            html.H5("📊 Analysis Summary", 
                    style={'color': '#6b46c1', 'margin-bottom': '15px'}),
            html.P(f"📍 NCT ID: {nct_id}", 
                   style={'margin-bottom': '8px', 'font-weight': 'bold'}),
            html.P(f"💾 Results saved to: {output_path.split('/')[-1]}", 
                   style={'margin-bottom': '8px', 'color': '#10b981'}),
            html.P("Workflow completed successfully following the 2-step chart extraction and analysis process.", 
                   style={'color': '#6b7280', 'font-style': 'italic'})
        ], style={
            'background-color': '#f8fafc',
            'padding': '15px',
            'border-radius': '6px',
            'border': '1px solid #e2e8f0',
            'margin-bottom': '20px'
        }),
        
        # Chart data preview
        html.Details([
            html.Summary("📋 View Saved Chart Data", 
                        style={'cursor': 'pointer', 'font-weight': 'bold', 'color': '#8b5cf6'}),
            html.Div([
                html.Pre(
                    json.dumps(chart_data, indent=2)[:2000] + "..." if len(json.dumps(chart_data, indent=2)) > 2000 else json.dumps(chart_data, indent=2),
                    style={
                        'background-color': '#f3f4f6',
                        'padding': '15px',
                        'border-radius': '6px',
                        'font-family': 'monospace',
                        'font-size': '12px',
                        'white-space': 'pre-wrap',
                        'border': '1px solid #d1d5db',
                        'max-height': '400px',
                        'overflow-y': 'auto'
                    }
                )
            ], style={'margin-top': '10px'})
        ], style={'margin-bottom': '20px'}),
        
        # Process notes
        html.Div([
            html.H6("📝 Process Notes:", style={'color': '#374151', 'margin-bottom': '10px'}),
            html.Ul([
                html.Li("Step 1: Chart figures were extracted from the PDF using AI-assisted image processing"),
                html.Li("Step 2: Chart data was standardized into JSON format following the predefined schema"),
                html.Li("Step 3: Results were saved with NCT ID linking for future reference and analysis")
            ], style={'color': '#6b7280', 'line-height': '1.6'})
        ], style={
            'background-color': '#f9fafb',
            'padding': '15px',
            'border-radius': '6px',
            'border': '1px solid #e5e7eb'
        })
    ])


# Chart analysis helper functions
def _create_chart_workflow_instructions():
    """Create the chart analysis workflow instruction components"""
    return html.Div([
        html.H5("Chart Analysis Workflow", style={'color': '#8b5cf6', 'margin-bottom': '15px'}),
        html.P("This workflow helps extract and standardize chart data from research papers:", 
               style={'margin-bottom': '15px'}),
        html.Ol([
            html.Li("Upload your PDF to an AI service that can detect and crop chart figures"),
            html.Li("Use the provided prompt to get standardized JSON output for each chart"),
            html.Li("Paste the resulting JSON here to save it with proper NCT ID linking")
        ], style={'color': '#374151', 'line-height': '1.6'})
    ])
