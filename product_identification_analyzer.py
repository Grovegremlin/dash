#!/usr/bin/env python3
"""
product_identification_analyzer.py

Analyzes studies with FDA oversight from studies_analyzed.json to identify
commercial product names using AI-powered web search capabilities.
"""

import json
import os
import concurrent.futures
from typing import Dict, Any, List
from dotenv import load_dotenv
from google import genai
from google.genai.types import GenerateContentConfig, Tool, GoogleSearch

# Load environment variables from .env file
load_dotenv()

class GeminiLLMService:
    """Service to interact with Google Gemini with grounding capabilities."""
    
    def __init__(self, api_key: str = None):
        # Either use passed key or fallback to env var
        api_key = api_key or os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError("GOOGLE_API_KEY not found in environment variables")

        # Instantiate client directly—no genai.configure()
        self.client = genai.Client(api_key=api_key)
        

    def analyze_with_grounding(self, text: str) -> str:
        """
        Generates content with web search grounding for more accurate results.
        """
        search_tool = Tool(google_search=GoogleSearch())
        try:
            response = self.client.models.generate_content(
                model='gemini-2.0-flash-lite',
                contents=text,
                config=GenerateContentConfig(
                    tools=[search_tool],
                    temperature=0.1,
                    max_output_tokens=200
                )
            )
            return response.text.strip()
        except Exception as e:
            print(f"Error in analyze_with_grounding: {e}")
            return f"Error: {str(e)}"


def create_product_identification_prompt_search(trial_data: Dict[str, Any]) -> str:
    """
    Builds the LLM prompt used to identify the commercial product name
    (if any) from a ClinicalTrials.gov–style record.
    """
    trial_json = json.dumps(trial_data, indent=2)

    return f"""You are a **Clinical‑Trial Product Identifier** with full web‑search capabilities.

Given the following clinical‑trial record in JSON, your goal is to determine
whether a **proprietary / branded** therapy (e.g., "Remestemcel‑L", "Prochymal")
is being tested, or whether the cells/devices are non‑proprietary.

**How to decide**

1. Parse titles, interventions, and sponsor information.  
2. Search the web (press releases, pipeline pages, PubMed) to confirm any
   suspected brand/trade name.  
3. Assign a **confidence score** (`0‒1`).  
   • If confidence ≥ 0.80 *and* a clear brand name is found → report that name.  
   • Otherwise → treat the therapy as **non‑proprietary**.

**Return only this JSON**

```json
{{
  "productName": "<brand name | Non‑proprietary (generic)>",
  "manufacturer": "<company | institution | Unknown>",
  "certainty": <float 0–1>,
  "method": "<one‑sentence rationale>"
}}
```

Here's the trial:

{trial_json}

Provide only the JSON – no extra commentary.
"""


def process_single_study(study: Dict[str, Any], gemini_service: GeminiLLMService) -> Dict[str, Any]:
    """
    Process a single study to identify commercial products.
    
    Args:
        study: The study data dictionary
        gemini_service: The Gemini service instance
    
    Returns:
        The study with added product identification information
    """
    try:
        # Create the prompt
        prompt = create_product_identification_prompt_search(study)
        
        # Get the product identification response
        response = gemini_service.analyze_with_grounding(prompt)
        
        # Try to parse the JSON response
        try:
            # Extract JSON from response if it's wrapped in markdown
            if "```json" in response:
                json_start = response.find("```json") + 7
                json_end = response.find("```", json_start)
                json_str = response[json_start:json_end].strip()
            elif "{" in response and "}" in response:
                # Find the JSON object in the response
                start = response.find("{")
                end = response.rfind("}") + 1
                json_str = response[start:end]
            else:
                json_str = response
            
            product_info = json.loads(json_str)
            
            # Add the product identification to the study
            study['productIdentification'] = product_info
            
            print(f"✓ Processed {study.get('nctId', 'Unknown ID')}: {product_info.get('productName', 'Unknown')}")
            
        except json.JSONDecodeError as e:
            print(f"✗ JSON parsing error for {study.get('nctId', 'Unknown ID')}: {e}")
            print(f"Response was: {response}")
            study['productIdentification'] = {
                "productName": "Error - Invalid JSON response",
                "manufacturer": "Unknown",
                "certainty": 0.0,
                "source": "Error",
                "method": f"JSON parsing failed: {str(e)}"
            }
            
    except Exception as e:
        print(f"✗ Error processing {study.get('nctId', 'Unknown ID')}: {e}")
        study['productIdentification'] = {
            "productName": "Error - Processing failed",
            "manufacturer": "Unknown", 
            "certainty": 0.0,
            "source": "Error",
            "method": f"Processing error: {str(e)}"
        }
    
    return study


