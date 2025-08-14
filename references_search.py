"""
References search functionality for MSC Clinical Trials Dashboard
Updated with two-tab layout for Research and Products sections
"""
import re
import json
import pandas as pd
from dash import html, dash_table, dcc
from preexisting_analysis_utils import get_preexisting_analyses_for_nct, format_dropdown_options
from layout_components import create_pdf_viewer_layout
from trial_selection_ui import create_selection_management_interface


def format_completion_date(completion_date):
    """Format completion date for display"""
    if completion_date is None:
        return "Not specified"
    
    try:
        # Handle pandas NaT or None
        if pd.isna(completion_date):
            return "Not specified"
        
        # If it's already a datetime object, format it
        if hasattr(completion_date, 'strftime'):
            return completion_date.strftime('%Y-%m-%d')
        
        # If it's a string, try to parse and format it
        if isinstance(completion_date, str):
            try:
                parsed_date = pd.to_datetime(completion_date)
                if pd.isna(parsed_date):
                    return "Not specified"
                return parsed_date.strftime('%Y-%m-%d')
            except:
                return completion_date  # Return as-is if can't parse
        
        return str(completion_date)
    except:
        return "Not specified"


def extract_donor_type(trial_data):
    """Extract donor type from trial data based on donor_* fields"""
    donor_fields = [
        'donor_autologous',
        'donor_allogeneic', 
        'donor_donor_derived',
        'donor_related_donor',
        'donor_family_donor',
        'donor_recipient_derived',
        'donor_haploidentical',
        'donor_mobilised'
    ]
    
    active_donors = []
    for field in donor_fields:
        if trial_data.get(field) is True:
            # Convert field name to readable format
            donor_type = field.replace('donor_', '').replace('_', ' ').title()
            active_donors.append(donor_type)
    
    if active_donors:
        return ', '.join(active_donors)
    else:
        return 'Not specified'


def extract_cell_source_safe(trial_data):
    """Safely extract cell source from trial data"""
    cell_source = trial_data.get('cellSource')
    
    # Handle different data types and null values
    if cell_source is None or cell_source == '' or pd.isna(cell_source):
        return 'Not specified'
    
    if cell_source == 'Unspecified':
        return 'Not specified'
    
    return str(cell_source)


def extract_doi(citation):
    """Extract DOI from citation string"""
    # Look for DOI patterns like "doi: 10.1016/j.trsl.2018.11.003" or "DOI: 10.1016/..."
    doi_pattern = r'doi:\s*([^\s,;]+)'
    match = re.search(doi_pattern, citation, re.IGNORECASE)
    if match:
        return match.group(1).strip()
    
    # Look for DOI patterns like "10.1016/j.trsl.2018.11.003" directly
    doi_pattern = r'\b(10\.\d{4,}/[^\s,;]+)'
    match = re.search(doi_pattern, citation)
    if match:
        return match.group(1).strip()
    
    return None


def get_trials_with_references(df_filtered):
    """Get all filtered trials with reference status information"""
    trials_info = []
    
    for _, row in df_filtered.iterrows():
        trial_data = row.to_dict()
        has_references = False
        reference_count = 0
        
        try:
            refs_module = row['referencesModule']
            
            # Check if trial has references
            if refs_module is not None:
                # Handle case where referencesModule might be a string
                if isinstance(refs_module, str):
                    refs_module = json.loads(refs_module)
                
                if isinstance(refs_module, dict) and 'references' in refs_module:
                    # Count non-background references
                    for ref in refs_module['references']:
                        if 'citation' in ref:
                            ref_type = ref.get('type', 'Unknown')
                            if ref_type.upper() != 'BACKGROUND':
                                reference_count += 1
                    
                    has_references = reference_count > 0
                    
        except (json.JSONDecodeError, TypeError, AttributeError) as e:
            print(f"Error processing references for {row.get('nctId', 'unknown')}: {e}")
        
        # Extract product identification information
        product_info = trial_data.get('productIdentification', {})
        if product_info is None:
            product_info = {}
        product_name = product_info.get('productName', 'Unknown')
        manufacturer = product_info.get('manufacturer', 'Unknown')
        certainty = product_info.get('certainty', None)
        
        # Extract donor type and cell source information
        donor_type = extract_donor_type(trial_data)
        cell_source = extract_cell_source_safe(trial_data)
        
        trials_info.append({
            'nctId': row['nctId'],
            'briefTitle': row.get('briefTitle', 'No title available'),
            'overallStatus': row.get('overallStatus', 'Unknown'),
            'enrollmentCount': row.get('enrollmentCount', 'Unknown'),
            'phases': row.get('phases', 'Unknown'),
            'country': row.get('country', 'Unknown'),
            'cellSource': cell_source,
            'donorType': donor_type,
            'therapeuticArea': row.get('therapeuticArea', 'Unknown'),
            'leadSponsorName': row.get('leadSponsorName', 'Unknown'),
            'completionDate': row.get('completionDate', None),
            'productName': product_name,
            'manufacturer': manufacturer,
            'certainty': certainty,
            'has_references': has_references,
            'reference_count': reference_count,
            'trial_data': trial_data
        })
    
    return trials_info


def search_references(df_filtered):
    """Search for references in filtered trials, excluding BACKGROUND reference types"""
    # Get records with non-null referencesModule
    df_with_refs = df_filtered[df_filtered['referencesModule'].notnull()]
    
    citations = []
    citation_id = 0
    
    for _, row in df_with_refs.iterrows():
        try:
            # referencesModule is already a dict, not a JSON string
            refs_module = row['referencesModule']
            trial_data = row.to_dict()  # Include complete trial data
            
            # Handle case where referencesModule might be a string (for backward compatibility)
            if isinstance(refs_module, str):
                refs_module = json.loads(refs_module)
            
            if isinstance(refs_module, dict) and 'references' in refs_module:
                for ref in refs_module['references']:
                    if 'citation' in ref:
                        ref_type = ref.get('type', 'Unknown')
                        # Filter out BACKGROUND reference types
                        if ref_type.upper() != 'BACKGROUND':
                            citations.append({
                                'id': citation_id,
                                'NCT ID': row['nctId'],
                                'Citation': ref['citation'],
                                'Type': ref_type,
                                'trial_data': trial_data  # Add complete trial data
                            })
                            citation_id += 1
        except (json.JSONDecodeError, TypeError, AttributeError) as e:
            # Debug: print which study failed
            print(f"Error processing references for {row.get('nctId', 'unknown')}: {e}")
            continue
    
    return citations


