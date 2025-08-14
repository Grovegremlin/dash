"""
PDF Analysis Module with JSON Output
Handles PDF analysis results and saves them in standardized JSON format linked to studies
"""
import os
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
from pdf_processor import pdf_processor, decode_pdf_content
from utils_stats import extract_tables_docai_bytes, tables_to_json

logger = logging.getLogger(__name__)

# Output directory for JSON files
import os
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "pdf_analysis_output")




class PDFAnalysisManager:
    """Manages PDF analysis results and JSON output"""
    
    def __init__(self, output_dir: str = OUTPUT_DIR):
        self.output_dir = output_dir
        self._ensure_output_dir()
    
    def _ensure_output_dir(self):
        """Ensure output directory exists"""
        os.makedirs(self.output_dir, exist_ok=True)
    
    def _generate_filename(self, nct_id: str, analysis_type: str, timestamp: str) -> str:
        """Generate standardized filename for analysis results"""
        # Clean NCT ID for filename
        clean_nct_id = nct_id.replace('NCT', '').replace('/', '').replace('\\', '')
        return f"{clean_nct_id}_{analysis_type}_{timestamp}.json"
    
    def _create_base_metadata(self, nct_id: str, filename: str, analysis_type: str) -> Dict[str, Any]:
        """Create base metadata for all analysis types"""
        timestamp = datetime.now().isoformat()
        return {
            "analysis_metadata": {
                "nct_id": nct_id,
                "analysis_type": analysis_type,
                "pdf_filename": filename,
                "analysis_timestamp": timestamp,
                "analysis_version": "1.0"
            }
        }
    
    def save_basic_analysis(self, nct_id: str, filename: str, analysis_result: Dict) -> str:
        """Save basic PDF analysis results to JSON"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_filename = self._generate_filename(nct_id, "basic_analysis", timestamp)
            output_path = os.path.join(self.output_dir, output_filename)
            
            # Create standardized output structure
            output_data = self._create_base_metadata(nct_id, filename, "basic_analysis")
            
            # Add analysis results
            output_data.update({
                "document_statistics": {
                    "text_length": analysis_result.get('text_length', 0),
                    "num_chunks": analysis_result.get('num_chunks', 0),
                    "success": analysis_result.get('success', False)
                },
                "summary": {
                    "final_summary": analysis_result.get('final_summary', ''),
                    "chunk_summaries": analysis_result.get('chunk_summaries', [])
                },
                "extracted_text": analysis_result.get('extracted_text', '')[:5000] + "..." if len(analysis_result.get('extracted_text', '')) > 5000 else analysis_result.get('extracted_text', ''),
                "error": analysis_result.get('error', None)
            })
            
            # Save to file
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(output_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Basic analysis saved to: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Error saving basic analysis for {nct_id}: {str(e)}")
            raise
    
    def save_assertions_analysis(self, nct_id: str, filename: str, assertions: List[Dict]) -> str:
        """Save assertions analysis results to JSON"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_filename = self._generate_filename(nct_id, "assertions", timestamp)
            output_path = os.path.join(self.output_dir, output_filename)
            
            # Create standardized output structure
            output_data = self._create_base_metadata(nct_id, filename, "assertions")
            
            # Add assertions analysis results
            sections_found = list(set(assertion.get('section', 'UNKNOWN') for assertion in assertions))
            
            output_data.update({
                "assertions_summary": {
                    "total_assertions": len(assertions),
                    "sections_analyzed": sections_found,
                    "assertion_types": list(set(assertion.get('type', 'unknown') for assertion in assertions))
                },
                "assertions": assertions,
                "analysis_notes": "Analysis focused on RESULTS, DISCUSSION, and CONCLUSION sections, plus sentences near tables/figures"
            })
            
            # Save to file
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(output_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Assertions analysis saved to: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Error saving assertions analysis for {nct_id}: {str(e)}")
            raise
    
    def save_stats_extraction(self, nct_id: str, filename: str, extracted_tables: List, tables_json: List[Dict]) -> str:
        """Save statistics extraction results to JSON"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_filename = self._generate_filename(nct_id, "stats_extraction", timestamp)
            output_path = os.path.join(self.output_dir, output_filename)
            
            # Create standardized output structure
            output_data = self._create_base_metadata(nct_id, filename, "stats_extraction")
            
            # Add stats extraction results
            output_data.update({
                "extraction_summary": {
                    "total_tables": len(extracted_tables),
                    "extraction_method": "Google Document AI",
                    "project_id": "538428011026",  # Document AI project ID
                    "processor_location": "us",
                    "processor_id": "88f84759cf9b4001"
                },
                "tables": tables_json,
                "analysis_notes": "Table extraction using Google Document AI processor"
            })
            
            # Save to file
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(output_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Stats extraction saved to: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Error saving stats extraction for {nct_id}: {str(e)}")
            raise
    
    def get_analysis_history(self, nct_id: str) -> List[Dict]:
        """Get analysis history for a specific NCT ID"""
        try:
            clean_nct_id = nct_id.replace('NCT', '').replace('/', '').replace('\\', '')
            history = []
            
            # Look for files matching the NCT ID
            for filename in os.listdir(self.output_dir):
                if filename.startswith(clean_nct_id) and filename.endswith('.json'):
                    filepath = os.path.join(self.output_dir, filename)
                    try:
                        with open(filepath, 'r', encoding='utf-8') as f:
                            data = json.load(f)
                            metadata = data.get('analysis_metadata', {})
                            history.append({
                                'filename': filename,
                                'filepath': filepath,
                                'analysis_type': metadata.get('analysis_type', 'unknown'),
                                'timestamp': metadata.get('analysis_timestamp', 'unknown'),
                                'pdf_filename': metadata.get('pdf_filename', 'unknown')
                            })
                    except Exception as e:
                        logger.warning(f"Could not read analysis file {filename}: {e}")
            
            # Sort by timestamp (newest first)
            history.sort(key=lambda x: x['timestamp'], reverse=True)
            return history
            
        except Exception as e:
            logger.error(f"Error getting analysis history for {nct_id}: {str(e)}")
            return []
    
    def load_analysis_result(self, filepath: str) -> Optional[Dict]:
        """Load a specific analysis result from file"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error loading analysis result from {filepath}: {str(e)}")
            return None


