"""
Utility functions for managing pre-existing PDF analysis results
Allows users to load previously generated analysis JSON files instead of uploading new PDFs
"""
import os
import json
import re
from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)

# Path to the analysis output directory
import os
ANALYSIS_OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "pdf_analysis_output")


def get_preexisting_analyses_for_nct(nct_id: str) -> Dict[str, List[Dict]]:
    """
    Get all pre-existing analysis files for a given NCT ID
    
    Args:
        nct_id: The NCT ID to search for (e.g., "NCT00136903")
        
    Returns:
        Dictionary with analysis types as keys and lists of available files as values
    """
    # Clean NCT ID (remove "NCT" prefix if present)
    clean_nct_id = nct_id.replace('NCT', '').replace('/', '').replace('\\', '')
    
    result = {
        'assertions': [],
        'stats_extraction': [],
        'chart_analysis': []
    }
    
    if not os.path.exists(ANALYSIS_OUTPUT_DIR):
        logger.warning(f"Analysis output directory does not exist: {ANALYSIS_OUTPUT_DIR}")
        return result
    
    try:
        # Get all JSON files in the directory
        files = [f for f in os.listdir(ANALYSIS_OUTPUT_DIR) if f.endswith('.json')]
        
        for filename in files:
            # Check if file belongs to this NCT ID
            if not filename.startswith(clean_nct_id):
                continue
                
            filepath = os.path.join(ANALYSIS_OUTPUT_DIR, filename)
            
            # Try to read the file and verify NCT ID match
            try:
                with open(filepath, 'r') as f:
                    data = json.load(f)
                    
                # Check if the analysis_metadata contains the correct NCT ID
                metadata = data.get('analysis_metadata', {})
                file_nct_id = metadata.get('nct_id', '')
                
                # Only include files that match the exact NCT ID
                if file_nct_id != nct_id:
                    continue
                
                # Categorize by analysis type
                if '_assertions_' in filename:
                    file_info = {
                        'filename': filename,
                        'filepath': filepath,
                        'timestamp': metadata.get('analysis_timestamp', 'Unknown'),
                        'pdf_filename': metadata.get('pdf_filename', 'Unknown'),
                        'summary': _get_assertions_summary(data)
                    }
                    result['assertions'].append(file_info)
                    
                elif '_stats_extraction_' in filename:
                    file_info = {
                        'filename': filename,
                        'filepath': filepath,
                        'timestamp': metadata.get('analysis_timestamp', 'Unknown'),
                        'pdf_filename': metadata.get('pdf_filename', 'Unknown'),
                        'summary': _get_stats_summary(data)
                    }
                    result['stats_extraction'].append(file_info)
                    
                elif '_chart_analysis_' in filename:
                    file_info = {
                        'filename': filename,
                        'filepath': filepath,
                        'timestamp': metadata.get('analysis_timestamp', 'Unknown'),
                        'pdf_filename': metadata.get('pdf_filename', 'Unknown'),
                        'summary': _get_chart_summary(data)
                    }
                    result['chart_analysis'].append(file_info)
                    
            except (json.JSONDecodeError, IOError) as e:
                logger.warning(f"Could not read analysis file {filename}: {e}")
                continue
        
        # Sort each list by timestamp (newest first)
        for analysis_type in result:
            result[analysis_type].sort(key=lambda x: x['timestamp'], reverse=True)
            
    except OSError as e:
        logger.error(f"Error accessing analysis output directory: {e}")
    
    return result


def load_preexisting_analysis(filepath: str) -> Optional[Dict]:
    """
    Load a pre-existing analysis file
    
    Args:
        filepath: Full path to the analysis JSON file
        
    Returns:
        The analysis data as a dictionary, or None if loading fails
    """
    try:
        with open(filepath, 'r') as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError) as e:
        logger.error(f"Error loading analysis file {filepath}: {e}")
        return None


def _get_assertions_summary(data: Dict) -> str:
    """Generate a summary string for assertions analysis"""
    try:
        summary = data.get('assertions_summary', {})
        total = summary.get('total_assertions', 0)
        types = summary.get('assertion_types', [])
        type_str = ', '.join(types) if types else 'None'
        return f"{total} assertions ({type_str})"
    except:
        return "Summary unavailable"


def _get_stats_summary(data: Dict) -> str:
    """Generate a summary string for stats extraction analysis"""
    try:
        # Check extraction_summary first (preferred)
        extraction_summary = data.get('extraction_summary', {})
        if 'total_tables' in extraction_summary:
            total = extraction_summary['total_tables']
            return f"{total} tables extracted"
        
        # Fallback to counting tables directly
        tables = data.get('tables', [])
        if isinstance(tables, list):
            return f"{len(tables)} tables extracted"
        else:
            return "Stats extraction completed"
    except:
        return "Summary unavailable"


def _get_chart_summary(data: Dict) -> str:
    """Generate a summary string for chart analysis"""
    try:
        chart_data = data.get('chart_analysis', {}).get('data', {})
        if 'figure_metadata' in chart_data:
            fig_metadata = chart_data['figure_metadata']
            fig_label = fig_metadata.get('figure_label', 'Unknown')
            caption = fig_metadata.get('caption', '')
            
            # Create summary with caption if available
            if caption and caption.strip():
                # Display the full caption without truncation
                return f"{fig_label}: {caption.strip()}"
            else:
                return f"Chart analysis: {fig_label}"
        else:
            return "Chart analysis completed"
    except:
        return "Summary unavailable"


def format_dropdown_options(analyses: List[Dict]) -> List[Dict]:
    """
    Format analysis files for dropdown options
    
    Args:
        analyses: List of analysis file info dictionaries
        
    Returns:
        List of dictionaries with 'label' and 'value' keys for dropdown
    """
    options = []
    
    for analysis in analyses:
        # Create a descriptive label
        timestamp = analysis.get('timestamp', 'Unknown')
        pdf_name = analysis.get('pdf_filename', 'Unknown')
        summary = analysis.get('summary', '')
        
        # Format timestamp for display
        if isinstance(timestamp, str) and len(timestamp) >= 15:
            try:
                # Handle format like "20250728_131240" or "2025-07-28T13:14:13.637150"
                if 'T' in timestamp:
                    display_time = timestamp.split('T')[0] + ' ' + timestamp.split('T')[1][:8]
                elif '_' in timestamp:
                    date_part = timestamp.split('_')[0]
                    time_part = timestamp.split('_')[1]
                    display_time = f"{date_part[:4]}-{date_part[4:6]}-{date_part[6:8]} {time_part[:2]}:{time_part[2:4]}"
                else:
                    display_time = timestamp
            except:
                display_time = timestamp
        else:
            display_time = timestamp
        
        label = f"{display_time} | {pdf_name} | {summary}"
        
        options.append({
            'label': label,
            'value': analysis['filepath']
        })
    
    return options
