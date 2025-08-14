"""
Assertion Testing Utilities
Handles the logic for testing assertions against tables and figures using Gemini LLM
"""
import logging
import json
import os
from datetime import datetime
from typing import List, Dict, Optional, Tuple, Any
from callbacks.utils import gemini_service

logger = logging.getLogger(__name__)

# Path to the analysis output directory
PROJECT_ROOT = os.getenv("MSC_PROJECT_ROOT", os.path.dirname(os.path.abspath(__file__)))
ANALYSIS_OUTPUT_DIR = os.getenv("PDF_ANALYSIS_OUTPUT_DIR", os.path.join(PROJECT_ROOT, "pdf_analysis_output"))


def extract_assertion_options(assertions_data: Dict) -> List[Dict]:
    """
    Extract assertion options for dropdown selection
    
    Args:
        assertions_data: The loaded assertions analysis data
        
    Returns:
        List of assertion options with text and metadata
    """
    assertions = assertions_data.get('assertions', [])
    options = []
    
    for i, assertion in enumerate(assertions):
        text = assertion.get('text', 'Unknown assertion')
        assertion_type = assertion.get('type', 'unknown')
        section = assertion.get('section', 'unknown')
        
        # Show the full assertion text instead of truncating
        display_text = text
        
        options.append({
            'label': f"[{assertion_type.upper()}] {display_text}",
            'value': i,  # Use index as value
            'full_text': text,
            'type': assertion_type,
            'section': section
        })
    
    return options


def extract_table_options(stats_data: Dict) -> List[Dict]:
    """
    Extract table options for selection from stats extraction data
    
    Args:
        stats_data: The loaded stats extraction data
        
    Returns:
        List of table options with metadata
    """
    tables = stats_data.get('tables', [])
    options = []
    
    for i, table in enumerate(tables):
        table_id = table.get('table_id', f'table_{i}')
        caption = table.get('caption', 'No caption')
        page = table.get('page', 'Unknown')
        
        # Create display label
        display_caption = caption[:80] + "..." if len(caption) > 80 else caption
        if not display_caption or display_caption.strip() == "":
            display_caption = "No caption available"
            
        label = f"Page {page}: {table_id} - {display_caption}"
        
        options.append({
            'label': label,
            'value': f'table_{i}'  # Use table index
        })
    
    return options


def extract_figure_options(chart_data: Dict) -> List[Dict]:
    """
    Extract figure/chart options for selection from chart analysis data
    
    Args:
        chart_data: The loaded chart analysis data
        
    Returns:
        List of figure options with metadata
    """
    options = []
    
    # Get main figure metadata
    chart_analysis = chart_data.get('chart_analysis', {})
    data = chart_analysis.get('data', {})
    figure_metadata = data.get('figure_metadata', {})
    
    figure_label = figure_metadata.get('figure_label', 'Unknown Figure')
    caption = figure_metadata.get('caption', 'No caption')
    
    # Get panels if they exist
    panels = data.get('panels', [])
    
    if panels:
        # Create options for each panel
        for i, panel in enumerate(panels):
            panel_label = panel.get('panel_label', f'Panel {i+1}')
            description = panel.get('description', 'No description')
            
            display_label = f"{figure_label} - Panel {panel_label}: {description}"
            
            options.append({
                'label': display_label,
                'value': f'panel_{i}'
            })
    else:
        # Single figure without panels
        options.append({
            'label': f"{figure_label}: {caption[:100]}{'...' if len(caption) > 100 else ''}",
            'value': 'figure_main'
        })
    
    return options


