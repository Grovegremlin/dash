"""
Notes UI Components
Creates UI components for the trial notes taking interface
"""
from dash import html, dcc
from typing import Dict, Optional
import logging

logger = logging.getLogger(__name__)


def create_notes_interface(nct_id: str, existing_notes: Dict = None) -> html.Div:
    """
    Create the notes interface for a specific trial
    
    Args:
        nct_id: The NCT ID for the trial
        existing_notes: Existing notes data if available
        
    Returns:
        html.Div: Complete notes interface
    """
    notes_content = ""
    if existing_notes and 'notes_content' in existing_notes:
        notes_content = existing_notes['notes_content']
    
    return html.Div([
        # Notes header with styling
        html.Div([
            html.H4([
                html.Span("📝", style={'margin-right': '8px'}),
                f"Trial Notes - {nct_id}"
            ], style={
                'color': '#1f2937',
                'margin-bottom': '15px',
                'font-weight': 'bold',
                'border-bottom': '2px solid #3b82f6',
                'padding-bottom': '8px'
            }),
            
            # Notes metadata
            html.Div([
                html.Span("💡 ", style={'margin-right': '5px'}),
                html.Span("Click Save Notes to save • Supports basic formatting", 
                         style={
                             'color': '#6b7280',
                             'font-size': '12px',
                             'font-style': 'italic'
                         })
            ], style={'margin-bottom': '10px'})
        ]),
        
        # Formatting toolbar
        html.Div([
            html.Div([
                html.Button([
                    html.Span("𝐁", style={'font-weight': 'bold'})
                ], 
                id={'type': 'notes-format-bold', 'index': nct_id},
                title="Bold (Ctrl+B)",
                style={
                    'background-color': '#f3f4f6',
                    'border': '1px solid #d1d5db',
                    'padding': '6px 10px',
                    'margin-right': '5px',
                    'border-radius': '4px',
                    'cursor': 'pointer',
                    'font-size': '14px'
                }),
                
                html.Button([
                    html.Span("𝐼", style={'font-style': 'italic'})
                ], 
                id={'type': 'notes-format-italic', 'index': nct_id},
                title="Italic (Ctrl+I)",
                style={
                    'background-color': '#f3f4f6',
                    'border': '1px solid #d1d5db',
                    'padding': '6px 10px',
                    'margin-right': '5px',
                    'border-radius': '4px',
                    'cursor': 'pointer',
                    'font-size': '14px'
                }),
                
                html.Button([
                    html.Span("U", style={'text-decoration': 'underline'})
                ], 
                id={'type': 'notes-format-underline', 'index': nct_id},
                title="Underline (Ctrl+U)",
                style={
                    'background-color': '#f3f4f6',
                    'border': '1px solid #d1d5db',
                    'padding': '6px 10px',
                    'margin-right': '10px',
                    'border-radius': '4px',
                    'cursor': 'pointer',
                    'font-size': '14px'
                }),
                
                html.Button([
                    "•"
                ], 
                id={'type': 'notes-format-bullet', 'index': nct_id},
                title="Bullet Point",
                style={
                    'background-color': '#f3f4f6',
                    'border': '1px solid #d1d5db',
                    'padding': '6px 10px',
                    'margin-right': '5px',
                    'border-radius': '4px',
                    'cursor': 'pointer',
                    'font-size': '14px'
                }),
                
                html.Button([
                    "→"
                ], 
                id={'type': 'notes-format-indent', 'index': nct_id},
                title="Indent",
                style={
                    'background-color': '#f3f4f6',
                    'border': '1px solid #d1d5db',
                    'padding': '6px 10px',
                    'margin-right': '5px',
                    'border-radius': '4px',
                    'cursor': 'pointer',
                    'font-size': '14px'
                })
            ], style={'margin-bottom': '10px'})
        ]),
        
        # Notes textarea with enhanced styling
        html.Div([
            dcc.Textarea(
                id={'type': 'notes-textarea', 'index': nct_id},
                value=notes_content,
                placeholder=f"Enter your notes for trial {nct_id}...\n\nYou can use:\n• **bold text**\n• *italic text*\n• __underlined text__\n• - bullet points\n• Indented paragraphs\n\nClick 'Save Notes' when ready to save.",
                style={
                    'width': '100%',
                    'height': '300px',
                    'padding': '15px',
                    'border': '2px solid #e5e7eb',
                    'border-radius': '8px',
                    'font-family': 'Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif',
                    'font-size': '14px',
                    'line-height': '1.6',
                    'resize': 'vertical',
                    'background-color': '#ffffff',
                    'color': '#1f2937',
                    'transition': 'border-color 0.2s ease'
                },
                persistence=True,
                persistence_type='local'
            )
        ]),
        
        # Save status
        html.Div([
            html.Div(
                id={'type': 'notes-save-status', 'index': nct_id},
                children=html.Span("Ready to save notes", style={'color': '#6b7280', 'font-style': 'italic'}),
                style={
                    'margin-top': '10px',
                    'text-align': 'right',
                    'font-size': '12px',
                    'color': '#6b7280'
                }
            )
        ]),
        
        # Notes preview section (for formatted display)
        html.Div([
            html.H5("📖 Formatted Preview", style={
                'color': '#1f2937',
                'margin': '20px 0 10px 0',
                'font-weight': 'bold'
            }),
            html.Div(
                id={'type': 'notes-preview', 'index': nct_id},
                style={
                    'border': '1px solid #e5e7eb',
                    'border-radius': '8px',
                    'padding': '15px',
                    'background-color': '#f9fafb',
                    'min-height': '100px',
                    'font-family': 'Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif',
                    'font-size': '14px',
                    'line-height': '1.6'
                }
            )
        ], style={'margin-top': '20px'}),
        
        # Notes actions
        html.Div([
            html.Button([
                html.Span("💾", style={'margin-right': '5px'}),
                "Save Notes"
            ],
            id={'type': 'notes-save-button', 'index': nct_id},
            style={
                'background-color': '#10b981',
                'color': 'white',
                'padding': '8px 16px',
                'border': 'none',
                'border-radius': '6px',
                'cursor': 'pointer',
                'font-weight': '600',
                'margin-right': '10px',
                'transition': 'background-color 0.2s ease'
            }),
            
            html.Button([
                html.Span("🗑️", style={'margin-right': '5px'}),
                "Clear Notes"
            ],
            id={'type': 'notes-clear-button', 'index': nct_id},
            style={
                'background-color': '#ef4444',
                'color': 'white',
                'padding': '8px 16px',
                'border': 'none',
                'border-radius': '6px',
                'cursor': 'pointer',
                'font-weight': '600',
                'transition': 'background-color 0.2s ease'
            })
        ], style={'margin-top': '15px', 'text-align': 'right'})
        
    ], style={
        'background-color': '#ffffff',
        'border': '1px solid #e5e7eb',
        'border-radius': '12px',
        'padding': '20px',
        'margin-top': '20px',
        'box-shadow': '0 2px 4px rgba(0, 0, 0, 0.05)'
    })


