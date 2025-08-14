"""
Discovery Results Manager
Handles loading and displaying previously generated discovery results
"""
import os
import json
import logging
from datetime import datetime
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)

import os
DISCOVERY_OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "sponsor_discovery_output")
# or

def find_existing_discovery_results(sponsors: List[str], filters: Dict = None) -> List[Dict]:
    """
    Find existing discovery results for the given sponsors
    
    Args:
        sponsors: List of sponsor names to search for
        filters: Optional filters to match (for more precise matching)
        
    Returns:
        List of existing discovery result metadata
    """
    if not os.path.exists(DISCOVERY_OUTPUT_DIR):
        return []
    
    existing_results = []
    
    try:
        # Get all JSON files in the directory
        files = [f for f in os.listdir(DISCOVERY_OUTPUT_DIR) if f.endswith('.json')]
        
        for filename in files:
            filepath = os.path.join(DISCOVERY_OUTPUT_DIR, filename)
            
            try:
                with open(filepath, 'r') as f:
                    data = json.load(f)
                
                # Check if sponsors match
                file_sponsors = data.get('sponsors_searched', [])
                if sponsors_match(sponsors, file_sponsors):
                    result_info = {
                        'filepath': filepath,
                        'filename': filename,
                        'timestamp': data.get('timestamp', ''),
                        'sponsors_searched': file_sponsors,
                        'total_discovered': data.get('total_discovered', 0),
                        'current_trials_count': data.get('current_trials_count', 0),
                        'filters_applied': data.get('filters_applied', {}),
                        'preview': create_result_preview(data)
                    }
                    existing_results.append(result_info)
                    
            except (json.JSONDecodeError, IOError) as e:
                logger.warning(f"Could not read discovery file {filename}: {e}")
                continue
        
        # Sort by timestamp (newest first)
        existing_results.sort(key=lambda x: x['timestamp'], reverse=True)
        
    except OSError as e:
        logger.error(f"Error accessing discovery output directory: {e}")
    
    return existing_results


def sponsors_match(current_sponsors: List[str], file_sponsors: List[str]) -> bool:
    """
    Check if sponsor lists match (case-insensitive, order-independent)
    """
    if len(current_sponsors) != len(file_sponsors):
        return False
    
    # Normalize and sort for comparison
    current_normalized = sorted([s.lower().strip() for s in current_sponsors])
    file_normalized = sorted([s.lower().strip() for s in file_sponsors])
    
    return current_normalized == file_normalized


def create_result_preview(discovery_data: Dict) -> str:
    """Create a preview string for the discovery result"""
    total = discovery_data.get('total_discovered', 0)
    if total == 0:
        return "No trials discovered"
    
    discovered_trials = discovery_data.get('discovered_trials', [])
    if not discovered_trials:
        return f"{total} trials found"
    
    # Create a preview with first few trial titles
    preview_trials = []
    for trial in discovered_trials[:3]:  # Show first 3 trials
        title = trial.get('title', 'Unknown title')
        nct_id = trial.get('nct_id', '')
        if nct_id:
            preview_trials.append(f"{nct_id}: {title[:50]}...")
        else:
            preview_trials.append(f"{title[:50]}...")
    
    preview = "; ".join(preview_trials)
    if len(discovered_trials) > 3:
        preview += f" (and {len(discovered_trials) - 3} more)"
    
    return preview


def load_discovery_result(filepath: str) -> Optional[Dict]:
    """Load a discovery result from file"""
    try:
        with open(filepath, 'r') as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError) as e:
        logger.error(f"Error loading discovery result from {filepath}: {e}")
        return None


def format_timestamp_for_display(timestamp_str: str) -> str:
    """Format timestamp for user-friendly display"""
    try:
        dt = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
        return dt.strftime('%Y-%m-%d %H:%M:%S')
    except:
        return timestamp_str


def get_filters_summary(filters: Dict) -> str:
    """Create a summary string of applied filters"""
    filter_parts = []
    
    if filters.get('phase'):
        filter_parts.append(f"Phase: {', '.join(filters['phase'])}")
    if filters.get('therapeutic_area'):
        filter_parts.append(f"Therapeutic: {', '.join(filters['therapeutic_area'])}")
    if filters.get('cell_source'):
        filter_parts.append(f"Cell source: {', '.join(filters['cell_source'])}")
    if filters.get('region'):
        filter_parts.append(f"Region: {', '.join(filters['region'])}")
    if filters.get('min_enrollment'):
        filter_parts.append(f"Min enrollment: {filters['min_enrollment']}")
    
    return "; ".join(filter_parts) if filter_parts else "No specific filters"