def test_assertion_against_table(assertion: Dict, table_data: Dict, table_metadata: Dict, verbose: bool = False) -> Dict:
    """
    Test a single assertion against a table using Gemini LLM
    
    Args:
        assertion: The assertion data (text, type, section)
        table_data: The table data from stats extraction
        table_metadata: Table metadata (id, caption, page)
        verbose: Whether to use the detailed/long version of the prompt
        
    Returns:
        Dictionary with test results
    """
    if not gemini_service:
        return {
            'success': False,
            'error': 'Gemini service not available',
            'result': None
        }
    
    try:
        # Prepare the prompt for testing (use verbose version if requested)
        if verbose:
            prompt = create_table_testing_prompt_long(assertion, table_data, table_metadata)
        else:
            prompt = create_table_testing_prompt(assertion, table_data, table_metadata)
        
        # Call Gemini LLM
        response = gemini_service.analyze_assertion_testing(prompt)
        
        # Parse the response
        result = parse_testing_response(response)
        
        return {
            'success': True,
            'result': result,
            'table_metadata': table_metadata,
            'assertion': assertion,
            'raw_response': response,
            'verbose': verbose
        }
        
    except Exception as e:
        logger.error(f"Error testing assertion against table: {str(e)}")
        return {
            'success': False,
            'error': str(e),
            'result': None
        }

def test_assertion_against_figure(assertion: Dict, figure_data: Dict, figure_metadata: Dict, verbose: bool = False) -> Dict:
    """
    Test a single assertion against a figure using Gemini LLM
    
    Args:
        assertion: The assertion data (text, type, section)
        figure_data: The figure data from chart analysis
        figure_metadata: Figure metadata (label, caption, panel info)
        verbose: Whether to use the detailed/long version of the prompt
        
    Returns:
        Dictionary with test results
    """
    if not gemini_service:
        return {
            'success': False,
            'error': 'Gemini service not available',
            'result': None
        }
    
    try:
        # Prepare the prompt for testing (use verbose version if requested)
        if verbose:
            prompt = create_figure_testing_prompt_long(assertion, figure_data, figure_metadata)
        else:
            prompt = create_figure_testing_prompt(assertion, figure_data, figure_metadata)
        
        # Call Gemini LLM
        response = gemini_service.analyze_assertion_testing(prompt)
        
        # Parse the response
        result = parse_testing_response(response)
        
        return {
            'success': True,
            'result': result,
            'figure_metadata': figure_metadata,
            'assertion': assertion,
            'raw_response': response,
            'verbose': verbose
        }
        
    except Exception as e:
        logger.error(f"Error testing assertion against figure: {str(e)}")
        return {
            'success': False,
            'error': str(e),
            'result': None
        }

def create_table_testing_prompt_long(assertion: Dict, table_data: Dict, table_metadata: Dict) -> str:
    """Create a prompt for testing an assertion against table data"""
    
    assertion_text = assertion.get('full_text', assertion.get('text', ''))
    assertion_type = assertion.get('type', 'unknown')
    
    table_id = table_metadata.get('table_id', 'Unknown')
    caption = table_metadata.get('caption', 'No caption')
    
    # Convert table data to a readable format
    rows = table_data.get('rows', [])
    table_content = format_table_for_prompt(rows)
    
    prompt = f"""
You are a clinical research expert tasked with evaluating whether clinical data supports, contradicts, or is irrelevant to a specific assertion.

**ASSERTION TO TEST:**
Type: {assertion_type}
Statement: "{assertion_text}"

**TABLE DATA:**
Table ID: {table_id}
Caption: {caption}
Content:
{table_content}

**TASK:**
Analyze the table data and determine if it:
1. SUPPORTS the assertion (provides evidence that confirms or validates the statement)
2. CONTRADICTS the assertion (provides evidence that refutes or contradicts the statement)  
3. NOT_RELEVANT (the data is not directly related to the assertion or insufficient to evaluate it)

**RESPONSE FORMAT:**
Return your analysis in the following JSON format:
{{
    "result": "SUPPORTS|CONTRADICTS|NOT_RELEVANT",
    "confidence": "HIGH|MEDIUM|LOW",
    "reasoning": "Detailed explanation of your analysis, referencing specific data points from the table",
    "key_data_points": ["List of specific data points that support your conclusion"],
    "limitations": "Any limitations or caveats in your analysis"
}}

Be thorough in your analysis and clearly explain your reasoning. Consider the statistical significance, clinical relevance, and methodological aspects when available.
"""
    
    return prompt


