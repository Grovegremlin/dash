"""
PDF Utilities for Callbacks
Common utility functions used across PDF callback modules
"""
import logging

try:
    # Try relative import (normal case when imported as part of package)
    from .. import utils
except ImportError:
    # Fallback for direct execution or testing
    try:
        import sys
        import os
        sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        import utils
    except ImportError:
        # Create a mock utils if not available
        class MockUtils:
            current_citations = []
        utils = MockUtils()

logger = logging.getLogger(__name__)


def get_nct_id_from_citation_index(citation_index: int) -> str:
    """
    Get NCT ID from citation index using global citations state
    
    Args:
        citation_index: Index of the citation in the global citations list
        
    Returns:
        str: NCT ID or 'UNKNOWN_NCT' if not found
    """
    try:
        # Look for the citation with the matching index
        for citation in utils.current_citations:
            if citation.get('id') == citation_index:
                return citation.get('NCT ID', 'UNKNOWN_NCT')
        
        # If not found, try to extract from trial data
        if utils.current_citations and len(utils.current_citations) > citation_index:
            citation = utils.current_citations[citation_index]
            return citation.get('NCT ID', 'UNKNOWN_NCT')
        
        logger.warning(f"Could not find NCT ID for citation index {citation_index}")
        return 'UNKNOWN_NCT'
        
    except Exception as e:
        logger.error(f"Error getting NCT ID for citation index {citation_index}: {str(e)}")
        return 'UNKNOWN_NCT'


def validate_pdf_file(filename: str) -> bool:
    """
    Validate that uploaded file is a PDF
    
    Args:
        filename: Name of the uploaded file
        
    Returns:
        bool: True if valid PDF file, False otherwise
    """
    if not filename:
        return False
    return filename.lower().endswith('.pdf')


def create_upload_success_message(filename: str) -> dict:
    """
    Create standardized upload success message
    
    Args:
        filename: Name of the uploaded file
        
    Returns:
        dict: Message components for display
    """
    return {
        'status': 'success',
        'filename': filename,
        'message': f"📄 Uploaded: {filename}",
        'subtext': "Ready for analysis. Click 'Analyze PDF' button below."
    }


def create_upload_error_message(filename: str, error: str = None) -> dict:
    """
    Create standardized upload error message
    
    Args:
        filename: Name of the uploaded file
        error: Optional error details
        
    Returns:
        dict: Error message components for display
    """
    return {
        'status': 'error',
        'filename': filename,
        'message': f"❌ Error uploading: {filename}",
        'error': error or "Please upload a PDF file."
    }
