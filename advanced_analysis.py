"""
Advanced Analysis Module
Handles comprehensive trial design and results analysis using Gemini LLM with grounding
"""
import os
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any

try:
    from analyze_studies import GeminiLLMService
    from google.genai.types import GenerateContentConfig, Tool, GoogleSearch
    GEMINI_AVAILABLE = True
except ImportError as e:
    print(f"Warning: Gemini service not available: {e}")
    GEMINI_AVAILABLE = False
    GeminiLLMService = None

logger = logging.getLogger(__name__)

# Output directory for analysis results
import os
ANALYSIS_OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "analyses")


class AdvancedAnalysisManager:
    """Manages advanced trial analysis functionality"""
    
    def __init__(self, output_dir: str = ANALYSIS_OUTPUT_DIR):
        self.output_dir = output_dir
        if GEMINI_AVAILABLE and GeminiLLMService:
            try:
                self.gemini_service = GeminiLLMService()
            except Exception as e:
                logger.warning(f"Could not initialize Gemini service: {e}")
                self.gemini_service = None
        else:
            self.gemini_service = None
        self._ensure_output_dir()
    
    def _ensure_output_dir(self):
        """Ensure output directory exists"""
        os.makedirs(self.output_dir, exist_ok=True)
    
    def _ensure_nct_dir(self, nct_id: str) -> str:
        """Ensure NCT-specific directory exists and return path"""
        nct_dir = os.path.join(self.output_dir, nct_id)
        os.makedirs(nct_dir, exist_ok=True)
        return nct_dir
    
    def get_existing_analyses(self, nct_id: str) -> List[Dict]:
        """Get list of existing analysis files for an NCT ID"""
        nct_dir = os.path.join(self.output_dir, nct_id)
        if not os.path.exists(nct_dir):
            return []
        
        analyses = []
        try:
            files = [f for f in os.listdir(nct_dir) if f.endswith('.json')]
            for filename in files:
                filepath = os.path.join(nct_dir, filename)
                try:
                    with open(filepath, 'r') as f:
                        data = json.load(f)
                    
                    # Extract metadata for display
                    metadata = data.get('metadata', {})
                    analyses.append({
                        'filename': filename,
                        'filepath': filepath,
                        'timestamp': metadata.get('timestamp', 'Unknown'),
                        'formatted_timestamp': self._format_timestamp(metadata.get('timestamp', '')),
                        'design_facts': len(data.get('design', [])),
                        'results_facts': len(data.get('results', [])),
                        'total_facts': len(data.get('design', [])) + len(data.get('results', []))
                    })
                except (json.JSONDecodeError, IOError) as e:
                    logger.warning(f"Could not read analysis file {filepath}: {e}")
            
            # Sort by timestamp (newest first)
            analyses.sort(key=lambda x: x['timestamp'], reverse=True)
            
        except OSError as e:
            logger.error(f"Error accessing NCT directory {nct_dir}: {e}")
        
        return analyses
    
    def _format_timestamp(self, timestamp_str: str) -> str:
        """Format timestamp for display"""
        try:
            dt = datetime.fromisoformat(timestamp_str)
            return dt.strftime('%Y-%m-%d %H:%M:%S')
        except:
            return timestamp_str
    
    def create_analysis_prompt(self, nct_id: str, trial_data: Dict) -> str:
        """Create the analysis prompt with trial context"""
        
        # Extract key trial information
        title = trial_data.get('briefTitle', 'Unknown Title')
        summary = trial_data.get('briefSummary', {}).get('textblock', 'No summary available')
        detailed_description = trial_data.get('detailedDescription', {}).get('textblock', '')
        
        # Get intervention information
        interventions = trial_data.get('interventionsModule', {}).get('interventions', [])
        intervention_text = ""
        if interventions:
            intervention_names = [i.get('name', 'Unknown') for i in interventions]
            intervention_text = f"Interventions: {', '.join(intervention_names)}\n"
        
        # Get design information
        design_info = trial_data.get('designModule', {})
        design_text = ""
        if design_info:
            design_parts = []
            if design_info.get('phases'):
                design_parts.append(f"Phase: {', '.join(design_info['phases'])}")
            if design_info.get('studyType'):
                design_parts.append(f"Study Type: {design_info['studyType']}")
            if design_info.get('designInfo', {}).get('allocation'):
                design_parts.append(f"Allocation: {design_info['designInfo']['allocation']}")
            if design_info.get('designInfo', {}).get('interventionModel'):
                design_parts.append(f"Model: {design_info['designInfo']['interventionModel']}")
            if design_parts:
                design_text = f"Design: {'; '.join(design_parts)}\n"
        
        # Get enrollment information
        enrollment_info = trial_data.get('designModule', {}).get('enrollmentInfo', {})
        enrollment_text = ""
        if enrollment_info:
            count = enrollment_info.get('count', 'Unknown')
            enrollment_text = f"Target Enrollment: {count}\n"
        
        # Combine context passages
        context_passages = []
        
        # Add basic trial information
        context_passages.append(f"CTX_001: Title: {title}")
        context_passages.append(f"CTX_002: Brief Summary: {summary}")
        
        if detailed_description:
            context_passages.append(f"CTX_003: Detailed Description: {detailed_description}")
        
        if intervention_text:
            context_passages.append(f"CTX_004: {intervention_text.strip()}")
        
        if design_text:
            context_passages.append(f"CTX_005: {design_text.strip()}")
        
        if enrollment_text:
            context_passages.append(f"CTX_006: {enrollment_text.strip()}")
        
        # Add conditions/eligibility if available
        conditions = trial_data.get('conditionsModule', {}).get('conditions', [])
        if conditions:
            context_passages.append(f"CTX_007: Conditions: {', '.join(conditions)}")
        
        eligibility = trial_data.get('eligibilityModule', {})
        if eligibility.get('eligibilityCriteria'):
            context_passages.append(f"CTX_008: Eligibility: {eligibility['eligibilityCriteria']}")
        
        # Create the combined context
        retrieved_document_chunks = "\n\n".join(context_passages)
        
        # Create the analysis prompt
        prompt = f"""<<SYSTEM>>
You are a medical evidence analyst. Your job is to summarise clinical-trial information ONLY from the
supplied context passages. Cite each claim with its passage ID. If a claim is not fully supported,
respond "INSUFFICIENT EVIDENCE".

<<USER>>
Study ID: {nct_id}

Task:
1. Extract details of TRIAL DESIGN (phase, enrolment, randomisation, blinding, control, endpoints).
2. Extract TRIAL RESULTS (primary outcome metrics, statistical significance, adverse events).

Guidelines:
– Use ONLY non-government scientific literature in <CONTEXT>. Ignore press releases or registry pages.  
– Assign a numeric CONFIDENCE score (0–1) to each extracted fact. Only include facts with CONFIDENCE ≥ 0.80.  
– Output valid JSON exactly in the schema below—no prose.

Schema:
{{
  "study_id": "{nct_id}",
  "design": [
    {{"field": "<name>", "value": "<text>", "confidence": 0.<2 decimals>, "source_id": "<CTX_ID>"}}
  ],
  "results": [
    {{"endpoint": "<name>", "value": "<text>", "statistic": "<e.g., HR 0.65 (95% CI 0.45–0.92)>",
     "p_value": "<if given>", "confidence": 0.<2 decimals>, "source_id": "<CTX_ID>"}}
  ]
}}

<<CONTEXT>>
{retrieved_document_chunks}"""
        
        return prompt
    
    def run_analysis(self, nct_id: str, trial_data: Dict) -> tuple[Dict, str]:
        """Run advanced analysis and save results"""
        if not self.gemini_service:
            raise ValueError("Gemini service is not available. Please check your API key and dependencies.")
        
        try:
            # Create analysis prompt
            prompt = self.create_analysis_prompt(nct_id, trial_data)
            
            # Run analysis with grounding
            response = self.gemini_service.analyze_with_grounding(prompt)
            
            # Parse JSON response
            try:
                analysis_result = json.loads(response)
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse JSON response: {e}")
                # Try to extract JSON from response if it's wrapped in other text
                import re
                json_match = re.search(r'\{.*\}', response, re.DOTALL)
                if json_match:
                    try:
                        analysis_result = json.loads(json_match.group())
                    except json.JSONDecodeError:
                        raise ValueError(f"Invalid JSON response from analysis: {response}")
                else:
                    raise ValueError(f"No JSON found in response: {response}")
            
            # Add metadata
            timestamp = datetime.now().isoformat()
            analysis_result['metadata'] = {
                'nct_id': nct_id,
                'timestamp': timestamp,
                'analysis_version': '1.0',
                'model_used': 'gemini-2.0-flash-lite'
            }
            
            # Save to file
            nct_dir = self._ensure_nct_dir(nct_id)
            filename = f"analysis_{timestamp.replace(':', '-').replace('.', '-')}.json"
            filepath = os.path.join(nct_dir, filename)
            
            with open(filepath, 'w') as f:
                json.dump(analysis_result, f, indent=2)
            
            logger.info(f"Advanced analysis saved to {filepath}")
            return analysis_result, filepath
            
        except Exception as e:
            logger.error(f"Error in advanced analysis for {nct_id}: {e}")
            raise
    
    def load_analysis(self, filepath: str) -> Optional[Dict]:
        """Load an existing analysis from file"""
        try:
            with open(filepath, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            logger.error(f"Error loading analysis from {filepath}: {e}")
            return None


# Global analysis manager instance
advanced_analysis_manager = AdvancedAnalysisManager()


def format_analysis_for_display(analysis_data: Dict, filepath: str) -> Dict:
    """Format analysis data for UI display"""
    nct_id = analysis_data.get('study_id', 'Unknown')
    metadata = analysis_data.get('metadata', {})
    design_facts = analysis_data.get('design', [])
    results_facts = analysis_data.get('results', [])
    
    return {
        'nct_id': nct_id,
        'filepath': filepath,
        'filename': os.path.basename(filepath),
        'timestamp': metadata.get('timestamp', 'Unknown'),
        'formatted_timestamp': advanced_analysis_manager._format_timestamp(metadata.get('timestamp', '')),
        'model_used': metadata.get('model_used', 'Unknown'),
        'design_facts': design_facts,
        'results_facts': results_facts,
        'total_facts': len(design_facts) + len(results_facts),
        'design_count': len(design_facts),
        'results_count': len(results_facts)
    }