def create_table_testing_prompt(assertion: Dict, table_data: Dict, table_metadata: Dict) -> str:
    """
    Create a prompt for testing an assertion against table data, requesting a
    *concise* JSON-only answer (≤ 120 tokens, no null fields, no repetition).
    """
    assertion_text = assertion.get("full_text", assertion.get("text", ""))
    assertion_type = assertion.get("type", "unknown")

    table_id = table_metadata.get("table_id", "Unknown")
    caption  = table_metadata.get("caption",  "No caption")

    rows = table_data.get("rows", [])
    table_content = format_table_for_prompt(rows)

    prompt = f"""
    You are a clinical-research expert. Judge whether the TABLE DATA
    SUPPORTS, CONTRADICTS, or is NOT_RELEVANT to the ASSERTION.

    ### ASSERTION
    Type: {assertion_type}
    Text: "{assertion_text}"

    ### TABLE {table_id}
    Caption: {caption}
    {table_content}

    ### RESPONSE
    Return **one** JSON object **only** (no prose, no markdown).
    Rules:
    • Total output ≤ 120 tokens.  
    • Omit keys whose value would be null or empty.  
    • "reasoning" ≤ 40 tokens.  
    • List **≤ 3** key_data_points (compact form).  
    • Do not repeat the assertion or caption.

    Schema:
    {{
    "result": "SUPPORTS|CONTRADICTS|NOT_RELEVANT",
    "confidence": "HIGH|MEDIUM|LOW",
    "reasoning": "≤40-token explanation",
    "key_data_points": ["...","...","..."],
    "limitations": "≤30 tokens (optional)"
    }}
    """
    return prompt


def create_figure_testing_prompt(assertion: Dict,
                                     figure_data: Dict,
                                     figure_metadata: Dict) -> str:
    """
    Low-verbosity prompt for testing an assertion against figure data.
    Size guards:
      • Total JSON ≤ 120 tokens
      • "reasoning"   ≤ 30 tokens
      • "limitations" ≤ 20 tokens (optional)
      • ≤ 3 key_data_points
    """

    assertion_text = assertion.get("full_text", assertion.get("text", ""))
    assertion_type = assertion.get("type", "unknown")

    fig_label = figure_metadata.get("figure_label", "Unknown")
    caption   = figure_metadata.get("caption",       "No caption")
    panel     = figure_metadata.get("panel_label")
    descr     = figure_metadata.get("description", "")

    fig_content = format_figure_for_prompt(figure_data, figure_metadata)
    panel_info  = f" (Panel {panel}: {descr})" if panel else ""

    prompt = f"""
You are a clinical-research expert.  Decide whether the FIGURE DATA
SUPPORTS, CONTRADICTS, or is NOT_RELEVANT to the ASSERTION.

✱ HARD RULES
1. If patient populations mismatch (e.g., elevated-CRP vs CRP<4 mg/L) → 
   {{ "result":"NOT_RELEVANT","confidence":"HIGH","reasoning":"Population mismatch", "key_data_points":[], "limitations":"No data on target group" }}
2. If any SE/SEM value is missing:
   • Mention in "limitations" (≤20 tokens)
   • Lower "confidence" as needed.

### ASSERTION
Type: {assertion_type}
Text: "{assertion_text}"

### FIGURE {fig_label}{panel_info}
Caption: {caption}
{fig_content}

### RESPONSE (JSON only, omit nulls)
• Total output ≤ 120 tokens
• "reasoning" ≤ 30 tokens
• ≤ 3 "key_data_points"

{{
  "result":          "SUPPORTS | CONTRADICTS | NOT_RELEVANT",
  "confidence":      "HIGH | MEDIUM | LOW",
  "reasoning":       "<≤30-token explanation>",
  "key_data_points": ["pt1","pt2","pt3"],
  "limitations":     "<≤20-token caveat>"
}}
"""
    return prompt