def get_trial_references(trial_data):
    """Get references for a specific trial"""
    citations = []
    citation_id = 0
    
    try:
        refs_module = trial_data.get('referencesModule')
        
        if refs_module is not None:
            # Handle case where referencesModule might be a string
            if isinstance(refs_module, str):
                refs_module = json.loads(refs_module)
            
            if isinstance(refs_module, dict) and 'references' in refs_module:
                for ref in refs_module['references']:
                    if 'citation' in ref:
                        ref_type = ref.get('type', 'Unknown')
                        # Filter out BACKGROUND reference types
                        if ref_type.upper() != 'BACKGROUND':
                            citations.append({
                                'id': citation_id,
                                'NCT ID': trial_data.get('nctId', 'Unknown'),
                                'Citation': ref['citation'],
                                'Type': ref_type,
                                'trial_data': trial_data
                            })
                            citation_id += 1
    except (json.JSONDecodeError, TypeError, AttributeError) as e:
        print(f"Error processing references for {trial_data.get('nctId', 'unknown')}: {e}")
    
    return citations


def format_trials_list(trials_info, show_selection_controls=True):
    """Format the trials list with reference indicators and selection controls"""
    if not trials_info:
        return html.Div([
            html.Div([
                html.H3("🔍 Search Results", style={
                    'color': '#1f2937', 
                    'text-align': 'center',
                    'margin-bottom': '15px',
                    'font-weight': 'bold'
                }),
                html.P("No trials found for the current filters.", style={
                    'text-align': 'center',
                    'color': '#6b7280',
                    'font-size': '16px'
                })
            ], style={
                'background-color': '#f8fafc',
                'padding': '40px',
                'border-radius': '8px',
                'border': '1px solid #e2e8f0',
                'text-align': 'center'
            })
        ])
    
    # Count trials with references
    trials_with_refs = len([t for t in trials_info if t['has_references']])
    
    # Create trial list items
    trial_items = []
    for i, trial in enumerate(trials_info):
        # Import notes manager to check for existing notes
        try:
            from notes_manager import notes_manager
            existing_notes = notes_manager.load_notes(trial['nctId'])
            has_notes = bool(existing_notes.get('notes_content', '').strip())
        except:
            has_notes = False
        
        # Reference indicator
        ref_indicator = "✅" if trial['has_references'] else "❌"
        ref_text = f"{trial['reference_count']} references" if trial['has_references'] else "No references"
        
        # Notes indicator
        notes_indicator = "📝" if has_notes else "📄"
        notes_text = "Has notes" if has_notes else "No notes"
        
        # Trial card
        trial_card = html.Div([
            html.Div([
                # Selection checkbox and header row
                html.Div([
                    # Checkbox for trial selection (if selection controls are enabled)
                    html.Div([
                        dcc.Checklist(
                            id={'type': 'trial-checkbox', 'index': trial['nctId']},
                            options=[{'label': '', 'value': trial['nctId']}],
                            value=[],  # Initially unchecked
                            style={'margin': '0'}
                        )
                    ], style={
                        'display': 'flex' if show_selection_controls else 'none',
                        'align-items': 'center',
                        'margin-right': '15px'
                    }),
                    
                    # Header with trial info and reference indicator
                    html.Div([
                        html.H4(f"{trial['nctId']}", style={
                            'color': '#1f2937', 
                            'margin': '0',
                            'font-weight': 'bold',
                            'font-size': '18px'
                        }),
                        html.Div([
                            html.Span(ref_indicator, style={
                                'font-size': '20px',
                                'margin-right': '8px'
                            }),
                            html.Span(ref_text, style={
                                'color': '#10b981' if trial['has_references'] else '#6b7280',
                                'font-weight': '600',
                                'font-size': '14px'
                            })
                        ], style={'display': 'flex', 'align-items': 'center'}),
                        
                        # Notes indicator
                        html.Div([
                            html.Span(notes_indicator, style={
                                'font-size': '16px',
                                'margin-right': '5px'
                            }),
                            html.Span(notes_text, style={
                                'color': '#3b82f6' if has_notes else '#9ca3af',
                                'font-weight': '500',
                                'font-size': '12px'
                            })
                        ], style={'display': 'flex', 'align-items': 'center', 'margin-top': '4px'})
                    ], style={
                        'display': 'flex', 
                        'justify-content': 'space-between', 
                        'align-items': 'center',
                        'flex-grow': '1'
                    })
                ], style={
                    'display': 'flex',
                    'align-items': 'center',
                    'margin-bottom': '10px'
                }),
                
                # Trial title
                html.H5(trial['briefTitle'], style={
                    'color': '#374151',
                    'margin-bottom': '12px',
                    'font-size': '16px',
                    'line-height': '1.4'
                }),
                
                # Trial details
                html.Div([
                    html.Div([
                        html.Span("Lead Sponsor: ", style={'font-weight': 'bold', 'color': '#6b7280'}),
                        html.Span(trial['leadSponsorName'], style={'color': '#374151'})
                    ], style={'margin-bottom': '4px'}),
                    
                    html.Div([
                        html.Span("Status: ", style={'font-weight': 'bold', 'color': '#6b7280'}),
                        html.Span(trial['overallStatus'], style={'color': '#374151'})
                    ], style={'margin-bottom': '4px'}),
                    
                    html.Div([
                        html.Span("Enrollment: ", style={'font-weight': 'bold', 'color': '#6b7280'}),
                        html.Span(str(trial['enrollmentCount']), style={'color': '#374151'})
                    ], style={'margin-bottom': '4px'}),
                    
                    html.Div([
                        html.Span("Phase: ", style={'font-weight': 'bold', 'color': '#6b7280'}),
                        html.Span(trial['phases'], style={'color': '#374151'})
                    ], style={'margin-bottom': '4px'}),
                    
                    html.Div([
                        html.Span("Completion Date: ", style={'font-weight': 'bold', 'color': '#6b7280'}),
                        html.Span(
                            format_completion_date(trial['completionDate']),
                            style={'color': '#374151'}
                        )
                    ], style={'margin-bottom': '4px'}),
                    
                    html.Div([
                        html.Span("Cell Source: ", style={'font-weight': 'bold', 'color': '#6b7280'}),
                        html.Span(trial['cellSource'], style={'color': '#374151'})
                    ], style={'margin-bottom': '4px'}),
                    
                    html.Div([
                        html.Span("Donor Type: ", style={'font-weight': 'bold', 'color': '#6b7280'}),
                        html.Span(trial['donorType'], style={'color': '#374151'})
                    ], style={'margin-bottom': '4px'}),
                    
                    html.Div([
                        html.Span("Therapeutic Area: ", style={'font-weight': 'bold', 'color': '#6b7280'}),
                        html.Span(trial['therapeuticArea'], style={'color': '#374151'})
                    ], style={'margin-bottom': '4px'}),
                    
                    # Product Information Section
                    html.Div([
                        html.Span("Product: ", style={'font-weight': 'bold', 'color': '#6b7280'}),
                        html.Span(trial['productName'], style={'color': '#374151'})
                    ], style={'margin-bottom': '4px'}),
                    
                    html.Div([
                        html.Span("Manufacturer: ", style={'font-weight': 'bold', 'color': '#6b7280'}),
                        html.Span(trial['manufacturer'], style={'color': '#374151'})
                    ], style={'margin-bottom': '4px'}),
                    
                    html.Div([
                        html.Span("Certainty: ", style={'font-weight': 'bold', 'color': '#6b7280'}),
                        html.Span(
                            f"{trial['certainty']:.2f}" if trial['certainty'] is not None else "N/A",
                            style={'color': '#374151'}
                        )
                    ], style={'margin-bottom': '8px'})
                ], style={'font-size': '14px'}),
                
                # Click button - different buttons for trials with and without references
                html.Div([
                    html.Button(
                        "View References & Analysis Tools",
                        id={'type': 'trial-button', 'index': trial['nctId']},
                        n_clicks=0,
                        style={
                            'background-color': '#3b82f6',
                            'color': 'white',
                            'padding': '10px 20px',
                            'border': 'none',
                            'border-radius': '6px',
                            'cursor': 'pointer',
                            'font-weight': '600',
                            'width': '100%',
                            'margin-bottom': '10px'
                        }
                    )
                ] if trial['has_references'] else [
                    html.Button(
                        "References & Analysis Tools",
                        id={'type': 'trial-button-no-refs', 'index': trial['nctId']},
                        n_clicks=0,
                        style={
                            'background-color': '#6b7280',
                            'color': 'white',
                            'padding': '10px 20px',
                            'border': 'none',
                            'border-radius': '6px',
                            'cursor': 'pointer',
                            'font-weight': '600',
                            'width': '100%',
                            'margin-bottom': '10px'
                        }
                    )
                ]),
                
                # Advanced Analysis button (for all trials)
                html.Div([
                    html.Button(
                        "Run Detailed Analysis",
                        id={'type': 'advanced-analysis-button', 'index': trial['nctId']},
                        n_clicks=0,
                        style={
                            'background-color': '#7c3aed',
                            'color': 'white',
                            'padding': '10px 20px',
                            'border': 'none',
                            'border-radius': '6px',
                            'cursor': 'pointer',
                            'font-weight': '600',
                            'width': '100%'
                        }
                    )
                ]),
                
                # Container for trial details (initially hidden)
                html.Div(
                    id={'type': 'trial-details', 'index': trial['nctId']},
                    style={'display': 'none', 'margin-top': '20px'}
                ),
                
                # Container for advanced analysis (initially hidden)
                html.Div(
                    id={'type': 'advanced-analysis-container', 'index': trial['nctId']},
                    style={'display': 'none', 'margin-top': '20px'}
                )
                
            ])
        ], style={
            'border': '1px solid' + (' #10b981' if trial['has_references'] else ' #d1d5db'),
            'background-color': '#ffffff' if trial['has_references'] else '#f9fafb',
            'padding': '20px',
            'margin': '15px 0',
            'border-radius': '8px',
            'box-shadow': '0 2px 4px rgba(0, 0, 0, 0.1)',
            'transition': 'box-shadow 0.2s ease-in-out'
        }, id={'type': 'trial-card', 'index': trial['nctId']})
        
        trial_items.append(trial_card)
    
    return html.Div([
        html.Div([
            html.H3(f"🔍 Clinical Trials ({len(trials_info)} total, {trials_with_refs} with references)", 
                    style={
                        'color': '#1f2937', 
                        'text-align': 'center', 
                        'margin-bottom': '15px',
                        'font-weight': 'bold',
                        'font-size': '24px'
                    }),
            html.P("Click on trials with ✅ to view their references and analysis tools. "
                   "Trials with ❌ do not have any references available.",
                   style={
                       'text-align': 'center',
                       'color': '#6b7280',
                       'margin-bottom': '20px',
                       'font-style': 'italic'
                   })
        ], style={
            'background-color': '#f8fafc',
            'padding': '20px',
            'border-radius': '8px',
            'margin-bottom': '20px',
            'border': '1px solid #e2e8f0'
        }),
        
        # Selection controls (only show if selection controls are enabled)
        html.Div([
            html.Div([
                html.Div([
                    html.H4("Trial Selection Controls", style={
                        'color': '#1f2937',
                        'margin': '0 0 10px 0',
                        'font-weight': 'bold',
                        'font-size': '18px'
                    }),
                    html.P("Use checkboxes to select trials, then use controls below to filter your selection.",
                           style={
                               'color': '#6b7280',
                               'margin': '0 0 15px 0',
                               'font-size': '14px'
                           })
                ], style={'margin-bottom': '15px'}),
                
                html.Div([
                    # Select All/None buttons
                    html.Div([
                        html.Button(
                            "Select All",
                            id='select-all-trials-btn',
                            n_clicks=0,
                            style={
                                'background-color': '#10b981',
                                'color': 'white',
                                'padding': '8px 16px',
                                'border': 'none',
                                'border-radius': '6px',
                                'cursor': 'pointer',
                                'font-weight': '600',
                                'margin-right': '10px'
                            }
                        ),
                        html.Button(
                            "Select None",
                            id='select-none-trials-btn',
                            n_clicks=0,
                            style={
                                'background-color': '#ef4444',
                                'color': 'white',
                                'padding': '8px 16px',
                                'border': 'none',
                                'border-radius': '6px',
                                'cursor': 'pointer',
                                'font-weight': '600',
                                'margin-right': '20px'
                            }
                        )
                    ], style={'display': 'inline-block', 'margin-right': '20px'}),
                    
                    # Hide/Show toggle
                    html.Div([
                        html.Button(
                            "Hide Non-Selected",
                            id='hide-non-selected-btn',
                            n_clicks=0,
                            style={
                                'background-color': '#3b82f6',
                                'color': 'white',
                                'padding': '8px 16px',
                                'border': 'none',
                                'border-radius': '6px',
                                'cursor': 'pointer',
                                'font-weight': '600'
                            }
                        ),
                        html.Span(id='selection-status', style={
                            'margin-left': '15px',
                            'color': '#6b7280',
                            'font-weight': '500'
                        })
                    ], style={'display': 'inline-block'})
                ], style={'display': 'flex', 'align-items': 'center', 'justify-content': 'center'})
            ], style={
                'background-color': '#f1f5f9',
                'padding': '20px',
                'border-radius': '8px',
                'border': '1px solid #cbd5e1',
                'margin-bottom': '20px'
            }),
            
            # Trial Selection Management Interface
            html.Div(id='trial-selection-management')
        ], style={'display': 'block' if show_selection_controls else 'none'}, id='trial-selection-controls'),
        
        html.Div(trial_items, style={
            'margin': '0 auto', 
            'width': '100%',
            'padding': '0 20px'  # Add some padding instead of limiting width
        }, id='trials-container')
    ])
