"""
Trial Data Management Module
Handles adding new trials to the studies_canonicalized.json database with field enrichment
"""
import json
import os
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
from analyze_studies import GeminiLLMService, create_source_category_prompt, create_autologous_prompt, create_product_identification_prompt
from data_loader import normalize_cell_source, categorize_therapeutic_area_from_condition, extract_country

logger = logging.getLogger(__name__)

# Path to the main studies database
PROJECT_ROOT = os.getenv("MSC_PROJECT_ROOT", os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.getenv("MSC_DATA_DIR", os.path.join(PROJECT_ROOT, "cleaned_data_v4"))
STUDIES_JSON_PATH = os.getenv("STUDIES_JSON_PATH", os.path.join(DATA_DIR, "studies_canonicalized.json"))

class TrialDataManager:
    """Manages trial data operations including enrichment and persistence"""
    
    def __init__(self):
        self.gemini_service = GeminiLLMService()
    
    def add_trials_to_database(self, discovered_trials: List[Dict]) -> Dict[str, Any]:
        """
        Add new trials to the studies database with full field enrichment
        
        Args:
            discovered_trials: List of discovered trial data from LLM
            
        Returns:
            Dictionary with results of the addition process
        """
        try:
            # Load existing data
            existing_trials = self._load_existing_trials()
            existing_nct_ids = {trial.get('nctId') for trial in existing_trials if trial.get('nctId')}
            
            # Process each discovered trial
            added_trials = []
            duplicate_trials = []
            failed_trials = []
            
            for trial in discovered_trials:
                nct_id = trial.get('nct_id', trial.get('nctId', ''))
                
                # Check for duplicates
                if nct_id in existing_nct_ids:
                    duplicate_trials.append(nct_id)
                    continue
                
                try:
                    # Enrich trial data with all required fields
                    enriched_trial = self._enrich_trial_data(trial)
                    existing_trials.append(enriched_trial)
                    added_trials.append(nct_id)
                    
                except Exception as e:
                    logger.error(f"Failed to enrich trial {nct_id}: {e}")
                    failed_trials.append(nct_id)
            
            # Save updated data back to file
            if added_trials:
                self._save_trials_to_file(existing_trials)
            
            return {
                'success': True,
                'trials_added': len(added_trials),
                'added_nct_ids': added_trials,
                'duplicate_trials': duplicate_trials,
                'failed_trials': failed_trials,
                'message': f'Successfully added {len(added_trials)} trial{"s" if len(added_trials) != 1 else ""} to the database'
            }
            
        except Exception as e:
            logger.error(f"Error adding trials to database: {e}")
            return {
                'success': False,
                'trials_added': 0,
                'error': str(e),
                'message': f'Failed to add trials: {str(e)}'
            }
    
    def _load_existing_trials(self) -> List[Dict]:
        """Load existing trials from the JSON file"""
        try:
            with open(STUDIES_JSON_PATH, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error loading existing trials: {e}")
            return []
    
    def _save_trials_to_file(self, trials_data: List[Dict]) -> None:
        """Save trials data back to the JSON file"""
        # Create backup first
        backup_path = f"{STUDIES_JSON_PATH}.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        try:
            with open(STUDIES_JSON_PATH, 'r') as original:
                with open(backup_path, 'w') as backup:
                    backup.write(original.read())
        except Exception as e:
            logger.warning(f"Could not create backup: {e}")
        
        # Save updated data
        with open(STUDIES_JSON_PATH, 'w') as f:
            json.dump(trials_data, f, indent=2)
    
    def _enrich_trial_data(self, trial: Dict) -> Dict:
        """
        Enrich trial data with all required fields using LLM analysis
        
        Args:
            trial: Basic trial data from discovery
            
        Returns:
            Fully enriched trial data matching the database schema
        """
        # Extract basic information
        nct_id = trial.get('nct_id', trial.get('nctId', ''))
        title = trial.get('title', trial.get('briefTitle', ''))
        sponsor = trial.get('sponsor', trial.get('leadSponsorName', ''))
        status = trial.get('status', trial.get('overallStatus', 'UNKNOWN'))
        intervention = trial.get('intervention', '')
        indication = trial.get('indication', trial.get('condition', ''))
        phase = trial.get('phase', trial.get('phases', ''))
        
        # Create base trial structure
        enriched_trial = {
            "nctId": nct_id,
            "briefTitle": title,
            "officialTitle": title,  # Will be enriched by LLM
            "orgStudyId": "",
            "organizationFullName": sponsor,
            "organizationClass": "INDUSTRY" if sponsor else "UNKNOWN",
            "overallStatus": self._normalize_status(status),
            "startDate": "",
            "primaryCompletionDate": "",
            "completionDate": "",
            "studyType": "INTERVENTIONAL",
            "phases": self._normalize_phase(phase),
            "enrollmentCount": None,
            "leadSponsorName": sponsor,
            "responsiblePartyType": "SPONSOR",
            "healthyVolunteers": False,
            "sex": "ALL",
            "minimumAge": "",
            "stdAges": "",
            "hasResults": False,
            "referencesModule": {"references": []},
            "FDAOVERSIGHT": False,
            "LOCATIONS": [],
            "experimentalInterventionNames": [intervention] if intervention else [],
        }
        
        # Use LLM to enrich missing fields
        try:
            # Get MSC source category
            source_prompt = create_source_category_prompt(title, indication, intervention)
            msc_source = self.gemini_service.analyze_text(source_prompt)
            enriched_trial["msc_source_category"] = msc_source.strip().lower()
            enriched_trial["cellSource"] = normalize_cell_source(msc_source)
            enriched_trial["canonical_source"] = msc_source.strip().lower().replace('-', '_').replace(' ', '_')
            
            # Get autologous/allogeneic information
            autologous_prompt = create_autologous_prompt(title, indication, intervention)
            autologous_response = self.gemini_service.analyze_text(autologous_prompt)
            self._parse_donor_attributes(enriched_trial, autologous_response)
            
            # Get product identification
            product_prompt = create_product_identification_prompt({
                'briefTitle': title,
                'leadSponsorName': sponsor,
                'experimentalInterventionNames': [intervention] if intervention else []
            })
            product_response = self.gemini_service.analyze_text(product_prompt)
            enriched_trial["productIdentification"] = self._parse_product_identification(product_response)
            
            # Get additional trial details using a comprehensive prompt
            details_prompt = self._create_trial_details_prompt(trial)
            details_response = self.gemini_service.analyze_with_grounding(details_prompt)
            self._parse_trial_details(enriched_trial, details_response)
            
        except Exception as e:
            logger.warning(f"LLM enrichment failed for {nct_id}: {e}")
        
        # Set derived fields
        enriched_trial["therapeuticArea"] = categorize_therapeutic_area_from_condition(indication)
        enriched_trial["condition"] = indication
        enriched_trial["country"] = extract_country(sponsor)
        
        # Set default donor attributes if not set
        donor_fields = [
            "donor_autologous", "donor_allogeneic", "donor_donor_derived",
            "donor_related_donor", "donor_family_donor", "donor_recipient_derived",
            "donor_haploidentical", "donor_mobilised"
        ]
        for field in donor_fields:
            if field not in enriched_trial:
                enriched_trial[field] = False
        
        return enriched_trial
    
    def _create_trial_details_prompt(self, trial: Dict) -> str:
        """Create a comprehensive prompt to get additional trial details"""
        nct_id = trial.get('nct_id', trial.get('nctId', ''))
        title = trial.get('title', trial.get('briefTitle', ''))
        
        return f"""
        Find additional details for clinical trial {nct_id} titled "{title}".
        
        Please provide the following information in a structured format:
        
        1. **Official Title**: The full official title of the study
        2. **Organization Study ID**: The sponsor's internal study identifier
        3. **Start Date**: When the study started (format: YYYY-MM-DD)
        4. **Completion Date**: When the study completed or is expected to complete
        5. **Enrollment**: Number of participants enrolled or planned
        6. **Minimum Age**: Minimum age for participants
        7. **Standard Ages**: Age categories (e.g., ADULT, OLDER_ADULT)
        8. **Locations**: Countries or regions where the study is conducted
        9. **FDA Oversight**: Whether the study has FDA oversight (true/false)
        10. **Has Results**: Whether results are available (true/false)
        
        Format your response clearly with each field labeled.
        """
    
    def _parse_trial_details(self, trial: Dict, response: str) -> None:
        """Parse LLM response to extract trial details"""
        try:
            lines = response.split('\n')
            for line in lines:
                line = line.strip()
                if ':' in line:
                    key, value = line.split(':', 1)
                    key = key.strip().lower()
                    value = value.strip()
                    
                    if 'official title' in key and value:
                        trial['officialTitle'] = value
                    elif 'organization study id' in key and value:
                        trial['orgStudyId'] = value
                    elif 'start date' in key and value:
                        trial['startDate'] = self._parse_date(value)
                        if trial['startDate']:
                            trial['startYear'] = float(trial['startDate'][:4])
                    elif 'completion date' in key and value:
                        trial['completionDate'] = self._parse_date(value)
                        trial['primaryCompletionDate'] = trial['completionDate']
                        if trial['completionDate']:
                            trial['completionYear'] = float(trial['completionDate'][:4])
                    elif 'enrollment' in key and value:
                        try:
                            trial['enrollmentCount'] = float(value.split()[0])
                        except:
                            pass
                    elif 'minimum age' in key and value:
                        trial['minimumAge'] = value
                    elif 'standard ages' in key and value:
                        trial['stdAges'] = value
                    elif 'locations' in key and value:
                        trial['LOCATIONS'] = [loc.strip() for loc in value.split(',')]
                    elif 'fda oversight' in key:
                        trial['FDAOVERSIGHT'] = 'true' in value.lower()
                    elif 'has results' in key:
                        trial['hasResults'] = 'true' in value.lower()
        except Exception as e:
            logger.warning(f"Error parsing trial details: {e}")
    
    def _parse_donor_attributes(self, trial: Dict, response: str) -> None:
        """Parse autologous/allogeneic response"""
        response_lower = response.lower()
        trial["donor_autologous"] = 'autologous' in response_lower
        trial["donor_allogeneic"] = 'allogeneic' in response_lower
        trial["donor_donor_derived"] = 'donor' in response_lower and 'derived' in response_lower
        trial["donor_related_donor"] = 'related' in response_lower
        trial["donor_family_donor"] = 'family' in response_lower
        trial["donor_haploidentical"] = 'haploidentical' in response_lower
        trial["donor_mobilised"] = 'mobilized' in response_lower or 'mobilised' in response_lower
    
    def _parse_product_identification(self, response: str) -> Dict:
        """Parse product identification response"""
        return {
            "productName": "Unknown",
            "manufacturer": "Unknown", 
            "certainty": 0.5,
            "method": "LLM-based analysis during trial addition",
            "isCellular": True
        }
    
    def _normalize_status(self, status: str) -> str:
        """Normalize trial status"""
        if not status:
            return "UNKNOWN"
        status_upper = status.upper()
        valid_statuses = ["COMPLETED", "RECRUITING", "ACTIVE_NOT_RECRUITING", "TERMINATED", "WITHDRAWN", "SUSPENDED"]
        for valid_status in valid_statuses:
            if valid_status in status_upper:
                return valid_status
        return "UNKNOWN"
    
    def _normalize_phase(self, phase: str) -> str:
        """Normalize trial phase"""
        if not phase:
            return "NOT_SPECIFIED"
        phase_upper = phase.upper().replace('PHASE ', '').replace('PHASE', '').strip()
        if '1' in phase_upper and '2' in phase_upper:
            return "PHASE1_PHASE2"
        elif '2' in phase_upper and '3' in phase_upper:
            return "PHASE2_PHASE3"
        elif '1' in phase_upper:
            return "PHASE1"
        elif '2' in phase_upper:
            return "PHASE2"
        elif '3' in phase_upper:
            return "PHASE3"
        elif '4' in phase_upper:
            return "PHASE4"
        else:
            return "NOT_SPECIFIED"
    
    def _parse_date(self, date_str: str) -> str:
        """Parse date string to ISO format"""
        try:
            # Try to parse common date formats
            for fmt in ['%Y-%m-%d', '%Y-%m', '%Y', '%B %d, %Y', '%B %Y']:
                try:
                    dt = datetime.strptime(date_str.strip(), fmt)
                    return dt.strftime('%Y-%m-%dT00:00:00')
                except:
                    continue
        except:
            pass
        return ""

# Global instance
trial_data_manager = TrialDataManager()