def create_figure_testing_prompt_long(assertion: Dict, figure_data: Dict, figure_metadata: Dict) -> str:
    """Create a prompt for testing an assertion against figure data"""
    
    assertion_text = assertion.get('full_text', assertion.get('text', ''))
    assertion_type = assertion.get('type', 'unknown')
    
    figure_label = figure_metadata.get('figure_label', 'Unknown')
    caption = figure_metadata.get('caption', 'No caption')
    panel_label = figure_metadata.get('panel_label')
    description = figure_metadata.get('description', '')
    
    # Format figure data for the prompt
    figure_content = format_figure_for_prompt(figure_data, figure_metadata)
    
    panel_info = f" (Panel {panel_label}: {description})" if panel_label else ""
    
    prompt = f"""
You are a clinical research expert.  **MUST** follow these rules exactly, even if the data “looks” like it belongs:

 **IF** the assertion’s patient population (e.g. “elevated CRP”) does not match the figure’s population (e.g. “CRP <4 mg/L”), 
    **IMMEDIATELY** return:
    result = NOT_RELEVANT
    confidence = HIGH
    reasoning = “Population mismatch…”
    key_data_points = […]
    limitations = “No data on <…>”

**IF** any standard‐error (SE) value in the figure data is null or missing,  
    **THEN** you must:
    • note in “limitations” that SEM is unreported and precision cannot be assessed,  
    • lower your “confidence” accordingly,  
    • proceed with caution in “reasoning” about statistical significance.

**ASSERTION TO TEST:**
Type: {assertion_type}
Statement: "{assertion_text}"

**FIGURE DATA:**
Figure: {figure_label}{panel_info}
Caption: {caption}
Data Content:
{figure_content}

**TASK:**
Analyze the figure data and determine if it:
1. SUPPORTS the assertion (provides evidence that confirms or validates the statement)
2. CONTRADICTS the assertion (provides evidence that refutes or contradicts the statement)  
3. NOT_RELEVANT (the data is not directly related to the assertion or insufficient to evaluate it)

**RESPONSE FORMAT:**
Return your analysis in the following JSON format:
{{
    "result": "SUPPORTS|CONTRADICTS|NOT_RELEVANT",
    "confidence": "HIGH|MEDIUM|LOW",
    "reasoning": "Concise explanation highlighting key trends and specific data points from the figure."
    "key_data_points": ["List of specific data points that support your conclusion"],
    "limitations": "Any limitations or caveats in your analysis"
}}

Be thorough in your analysis and clearly explain your reasoning. Consider trends, statistical significance, clinical relevance, the size of standard‑error bars when available.
"""
    
    return prompt


def format_table_for_prompt(rows: List[List[str]]) -> str:
    """Format table rows for inclusion in LLM prompt"""
    if not rows:
        return "No table data available"
    
    # Limit the number of rows to avoid prompt size issues
    max_rows = 20
    formatted_rows = []
    
    for i, row in enumerate(rows[:max_rows]):
        if isinstance(row, list):
            # Join cells with | separator
            row_text = " | ".join(str(cell) for cell in row if cell)
            if row_text.strip():
                formatted_rows.append(f"Row {i+1}: {row_text}")
    
    if len(rows) > max_rows:
        formatted_rows.append(f"... ({len(rows) - max_rows} more rows not shown)")
    
    return "\n".join(formatted_rows) if formatted_rows else "No readable table data"