def format_trial_details(trial_data):
    """Format the detailed view for a specific trial with its references and analysis tools"""
    # Get references for this trial
    citations = get_trial_references(trial_data)
    nct_id = trial_data.get('nctId', 'unknown')
    
    if not citations:
        no_refs_content = html.Div([
            html.P("No references found for this trial.", style={
                'text-align': 'center',
                'color': '#6b7280',
                'font-style': 'italic',
                'margin': '20px 0'
            })
        ])
        # Still show PDF viewer even if no references
        return create_pdf_viewer_layout(no_refs_content, nct_id)
    
    # Create detailed view similar to the original format_references_output
    citation_items = []
    for citation in citations:
        doi = extract_doi(citation['Citation'])
        nct_id = citation['NCT ID']
        
        # Get pre-existing analyses for this NCT ID
        preexisting_analyses = get_preexisting_analyses_for_nct(nct_id)
        
        # Format dropdown options
        assertions_options = format_dropdown_options(preexisting_analyses['assertions'])
        stats_options = format_dropdown_options(preexisting_analyses['stats_extraction'])
        chart_options = format_dropdown_options(preexisting_analyses['chart_analysis'])
        
        citation_items.append(
            html.Div([
                # Trial header with card-like styling
                html.Div([
                    html.H4(f"Reference #{citation['id'] + 1}: {citation['NCT ID']}", 
                           style={
                               'color': '#1f2937', 
                               'margin': '0 0 8px 0',
                               'font-weight': 'bold',
                               'font-size': '18px'
                           }),
                    html.Div(f"Reference Type: {citation['Type']}", 
                            style={
                                'color': '#6b7280',
                                'font-size': '14px',
                                'font-weight': '500',
                                'background-color': '#e5e7eb',
                                'padding': '4px 8px',
                                'border-radius': '4px',
                                'display': 'inline-block',
                                'margin-bottom': '10px'
                            })
                ], style={
                    'border-bottom': '2px solid #e5e7eb',
                    'padding-bottom': '12px',
                    'margin-bottom': '15px'
                }),
                
                # Citation content section
                html.Div([
                    html.Label("Citation:", style={
                        'font-weight': 'bold', 
                        'color': '#374151',
                        'display': 'block',
                        'margin-bottom': '8px'
                    }),
                    html.Button(
                        citation['Citation'],
                        id={'type': 'citation-button', 'index': citation['id']},
                        n_clicks=0,
                        style={
                            'background': '#f3f4f6',
                            'border': '1px solid #d1d5db',
                            'text-align': 'left',
                            'color': '#3b82f6',
                            'text-decoration': 'none',
                            'cursor': 'pointer',
                            'padding': '12px',
                            'font-size': '13px',
                            'width': '100%',
                            'border-radius': '6px',
                            'line-height': '1.4'
                        }
                    ),
                    html.Div(f"DOI: {doi if doi else 'Not found'}", 
                            style={
                                'font-size': '12px', 
                                'color': '#6b7280', 
                                'margin-top': '8px',
                                'font-style': 'italic'
                            })
                ], style={'margin-bottom': '20px'}),
                
                # Two-tab structure for trial analysis
                html.Div([
                    html.Hr(style={'margin': '20px 0', 'border': '1px solid #e5e7eb'}),
                    
                    # Tab navigation
                    html.Div([
                        html.Button("Research", 
                                   id={'type': 'research-tab-button', 'index': citation['id']},
                                   n_clicks=0,
                                   style={
                                       'background-color': '#3b82f6',
                                       'color': 'white',
                                       'padding': '10px 20px',
                                       'border': 'none',
                                       'border-radius': '6px 6px 0 0',
                                       'cursor': 'pointer',
                                       'margin-right': '2px',
                                       'font-weight': '600'
                                   }),
                        html.Button("Products", 
                                   id={'type': 'products-tab-button', 'index': citation['id']},
                                   n_clicks=0,
                                   style={
                                       'background-color': '#e5e7eb',
                                       'color': '#6b7280',
                                       'padding': '10px 20px',
                                       'border': 'none',
                                       'border-radius': '6px 6px 0 0',
                                       'cursor': 'pointer',
                                       'font-weight': '600'
                                   })
                    ], style={'margin-bottom': '0'}),
                    
                    # Research tab content (default visible)
                    html.Div([
                        html.Div([
                            html.H5("📄 Academic Research Tools", style={
                                'color': '#3b82f6', 
                                'margin-bottom': '15px',
                                'font-weight': '600'
                            }),
                            
                            # Pre-existing Analysis Section
                            html.Div([
                                html.H6("🔄 Use Pre-existing Analysis", style={
                                    'color': '#059669', 
                                    'margin-bottom': '10px',
                                    'font-weight': '600'
                                }),
                                html.P("Select from previously generated analysis files for this trial:", 
                                       style={
                                           'color': '#6b7280',
                                           'font-style': 'italic',
                                           'margin-bottom': '12px',
                                           'font-size': '14px'
                                       }),
                                
                                # Assertions dropdown
                                html.Div([
                                    html.Label("Assertions Analysis:", style={
                                        'font-weight': 'bold', 
                                        'color': '#374151',
                                        'display': 'block',
                                        'margin-bottom': '5px'
                                    }),
                                    dcc.Dropdown(
                                        id={'type': 'preexisting-assertions-dropdown', 'index': citation['id']},
                                        options=assertions_options,
                                        placeholder="Select pre-existing assertions analysis..." if assertions_options else "No assertions analysis available",
                                        disabled=len(assertions_options) == 0,
                                        style={'margin-bottom': '10px'}
                                    )
                                ]),
                                
                                # Stats extraction dropdown
                                html.Div([
                                    html.Label("Stats Extraction:", style={
                                        'font-weight': 'bold', 
                                        'color': '#374151',
                                        'display': 'block',
                                        'margin-bottom': '5px'
                                    }),
                                    dcc.Dropdown(
                                        id={'type': 'preexisting-stats-dropdown', 'index': citation['id']},
                                        options=stats_options,
                                        placeholder="Select pre-existing stats extraction..." if stats_options else "No stats extraction available",
                                        disabled=len(stats_options) == 0,
                                        style={'margin-bottom': '10px'}
                                    )
                                ]),
                                
                                # Chart analysis dropdown (multi-select)
                                html.Div([
                                    html.Label("Chart Analysis:", style={
                                        'font-weight': 'bold', 
                                        'color': '#374151',
                                        'display': 'block',
                                        'margin-bottom': '5px'
                                    }),
                                    dcc.Dropdown(
                                        id={'type': 'preexisting-chart-dropdown', 'index': citation['id']},
                                        options=chart_options,
                                        placeholder="Select pre-existing chart analysis..." if chart_options else "No chart analysis available",
                                        disabled=len(chart_options) == 0,
                                        multi=True,
                                        style={
                                            'margin-bottom': '10px',
                                            'min-height': '40px'  # Allow for taller dropdown options
                                        },
                                        optionHeight=80  # Allow more height for each option to display longer text
                                    )
                                ]),
                                
                                # Load button for pre-existing analysis
                                html.Button(
                                    'Load Pre-existing Analysis',
                                    id={'type': 'load-preexisting-button', 'index': citation['id']},
                                    n_clicks=0,
                                    style={
                                        'background-color': '#059669',
                                        'color': 'white',
                                        'padding': '10px 20px',
                                        'border': 'none',
                                        'border-radius': '6px',
                                        'cursor': 'pointer',
                                        'font-weight': '600',
                                        'margin-bottom': '15px'
                                    }
                                ),
                                
                                # Status display for pre-existing analysis loading
                                html.Div(id={'type': 'preexisting-status', 'index': citation['id']}, 
                                        style={'margin-bottom': '15px', 'text-align': 'center'}),
                                
                                # Output display for pre-existing analysis results
                                html.Div(id={'type': 'preexisting-analysis-output', 'index': citation['id']}, 
                                        style={
                                            'margin-top': '15px',
                                            'display': 'block',
                                            'visibility': 'visible',
                                            'min-height': '20px'
                                        })
                                
                            ], style={
                                'margin-bottom': '20px',
                                'padding': '15px',
                                'background-color': '#f0fdf4',
                                'border-radius': '6px',
                                'border': '1px solid #bbf7d0'
                            }),
                            
                            # Standalone Analysis Actions Section
                            html.Div([
                                html.H6("🎯 Analysis Actions", style={
                                    'color': '#1f2937', 
                                    'margin-bottom': '15px',
                                    'font-weight': '600'
                                }),
                                
                                html.P("Choose what you want to do:", 
                                       style={
                                           'color': '#6b7280',
                                           'font-style': 'italic',
                                           'margin-bottom': '15px',
                                           'font-size': '14px'
                                       }),
                                
                                # Action selection dropdown
                                dcc.Dropdown(
                                    id={'type': 'standalone-action-dropdown', 'index': citation['id']},
                                    options=[
                                        {'label': '🧪 Test Assertions Against Data', 'value': 'test_assertions'},
                                        {'label': '🤖 Custom Prompt', 'value': 'custom_prompt'},
                                        {'label': '📤 Upload New PDF for Analysis', 'value': 'upload_pdf'},
                                        {'label': '📋 Generate Concise Summary', 'value': 'generate_summary'}
                                    ],
                                    placeholder="Select an action...",
                                    style={'margin-bottom': '20px'}
                                ),
                                
                                # Content area that will be dynamically populated based on dropdown selection
                                html.Div(id={'type': 'standalone-action-content', 'index': citation['id']}, 
                                        style={'display': 'none'})
                                
                            ], style={
                                'margin-bottom': '20px',
                                'padding': '20px',
                                'background-color': '#f9fafb',
                                'border-radius': '8px',
                                'border': '1px solid #e5e7eb'
                            }),
                            
                        ])
                    ], id={'type': 'research-tab-content', 'index': citation['id']}, 
                       style={'display': 'block', 'padding': '20px', 'background-color': '#ffffff', 
                              'border': '1px solid #d1d5db', 'border-top': 'none', 'border-radius': '0 0 6px 6px'}),
                    
                    # Products tab content (initially hidden)
                    html.Div([
                        html.Div([
                            # Disclaimer
                            html.Div([
                                html.P("⚠️ Commercial Disclaimer: Some trials may lack identifiable proprietary products. "
                                      "The analysis below attempts to identify commercial products and regulatory status "
                                      "where possible.", 
                                      style={
                                          'color': '#92400e',
                                          'font-style': 'italic',
                                          'margin': '0',
                                          'padding': '10px',
                                          'background-color': '#fef3c7',
                                          'border': '1px solid #f59e0b',
                                          'border-radius': '4px'
                                      })
                            ], style={'margin-bottom': '20px'}),
                            
                            # Product Identification Section
                            html.Div([
                                html.H5("🔍 Product Identification", style={
                                    'color': '#3b82f6', 
                                    'margin-bottom': '10px',
                                    'font-weight': '600'
                                }),
                                html.Button(
                                    'Identify Product',
                                    id={'type': 'product-id-button', 'index': citation['id']},
                                    n_clicks=0,
                                    style={
                                        'background-color': '#3b82f6',
                                        'color': 'white',
                                        'padding': '10px 18px',
                                        'border': 'none',
                                        'border-radius': '6px',
                                        'cursor': 'pointer',
                                        'margin-bottom': '12px',
                                        'font-weight': '500',
                                        'transition': 'background-color 0.2s'
                                    }
                                ),
                                html.Div(
                                    id={'type': 'product-id-output', 'index': citation['id']},
                                    style={
                                        'margin-top': '10px', 
                                        'padding': '15px', 
                                        'border': '1px solid #d1d5db', 
                                        'border-radius': '6px', 
                                        'background-color': '#f9fafb', 
                                        'display': 'none'
                                    }
                                )
                            ], style={
                                'margin-bottom': '20px',
                                'padding': '15px',
                                'background-color': '#f8fafc',
                                'border-radius': '6px',
                                'border': '1px solid #e2e8f0'
                            }),
                            
                            # Regulatory Analysis Section
                            html.Div([
                                html.H5("📋 Regulatory Analysis", style={
                                    'color': '#f59e0b', 
                                    'margin-bottom': '10px',
                                    'font-weight': '600'
                                }),
                                html.Div([
                                    html.Label("Paste Product Info JSON:", style={
                                        'font-weight': 'bold', 
                                        'margin-bottom': '8px',
                                        'display': 'block',
                                        'color': '#374151'
                                    }),
                                    dcc.Textarea(
                                        id={'type': 'product-info-input', 'index': citation['id']},
                                        placeholder='Paste the JSON output from Product Identification here...',
                                        style={
                                            'width': '100%',
                                            'height': '100px',
                                            'margin-bottom': '12px',
                                            'border': '1px solid #d1d5db',
                                            'border-radius': '6px',
                                            'padding': '10px',
                                            'font-family': 'monospace',
                                            'resize': 'vertical'
                                        }
                                    ),
                                    html.Button(
                                        'Analyze Regulatory Status',
                                        id={'type': 'regulatory-button', 'index': citation['id']},
                                        n_clicks=0,
                                        style={
                                            'background-color': '#f59e0b',
                                            'color': 'white',
                                            'padding': '10px 18px',
                                            'border': 'none',
                                            'border-radius': '6px',
                                            'cursor': 'pointer',
                                            'margin-bottom': '12px',
                                            'margin-right': '10px',
                                            'font-weight': '500'
                                        }
                                    ),
                                    html.Div(
                                        id={'type': 'regulatory-output', 'index': citation['id']},
                                        style={
                                            'margin-top': '10px', 
                                            'padding': '15px', 
                                            'border': '1px solid #d1d5db', 
                                            'border-radius': '6px', 
                                            'background-color': '#f9fafb', 
                                            'display': 'none'
                                        }
                                    )
                                ])
                            ], style={
                                'padding': '15px',
                                'background-color': '#fffbeb',
                                'border-radius': '6px',
                                'border': '1px solid #fed7aa',
                                'margin-bottom': '20px'
                            }),
                            
                            # Regulatory Review Section
                            html.Div([
                                html.H5("🏛️ Regulatory Review Analysis", style={
                                    'color': '#7c3aed', 
                                    'margin-bottom': '10px',
                                    'font-weight': '600'
                                }),
                                html.Div([
                                    html.Label("Analysis Verbosity:", style={
                                        'font-weight': 'bold', 
                                        'margin-bottom': '8px',
                                        'display': 'block',
                                        'color': '#374151'
                                    }),
                                    dcc.Dropdown(
                                        id={'type': 'verbosity-dropdown', 'index': citation['id']},
                                        options=[
                                            {'label': 'Concise (≤80 words TL;DR, 3-4 table rows)', 'value': 'concise'},
                                            {'label': 'Medium (≤120 words TL;DR, 4-6 table rows)', 'value': 'medium'},
                                            {'label': 'Comprehensive (≤200 words TL;DR, 6-8 table rows)', 'value': 'comprehensive'}
                                        ],
                                        value='medium',
                                        style={
                                            'margin-bottom': '12px'
                                        }
                                    ),
                                    html.Button(
                                        'Generate Regulatory Review',
                                        id={'type': 'regulatory-review-button', 'index': citation['id']},
                                        n_clicks=0,
                                        style={
                                            'background-color': '#7c3aed',
                                            'color': 'white',
                                            'padding': '10px 18px',
                                            'border': 'none',
                                            'border-radius': '6px',
                                            'cursor': 'pointer',
                                            'margin-bottom': '12px',
                                            'font-weight': '500'
                                        }
                                    ),
                                    html.Div(
                                        id={'type': 'regulatory-review-output', 'index': citation['id']},
                                        style={
                                            'margin-top': '10px', 
                                            'padding': '15px', 
                                            'border': '1px solid #d1d5db', 
                                            'border-radius': '6px', 
                                            'background-color': '#f9fafb', 
                                            'display': 'none'
                                        }
                                    )
                                ])
                            ], style={
                                'padding': '15px',
                                'background-color': '#faf5ff',
                                'border-radius': '6px',
                                'border': '1px solid #c4b5fd'
                            })
                        ])
                    ], id={'type': 'products-tab-content', 'index': citation['id']}, 
                       style={'display': 'none', 'padding': '20px', 'background-color': '#ffffff', 
                              'border': '1px solid #d1d5db', 'border-top': 'none', 'border-radius': '0 0 6px 6px'})
                ], style={
                    'background-color': '#f8fafc', 
                    'border-radius': '8px', 
                    'margin-top': '15px',
                    'border': '1px solid #e2e8f0'
                }),
                
                # Container for Sci-Hub link and upload component (initially hidden)
                html.Div(
                    id={'type': 'citation-details', 'index': citation['id']},
                    style={'display': 'none'}
                )
            ], style={
                'border': '1px solid #d1d5db',
                'padding': '20px',
                'margin': '15px 0',
                'border-radius': '8px',
                'background-color': '#ffffff' if citation['id'] % 2 == 0 else '#f8fafc',
                'box-shadow': '0 2px 4px rgba(0, 0, 0, 0.1)',
                'transition': 'box-shadow 0.2s ease-in-out'
            })
        )
    
    # Create the trial details content for the left side of the PDF viewer layout
    trial_details_content = html.Div([
        html.Hr(style={'margin': '20px 0', 'border': '2px solid #e5e7eb'}),
        html.H4(f"📚 References for {citations[0]['NCT ID']} ({len(citations)} found)", 
                style={
                    'color': '#1f2937', 
                    'margin-bottom': '20px',
                    'font-weight': 'bold'
                }),
        html.Div(citation_items)
    ])
    
    # Use the new PDF viewer layout
    return create_pdf_viewer_layout(trial_details_content, nct_id)


