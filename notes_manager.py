"""
Notes Manager for MSC Clinical Trials Dashboard
Handles saving and loading of trial-specific notes with simple formatting
"""
import os
import json
from datetime import datetime
from typing import Dict, Optional, List
import logging

logger = logging.getLogger(__name__)

# Directory for storing notes
import os
NOTES_DIR = os.path.join(os.path.dirname(__file__), "trial_notes")
# or

class NotesManager:
    """Manages trial-specific notes with automatic saving"""
    
    def __init__(self, notes_dir: str = NOTES_DIR):
        self.notes_dir = notes_dir
        self._ensure_notes_dir()
    
    def _ensure_notes_dir(self):
        """Ensure notes directory exists"""
        os.makedirs(self.notes_dir, exist_ok=True)
    
    def _get_notes_filepath(self, nct_id: str) -> str:
        """Get the filepath for a trial's notes"""
        # Clean NCT ID for filename
        clean_nct_id = nct_id.replace('NCT', '').replace('/', '').replace('\\', '')
        return os.path.join(self.notes_dir, f"{clean_nct_id}_notes.json")
    
    def load_notes(self, nct_id: str) -> Dict:
        """
        Load notes for a specific trial
        
        Args:
            nct_id: The NCT ID of the trial
            
        Returns:
            Dict containing notes data or empty structure if no notes exist
        """
        filepath = self._get_notes_filepath(nct_id)
        
        default_notes = {
            "nct_id": nct_id,
            "notes_content": "",
            "created_timestamp": datetime.now().isoformat(),
            "last_modified": datetime.now().isoformat(),
            "version": "1.0"
        }
        
        if not os.path.exists(filepath):
            return default_notes
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                notes_data = json.load(f)
                # Ensure all required fields exist
                for key, value in default_notes.items():
                    if key not in notes_data:
                        notes_data[key] = value
                return notes_data
        except (json.JSONDecodeError, IOError) as e:
            logger.error(f"Error loading notes for {nct_id}: {e}")
            return default_notes
    
    def save_notes(self, nct_id: str, notes_content: str) -> bool:
        """
        Save notes for a specific trial
        
        Args:
            nct_id: The NCT ID of the trial
            notes_content: The notes content to save
            
        Returns:
            bool: True if save successful, False otherwise
        """
        try:
            filepath = self._get_notes_filepath(nct_id)
            
            # Load existing data or create new
            existing_notes = self.load_notes(nct_id)
            
            # Update notes data
            notes_data = {
                "nct_id": nct_id,
                "notes_content": notes_content,
                "created_timestamp": existing_notes.get("created_timestamp", datetime.now().isoformat()),
                "last_modified": datetime.now().isoformat(),
                "version": "1.0"
            }
            
            # Save to file
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(notes_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Notes saved successfully for {nct_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error saving notes for {nct_id}: {e}")
            return False
    
    def get_all_trial_notes(self) -> List[Dict]:
        """
        Get a list of all trials that have notes
        
        Returns:
            List of dictionaries with trial notes metadata
        """
        if not os.path.exists(self.notes_dir):
            return []
        
        notes_list = []
        try:
            files = [f for f in os.listdir(self.notes_dir) if f.endswith('_notes.json')]
            
            for filename in files:
                filepath = os.path.join(self.notes_dir, filename)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        notes_data = json.load(f)
                        notes_list.append({
                            'nct_id': notes_data.get('nct_id', 'Unknown'),
                            'filename': filename,
                            'filepath': filepath,
                            'last_modified': notes_data.get('last_modified', 'Unknown'),
                            'has_content': bool(notes_data.get('notes_content', '').strip())
                        })
                except Exception as e:
                    logger.error(f"Error reading notes file {filename}: {e}")
                    
        except OSError as e:
            logger.error(f"Error accessing notes directory: {e}")
        
        # Sort by last modified (newest first)
        notes_list.sort(key=lambda x: x.get('last_modified', ''), reverse=True)
        return notes_list
    
    def delete_notes(self, nct_id: str) -> bool:
        """
        Delete notes for a specific trial
        
        Args:
            nct_id: The NCT ID of the trial
            
        Returns:
            bool: True if deletion successful, False otherwise
        """
        try:
            filepath = self._get_notes_filepath(nct_id)
            if os.path.exists(filepath):
                os.remove(filepath)
                logger.info(f"Notes deleted successfully for {nct_id}")
                return True
            return False
        except Exception as e:
            logger.error(f"Error deleting notes for {nct_id}: {e}")
            return False

# Global notes manager instance
notes_manager = NotesManager()