def format_figure_for_prompt(figure_data: Dict, figure_metadata: Dict) -> str:
    """Format figure data for inclusion in LLM prompt"""
    formatted_parts = []
    
    # Add chart type and description
    chart_type = figure_data.get('chart_type', 'Unknown')
    description = figure_metadata.get('description', '')
    
    formatted_parts.append(f"Chart Type: {chart_type}")
    if description:
        formatted_parts.append(f"Description: {description}")
    
    # Add axes information
    axes = figure_data.get('axes', {})
    if axes:
        x_axis = axes.get('x', {})
        y_axis = axes.get('y', {})
        
        if x_axis.get('name'):
            formatted_parts.append(f"X-axis: {x_axis.get('name')} ({x_axis.get('unit', 'no unit')})")
        if y_axis.get('name'):
            formatted_parts.append(f"Y-axis: {y_axis.get('name')} ({y_axis.get('unit', 'no unit')})")
    
    # Add series data (now include all series and timepoints)
    series = figure_data.get('series', [])
    if series:
        formatted_parts.append("Data Series:")
        for i, s in enumerate(series):  # Remove the slicing for all series
            label = s.get('label', f'Series {i+1}')
            points = s.get('points', [])
            point_count = len(points)
            formatted_parts.append(f"  - {label}: {point_count} data points")
            
            # Include all points instead of only a sample
            if points:
                for point in points:
                    x_val = point.get('x', 'N/A')
                    y_val = point.get('y', 'N/A')
                    se_val = point.get('se', 'N/A')
                    timepoint = point.get('timepoint_label', str(x_val))
                    formatted_parts.append(f"    Point at day {timepoint}: ({x_val}, {y_val}) ± SE {se_val}")
    
    # Add groups information
    groups = figure_data.get('groups', [])
    if groups:
        formatted_parts.append("Groups:")
        for group in groups:
            label = group.get('label', 'Unknown')
            formatted_parts.append(f"  - {label}")
    
    return "\n".join(formatted_parts) if formatted_parts else "No figure data available"

def parse_testing_response(response: str) -> Dict:
    """Parse the LLM response for assertion testing"""
    try:
        # Try to extract JSON from the response
        response_clean = response.strip()
        
        # Remove markdown code blocks if present
        if response_clean.startswith('```json'):
            response_clean = response_clean[7:]
        if response_clean.startswith('```'):
            response_clean = response_clean[3:]
        if response_clean.endswith('```'):
            response_clean = response_clean[:-3]
        
        # Parse JSON
        result = json.loads(response_clean.strip())
        
        # Validate required fields
        required_fields = ['result', 'confidence', 'reasoning']
        for field in required_fields:
            if field not in result:
                result[field] = 'Not provided'
        
        # Validate result value
        valid_results = ['SUPPORTS', 'CONTRADICTS', 'NOT_RELEVANT']
        if result['result'] not in valid_results:
            result['result'] = 'NOT_RELEVANT'
        
        # Validate confidence value
        valid_confidence = ['HIGH', 'MEDIUM', 'LOW']
        if result['confidence'] not in valid_confidence:
            result['confidence'] = 'MEDIUM'
        
        return result
        
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse JSON response: {e}")
        # Return a fallback result
        return {
            'result': 'NOT_RELEVANT',
            'confidence': 'LOW',
            'reasoning': f'Failed to parse LLM response. Raw response: {response[:200]}...',
            'key_data_points': [],
            'limitations': 'Response parsing failed'
        }
    except Exception as e:
        logger.error(f"Error parsing testing response: {e}")
        return {
            'result': 'NOT_RELEVANT',
            'confidence': 'LOW',
            'reasoning': f'Error processing response: {str(e)}',
            'key_data_points': [],
            'limitations': 'Processing error'
        }


