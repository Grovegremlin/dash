"""
Layout components for MSC Clinical Trials Dashboard
"""
from dash import dcc, html, dash_table


def create_filter_controls(dropdown_options):
    """Create the filter controls section"""
    return html.Div([
        html.Div([
            html.Label("Cell Source:", style={'font-weight': 'bold', 'margin-bottom': '5px'}),
            dcc.Dropdown(
                id='cell-source-dropdown',
                options=dropdown_options['cell_source'],
                value=[],
                multi=True,
                placeholder="Select cell sources..."
            )
        ], style={'width': '18%', 'display': 'inline-block', 'margin-right': '2%'}),
        
        html.Div([
            html.Label("Therapeutic Area:", style={'font-weight': 'bold', 'margin-bottom': '5px'}),
            dcc.Dropdown(
                id='therapeutic-area-dropdown',
                options=dropdown_options['therapeutic_area'],
                value=[],
                multi=True,
                placeholder="Select therapeutic areas..."
            )
        ], style={'width': '18%', 'display': 'inline-block', 'margin-right': '2%'}),
        
        html.Div([
            html.Label("Region:", style={'font-weight': 'bold', 'margin-bottom': '5px'}),
            dcc.Dropdown(
                id='region-dropdown',
                options=dropdown_options['region'],
                value=[],
                multi=True,
                placeholder="Select regions..."
            )
        ], style={'width': '18%', 'display': 'inline-block', 'margin-right': '2%'}),
        
        html.Div([
            html.Label("Phase:", style={'font-weight': 'bold', 'margin-bottom': '5px'}),
            dcc.Dropdown(
                id='phase-dropdown',
                options=dropdown_options['phase'],
                value=[],
                multi=True,
                placeholder="Select phases..."
            )
        ], style={'width': '18%', 'display': 'inline-block', 'margin-right': '2%'}),
        
        html.Div([
            html.Label("Status:", style={'font-weight': 'bold', 'margin-bottom': '5px'}),
            dcc.Dropdown(
                id='status-dropdown',
                options=dropdown_options['status'],
                value=[],
                multi=True,
                placeholder="Select statuses..."
            )
        ], style={'width': '18%', 'display': 'inline-block'})
    ], style={'margin-bottom': '20px'})


def create_enrollment_filter():
    """Create the enrollment filter section"""
    return html.Div([
        html.Div([
            html.Label("Minimum Enrollment Count:", style={'font-weight': 'bold', 'margin-right': '10px'}),
            dcc.Input(id='min-enrollment-input', type='number', placeholder='Enter minimum enrollment', debounce=True, min=0, style={'width': '200px'}),
        ], style={'display': 'inline-block', 'margin-right': '30px'}),
        
        html.Div([
            html.Label("🏛️ Hone in on potential FDA trials:", style={'font-weight': 'bold', 'margin-right': '10px', 'color': '#e74c3c'}),
            dcc.Checklist(
                id='fda-toggle',
                options=[{'label': 'Apply FDA-focused criteria', 'value': 'fda_on'}],
                value=[],
                style={'display': 'inline-block'}
            ),
        ], style={'display': 'inline-block', 'margin-right': '30px'}),
        
        html.Div([
            html.Button('Apply Filters', id='apply-filters', n_clicks=0, 
                       style={'padding': '8px 16px', 'background-color': '#3498db', 'color': 'white', 
                              'border': 'none', 'border-radius': '4px', 'cursor': 'pointer'})
        ], style={'display': 'inline-block'})
    ], style={'text-align': 'center', 'margin-bottom': '20px'})


def create_chart_section(chart_id, title, width='100%'):
    """Create a standardized chart section"""
    return html.Div([
        html.H2(title, style={'text-align': 'center', 'color': '#2c3e50'}),
        dcc.Graph(id=chart_id)
    ], style={'margin-bottom': '40px', 'width': width})


def create_dual_chart_section(chart1_id, chart1_title, chart2_id, chart2_title):
    """Create a section with two charts side by side"""
    return html.Div([
        html.Div([
            html.H2(chart1_title, style={'text-align': 'center', 'color': '#2c3e50'}),
            dcc.Graph(id=chart1_id)
        ], style={'width': '48%', 'display': 'inline-block'}),
        
        html.Div([
            html.H2(chart2_title, style={'text-align': 'center', 'color': '#2c3e50'}),
            dcc.Graph(id=chart2_id)
        ], style={'width': '48%', 'display': 'inline-block', 'margin-left': '4%'})
    ], style={'margin-bottom': '40px'})


