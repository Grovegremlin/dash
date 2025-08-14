"""
Sponsor Trial Discovery Module
Uses grounded LLM to find potentially missing trials for selected sponsors
"""
import json
import os
import logging
from datetime import datetime
from typing import List, Dict, Optional, Tuple, Any
from analyze_studies import GeminiLLMService

logger = logging.getLogger(__name__)

# Output directory for discovery results
PROJECT_ROOT = os.getenv("MSC_PROJECT_ROOT", os.path.dirname(os.path.abspath(__file__)))
SPONSOR_DISCOVERY_OUTPUT_DIR = os.getenv("SPONSOR_DISCOVERY_OUTPUT_DIR", os.path.join(PROJECT_ROOT, "sponsor_discovery_output"))

class SponsorTrialDiscovery:
    """Handles sponsor-based trial discovery using grounded LLM"""
    
    def __init__(self):
        self.gemini_service = GeminiLLMService()
        self._ensure_output_dir()
    
    def _ensure_output_dir(self):
        """Ensure output directory exists"""
        os.makedirs(SPONSOR_DISCOVERY_OUTPUT_DIR, exist_ok=True)
    
    def discover_missing_trials(self, sponsor_names: List[str], 
                              current_trials: List[Dict], 
                              filters: Dict) -> Dict[str, Any]:
        """
        Discover potentially missing trials for given sponsors
        
        Args:
            sponsor_names: List of sponsor names to search for
            current_trials: List of currently displayed trials
            filters: Applied filters (phase, therapeutic area, etc.)
            
        Returns:
            Dictionary containing discovered trials and metadata
        """
        try:
            # Create search prompt
            prompt = self._create_discovery_prompt(sponsor_names, current_trials, filters)
            
            # Use grounded search to find additional trials
            response = self.gemini_service.analyze_with_grounding(prompt)
            
            # Parse the response to extract trial information
            discovered_trials = self._parse_discovery_response(response)
            
            # Save results
            result = {
                'timestamp': datetime.now().isoformat(),
                'sponsors_searched': sponsor_names,
                'filters_applied': filters,
                'current_trials_count': len(current_trials),
                'current_trials': [trial.get('nctId', 'Unknown') for trial in current_trials],
                'discovered_trials': discovered_trials,
                'discovery_response': response,
                'total_discovered': len(discovered_trials)
            }
            
            output_path = self._save_discovery_results(result)
            result['output_path'] = output_path
            
            return result
            
        except Exception as e:
            logger.error(f"Error in trial discovery: {e}")
            return {
                'error': str(e),
                'sponsors_searched': sponsor_names,
                'discovered_trials': [],
                'total_discovered': 0
            }
    
    def _create_discovery_prompt(self, sponsor_names: List[str], 
                               current_trials: List[Dict], 
                               filters: Dict) -> str:
        """Create a prompt for discovering missing trials"""
        
        # Build filter description
        filter_desc = []
        if filters.get('phase'):
            filter_desc.append(f"Phase: {', '.join(filters['phase'])}")
        if filters.get('therapeutic_area'):
            filter_desc.append(f"Therapeutic areas: {', '.join(filters['therapeutic_area'])}")
        if filters.get('cell_source'):
            filter_desc.append(f"Cell sources: {', '.join(filters['cell_source'])}")
        if filters.get('region'):
            filter_desc.append(f"Regions: {', '.join(filters['region'])}")
        
        filters_text = "; ".join(filter_desc) if filter_desc else "No specific filters"
        
        # Get current trial NCT IDs
        current_nct_ids = [trial.get('nctId', 'Unknown') for trial in current_trials]
        current_nct_text = ", ".join(current_nct_ids) if current_nct_ids else "None"
        
        prompt = f"""
You are a clinical trials research assistant. I need you to search for mesenchymal stem cell (MSC) clinical trials that might be missing from my current analysis.

**SPONSORS TO SEARCH FOR:**
{', '.join(sponsor_names)}

**SEARCH CRITERIA:**
- Focus on Phase 2 and above clinical trials
- Must involve mesenchymal stem cells (MSCs), stromal cells, or related cell therapies
- Applied filters: {filters_text}
- Exclude trials that are clearly pre-clinical or Phase 1 only

**CURRENT TRIALS ALREADY INCLUDED:**
{current_nct_text}

**TASK:**
Search for additional clinical trials sponsored by or involving the specified sponsors that match the criteria and are NOT in the current list. For each potentially missing trial, provide:

1. NCT ID (if available)
2. Official study title
3. Sponsor name
4. Phase
5. Study status
6. Brief description of the intervention
7. Therapeutic area/indication
8. Estimated enrollment
9. Why this trial might be relevant for MSC research

**OUTPUT FORMAT:**
Return your findings as a structured list. If you find relevant trials, format each as:

Trial [X]:
- NCT ID: [NCT number or "Not found"]
- Title: [Official title]
- Sponsor: [Primary sponsor]
- Phase: [Phase information]
- Status: [Current status]
- Intervention: [Brief description]
- Indication: [Therapeutic area]
- Enrollment: [Number of participants]
- Relevance: [Why this is relevant for MSC research]

If no additional relevant trials are found, clearly state "No additional relevant trials found for the specified sponsors."

Focus on trials that are likely to contain valuable data for MSC research analysis.
"""
        
        return prompt
    
    def _parse_discovery_response(self, response: str) -> List[Dict]:
        """Parse the LLM response to extract trial information"""
        discovered_trials = []
        
        try:
            # Look for trial entries in the response
            trial_sections = self._split_trials_from_response(response)
            
            for section in trial_sections:
                trial_info = self._extract_trial_info_from_section(section)
                if trial_info:
                    discovered_trials.append(trial_info)
        
        except Exception as e:
            logger.error(f"Error parsing discovery response: {e}")
        
        return discovered_trials
    
    def _split_trials_from_response(self, response: str) -> List[str]:
        """Split the response into individual trial sections"""
        # Look for patterns like "Trial [X]:" or "Trial X:"
        import re
        
        # Split by trial markers
        trial_pattern = r'Trial \[?\d+\]?:'
        sections = re.split(trial_pattern, response, flags=re.IGNORECASE)
        
        # Remove the first section (usually contains intro text)
        if len(sections) > 1:
            return sections[1:]
        
        # If no clear trial markers, try to split by NCT patterns
        nct_pattern = r'(?=- NCT ID:|NCT\d{8})'
        nct_sections = re.split(nct_pattern, response)
        
        return nct_sections if len(nct_sections) > 1 else [response]
    
    def _extract_trial_info_from_section(self, section: str) -> Optional[Dict]:
        """Extract structured trial information from a text section"""
        try:
            trial_info = {
                'nct_id': self._extract_field(section, ['NCT ID', 'NCT']),
                'title': self._extract_field(section, ['Title', 'Study Title']),
                'sponsor': self._extract_field(section, ['Sponsor', 'Primary Sponsor']),
                'phase': self._extract_field(section, ['Phase']),
                'status': self._extract_field(section, ['Status', 'Study Status']),
                'intervention': self._extract_field(section, ['Intervention', 'Treatment']),
                'indication': self._extract_field(section, ['Indication', 'Therapeutic Area', 'Condition']),
                'enrollment': self._extract_field(section, ['Enrollment', 'Participants']),
                'relevance': self._extract_field(section, ['Relevance', 'Why relevant']),
                'raw_section': section.strip()
            }
            
            # Only return if we have at least a title or NCT ID
            if trial_info['title'] or trial_info['nct_id']:
                return trial_info
                
        except Exception as e:
            logger.error(f"Error extracting trial info: {e}")
        
        return None
    
    def _extract_field(self, text: str, field_names: List[str]) -> str:
        """Extract a specific field from text using multiple possible field names"""
        import re
        
        for field_name in field_names:
            # Look for patterns like "Field Name: value"
            pattern = rf'{re.escape(field_name)}:\s*([^\n]*)'
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                value = match.group(1).strip()
                # Clean up common artifacts
                value = re.sub(r'^\[|\]$', '', value)  # Remove brackets
                if value and value.lower() not in ['not found', 'not available', 'n/a', 'none', 'unknown']:
                    return value
        
        return ""
    
    def _save_discovery_results(self, result: Dict) -> str:
        """Save discovery results to JSON file"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        sponsors_str = "_".join(result['sponsors_searched'][:2])  # Limit for filename
        filename = f"sponsor_discovery_{sponsors_str}_{timestamp}.json"
        filepath = os.path.join(SPONSOR_DISCOVERY_OUTPUT_DIR, filename)
        
        try:
            with open(filepath, 'w') as f:
                json.dump(result, f, indent=2)
            logger.info(f"Discovery results saved to: {filepath}")
            return filepath
        except Exception as e:
            logger.error(f"Error saving discovery results: {e}")
            return ""


# Global discovery service instance
sponsor_discovery_service = SponsorTrialDiscovery()