def save_assertion_testing_results(nct_id: str, test_results: List[Dict], 
                                 assertion_data: Dict, selected_tables: List[str] = None, 
                                 selected_figures: List[str] = None) -> List[str]:
    """
    Save assertion testing results to separate JSON files (one per test)
    
    Args:
        nct_id: The NCT ID for the study
        test_results: List of test results from assertion testing
        assertion_data: The assertion being tested (text, type, section)
        selected_tables: List of selected table identifiers
        selected_figures: List of selected figure identifiers
        
    Returns:
        List[str]: Paths to the saved files
    """
    saved_files = []
    
    try:
        # Clean NCT ID
        clean_nct_id = nct_id.replace('NCT', '').replace('/', '').replace('\\', '')
        
        # Create base timestamp
        base_timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Ensure directory exists
        os.makedirs(ANALYSIS_OUTPUT_DIR, exist_ok=True)
        
        # Save each test result as a separate file
        for i, test_result in enumerate(test_results):
            # Create unique timestamp for each file (add milliseconds)
            unique_timestamp = f"{base_timestamp}_{i:03d}"
            
            # Determine data source type and identifier
            data_source_info = {}
            if test_result.get('table_metadata'):
                table_meta = test_result['table_metadata']
                data_source_type = "table"
                data_source_id = table_meta.get('table_id', f'table_{i}')
                data_source_info = {
                    'type': 'table',
                    'table_id': table_meta.get('table_id'),
                    'caption': table_meta.get('caption'),
                    'page': table_meta.get('page')
                }
            elif test_result.get('figure_metadata'):
                figure_meta = test_result['figure_metadata']
                data_source_type = "figure"
                figure_label = figure_meta.get('figure_label', 'unknown')
                panel_label = figure_meta.get('panel_label')
                data_source_id = f"{figure_label}_{panel_label}" if panel_label else figure_label
                data_source_info = {
                    'type': 'figure',
                    'figure_label': figure_meta.get('figure_label'),
                    'panel_label': figure_meta.get('panel_label'),
                    'caption': figure_meta.get('caption'),
                    'description': figure_meta.get('description')
                }
            else:
                data_source_type = "unknown"
                data_source_id = f"unknown_{i}"
                data_source_info = {'type': 'unknown'}
            
            # Create filename with data source info
            safe_data_source_id = "".join(c for c in data_source_id if c.isalnum() or c in ('_', '-')).rstrip()
            filename = f"{clean_nct_id}_assertion_testing_{data_source_type}_{safe_data_source_id}_{unique_timestamp}.json"
            filepath = os.path.join(ANALYSIS_OUTPUT_DIR, filename)
            
            # Prepare data structure for individual test
            testing_data = {
                'nct_id': nct_id,
                'timestamp': unique_timestamp,
                'assertion': assertion_data,
                'data_source': data_source_info,
                'test_result': test_result,
                'summary': {
                    'result': test_result.get('result', {}).get('result', 'UNKNOWN'),
                    'confidence': test_result.get('result', {}).get('confidence', 'UNKNOWN'),
                    'success': test_result.get('success', False)
                }
            }
            
            # Save to file
            with open(filepath, 'w') as f:
                json.dump(testing_data, f, indent=2)
            
            saved_files.append(filepath)
            logger.info(f"Saved individual assertion test result to {filepath}")
        
        return saved_files
        
    except Exception as e:
        logger.error(f"Error saving assertion testing results: {e}")
        raise