def create_pdf_viewer_layout(trial_details_content, nct_id):
    """
    Creates a side-by-side layout for trial details, notes, and a PDF viewer.
    
    Args:
        trial_details_content: The HTML components for the trial details.
        nct_id: The NCT ID for unique component IDs.
        
    Returns:
        html.Div: The side-by-side layout with notes section.
    """
    # Import here to avoid circular imports
    from notes_ui import create_notes_interface
    from notes_callbacks import load_existing_notes
    
    # Load existing notes for this trial
    existing_notes = load_existing_notes(nct_id)
    
    return html.Div([
        # Toggle buttons for PDF viewer and notes
        html.Div([
            html.Button([
                html.Span("📄", style={'margin-right': '8px'}),
                "Show PDF Viewer"
            ], 
            id={'type': 'toggle-pdf-viewer', 'index': nct_id},
            n_clicks=0,
            style={
                'background-color': '#3b82f6',
                'color': 'white',
                'padding': '10px 20px',
                'border': 'none',
                'border-radius': '8px',
                'cursor': 'pointer',
                'font-weight': '600',
                'margin-right': '15px',
                'margin-bottom': '15px',
                'transition': 'all 0.2s ease',
                'box-shadow': '0 2px 4px rgba(0, 0, 0, 0.1)'
            }),
            
            html.Button([
                html.Span("📝", style={'margin-right': '8px'}),
                "Show Notes"
            ], 
            id={'type': 'toggle-notes-section', 'index': nct_id},
            n_clicks=0,
            style={
                'background-color': '#10b981',
                'color': 'white',
                'padding': '10px 20px',
                'border': 'none',
                'border-radius': '8px',
                'cursor': 'pointer',
                'font-weight': '600',
                'margin-bottom': '15px',
                'transition': 'all 0.2s ease',
                'box-shadow': '0 2px 4px rgba(0, 0, 0, 0.1)'
            })
        ], style={'text-align': 'center'}),
        
        # Main content area
        html.Div([
            # Left side: Trial Details & Analysis Tools (always visible)
            html.Div([
                html.Div([
                    html.H3(f"📊 Trial Analysis Dashboard - {nct_id}", 
                           style={
                               'color': '#1f2937', 
                               'margin-bottom': '20px',
                               'font-weight': 'bold',
                               'border-bottom': '3px solid #3b82f6',
                               'padding-bottom': '10px'
                           }),
                    trial_details_content,
                    
                    # Notes section (toggleable)
                    html.Div([
                        create_notes_interface(nct_id, existing_notes)
                    ], style={
                        'display': 'none'  # Initially hidden
                    }, id={'type': 'notes-section-container', 'index': nct_id})
                    
                ], style={
                    'height': '100%',
                    'overflow-y': 'auto',
                    'padding-right': '15px',
                    'flex': '1',  # Allow to expand
                    'min-height': '0'  # Allow shrinking
                }, className='trial-details')
            ], style={
                'height': '90vh',
                'overflow': 'hidden',
                'width': '100%',  # Start with full width
                'display': 'flex',  # Use flexbox
                'flex-direction': 'column'  # Stack content vertically
            }, id={'type': 'trial-details-container', 'index': nct_id}),
            
            # Right side: PDF Viewer (toggleable)
            html.Div([
                html.Div([
                    html.H4("📄 PDF Document Viewer", style={
                        'color': '#1f2937', 
                        'margin-bottom': '15px',
                        'font-weight': 'bold'
                    }),
                    html.P("Upload a PDF file to view it alongside the trial analysis tools. The viewer supports zoom, navigation, and full browser PDF functionality.", 
                           style={
                               'color': '#6b7280',
                               'font-style': 'italic',
                               'margin-bottom': '15px',
                               'font-size': '14px',
                               'line-height': '1.5'
                           }),
                    
                    # Upload area with hover effects
                    dcc.Upload(
                        id={'type': 'pdf-viewer-upload', 'index': nct_id},
                        children=html.Div([
                            html.Div("📎", style={'font-size': '24px', 'margin-bottom': '8px'}),
                            html.Div(['Drag and Drop or ', 
                                     html.Span('Select PDF File', 
                                              style={'font-weight': 'bold', 'color': '#3b82f6'})
                                    ], style={'font-size': '16px'})
                        ], style={'text-align': 'center'}),
                        style={
                            'width': '100%',
                            'height': '80px',
                            'borderWidth': '2px',
                            'borderStyle': 'dashed',
                            'borderRadius': '12px',
                            'borderColor': '#d1d5db',
                            'textAlign': 'center',
                            'margin': '0 0 15px 0',
                            'background-color': '#f9fafb',
                            'cursor': 'pointer',
                            'transition': 'all 0.3s ease',
                            'display': 'flex',
                            'alignItems': 'center',
                            'justifyContent': 'center'
                        },
                        className='pdf-upload-area',
                        multiple=False,
                        accept='.pdf'
                    ),
                    
                    # Status display
                    html.Div(id={'type': 'pdf-viewer-status', 'index': nct_id}, 
                            style={'margin-bottom': '15px', 'text-align': 'center'}),
                    
                    # PDF viewer iframe with enhanced styling
                    html.Div([
                        html.Iframe(
                            id={'type': 'pdf-viewer-iframe', 'index': nct_id},
                            style={
                                'width': '100%', 
                                'height': '100%',  # Use 100% to fill available space
                                'min-height': '600px',  # Minimum height
                                'border': '2px solid #d1d5db',
                                'border-radius': '12px',
                                'background-color': '#ffffff',
                                'box-shadow': '0 4px 6px rgba(0, 0, 0, 0.1)'
                            },
                            title="PDF Viewer - Use browser controls for zoom and navigation"
                        )
                    ], style={
                        'position': 'relative',
                        'background-color': '#f3f4f6',
                        'border-radius': '12px',
                        'padding': '4px',
                        'flex': '1',  # Take remaining space
                        'min-height': '0'  # Allow shrinking
                    }, className='pdf-iframe-container')
                ], style={
                    'height': '100%',
                    'display': 'flex',
                    'flex-direction': 'column'
                })
            ], style={
                'height': '90vh',
                'display': 'none'  # Initially hidden
            }, id={'type': 'pdf-viewer-container', 'index': nct_id})
            
        ], id={'type': 'main-content-area', 'index': nct_id}, style={
            'display': 'flex', 
            'flex-direction': 'row', 
            'gap': '20px',
            'height': '90vh',
            'max-height': '90vh',
            'width': '100%'  # Ensure full width utilization
        })
        
    ], style={
        'margin-top': '20px',
        'height': '95vh',
        'max-height': '95vh',
        'width': '100%',
        'padding': '0 20px'  # Add padding instead of limiting width
    }, className='pdf-viewer-layout')