def format_trial_details_no_refs(trial_data):
    """Format the detailed view for a trial without references but with analysis tools"""
    nct_id = trial_data.get('nctId', 'unknown')
    
    # Get pre-existing analyses for this NCT ID
    preexisting_analyses = get_preexisting_analyses_for_nct(nct_id)
    
    # Format dropdown options
    assertions_options = format_dropdown_options(preexisting_analyses['assertions'])
    stats_options = format_dropdown_options(preexisting_analyses['stats_extraction'])
    chart_options = format_dropdown_options(preexisting_analyses['chart_analysis'])
    
    # Create a citation ID for this trial (using 0 since there's only one interface)
    citation_id = 0
    
    trial_details_content = html.Div([
        html.H3(f"References & Analysis Tools for {nct_id}", 
                style={
                    'color': '#1f2937', 
                    'margin-bottom': '20px',
                    'font-weight': 'bold'
                }),
        
        # Single citation-like item for no references
        html.Div([
            # Trial header with card-like styling
            html.Div([
                html.H4(f"Trial: {nct_id}", 
                       style={
                           'color': '#1f2937', 
                           'margin': '0 0 8px 0',
                           'font-weight': 'bold',
                           'font-size': '18px'
                       }),
                html.Div("No published references available", 
                        style={
                            'color': '#6b7280',
                            'font-size': '14px',
                            'font-weight': '500',
                            'background-color': '#fef3c7',
                            'padding': '4px 8px',
                            'border-radius': '4px',
                            'display': 'inline-block',
                            'margin-bottom': '10px'
                        })
            ], style={
                'border-bottom': '2px solid #e5e7eb',
                'padding-bottom': '12px',
                'margin-bottom': '15px'
            }),
            
            # Citation placeholder section
            html.Div([
                html.Label("Citation:", style={
                    'font-weight': 'bold', 
                    'color': '#374151',
                    'display': 'block',
                    'margin-bottom': '8px'
                }),
                html.Div([
                    html.P("No published references found for this trial.", style={
                        'color': '#6b7280',
                        'font-style': 'italic',
                        'margin': '0',
                        'padding': '12px',
                        'background-color': '#f9fafb',
                        'border': '1px solid #e5e7eb',
                        'border-radius': '6px'
                    }),
                    html.P("You may manually add reference URLs or uploaded PDFs for analysis using the tools below.", style={
                        'color': '#374151',
                        'font-size': '13px',
                        'margin': '8px 0 0 0'
                    })
                ])
            ], style={'margin-bottom': '20px'}),
            
            # Two-tab structure for trial analysis (same as with references)
            html.Div([
                html.Hr(style={'margin': '20px 0', 'border': '1px solid #e5e7eb'}),
                
                # Tab navigation
                html.Div([
                    html.Button("Research", 
                               id={'type': 'research-tab-button', 'index': citation_id},
                               n_clicks=0,
                               style={
                                   'background-color': '#3b82f6',
                                   'color': 'white',
                                   'padding': '10px 20px',
                                   'border': 'none',
                                   'border-radius': '6px 6px 0 0',
                                   'cursor': 'pointer',
                                   'margin-right': '2px',
                                   'font-weight': '600'
                               }),
                    html.Button("Products", 
                               id={'type': 'products-tab-button', 'index': citation_id},
                               n_clicks=0,
                               style={
                                   'background-color': '#e5e7eb',
                                   'color': '#6b7280',
                                   'padding': '10px 20px',
                                   'border': 'none',
                                   'border-radius': '6px 6px 0 0',
                                   'cursor': 'pointer',
                                   'font-weight': '600'
                               })
                ], style={'margin-bottom': '0'}),
                
                # Research tab content (default visible)
                html.Div([
                    html.Div([
                        html.H5("📄 Academic Research Tools", style={
                            'color': '#3b82f6', 
                            'margin-bottom': '15px',
                            'font-weight': '600'
                        }),
                        
                        # Pre-existing Analysis Section
                        html.Div([
                            html.H6("🔄 Use Pre-existing Analysis", style={
                                'color': '#059669', 
                                'margin-bottom': '10px',
                                'font-weight': '600'
                            }),
                            html.P("Select from previously generated analysis files for this trial:", 
                                   style={
                                       'color': '#6b7280',
                                       'font-style': 'italic',
                                       'margin-bottom': '12px',
                                       'font-size': '14px'
                                   }),
                            
                            # Assertions dropdown
                            html.Div([
                                html.Label("Assertions Analysis:", style={
                                    'font-weight': 'bold', 
                                    'color': '#374151',
                                    'display': 'block',
                                    'margin-bottom': '5px'
                                }),
                                dcc.Dropdown(
                                    id={'type': 'preexisting-assertions-dropdown', 'index': citation_id},
                                    options=assertions_options,
                                    placeholder="Select pre-existing assertions analysis..." if assertions_options else "No assertions analysis available",
                                    disabled=len(assertions_options) == 0,
                                    style={'margin-bottom': '10px'}
                                )
                            ]),
                            
                            # Stats extraction dropdown
                            html.Div([
                                html.Label("Stats Extraction:", style={
                                    'font-weight': 'bold', 
                                    'color': '#374151',
                                    'display': 'block',
                                    'margin-bottom': '5px'
                                }),
                                dcc.Dropdown(
                                    id={'type': 'preexisting-stats-dropdown', 'index': citation_id},
                                    options=stats_options,
                                    placeholder="Select pre-existing stats extraction..." if stats_options else "No stats extraction available",
                                    disabled=len(stats_options) == 0,
                                    style={'margin-bottom': '10px'}
                                )
                            ]),
                            
                            # Chart analysis dropdown (multi-select)
                            html.Div([
                                html.Label("Chart Analysis:", style={
                                    'font-weight': 'bold', 
                                    'color': '#374151',
                                    'display': 'block',
                                    'margin-bottom': '5px'
                                }),
                                dcc.Dropdown(
                                    id={'type': 'preexisting-chart-dropdown', 'index': citation_id},
                                    options=chart_options,
                                    placeholder="Select pre-existing chart analysis..." if chart_options else "No chart analysis available",
                                    disabled=len(chart_options) == 0,
                                    multi=True,
                                    style={
                                        'margin-bottom': '10px',
                                        'min-height': '40px'
                                    },
                                    optionHeight=80
                                )
                            ]),
                            
                            # Load button for pre-existing analysis
                            html.Button(
                                'Load Pre-existing Analysis',
                                id={'type': 'load-preexisting-button', 'index': citation_id},
                                n_clicks=0,
                                style={
                                    'background-color': '#059669',
                                    'color': 'white',
                                    'padding': '10px 20px',
                                    'border': 'none',
                                    'border-radius': '6px',
                                    'cursor': 'pointer',
                                    'font-weight': '600',
                                    'margin-bottom': '15px'
                                }
                            ),
                            
                            # Status display for pre-existing analysis loading
                            html.Div(id={'type': 'preexisting-status', 'index': citation_id}, 
                                    style={'margin-bottom': '15px', 'text-align': 'center'}),
                            
                            # Output display for pre-existing analysis results
                            html.Div(id={'type': 'preexisting-analysis-output', 'index': citation_id}, 
                                    style={
                                        'margin-top': '15px',
                                        'display': 'block',
                                        'visibility': 'visible',
                                        'min-height': '20px'
                                    })
                            
                        ], style={
                            'margin-bottom': '20px',
                            'padding': '15px',
                            'background-color': '#f0fdf4',
                            'border-radius': '6px',
                            'border': '1px solid #bbf7d0'
                        }),
                        
                        # Standalone Analysis Actions Section
                        html.Div([
                            html.H6("🎯 Analysis Actions", style={
                                'color': '#1f2937', 
                                'margin-bottom': '15px',
                                'font-weight': '600'
                            }),
                            
                            html.P("Choose what you want to do:", 
                                   style={
                                       'color': '#6b7280',
                                       'font-style': 'italic',
                                       'margin-bottom': '15px',
                                       'font-size': '14px'
                                   }),
                            
                            # Action selection dropdown
                            dcc.Dropdown(
                                id={'type': 'standalone-action-dropdown', 'index': citation_id},
                                options=[
                                    {'label': '🧪 Test Assertions Against Data', 'value': 'test_assertions'},
                                    {'label': '🤖 Custom Prompt', 'value': 'custom_prompt'},
                                    {'label': '📤 Upload New PDF for Analysis', 'value': 'upload_pdf'},
                                    {'label': '📋 Generate Concise Summary', 'value': 'generate_summary'}
                                ],
                                placeholder="Select an action...",
                                style={'margin-bottom': '20px'}
                            ),
                            
                            # Content area that will be dynamically populated based on dropdown selection
                            html.Div(id={'type': 'standalone-action-content', 'index': citation_id}, 
                                    style={'display': 'none'})
                            
                        ], style={
                            'margin-bottom': '20px',
                            'padding': '20px',
                            'background-color': '#f9fafb',
                            'border-radius': '8px',
                            'border': '1px solid #e5e7eb'
                        }),
                        
                    ])
                ], id={'type': 'research-tab-content', 'index': citation_id}, 
                   style={'display': 'block', 'padding': '20px', 'background-color': '#ffffff', 
                          'border': '1px solid #d1d5db', 'border-top': 'none', 'border-radius': '0 0 6px 6px'}),
                
                # Products tab content (initially hidden) - Same as original
                html.Div([
                    html.Div([
                        # Disclaimer
                        html.Div([
                            html.P("⚠️ Commercial Disclaimer: Some trials may lack identifiable proprietary products. "
                                  "The analysis below attempts to identify commercial products and regulatory status "
                                  "where possible.", 
                                  style={
                                      'color': '#92400e',
                                      'font-style': 'italic',
                                      'margin': '0',
                                      'padding': '10px',
                                      'background-color': '#fef3c7',
                                      'border': '1px solid #f59e0b',
                                      'border-radius': '4px'
                                  })
                        ], style={'margin-bottom': '20px'}),
                        
                        # Product Identification Section
                        html.Div([
                            html.H5("🔍 Product Identification", style={
                                'color': '#3b82f6', 
                                'margin-bottom': '10px',
                                'font-weight': '600'
                            }),
                            html.Button(
                                'Identify Product',
                                id={'type': 'product-id-button', 'index': citation_id},
                                n_clicks=0,
                                style={
                                    'background-color': '#3b82f6',
                                    'color': 'white',
                                    'padding': '10px 18px',
                                    'border': 'none',
                                    'border-radius': '6px',
                                    'cursor': 'pointer',
                                    'margin-bottom': '12px',
                                    'font-weight': '500',
                                    'transition': 'background-color 0.2s'
                                }
                            ),
                            html.Div(
                                id={'type': 'product-id-output', 'index': citation_id},
                                style={
                                    'margin-top': '10px', 
                                    'padding': '15px', 
                                    'border': '1px solid #d1d5db', 
                                    'border-radius': '6px', 
                                    'background-color': '#f9fafb', 
                                    'display': 'none'
                                }
                            )
                        ], style={
                            'margin-bottom': '20px',
                            'padding': '15px',
                            'background-color': '#f8fafc',
                            'border-radius': '6px',
                            'border': '1px solid #e2e8f0'
                        }),
                        
                        # Regulatory Analysis Section
                        html.Div([
                            html.H5("📋 Regulatory Analysis", style={
                                'color': '#f59e0b', 
                                'margin-bottom': '10px',
                                'font-weight': '600'
                            }),
                            html.Div([
                                html.Label("Paste Product Info JSON:", style={
                                    'font-weight': 'bold', 
                                    'margin-bottom': '8px',
                                    'display': 'block',
                                    'color': '#374151'
                                }),
                                dcc.Textarea(
                                    id={'type': 'product-info-input', 'index': citation_id},
                                    placeholder='Paste the JSON output from Product Identification here...',
                                    style={
                                        'width': '100%',
                                        'height': '100px',
                                        'margin-bottom': '12px',
                                        'border': '1px solid #d1d5db',
                                        'border-radius': '6px',
                                        'padding': '10px',
                                        'font-family': 'monospace',
                                        'resize': 'vertical'
                                    }
                                ),
                                html.Button(
                                    'Analyze Regulatory Status',
                                    id={'type': 'regulatory-button', 'index': citation_id},
                                    n_clicks=0,
                                    style={
                                        'background-color': '#f59e0b',
                                        'color': 'white',
                                        'padding': '10px 18px',
                                        'border': 'none',
                                        'border-radius': '6px',
                                        'cursor': 'pointer',
                                        'margin-bottom': '12px',
                                        'font-weight': '500'
                                    }
                                ),
                                html.Div(
                                    id={'type': 'regulatory-output', 'index': citation_id},
                                    style={
                                        'margin-top': '10px', 
                                        'padding': '15px', 
                                        'border': '1px solid #d1d5db', 
                                        'border-radius': '6px', 
                                        'background-color': '#f9fafb', 
                                        'display': 'none'
                                    }
                                )
                            ])
                        ], style={
                            'margin-bottom': '20px',
                            'padding': '15px',
                            'background-color': '#fffbeb',
                            'border-radius': '6px',
                            'border': '1px solid #fed7aa'
                        }),
                        
                        # Enhanced Regulatory Review Section
                        html.Div([
                            html.H5("📝 Regulatory Review Generator", style={
                                'color': '#7c3aed', 
                                'margin-bottom': '10px',
                                'font-weight': '600'
                            }),
                            html.Div([
                                html.Label("Verbosity Level:", style={
                                    'font-weight': 'bold', 
                                    'margin-bottom': '8px',
                                    'display': 'block',
                                    'color': '#374151'
                                }),
                                dcc.Dropdown(
                                    id={'type': 'verbosity-dropdown', 'index': citation_id},
                                    options=[
                                        {'label': 'Concise (≤80 words TL;DR, 3-4 table rows)', 'value': 'concise'},
                                        {'label': 'Medium (≤120 words TL;DR, 4-6 table rows)', 'value': 'medium'},
                                        {'label': 'Comprehensive (≤200 words TL;DR, 6-8 table rows)', 'value': 'comprehensive'}
                                    ],
                                    value='medium',
                                    style={
                                        'margin-bottom': '12px'
                                    }
                                ),
                                html.Button(
                                    'Generate Regulatory Review',
                                    id={'type': 'regulatory-review-button', 'index': citation_id},
                                    n_clicks=0,
                                    style={
                                        'background-color': '#7c3aed',
                                        'color': 'white',
                                        'padding': '10px 18px',
                                        'border': 'none',
                                        'border-radius': '6px',
                                        'cursor': 'pointer',
                                        'margin-bottom': '12px',
                                        'font-weight': '500'
                                    }
                                ),
                                html.Div(
                                    id={'type': 'regulatory-review-output', 'index': citation_id},
                                    style={
                                        'margin-top': '10px', 
                                        'padding': '15px', 
                                        'border': '1px solid #d1d5db', 
                                        'border-radius': '6px', 
                                        'background-color': '#f9fafb', 
                                        'display': 'none'
                                    }
                                )
                            ])
                        ], style={
                            'padding': '15px',
                            'background-color': '#faf5ff',
                            'border-radius': '6px',
                            'border': '1px solid #c4b5fd'
                        })
                    ])
                ], id={'type': 'products-tab-content', 'index': citation_id}, 
                   style={'display': 'none', 'padding': '20px', 'background-color': '#ffffff', 
                          'border': '1px solid #d1d5db', 'border-top': 'none', 'border-radius': '0 0 6px 6px'})
            ])
            
        ], style={
            'background-color': '#ffffff',
            'padding': '25px',
            'border-radius': '12px',
            'border': '1px solid #e2e8f0',
            'margin-bottom': '20px',
            'box-shadow': '0 1px 3px 0 rgba(0, 0, 0, 0.1), 0 1px 2px 0 rgba(0, 0, 0, 0.06)'
        })
    ])
    
    # Use the new PDF viewer layout
    return create_pdf_viewer_layout(trial_details_content, nct_id)