def get_assertion_testing_results_for_nct(nct_id: str) -> List[Dict]:
    """
    Get all assertion testing result files for a given NCT ID
    
    Args:
        nct_id: The NCT ID to search for
        
    Returns:
        List of available assertion testing result files with metadata
    """
    # Clean NCT ID
    clean_nct_id = nct_id.replace('NCT', '').replace('/', '').replace('\\', '')
    
    results = []
    
    if not os.path.exists(ANALYSIS_OUTPUT_DIR):
        return results
    
    try:
        # Get all JSON files in the directory
        files = [f for f in os.listdir(ANALYSIS_OUTPUT_DIR) if f.endswith('.json')]
        
        for filename in files:
            if filename.startswith(clean_nct_id) and 'assertion_testing' in filename:
                try:
                    filepath = os.path.join(ANALYSIS_OUTPUT_DIR, filename)
                    with open(filepath, 'r') as f:
                        data = json.load(f)
                    
                    # Check if this is the new individual format or old combined format
                    if 'data_source' in data and 'test_result' in data:
                        # New individual format
                        assertion = data.get('assertion', {})
                        data_source = data.get('data_source', {})
                        summary = data.get('summary', {})
                        timestamp = data.get('timestamp', 'unknown')
                        
                        # Create display information
                        assertion_full_text = assertion.get('text', 'Unknown assertion')
                        assertion_display_text = assertion_full_text[:80] + ('...' if len(assertion_full_text) > 80 else '')
                        
                        # Format data source info
                        if data_source.get('type') == 'table':
                            data_source_desc = f"Table: {data_source.get('table_id', 'Unknown')}"
                        elif data_source.get('type') == 'figure':
                            figure_label = data_source.get('figure_label', 'Unknown')
                            panel_label = data_source.get('panel_label')
                            data_source_desc = f"Figure: {figure_label}" + (f" Panel {panel_label}" if panel_label else "")
                        else:
                            data_source_desc = "Unknown data source"
                        
                        result_desc = summary.get('result', 'UNKNOWN')
                        confidence = summary.get('confidence', 'UNKNOWN')
                        
                        results.append({
                            'filename': filename,
                            'filepath': filepath,
                            'timestamp': timestamp,
                            'assertion_text': assertion_full_text,  # Store full text for filtering
                            'assertion_display_text': assertion_display_text,  # Store truncated text for display
                            'assertion_type': assertion.get('type', 'unknown'),
                            'data_source_desc': data_source_desc,
                            'result': result_desc,
                            'confidence': confidence,
                            'summary': f"{data_source_desc} → {result_desc} ({confidence})"
                        })
                    else:
                        # Old combined format - create entries for each test result
                        assertion = data.get('assertion', {})
                        test_results = data.get('test_results', [])
                        timestamp = data.get('timestamp', 'unknown')
                        
                        assertion_full_text = assertion.get('text', 'Unknown assertion')
                        assertion_display_text = assertion_full_text[:80] + ('...' if len(assertion_full_text) > 80 else '')
                        
                        for j, test_result in enumerate(test_results):
                            # Determine data source
                            if test_result.get('table_metadata'):
                                table_meta = test_result['table_metadata']
                                data_source_desc = f"Table: {table_meta.get('table_id', 'Unknown')}"
                            elif test_result.get('figure_metadata'):
                                figure_meta = test_result['figure_metadata']
                                figure_label = figure_meta.get('figure_label', 'Unknown')
                                panel_label = figure_meta.get('panel_label')
                                data_source_desc = f"Figure: {figure_label}" + (f" Panel {panel_label}" if panel_label else "")
                            else:
                                data_source_desc = f"Unknown source {j+1}"
                            
                            result_info = test_result.get('result', {})
                            result_desc = result_info.get('result', 'UNKNOWN')
                            confidence = result_info.get('confidence', 'UNKNOWN')
                            
                            results.append({
                                'filename': filename,
                                'filepath': filepath,
                                'timestamp': f"{timestamp}_part{j}",
                                'assertion_text': assertion_full_text,  # Store full text for filtering
                                'assertion_display_text': assertion_display_text,  # Store truncated text for display
                                'assertion_type': assertion.get('type', 'unknown'),
                                'data_source_desc': data_source_desc,
                                'result': result_desc,
                                'confidence': confidence,
                                'summary': f"{data_source_desc} → {result_desc} ({confidence})",
                                'test_index': j  # For extracting specific test from combined file
                            })
                        
                except (json.JSONDecodeError, IOError, KeyError) as e:
                    logger.warning(f"Error processing file {filename}: {e}")
                    continue
        
        # Sort by timestamp (newest first)
        results.sort(key=lambda x: x['timestamp'], reverse=True)
        
    except OSError as e:
        logger.error(f"Error accessing analysis output directory: {e}")
    
    return results