def create_references_section():
    """Create the references search section with sponsor filtering"""
    return html.Div([
        html.H2("Search References by Sponsor", 
                style={'text-align': 'center', 'color': '#2c3e50', 'margin-bottom': '20px'}),
        
        html.Div([
            html.Div([
                html.Label("Select Lead Sponsors:", style={'font-weight': 'bold', 'margin-bottom': '5px'}),
                dcc.Dropdown(
                    id='sponsor-dropdown',
                    options=[],  # Will be populated dynamically
                    value=[],
                    multi=True,
                    placeholder="Select lead sponsors to search references for...",
                    style={'margin-bottom': '15px'}
                )
            ], style={'width': '90%', 'margin': '0 auto', 'margin-bottom': '20px'}),
            
            html.Button('Search References', id='search-references-btn', n_clicks=0, 
                       style={'padding': '10px 20px', 'background-color': '#e74c3c', 'color': 'white', 
                              'border': 'none', 'border-radius': '4px', 'cursor': 'pointer', 
                              'font-size': '16px', 'margin-bottom': '20px'})
        ], style={'text-align': 'center'}),
        
        html.Div(id='references-output', style={'margin-top': '20px'})
    ], style={'margin-bottom': '40px'})


def create_main_layout(dropdown_options):
    """Create the main dashboard layout"""
    return html.Div([
        html.Div([
            html.H1("MSC Clinical Trials Dashboard", 
                    style={'text-align': 'center', 'color': '#2c3e50', 'margin-bottom': '30px'}),
            
            # Filter controls
            create_filter_controls(dropdown_options),
            
            # Enrollment filter
            create_enrollment_filter(),
            
            # Total trials display
            html.Div(id='total-trials-display', style={'text-align': 'center', 'color': '#34495e', 'margin-bottom': '30px'})
        ]),
        
        # Charts sections
        create_dual_chart_section('start-date-chart', 'Clinical Trials Start Date', 'completion-date-chart', 'Completed Clinical Trials Finish Date'),
        create_chart_section('therapeutic-area-chart', 'Trials by Therapeutic Area'),
        create_chart_section('geographic-chart', 'Geographic Distribution'),
        create_dual_chart_section('phase-chart', 'Phase Distribution', 'status-chart', 'Status Distribution'),
        create_dual_chart_section(
            'canonical-source-chart', 'Distribution Of Canonical Cell Sources',
            'donor-attributes-chart', 'Donor‑relationship attributes'),
        
        # Product Identification Chart
        html.Div(id='product-identification-container', style={'display': 'none'}, children=[
            create_chart_section('product-identification-chart', '% Trials with a Product Identified'),
            
            # New section for Product Analysis Breakdown with a checklist
            html.Div([
                html.H2('Product Analysis Breakdown', style={'text-align': 'center', 'color': '#2c3e50'}),
                dcc.Checklist(
                    id='remove-duplicates-checklist',
                    options=[{'label': 'Count unique products only', 'value': 'remove_duplicates'}],
                    value=[],
                    style={'text-align': 'center', 'margin-bottom': '10px'}
                ),
                dcc.Graph(id='product-analysis-breakdown-chart')
            ], style={'margin-bottom': '40px'}),
            

        ]),
        
        # References section
        create_references_section()
    ], id='main-app-container', className='scrollable-content')