def analyze_fda_oversight_studies(
    input_file: str = None,
    output_file: str = None,
    max_workers: int = 5
):
    """
    Analyzes studies with FDA oversight to identify commercial products.
    
    Args:
        input_file: Path to the input JSON file with analyzed studies
        output_file: Path to save the results
        max_workers: Number of concurrent workers for processing
    """
    
    # Set default paths if not provided
    if input_file is None:
        input_file = os.path.join(os.path.dirname(__file__), "cleaned_data_v4", "studies_analyzed.json")
    if output_file is None:
        output_file = os.path.join(os.path.dirname(__file__), "cleaned_data_v4", "studies_with_product_identification.json")
    
    # Load the studies from the JSON file
    print(f"Loading studies from {input_file}...")
    with open(input_file, 'r') as f:
        all_studies = json.load(f)
    
    # Filter studies with FDA oversight
    fda_studies = [study for study in all_studies if study.get('FDAOVERSIGHT') is True]
    
    print(f"Found {len(fda_studies)} studies with FDA oversight out of {len(all_studies)} total studies")
    
    if not fda_studies:
        print("No studies with FDA oversight found. Exiting.")
        return
    
    # Initialize the Gemini service
    try:
        gemini_service = GeminiLLMService()
        print("✓ Gemini service initialized successfully")
    except ValueError as e:
        print(f"✗ {e}")
        print("Please make sure you have a .env file with your GOOGLE_API_KEY.")
        print("You can copy .env.example to .env and fill in your API key.")
        return
    
    # Process studies concurrently
    print(f"Processing {len(fda_studies)} FDA oversight studies with {max_workers} concurrent workers...")
    
    processed_studies = []
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        # Submit all tasks
        future_to_study = {
            executor.submit(process_single_study, study, gemini_service): study 
            for study in fda_studies
        }
        
        # Collect results as they complete
        for future in concurrent.futures.as_completed(future_to_study):
            try:
                processed_study = future.result()
                processed_studies.append(processed_study)
            except Exception as e:
                original_study = future_to_study[future]
                print(f"✗ Failed to process {original_study.get('nctId', 'Unknown ID')}: {e}")
                # Add the original study with error info
                original_study['productIdentification'] = {
                    "productName": "Error - Future failed",
                    "manufacturer": "Unknown",
                    "certainty": 0.0,
                    "source": "Error", 
                    "method": f"Future execution failed: {str(e)}"
                }
                processed_studies.append(original_study)
    
    # Sort by NCT ID to maintain consistent ordering
    processed_studies.sort(key=lambda x: x.get('nctId', ''))
    
    # Create the output directory if it doesn't exist
    output_dir = os.path.dirname(output_file)
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    # Save the results
    with open(output_file, 'w') as f:
        json.dump(processed_studies, f, indent=2)
    
    print(f"\n✓ Product identification analysis complete!")
    print(f"✓ Results saved to '{output_file}'")
    print(f"✓ Processed {len(processed_studies)} studies with FDA oversight")
    
    # Print summary statistics
    successful_analyses = [s for s in processed_studies if not s.get('productIdentification', {}).get('productName', '').startswith('Error')]
    branded_products = [s for s in successful_analyses if s.get('productIdentification', {}).get('productName') != 'Non‑proprietary (generic)']
    
    print(f"\n📊 Summary Statistics:")
    print(f"   • Total FDA oversight studies: {len(processed_studies)}")
    print(f"   • Successful analyses: {len(successful_analyses)}")
    print(f"   • Branded/proprietary products identified: {len(branded_products)}")
    print(f"   • Generic/non-proprietary products: {len(successful_analyses) - len(branded_products)}")
    
    if branded_products:
        print(f"\n🔬 Branded Products Found:")
        for study in branded_products:
            product_info = study.get('productIdentification', {})
            print(f"   • {study.get('nctId')}: {product_info.get('productName')} "
                  f"(certainty: {product_info.get('certainty', 0):.2f})")


def enrich_studies_with_product_info(
    analyzed_file: str = None,
    product_file: str = None,
    output_file: str = None
):
    """
    Enriches studies from studies_analyzed.json with product identification data.

    Args:
        analyzed_file: Path to the studies_analyzed.json file.
        product_file: Path to the studies_with_product_identification.json file.
        output_file: Path to save the enriched data.
    """
    print("\n--- Starting Enrichment Process ---")
    
    # Set default paths if not provided
    if analyzed_file is None:
        analyzed_file = os.path.join(os.path.dirname(__file__), "cleaned_data_v4", "studies_analyzed.json")
    if product_file is None:
        product_file = os.path.join(os.path.dirname(__file__), "cleaned_data_v4", "studies_with_product_identification.json")
    if output_file is None:
        output_file = os.path.join(os.path.dirname(__file__), "cleaned_data_v4", "studies_product_enriched.json")
    
    # Load the base studies
    try:
        with open(analyzed_file, 'r') as f:
            all_studies = json.load(f)
        print(f"✓ Loaded {len(all_studies)} studies from '{analyzed_file}'")
    except FileNotFoundError:
        print(f"✗ Error: Input file not found at '{analyzed_file}'. Cannot proceed with enrichment.")
        return
    except json.JSONDecodeError:
        print(f"✗ Error: Could not decode JSON from '{analyzed_file}'.")
        return

    # Load the product identification data
    try:
        with open(product_file, 'r') as f:
            product_studies = json.load(f)
        print(f"✓ Loaded {len(product_studies)} studies with product identification from '{product_file}'")
    except FileNotFoundError:
        print(f"✗ Warning: Product identification file not found at '{product_file}'. Output will not be enriched.")
        product_studies = []
    except json.JSONDecodeError:
        print(f"✗ Error: Could not decode JSON from '{product_file}'.")
        return

    # Create a lookup dictionary for product identification data
    product_info_map = {
        study['nctId']: study.get('productIdentification')
        for study in product_studies
        if 'nctId' in study and 'productIdentification' in study
    }
    
    enriched_studies = []
    enrichment_count = 0
    
    # Iterate through all studies and enrich them
    for study in all_studies:
        nct_id = study.get('nctId')
        if nct_id and nct_id in product_info_map:
            study['productIdentification'] = product_info_map[nct_id]
            enrichment_count += 1
        enriched_studies.append(study)
        
    # Save the enriched data
    output_dir = os.path.dirname(output_file)
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        
    with open(output_file, 'w') as f:
        json.dump(enriched_studies, f, indent=2)
        
    print(f"\n✓ Enrichment complete!")
    print(f"✓ Enriched data for {enrichment_count} studies.")
    print(f"✓ Results saved to '{output_file}'")


if __name__ == "__main__":
    # Run the analysis
    #analyze_fda_oversight_studies()
    
    # Run the enrichment script
    enrich_studies_with_product_info()