def load_assertion_testing_results(filepath: str, test_index: int = None) -> Optional[Dict]:
    """
    Load assertion testing results from a JSON file
    
    Args:
        filepath: Path to the assertion testing results file
        test_index: For old combined format files, specify which test to extract
        
    Returns:
        Dictionary with testing results or None if loading fails
    """
    try:
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        # Check if this is the new individual format or old combined format
        if 'data_source' in data and 'test_result' in data:
            # New individual format - return as is
            return data
        elif test_index is not None and 'test_results' in data:
            # Old combined format - extract specific test
            test_results = data.get('test_results', [])
            if test_index < len(test_results):
                # Convert to new format structure
                test_result = test_results[test_index]
                
                # Determine data source info
                data_source_info = {}
                if test_result.get('table_metadata'):
                    table_meta = test_result['table_metadata']
                    data_source_info = {
                        'type': 'table',
                        'table_id': table_meta.get('table_id'),
                        'caption': table_meta.get('caption'),
                        'page': table_meta.get('page')
                    }
                elif test_result.get('figure_metadata'):
                    figure_meta = test_result['figure_metadata']
                    data_source_info = {
                        'type': 'figure',
                        'figure_label': figure_meta.get('figure_label'),
                        'panel_label': figure_meta.get('panel_label'),
                        'caption': figure_meta.get('caption'),
                        'description': figure_meta.get('description')
                    }
                
                return {
                    'nct_id': data.get('nct_id'),
                    'timestamp': data.get('timestamp'),
                    'assertion': data.get('assertion'),
                    'data_source': data_source_info,
                    'test_result': test_result,
                    'summary': {
                        'result': test_result.get('result', {}).get('result', 'UNKNOWN'),
                        'confidence': test_result.get('result', {}).get('confidence', 'UNKNOWN'),
                        'success': test_result.get('success', False)
                    }
                }
            else:
                return None
        else:
            # Old combined format without test index - return as is for backward compatibility
            return data
            
    except (json.JSONDecodeError, IOError) as e:
        logger.error(f"Error loading assertion testing results from {filepath}: {e}")
        return None


def check_existing_results_for_combination(nct_id: str, assertion_text: str, 
                                         selected_tables: List[str] = None, 
                                         selected_figures: List[str] = None) -> List[Dict]:
    """
    Check if there are existing results for a specific assertion and data combination
    
    Args:
        nct_id: The NCT ID
        assertion_text: The assertion text to match
        selected_tables: Currently selected table identifiers
        selected_figures: Currently selected figure identifiers
        
    Returns:
        List of matching existing result files
    """
    all_results = get_assertion_testing_results_for_nct(nct_id)
    matching_results = []
    
    for result in all_results:
        try:
            # Load the full data to check assertion and data sources
            data = load_assertion_testing_results(result['filepath'])
            if not data:
                continue
            
            # Check if assertion matches (partial text match)
            stored_assertion = data.get('assertion', {}).get('text', '')
            if assertion_text.strip().lower() in stored_assertion.strip().lower() or stored_assertion.strip().lower() in assertion_text.strip().lower():
                # Check if data sources overlap
                stored_tables = set(data.get('selected_tables', []))
                stored_figures = set(data.get('selected_figures', []))
                current_tables = set(selected_tables or [])
                current_figures = set(selected_figures or [])
                
                # Consider it a match if there's any overlap in data sources
                if (stored_tables & current_tables) or (stored_figures & current_figures):
                    matching_results.append(result)
                    
        except Exception as e:
            logger.warning(f"Error checking result file {result['filepath']}: {e}")
            continue
    
    return matching_results
