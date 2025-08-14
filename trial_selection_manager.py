"""
Trial Selection Manager for MSC Clinical Trials Dashboard
Handles saving and loading of named trial selections with metadata
"""
import os
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Set

logger = logging.getLogger(__name__)

# Directory for storing selection files
import os
ANALYSIS_OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "trial_selections")


class TrialSelectionManager:
    """Manages named trial selections with automatic saving and loading"""
    
    def __init__(self, selections_dir: str = SELECTIONS_DIR):
        self.selections_dir = selections_dir
        self._ensure_selections_dir()
    
    def _ensure_selections_dir(self):
        """Ensure selections directory exists"""
        os.makedirs(self.selections_dir, exist_ok=True)
    
    def _get_selection_filepath(self, selection_name: str) -> str:
        """Get the filepath for a named selection"""
        # Clean selection name for filename (remove invalid characters)
        clean_name = "".join(c for c in selection_name if c.isalnum() or c in (' ', '-', '_')).rstrip()
        clean_name = clean_name.replace(' ', '_')
        return os.path.join(self.selections_dir, f"{clean_name}_selection.json")
    
    def save_selection(self, selection_name: str, selected_trial_ids: List[str], 
                      filter_context: Dict = None) -> bool:
        """
        Save a named trial selection
        
        Args:
            selection_name: Name for this selection
            selected_trial_ids: List of NCT IDs that are selected
            filter_context: Optional filter context when selection was made
            
        Returns:
            bool: True if save successful, False otherwise
        """
        try:
            selection_data = {
                "selection_name": selection_name,
                "selected_trial_ids": selected_trial_ids,
                "selection_count": len(selected_trial_ids),
                "filter_context": filter_context or {},
                "created_timestamp": datetime.now().isoformat(),
                "last_modified": datetime.now().isoformat(),
                "version": "1.0"
            }
            
            filepath = self._get_selection_filepath(selection_name)
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(selection_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Saved trial selection '{selection_name}' with {len(selected_trial_ids)} trials")
            return True
            
        except Exception as e:
            logger.error(f"Error saving selection '{selection_name}': {e}")
            return False
    
    def load_selection(self, selection_name: str) -> Optional[Dict]:
        """
        Load a named trial selection
        
        Args:
            selection_name: The name of the selection to load
            
        Returns:
            Dict containing selection data or None if loading fails
        """
        filepath = self._get_selection_filepath(selection_name)
        
        if not os.path.exists(filepath):
            logger.warning(f"Selection file not found: {filepath}")
            return None
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                selection_data = json.load(f)
            
            logger.info(f"Loaded trial selection '{selection_name}' with {selection_data.get('selection_count', 0)} trials")
            return selection_data
            
        except (json.JSONDecodeError, IOError) as e:
            logger.error(f"Error loading selection '{selection_name}': {e}")
            return None
    
    def get_all_selections(self) -> List[Dict]:
        """
        Get a list of all saved trial selections
        
        Returns:
            List of dictionaries with selection metadata
        """
        if not os.path.exists(self.selections_dir):
            return []
        
        selections_list = []
        try:
            for filename in os.listdir(self.selections_dir):
                if filename.endswith('_selection.json'):
                    filepath = os.path.join(self.selections_dir, filename)
                    try:
                        with open(filepath, 'r', encoding='utf-8') as f:
                            selection_data = json.load(f)
                        
                        # Extract summary info
                        selections_list.append({
                            'selection_name': selection_data.get('selection_name', 'Unknown'),
                            'selection_count': selection_data.get('selection_count', 0),
                            'created_timestamp': selection_data.get('created_timestamp', ''),
                            'last_modified': selection_data.get('last_modified', ''),
                            'filter_context': selection_data.get('filter_context', {}),
                            'filepath': filepath
                        })
                    except (json.JSONDecodeError, IOError) as e:
                        logger.error(f"Error reading selection file {filename}: {e}")
                        continue
                        
        except OSError as e:
            logger.error(f"Error accessing selections directory: {e}")
        
        # Sort by last modified (newest first)
        selections_list.sort(key=lambda x: x.get('last_modified', ''), reverse=True)
        return selections_list
    
    def delete_selection(self, selection_name: str) -> bool:
        """
        Delete a named trial selection
        
        Args:
            selection_name: The name of the selection to delete
            
        Returns:
            bool: True if deletion successful, False otherwise
        """
        try:
            filepath = self._get_selection_filepath(selection_name)
            if os.path.exists(filepath):
                os.remove(filepath)
                logger.info(f"Deleted trial selection '{selection_name}'")
                return True
            else:
                logger.warning(f"Selection '{selection_name}' not found for deletion")
                return False
        except Exception as e:
            logger.error(f"Error deleting selection '{selection_name}': {e}")
            return False
    
    def selection_exists(self, selection_name: str) -> bool:
        """
        Check if a selection with the given name already exists
        
        Args:
            selection_name: The name to check
            
        Returns:
            bool: True if selection exists, False otherwise
        """
        filepath = self._get_selection_filepath(selection_name)
        return os.path.exists(filepath)
    
    def get_valid_selection_name(self, base_name: str) -> str:
        """
        Get a valid selection name, adding a number suffix if needed
        
        Args:
            base_name: The base name to use
            
        Returns:
            str: A valid, unique selection name
        """
        if not self.selection_exists(base_name):
            return base_name
        
        counter = 1
        while self.selection_exists(f"{base_name}_{counter}"):
            counter += 1
        
        return f"{base_name}_{counter}"


# Global selection manager instance
selection_manager = TrialSelectionManager()
