"""
Custom Prompt Utilities
Handles the logic for custom user prompts against tables and figures using Gemini LLM
"""
import logging
import json
import os
from datetime import datetime
from typing import List, Dict, Optional, Tuple, Any

logger = logging.getLogger(__name__)

# Path to the analysis output directory
import os
ANALYSIS_OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "pdf_analysis_output")
# or


def run_custom_prompt_analysis(user_prompt: str, selected_tables: List[str], selected_figures: List[str],
                               stats_data: Dict = None, chart_data_list: List[Dict] = None) -> Dict:
    """
    Run custom prompt analysis against selected tables and figures
    
    Args:
        user_prompt: The user's custom question/prompt
        selected_tables: List of selected table identifiers
        selected_figures: List of selected figure identifiers  
        stats_data: Loaded stats extraction data
        chart_data_list: List of loaded chart analysis data
        
    Returns:
        Dict containing the analysis results
    """
    # Import here to avoid circular imports
    try:
        from callbacks.utils import gemini_service
    except ImportError:
        return {
            'success': False,
            'error': 'Gemini service not available - import error'
        }
    
    if not gemini_service:
        return {
            'success': False,
            'error': 'Gemini service not available'
        }
    
    if not user_prompt or not user_prompt.strip():
        return {
            'success': False,
            'error': 'User prompt cannot be empty'
        }
    
    if not selected_tables and not selected_figures:
        return {
            'success': False,
            'error': 'At least one table or figure must be selected'
        }
    
    try:
        # Build the prompt with selected data
        full_prompt = create_custom_prompt(user_prompt, selected_tables, selected_figures, 
                                         stats_data, chart_data_list)
        
        # Run the analysis
        response = gemini_service.analyze_custom_prompt(full_prompt)
        
        return {
            'success': True,
            'response': response,
            'user_prompt': user_prompt,
            'selected_tables': selected_tables,
            'selected_figures': selected_figures,
            'timestamp': datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error running custom prompt analysis: {e}")
        return {
            'success': False,
            'error': str(e)
        }


def create_custom_prompt(user_prompt: str, selected_tables: List[str], selected_figures: List[str],
                        stats_data: Dict = None, chart_data_list: List[Dict] = None) -> str:
    """
    Create the full prompt for Gemini including user question and selected data
    
    Args:
        user_prompt: The user's custom question/prompt
        selected_tables: List of selected table identifiers
        selected_figures: List of selected figure identifiers
        stats_data: Loaded stats extraction data  
        chart_data_list: List of loaded chart analysis data
        
    Returns:
        str: The complete prompt for the LLM
    """
    prompt_parts = []
    
    # Add the user's question
    prompt_parts.append(f"USER QUESTION: {user_prompt}")
    prompt_parts.append("\nPlease analyze the following clinical trial data to answer the user's question:")
    
    # Add selected tables
    if selected_tables and stats_data:
        prompt_parts.append("\n=== SELECTED TABLES ===")
        tables = stats_data.get('tables', [])
        
        for table_identifier in selected_tables:
            # Extract table index from identifier (e.g., 'table_0' -> 0)
            try:
                table_index = int(table_identifier.split('_')[1])
                if table_index < len(tables):
                    table = tables[table_index]
                    prompt_parts.append(f"\nTable {table_index + 1}:")
                    prompt_parts.append(f"Caption: {table.get('caption', 'No caption')}")
                    prompt_parts.append(f"Page: {table.get('page', 'Unknown')}")
                    
                    # Add table content
                    rows = table.get('rows', [])
                    if rows:
                        prompt_parts.append("Content:")
                        formatted_table = format_table_for_prompt(rows)
                        prompt_parts.append(formatted_table)
                    
                    prompt_parts.append("")  # Add spacing
                    
            except (ValueError, IndexError) as e:
                logger.warning(f"Could not parse table identifier {table_identifier}: {e}")
    
    # Add selected figures
    if selected_figures and chart_data_list:
        prompt_parts.append("\n=== SELECTED FIGURES ===")
        
        for figure_identifier in selected_figures:
            # Find the matching chart data
            chart_data = None
            figure_index = None
            
            try:
                # Parse figure identifier (e.g., 'chart_1_panel_0' or 'chart_0_figure_main')
                parts = figure_identifier.split('_')
                chart_index = int(parts[1])
                
                if chart_index < len(chart_data_list):
                    chart_data = chart_data_list[chart_index]
                    
                    if len(parts) >= 3 and parts[2] == 'panel':
                        # Panel figure (e.g., 'chart_1_panel_0')
                        figure_index = int(parts[3]) if len(parts) > 3 else 0
                    elif len(parts) >= 3 and parts[2] == 'figure':
                        # Figure main (e.g., 'chart_0_figure_main')
                        figure_index = None
                    else:
                        # Default case
                        figure_index = None
                    
            except (ValueError, IndexError) as e:
                logger.warning(f"Could not parse figure identifier {figure_identifier}: {e}")
                continue
            
            if chart_data:
                prompt_parts.append(f"\nFigure from Chart Analysis:")
                formatted_figure = format_figure_for_prompt(chart_data, figure_identifier, figure_index)
                prompt_parts.append(formatted_figure)
                prompt_parts.append("")  # Add spacing
    
    # Add instruction for response
    prompt_parts.append("\n=== INSTRUCTIONS ===")
    prompt_parts.append("Please provide a thorough analysis that directly answers the user's question based on the provided tables and figures.")
    prompt_parts.append("Be specific and reference the relevant data points from the tables and figures.")
    prompt_parts.append("If the provided data doesn't contain enough information to fully answer the question, please state that clearly.")
    
    return "\n".join(prompt_parts)


def format_table_for_prompt(rows: List[List[str]]) -> str:
    """Format table rows for inclusion in prompt"""
    if not rows:
        return "No table data available"
    
    formatted_rows = []
    for row in rows:
        if row:  # Skip empty rows
            formatted_row = " | ".join(str(cell) for cell in row)
            formatted_rows.append(formatted_row)
    
    return "\n".join(formatted_rows)


def format_figure_for_prompt(chart_data: Dict, figure_identifier: str, figure_index: int = None) -> str:
    """Format figure information for inclusion in prompt"""
    result_parts = []
    
    # Add main chart information
    chart_analysis = chart_data.get('chart_analysis', {})
    data = chart_analysis.get('data', {})
    figure_metadata = data.get('figure_metadata', {})
    
    # Get basic chart info
    figure_label = figure_metadata.get('figure_label', 'Unknown Figure')
    caption = figure_metadata.get('caption', 'No caption')
    
    result_parts.append(f"Figure Label: {figure_label}")
    result_parts.append(f"Caption: {caption}")
    
    # Add panel-specific information if this is a panel
    if figure_index is not None:
        panels = data.get('panels', [])
        if figure_index < len(panels):
            panel = panels[figure_index]
            panel_label = panel.get('panel_label', f'Panel {figure_index + 1}')
            description = panel.get('description', 'No description')
            chart_type = panel.get('chart_type', 'Unknown type')
            
            result_parts.append(f"Panel: {panel_label}")
            result_parts.append(f"Panel Description: {description}")
            result_parts.append(f"Chart Type: {chart_type}")
            
            # Add axes information if available
            axes = panel.get('axes', {})
            if axes:
                x_axis = axes.get('x', {})
                y_axis = axes.get('y', {})
                
                if x_axis.get('name'):
                    result_parts.append(f"X-axis: {x_axis.get('name')} ({x_axis.get('units', 'no units')})")
                if y_axis.get('name'):
                    result_parts.append(f"Y-axis: {y_axis.get('name')} ({y_axis.get('units', 'no units')})")
            
            # Add data points if available
            data_points = panel.get('data_points', [])
            if data_points:
                result_parts.append("Data Points:")
                for i, point in enumerate(data_points[:10]):  # Limit to first 10 points
                    result_parts.append(f"  Point {i+1}: {point}")
                if len(data_points) > 10:
                    result_parts.append(f"  ... and {len(data_points) - 10} more data points")
    
    # Add any additional extracted text or metadata
    extracted_text = chart_analysis.get('extracted_text', '')
    if extracted_text and extracted_text.strip():
        result_parts.append(f"Additional Text: {extracted_text}")
    
    return "\n".join(result_parts) if result_parts else "No figure information available"


def save_custom_prompt_results(nct_id: str, results: Dict, assertions_path: str = None, 
                              stats_path: str = None, chart_paths: List[str] = None) -> str:
    """
    Save custom prompt results to JSON file
    
    Args:
        nct_id: The NCT ID for the trial
        results: The custom prompt analysis results
        assertions_path: Path to assertions file (for metadata)
        stats_path: Path to stats file (for metadata)
        chart_paths: Paths to chart files (for metadata)
        
    Returns:
        str: Path to the saved file
    """
    # Ensure output directory exists
    os.makedirs(ANALYSIS_OUTPUT_DIR, exist_ok=True)
    
    # Create timestamp and filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    clean_nct_id = nct_id.replace('NCT', '').replace('/', '').replace('\\', '')
    filename = f"{clean_nct_id}_custom_prompt_{timestamp}.json"
    filepath = os.path.join(ANALYSIS_OUTPUT_DIR, filename)
    
    # Create complete results structure
    save_data = {
        'analysis_type': 'custom_prompt',
        'nct_id': nct_id,
        'timestamp': results.get('timestamp', datetime.now().isoformat()),
        'user_prompt': results.get('user_prompt', ''),
        'selected_tables': results.get('selected_tables', []),
        'selected_figures': results.get('selected_figures', []),
        'response': results.get('response', ''),
        'success': results.get('success', False),
        'metadata': {
            'assertions_file': assertions_path,
            'stats_file': stats_path,
            'chart_files': chart_paths or [],
            'created_at': datetime.now().isoformat()
        }
    }
    
    # Add error info if failed
    if not results.get('success', False):
        save_data['error'] = results.get('error', 'Unknown error')
    
    # Save to file
    try:
        with open(filepath, 'w') as f:
            json.dump(save_data, f, indent=2)
        logger.info(f"Custom prompt results saved to {filepath}")
        return filepath
    except Exception as e:
        logger.error(f"Error saving custom prompt results: {e}")
        raise


def get_custom_prompt_results_for_nct(nct_id: str) -> List[Dict]:
    """
    Get all custom prompt results for a given NCT ID
    
    Args:
        nct_id: The NCT ID to search for
        
    Returns:
        List of custom prompt result metadata
    """
    if not os.path.exists(ANALYSIS_OUTPUT_DIR):
        return []
    
    # Clean NCT ID for filename matching
    clean_nct_id = nct_id.replace('NCT', '').replace('/', '').replace('\\', '')
    
    results = []
    
    try:
        files = [f for f in os.listdir(ANALYSIS_OUTPUT_DIR) if f.endswith('.json')]
        
        for filename in files:
            if filename.startswith(clean_nct_id) and 'custom_prompt' in filename:
                filepath = os.path.join(ANALYSIS_OUTPUT_DIR, filename)
                try:
                    with open(filepath, 'r') as f:
                        data = json.load(f)
                    
                    if data.get('analysis_type') == 'custom_prompt':
                        results.append({
                            'filename': filename,
                            'filepath': filepath,
                            'timestamp': data.get('timestamp', ''),
                            'user_prompt': data.get('user_prompt', '')[:100] + '...' if len(data.get('user_prompt', '')) > 100 else data.get('user_prompt', ''),
                            'full_user_prompt': data.get('user_prompt', ''),
                            'selected_tables_count': len(data.get('selected_tables', [])),
                            'selected_figures_count': len(data.get('selected_figures', [])),
                            'success': data.get('success', False)
                        })
                        
                except (json.JSONDecodeError, IOError) as e:
                    logger.warning(f"Could not load custom prompt file {filename}: {e}")
        
        # Sort by timestamp (newest first)
        results.sort(key=lambda x: x['timestamp'], reverse=True)
        
    except OSError as e:
        logger.error(f"Error accessing analysis output directory: {e}")
    
    return results


def load_custom_prompt_results(filepath: str) -> Optional[Dict]:
    """
    Load custom prompt results from file
    
    Args:
        filepath: Path to the custom prompt results file
        
    Returns:
        Dict with the custom prompt results, or None if loading fails
    """
    try:
        with open(filepath, 'r') as f:
            data = json.load(f)
        return data
    except (json.JSONDecodeError, IOError) as e:
        logger.error(f"Error loading custom prompt results from {filepath}: {e}")
        return None
