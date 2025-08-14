"""
PDF processing callbacks for MSC Clinical Trials Dashboard
LEGACY FILE - Redirects to modular structure
"""
import logging

# Import the modular callback registration
from .pdf_callbacks import register_pdf_callbacks

# Re-export the main registration function for backward compatibility
__all__ = ['register_pdf_callbacks']
