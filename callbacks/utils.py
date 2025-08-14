"""
Utility functions and shared state for callbacks
"""
import logging
from analyze_studies import GeminiLLMService

logger = logging.getLogger(__name__)

# Global Gemini service instance for trial analysis
try:
    gemini_service = GeminiLLMService()
except Exception as e:
    print(f"Warning: Could not initialize Gemini service: {e}")
    gemini_service = None

# Global variable to store current citations with trial data
current_citations = []

# Global variable to store current filtered dataframe
current_filtered_df = None

# Global variable to store current trials with reference information
current_trials_info = []

# Global variable to store current sponsors for discovery
current_sponsors = []

# Global variable to store current discovery results
current_discovery_result = None

# Global variables for trial selection state
hide_non_selected = False
selected_trials = set()


def clean_trial_data_for_json(trial_data):
    """Clean trial data to make it JSON serializable"""
    cleaned_data = {}
    for key, value in trial_data.items():
        try:
            if value is None:
                cleaned_data[key] = None
            elif isinstance(value, (str, int, float, bool)):
                cleaned_data[key] = value
            elif isinstance(value, (list, dict)):
                # Try to serialize to see if it's already JSON-compatible
                import json
                json.dumps(value)
                cleaned_data[key] = value
            else:
                # Convert to string for non-serializable types
                cleaned_data[key] = str(value)
        except Exception as e:
            logger.warning(f"Could not serialize field {key}: {e}")
            cleaned_data[key] = str(value) if value is not None else None
    
    return cleaned_data
