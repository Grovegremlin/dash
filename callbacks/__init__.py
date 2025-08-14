"""
Modular callback system for MSC Clinical Trials Dashboard
"""
from dash import Input, Output, State, html, clientside_callback, ClientsideFunction
from .chart_callbacks import register_chart_callbacks
from .reference_callbacks import register_reference_callbacks
from .pdf_callbacks import register_pdf_callbacks
from .analysis_callbacks import register_analysis_callbacks
from .preexisting_analysis_callbacks import register_preexisting_analysis_callbacks
from .utils import clean_trial_data_for_json, gemini_service, current_citations


def register_callbacks(app, df):
    """Register all callbacks for the dashboard"""
    register_chart_callbacks(app, df)
    register_reference_callbacks(app, df)
    register_pdf_callbacks(app, df)
    register_analysis_callbacks(app, df)
    register_preexisting_analysis_callbacks(app, df)  # This now includes assertion testing callbacks
    
    # Register notes callbacks
    try:
        from notes_callbacks import register_notes_callbacks
        register_notes_callbacks(app, df)
    except ImportError as e:
        print(f"Warning: Notes callbacks not available: {e}")
    
    # Register advanced analysis callbacks
    try:
        from advanced_analysis_callbacks import register_advanced_analysis_callbacks
        register_advanced_analysis_callbacks(app, df)
    except ImportError as e:
        print(f"Warning: Advanced analysis callbacks not available: {e}")
    
    # Register enhanced sponsor discovery callbacks
    try:
        from enhanced_sponsor_callbacks import register_enhanced_sponsor_callbacks
        register_enhanced_sponsor_callbacks(app, df)
    except ImportError as e:
        print(f"Warning: Enhanced sponsor callbacks not available: {e}")
    
    # Register trial selection callbacks
    try:
        from .trial_selection_callbacks import register_trial_selection_callbacks
        register_trial_selection_callbacks(app, df)
    except ImportError as e:
        print(f"Warning: Trial selection callbacks not available: {e}")