# Global PDF analysis manager instance
pdf_analysis_manager = PDFAnalysisManager()


def extract_nct_id_from_context(trial_data: Dict) -> str:
    """Extract NCT ID from trial context data"""
    # Try different possible keys for NCT ID
    for key in ['nctId', 'NCT ID', 'nct_id', 'id']:
        if key in trial_data:
            nct_id = trial_data[key]
            if nct_id and isinstance(nct_id, str):
                return nct_id
    
    # If no NCT ID found, return a placeholder
    return "UNKNOWN_NCT"


def perform_basic_analysis_with_save(pdf_content: bytes, filename: str, nct_id: str) -> tuple[Any, str]:
    """Perform basic PDF analysis and save results to JSON"""
    try:
        # Process PDF
        result = pdf_processor.process_pdf(pdf_content, filename)
        
        # Save results to JSON
        output_path = pdf_analysis_manager.save_basic_analysis(nct_id, filename, result)
        
        return result, output_path
        
    except Exception as e:
        logger.error(f"Error in basic analysis with save for {nct_id}: {str(e)}")
        raise


def perform_assertions_analysis_with_save(pdf_content: bytes, filename: str, nct_id: str) -> tuple[List[Dict], str]:
    """Perform assertions analysis and save results to JSON"""
    try:
        # Extract assertions
        assertions = pdf_processor.flag_assertions(pdf_content)
        
        # Save results to JSON
        output_path = pdf_analysis_manager.save_assertions_analysis(nct_id, filename, assertions)
        
        return assertions, output_path
        
    except Exception as e:
        logger.error(f"Error in assertions analysis with save for {nct_id}: {str(e)}")
        raise


def perform_stats_extraction_with_save(pdf_content: bytes, filename: str, nct_id: str) -> tuple[List, List[Dict], str]:
    """Perform statistics extraction and save results to JSON"""
    try:
        # Document AI settings
        project_id = "538428011026"
        location = "us"
        processor_id = "88f84759cf9b4001"
        
        # Extract tables using Document AI
        extracted_tables = extract_tables_docai_bytes(
            pdf_content, 
            project_id, 
            location, 
            processor_id
        )
        
        # Convert tables to JSON format
        tables_json = tables_to_json(extracted_tables)
        
        # Save results to JSON
        output_path = pdf_analysis_manager.save_stats_extraction(nct_id, filename, extracted_tables, tables_json)
        
        return extracted_tables, tables_json, output_path
        
    except Exception as e:
        logger.error(f"Error in stats extraction with save for {nct_id}: {str(e)}")
        raise
