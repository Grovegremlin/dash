"""
PDF Callbacks Module
Modular PDF processing callbacks for MSC Clinical Trials Dashboard
"""

from .research_pdf_callbacks import register_research_pdf_callbacks
from .citation_pdf_callbacks import register_citation_pdf_callbacks
from .tab_management_callbacks import register_tab_management_callbacks
from .pdf_utils import get_nct_id_from_citation_index

def register_pdf_callbacks(app, df):
    """
    Register all PDF processing callbacks
    
    This is the main entry point that coordinates all PDF-related callbacks
    by delegating to specialized modules.
    """
    # Register callbacks by category
    # Removed main_pdf_callbacks - standalone PDF analysis no longer available
    register_research_pdf_callbacks(app, df)
    register_citation_pdf_callbacks(app, df)
    register_tab_management_callbacks(app, df)

__all__ = [
    'register_pdf_callbacks',
    'register_research_pdf_callbacks', 
    'register_citation_pdf_callbacks',
    'register_tab_management_callbacks',
    'get_nct_id_from_citation_index'
]