def create_citation_details(citation_id, citation_text, scihub_url, error_message=None):
    """Create the details section for a clicked citation"""
    details = []
    
    if error_message:
        details.append(html.Div([
            html.P(f"❌ Error: {error_message}", 
                   style={'color': '#e74c3c', 'font-weight': 'bold'})
        ]))
    elif scihub_url:
        details.append(html.Div([
            html.P("🔗 Academic Paper Access:", 
                   style={'font-weight': 'bold', 'margin-bottom': '10px', 'color': '#2c3e50'}),
            html.A("Open in Sci-Hub", 
                   href=scihub_url, 
                   target="_blank",
                   style={
                       'color': '#3498db', 
                       'text-decoration': 'none', 
                       'font-weight': 'bold',
                       'background-color': '#ecf0f1',
                       'padding': '8px 12px',
                       'border-radius': '4px',
                       'display': 'inline-block'
                   })
        ]))
    
    return html.Div(details, style={
        'margin-top': '15px', 
        'padding': '20px', 
        'background-color': '#f1f5f9',
        'border-radius': '8px',
        'border': '1px solid #cbd5e1'
    })


def construct_scihub_url(doi):
    """Construct Sci-Hub URL from DOI"""
    if doi:
        return f"https://sci-hub.se/{doi}"
    return None