def create_notes_save_confirmation(nct_id: str, success: bool = True) -> html.Div:
    """Create a save confirmation message"""
    if success:
        return html.Div([
            html.Span("✅", style={'margin-right': '5px'}),
            f"Notes saved successfully for {nct_id}"
        ], style={
            'color': '#10b981',
            'font-weight': 'bold',
            'padding': '8px',
            'background-color': '#f0fdf4',
            'border': '1px solid #bbf7d0',
            'border-radius': '4px',
            'margin-top': '10px'
        })
    else:
        return html.Div([
            html.Span("❌", style={'margin-right': '5px'}),
            f"Failed to save notes for {nct_id}"
        ], style={
            'color': '#ef4444',
            'font-weight': 'bold',
            'padding': '8px',
            'background-color': '#fef2f2',
            'border': '1px solid #fecaca',
            'border-radius': '4px',
            'margin-top': '10px'
        })


def format_notes_for_display(notes_content: str) -> html.Div:
    """
    Convert markdown-like formatting to HTML for display
    
    Args:
        notes_content: Raw notes content with formatting markers
        
    Returns:
        html.Div: Formatted content for display
    """
    if not notes_content or not notes_content.strip():
        return html.Div("No notes yet. Start typing to add notes for this trial.", 
                       style={'color': '#9ca3af', 'font-style': 'italic'})
    
    # Split into lines for processing
    lines = notes_content.split('\n')
    formatted_elements = []
    
    for line in lines:
        line = line.strip()
        
        if not line:
            formatted_elements.append(html.Br())
            continue
        
        # Process line formatting
        formatted_line = process_line_formatting(line)
        
        # Check for bullet points
        if line.startswith('- ') or line.startswith('• '):
            content = line[2:].strip()
            formatted_content = process_inline_formatting(content)
            formatted_elements.append(
                html.Div([
                    html.Span("• ", style={'margin-right': '5px'}),
                    formatted_content
                ], style={'margin-left': '20px', 'margin-bottom': '5px'})
            )
        # Check for indented lines (starting with spaces or tabs)
        elif line.startswith('    ') or line.startswith('\t'):
            content = line.lstrip()
            formatted_content = process_inline_formatting(content)
            formatted_elements.append(
                html.Div(formatted_content, 
                        style={'margin-left': '40px', 'margin-bottom': '5px'})
            )
        else:
            formatted_content = process_inline_formatting(line)
            formatted_elements.append(
                html.Div(formatted_content, style={'margin-bottom': '8px'})
            )
    
    return html.Div(formatted_elements)


def process_inline_formatting(text: str):
    """Process inline formatting like bold, italic, underline using Dash components"""
    import re
    
    # This is a simple implementation - can be enhanced with proper markdown parsing
    components = []
    last_end = 0
    
    # Find all formatting patterns
    patterns = [
        (r'\*\*(.*?)\*\*', 'bold'),      # **bold**
        (r'\*(.*?)\*', 'italic'),        # *italic*
        (r'__(.*?)__', 'underline')      # __underline__
    ]
    
    # For simplicity, just handle the first pattern found
    for pattern, style in patterns:
        match = re.search(pattern, text)
        if match:
            # Add text before the match
            if match.start() > last_end:
                components.append(text[last_end:match.start()])
            
            # Add formatted text
            formatted_text = match.group(1)
            if style == 'bold':
                components.append(html.Strong(formatted_text))
            elif style == 'italic':
                components.append(html.Em(formatted_text))
            elif style == 'underline':
                components.append(html.U(formatted_text))
            
            # Add remaining text
            remaining_text = text[match.end():]
            if remaining_text:
                components.append(remaining_text)
            
            return html.Span(components)
    
    # No formatting found, return as plain text
    return html.Span(text)


def process_line_formatting(line: str) -> str:
    """Process line-level formatting"""
    # This function can be extended for additional formatting
    return line
