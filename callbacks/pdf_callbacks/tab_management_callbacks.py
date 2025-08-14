"""
Tab Management Callbacks
Handles switching between Research and Products tabs in the UI
"""
from dash import Input, Output, State, no_update, html, ctx, MATCH
import logging

logger = logging.getLogger(__name__)


def register_tab_management_callbacks(app, df):
    """Register tab switching and management callbacks"""
    
    @app.callback(
        [Output({'type': 'research-tab-button', 'index': MATCH}, 'style'),
         Output({'type': 'products-tab-button', 'index': MATCH}, 'style'),
         Output({'type': 'research-tab-content', 'index': MATCH}, 'style'),
         Output({'type': 'products-tab-content', 'index': MATCH}, 'style')],
        [Input({'type': 'research-tab-button', 'index': MATCH}, 'n_clicks'),
         Input({'type': 'products-tab-button', 'index': MATCH}, 'n_clicks')],
        prevent_initial_call=True
    )
    def switch_tabs(research_clicks, products_clicks):
        """
        Handle tab switching between Research and Products
        
        This callback manages the visual state and content visibility
        when users switch between Research and Products tabs.
        """
        ctx_id = ctx.triggered[0]['prop_id'].split('.')[0] if ctx.triggered else None
        
        if ctx_id and 'research-tab-button' in ctx_id:
            # Research tab clicked
            return _get_research_tab_active_styles()
        elif ctx_id and 'products-tab-button' in ctx_id:
            # Products tab clicked
            return _get_products_tab_active_styles()
        
        # Default state (Research tab active)
        return _get_research_tab_active_styles()


def _get_research_tab_active_styles():
    """Get styles when Research tab is active"""
    return (
        # Research tab active style
        _get_active_tab_style(),
        # Products tab inactive style
        _get_inactive_tab_style(),
        # Research content visible
        _get_visible_content_style(),
        # Products content hidden
        _get_hidden_content_style()
    )


def _get_products_tab_active_styles():
    """Get styles when Products tab is active"""
    return (
        # Research tab inactive style
        _get_inactive_tab_style(),
        # Products tab active style
        _get_active_tab_style(),
        # Research content hidden
        _get_hidden_content_style(),
        # Products content visible
        _get_visible_content_style()
    )


def _get_active_tab_style():
    """Standard style for active tab button"""
    return {
        'background-color': '#3b82f6',
        'color': 'white',
        'padding': '10px 20px',
        'border': 'none',
        'border-radius': '6px 6px 0 0',
        'cursor': 'pointer',
        'margin-right': '2px',
        'font-weight': '600'
    }


def _get_inactive_tab_style():
    """Standard style for inactive tab button"""
    return {
        'background-color': '#e5e7eb',
        'color': '#6b7280',
        'padding': '10px 20px',
        'border': 'none',
        'border-radius': '6px 6px 0 0',
        'cursor': 'pointer',
        'margin-right': '2px',
        'font-weight': '600'
    }


def _get_visible_content_style():
    """Standard style for visible tab content"""
    return {
        'display': 'block', 
        'padding': '20px', 
        'background-color': '#ffffff', 
        'border': '1px solid #d1d5db', 
        'border-top': 'none', 
        'border-radius': '0 0 6px 6px'
    }


def _get_hidden_content_style():
    """Standard style for hidden tab content"""
    return {
        'display': 'none', 
        'padding': '20px', 
        'background-color': '#ffffff', 
        'border': '1px solid #d1d5db', 
        'border-top': 'none', 
        'border-radius': '0 0 6px 6px'
    }
