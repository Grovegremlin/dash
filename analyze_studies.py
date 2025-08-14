import os
import json
from google import genai
from google.genai.types import GenerateContentConfig, Tool, GoogleSearch
from dotenv import load_dotenv
import pandas as pd
import concurrent.futures
import logging

# Load environment variables from .env file
load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class GeminiLLMService:
    """Service to interact with Google Gemini."""
    
    
    def __init__(self, api_key: str = None):
        # Either use passed key or fallback to env var
        api_key = api_key or os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError("Google API key is required.")

        # Instantiate client directly—no genai.configure()
        self.client = genai.Client(api_key=api_key)
        

    def analyze_text(self, text: str) -> str:
        """
        Generates content directly from a given prompt string.
        """
        try:
            # Use GenerativeModel.generate_content with GenerationConfig
            response = self.client.models.generate_content(
                model="gemini-2.0-flash-lite",
                contents=text,
                config=GenerateContentConfig(
                    system_instruction="You are a concise summarizer.",
                    max_output_tokens=30,
                    temperature=0.1
                )
            )
            return response.text.strip()
        except Exception as e:
            print(f"Gemini LLM direct prompt error: {str(e)}")
            return ""

    def analyze_with_grounding(self, text: str) -> str:
        search_tool = Tool(google_search=GoogleSearch())
        try:
            response = self.client.models.generate_content(
                model="gemini-2.0-flash-lite",
                contents=[{"text": text}],
                config=GenerateContentConfig(
                    temperature=1.0,
                    max_output_tokens=1000,
                    tools=[search_tool]
                )
            )
            if response is None or not hasattr(response, "text"):
                print("GeminiReturn only a  API returned None or missing 'text'. Response:", response)
                return ""
            return response.text.strip()
        except Exception as e:
            print(f"Gemini LLM error: {e}")
            return ""
    
    def analyze_assertion_testing(self, text: str) -> str:
        """
        Generates content for assertion testing with appropriate token limits.
        """
        try:
            logger.info(f"Analyzing assertion testing for text: {text}")  
            response = self.client.models.generate_content(
                model="gemini-2.5-pro",
                contents=text,
                config=GenerateContentConfig(
                    system_instruction=(
                        "You are a clinical research expert analyzing whether data supports, contradicts, "
                        "or is irrelevant to research assertions. You must return only a valid JSON object as "
                        "specified below. Do not include any extra text, markdown formatting, or commentary. "
                        "If you cannot produce valid JSON, return an error JSON in the specified format."
                    ),
                    max_output_tokens=4096,
                    temperature=0.0
                )
            )
            logger.info(f"Gemini response: {response.text.strip()}")
            return response.text.strip()
        except Exception as e:
            print(f"Gemini LLM assertion testing error: {str(e)}")
            return ""

    def analyze_regulatory_with_grounding(self, text: str) -> str:
        """
        Generates regulatory analysis content with web search grounding using Gemini 2.5 Pro.
        """
        search_tool = Tool(google_search=GoogleSearch())
        try:
            logger.info(f"Analyzing regulatory status with grounding for text: {text[:100]}...")  
            response = self.client.models.generate_content(
                model="gemini-2.5-pro",
                contents=[{"text": text}],
                config=GenerateContentConfig(
                    system_instruction=(
                        "You are a regulatory-affairs & clinical-methods analyst. "
                        "Provide comprehensive analysis based on official regulatory sources only. "
                        "Search for and cite official regulatory documents from agencies like FDA, EMA, Health Canada, MHRA, TGA. "
                        "Use the web search tool to find the most recent and relevant regulatory information."
                    ),
                    temperature=0.3,
                    max_output_tokens=8000,
                    tools=[search_tool]
                )
            )
            if response is None or not hasattr(response, "text"):
                print("Gemini 2.5 Pro API returned None or missing 'text'. Response:", response)
                return ""
            logger.info(f"Gemini 2.5 Pro regulatory response received: {len(response.text)} characters")
            return response.text.strip()
        except Exception as e:
            print(f"Gemini 2.5 Pro regulatory analysis error: {e}")
            return ""

    def analyze_custom_prompt(self, text: str) -> str:
        """
        Generates content for custom user prompts with sufficient token limits.
        """
        try:
            logger.info(f"Analyzing custom prompt for text: {text[:100]}...")  
            response = self.client.models.generate_content(
                model="gemini-2.0-flash-lite",
                contents=text,
                config=GenerateContentConfig(
                    system_instruction=(
                        "You are a clinical research data analyst. "
                        "Provide comprehensive, detailed analysis based on the provided clinical trial data. "
                        "Be specific and reference relevant data points. "
                        "Use clear formatting with bullet points or numbered lists when appropriate. "
                        "If the data doesn't support a definitive answer, state that clearly."
                    ),
                    max_output_tokens=2048,
                    temperature=0.1
                )
            )
            logger.info(f"Gemini custom prompt response received: {len(response.text)} characters")
            return response.text.strip()
        except Exception as e:
            print(f"Gemini LLM custom prompt error: {str(e)}")
            return ""

def create_analysis_prompt(title: str, summary: str) -> str:
    """Creates a standardized prompt for the Gemini API."""
    return f"""
    Analyze the following clinical trial information to identify the specific type of mesenchymal stem cell (MSC) used.

    **Trial Title:** "{title}"
    **Trial Summary:** "{summary}"

    Based on the text, what is the mesenchymal stem cell type? (e.g., "adipose-derived", "bone marrow-derived", "umbilical cord-derived", "unspecified").
    Return only the cell type as a short string. If the source is not mentioned, return "unspecified".
    """

def create_source_category_prompt(title: str, summary: str, intervention_name: str = "") -> str:
    """Creates a prompt to extract the MSC source category."""
    intervention_text = f'**Intervention Name:** "{intervention_name}"\n' if intervention_name else ""
    return f"""
    Analyze the following clinical trial information to identify the specific source category of mesenchymal stem cells (MSC).

    **Trial Title:** "{title}"
    **Trial Summary:** "{summary}"
    {intervention_text}
    What is the MSC source category? (e.g., "adipose-derived", "bone marrow-derived", "umbilical cord-derived", "placenta-derived", "unspecified").
    Return only the source category as a short string. If not mentioned, return "unspecified".
    """

def create_source_category_prompt_broad(title: str, summary: str, intervention_name: str = "") -> str:
    """
    Creates a prompt to extract the stem cell (or cell product) source category.
    """
    intervention_text = f'**Intervention Name:** "{intervention_name}"\n' if intervention_name else ""
    return f"""
Identify the source category of the stem cells (or derived cell product) described below.

**Trial Title:** "{title}"
**Official title:** "{summary}"
{intervention_text}Return only the source category as a short lowercase string.

If not stated, return "unspecified".

Examples of possible outputs (not exhaustive):
"bone marrow-derived", "adipose-derived", "umbilical cord-derived", "placenta-derived",
"hematopoietic (CD34+)", "iPSC-derived", "embryonic", "neural stem cell-derived",
"amniotic", "dental pulp-derived", "unspecified".
"""

def create_autologous_prompt(title: str, summary: str, intervention_name: str = "") -> str:
    """Creates a prompt to determine if the MSCs are autologous or allogeneic."""
    intervention_text = f'**Intervention Name:** "{intervention_name}"\n' if intervention_name else ""
    return f"""
    Analyze the following clinical trial information to determine whether the mesenchymal stem cells (MSC) are autologous or allogeneic.

    **Trial Title:** "{title}"
    **Trial Summary:** "{summary}"
    {intervention_text}
    Are the MSCs "autologous", "allogeneic", or "unspecified"? Return only one of these as a short string.
    """

def create_processing_type_prompt(title: str, summary: str, intervention_name: str = "") -> str:
    """Creates a prompt to extract the MSC processing type."""
    intervention_text = f'**Intervention Name:** "{intervention_name}"\n' if intervention_name else ""
    return f"""
    Analyze the following clinical trial information to identify the processing type of the mesenchymal stem cells (MSC), such as "secretome", "exosome", "conditioned medium", or "unmodified cells".

    **Trial Title:** "{title}"
    **Trial Summary:** "{summary}"
    {intervention_text}
    What is the processing type? Return only a short string like "secretome", "exosome", "conditioned medium", "unmodified", or "unspecified".
    """

def create_delivery_route_prompt(title: str, summary: str, intervention_name: str = "") -> str:
    """Creates a prompt to extract the delivery route of the MSCs."""
    intervention_text = f'**Intervention Name:** "{intervention_name}"\n' if intervention_name else ""
    return f"""
    Analyze the following clinical trial information to identify the delivery route of the mesenchymal stem cells (MSC), such as "IV", "intrathecal", "intra-articular", "inhalation", etc.

    **Trial Title:** "{title}"
    **Trial Summary:** "{summary}"
    {intervention_text}
    What is the delivery route? Return only a short string like "IV", "intrathecal", "intra-articular", "inhalation", or "unspecified".
    """

def create_significant_sample_prompt(title: str, summary: str, intervention_name: str = "", enrollment_count: int = None, threshold: int = 50) -> str:
    """Creates a prompt to determine if the sample size is significant (>= threshold)."""
    intervention_text = f'**Intervention Name:** "{intervention_name}"\n' if intervention_name else ""
    enrollment_text = f'**Enrollment Count:** {enrollment_count}\n' if enrollment_count is not None else ""
    return f"""
    Analyze the following clinical trial information to determine if the sample size is significant.

    **Trial Title:** "{title}"
    **Trial Summary:** "{summary}"
    {intervention_text}{enrollment_text}
    Is the sample size (enrollment count) greater than or equal to {threshold}? Return only 'true' or 'false'.
    """

def analyze_enrollment_count(input_file: str, output_file: str, threshold: int):
    """
    Analyzes studies from an input JSON file to check if their enrollment count is over a given threshold.
    This function does not use an LLM.
    """
    # Load the studies from the JSON file
    with open(input_file, 'r') as f:
        studies = json.load(f)

    print(f"Analyzing enrollment count for {len(studies)} studies with threshold {threshold}...")

    # Analyze each study
    for study in studies:
        enrollment_count = study.get('enrollmentCount')
        if enrollment_count is not None:
            is_significant = enrollment_count >= threshold
            study['significant_sample_size_direct'] = is_significant
        else:
            study['significant_sample_size_direct'] = None

    # Create the output directory if it doesn't exist
    output_dir = os.path.dirname(output_file)
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    # Save the updated list of studies to a new JSON file
    with open(output_file, 'w') as f:
        json.dump(studies, f, indent=2)

    print(f"\nEnrollment count analysis complete. Results saved to '{output_file}'")


def analyze_studies(input_file: str, output_file: str, num_studies: int):
    """
    Analyzes a specified number of studies from the input JSON file and saves the results to a new JSON file.
    """
    # Load the studies from the JSON file
    with open(input_file, 'r') as f:
        studies = json.load(f)

    # Initialize the Gemini service
    try:
        gemini_service = GeminiLLMService()
    except ValueError as e:
        print(e)
        print("Please make sure you have a .env file with your GOOGLE_API_KEY.")
        print("You can copy .env.example to .env and fill in your API key.")
        return

    # Limit the number of studies to analyze
    studies_to_analyze = studies[:num_studies]
    print(f"Analyzing {len(studies_to_analyze)} studies...")

    def analyze_single_study(study):
        title = study.get('briefTitle', '')
        summary = study.get('officialTitle', '')
        # Use experimentalInterventionNames for context
        intervention_names = study.get('experimentalInterventionNames')
        if isinstance(intervention_names, list):
            intervention_name = ', '.join(intervention_names)
        elif isinstance(intervention_names, str):
            intervention_name = intervention_names
        else:
            intervention_name = ''
        # 1. MSC source category
        source_prompt = create_source_category_prompt_broad(title, summary, intervention_name)
        #logger.info(f"Source category prompt: {source_prompt}") 
        msc_source_category = gemini_service.analyze_text(source_prompt)
        study['msc_source_category'] = msc_source_category
        # 3. Processing type
        #proc_prompt = create_processing_type_prompt(title, summary, intervention_name)
        #processing_type = gemini_service.analyze_text(proc_prompt)
        #study['processing_type'] = processing_type
        return study

    analyzed_studies = []
    total = len(studies_to_analyze)
    with concurrent.futures.ThreadPoolExecutor() as executor:
        future_to_idx = {executor.submit(analyze_single_study, study): i for i, study in enumerate(studies_to_analyze)}
        for count, future in enumerate(concurrent.futures.as_completed(future_to_idx), 1):
            idx = future_to_idx[future]
            try:
                analyzed_study = future.result()
                analyzed_studies.append(analyzed_study)
            except Exception as exc:
                print(f"Study {idx+1} generated an exception: {exc}")
            print(f"Analyzed {count}/{total}", end='\r', flush=True)
    print(f"\nAnalysis complete. Results saved to '{output_file}'")

    # Create the output directory if it doesn't exist
    output_dir = os.path.dirname(output_file)
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    # Save the updated list of studies to a new JSON file
    with open(output_file, 'w') as f:
        json.dump(analyzed_studies, f, indent=2)

def create_regulatory_response_prompt(trial_data: dict, product_info: dict) -> str:
    """
    Creates a prompt that asks Gemini (with web-search tools) to find any 
    regulatory communications, approvals, refusals, safety recommendations,
    or other official actions by authorities such as the FDA or CDC 
    related to the given trial and product.
    
    Args:
        trial_data (dict): The clinical trial record as a dictionary.
        product_info (dict): The previously identified product information as a dictionary.
    Returns:
        str: The constructed prompt string including both trial and product info.
    """
    trial_json = json.dumps(trial_data, indent=2)
    product_info_json = json.dumps(product_info, indent=2)
    return f"""
You are a regulatory affairs analyst with full web-search capabilities.

Given the following clinical trial record and the previously identified product information, your goal is to:

Clinical Trial Record:
{trial_json}

Product Information:
{product_info_json}

1. Search for any regulatory actions (approvals, refusals, safety warnings, labels), formal recommendations, or meeting minutes 
   issued by the FDA (and if available, CDC) concerning this product or trial (e.g. via Drugs@FDA, openFDA, FDA press releases, FDA meeting transcripts, CDC guidance pages).
2. For each finding, extract:
   - **authority**: e.g. "FDA" or "CDC"
   - **actionType**: one of ["approval", "refusal", "warning", "recommendation", "label update", "other"]
   - **date**: ISO‐formatted date of the document or announcement
   - **summary**: a one-sentence description of the action or recommendation
   - **source**: URL to the official document or press release

Return a single JSON object with two top-level arrays:

```json
{{
  "regulatoryActions": [
    {{
      "authority": "FDA",
      "actionType": "approval",
      "date": "2019-05-10",
      "summary": "Approved Rexlemestrocel-L for chronic discogenic low back pain.",
      "source": "https://www.accessdata.fda.gov/drugsatfda_docs/label/2019/123456s000lbl.pdf"
    }},
    …
  ],
  "communications": [
    {{
      "authority": "CDC",
      "actionType": "recommendation",
      "date": "2020-02-15",
      "summary": "CDC issued guidance on monitoring patients receiving allogeneic MPCs.",
      "source": "https://www.cdc.gov/…"
    }},
    …
  ]
}}
    """

def create_compact_regulatory_prompt(trial_data: dict, product_info: dict) -> str:
    """
    Creates a compact but explicit prompt for Gemini to find regulatory actions.
    """
    trial_fields = {k: trial_data.get(k) for k in [
        'nctId', 'briefTitle', 'officialTitle', 'leadSponsorName', 'phases', 'enrollmentCount', 'LOCATIONS', 'experimentalInterventionNames'] if k in trial_data}
    product_fields = {k: product_info.get(k) for k in [
        'productName', 'manufacturer', 'source'] if k in product_info}
    trial_json = json.dumps(trial_fields, separators=(",", ":"))
    product_json = json.dumps(product_fields, separators=(",", ":"))
    return (
        f"Given this trial {trial_json} and product {product_json}, "
        "search for any official FDA or other regulatory actions (approval, refusal, warning, recommendation, label update, other) "
        "related to this product and this trial (regulator news that is related to this trial is much more valued). For each, return a JSON object with: "
        "authority, actionType, date, summary, and source. "
        "Example: "
        "[{{\"authority\":\"FDA\",\"actionType\":\"approval\",\"date\":\"2019-05-10\",\"summary\":\"Approved Rexlemestrocel-L for chronic discogenic low back pain.\",\"source\":\"https://www.accessdata.fda.gov/drugsatfda_docs/label/2019/123456s000lbl.pdf\"}}] "
        "If none found, return an empty list []."
    )

def create_regulatory_review_prompt(trial_id: str, verbosity: str = "medium") -> str:
    """
    Creates a comprehensive regulatory review prompt with verbosity options.
    
    Args:
        trial_id: The NCT ID of the trial to analyze
        verbosity: One of "concise", "medium", "comprehensive" 
    
    Returns:
        str: The formatted prompt for regulatory analysis
    """
    # Define verbosity-specific parameters
    verbosity_configs = {
        "concise": {
            "tl_dr_words": 80,
            "table_rows": "3-4",
            "timeline_bullets": 5,
            "max_output_tokens": 3000
        },
        "medium": {
            "tl_dr_words": 120,
            "table_rows": "4-6", 
            "timeline_bullets": 8,
            "max_output_tokens": 5000
        },
        "comprehensive": {
            "tl_dr_words": 200,
            "table_rows": "6-8",
            "timeline_bullets": 12,
            "max_output_tokens": 8000
        }
    }
    
    config = verbosity_configs.get(verbosity, verbosity_configs["medium"])
    
    return f"""You are a regulatory-affairs & clinical-methods analyst.

TASK 
For clinical trial *{trial_id}*, produce a concise yet comprehensive review of how official regulators (e.g., FDA, EMA, Health Canada, MHRA, TGA) have commented on the study's design, data quality, and evidentiary role.

SCOPE & ORDER 
1. *Fast TL;DR (≤ {config["tl_dr_words"]} words)* — one paragraph that answers: 
• Did regulators cite or critique this trial? 
• Bottom-line verdict on robustness (efficacy vs. safety only). 
2. *Regulator-Source Table* — {config["table_rows"]}-row table with columns: 
• Agency / year 
• Document title & link (official site only) 
• Key excerpts (quote ≤ 30 words) 
• Regulator's classification (e.g., "supportive safety", "not adequate for efficacy", "pivotal"). 
Include at least one FDA source if the trial is US-based. 
3. *Design Weaknesses Highlighted* — bullet list of the main methodological concerns regulators raised (sample size, lack of control, endpoint choice, CMC/potency assays, etc.). 
4. *Regulatory Consequences Timeline* — chronological bullets (max {config["timeline_bullets"]}) showing how those critiques shaped subsequent actions (CRL, conditional approval, post-market commitments, additional trials requested). 
5. *Citation List* — numbered list of every primary document used, each on a new line: 
• Agency | Year | Full title | Public URL.

RETRIEVAL & GROUNDING GUIDELINES 
- Search only *official domains*: .fda.gov, *.ema.europa.eu, *.canada.ca, *.tga.gov.au, *.gov.uk, *.clinicaltrials.gov. 
- Prioritise the most recent regulator document that still discusses the trial. 
- For FDA: check *SBRA*, *Clinical Review*, *ODAC briefing*, *CRL*, *application review files*. 
- For EMA: check *EPAR*; for Health Canada: *SBD*; for TGA: *AusPAR*. 
- If no regulator commentary exists, state that explicitly in TL;DR and table ("No public regulatory discussion located"). 
- Quote regulators verbatim inside double quotation marks and keep quotes short. 
- Do *not* rely on sponsor press releases."""

def create_concise_summary_prompt(trial_data: dict) -> str:
    """
    Creates a concise summary prompt for Gemini to summarize the trial data.
    """
    trial_json = json.dumps(trial_data, indent=2)
    return f"""
You are a clinical trial summarizer with web-search capabilities.
Given the following clinical trial record in JSON, your goal is to provide a concise summary of the trial.      
Here’s the trial:
{trial_json}
Return only a short summary of the trial, focusing on the key aspects such as the purpose, interventions, and outcomes.
    """

def create_product_identification_prompt(trial_data: dict) -> str:
    """
    Builds the LLM prompt used to identify the commercial product name
    (if any) from a ClinicalTrials.gov‑style record.
    """
    trial_json = json.dumps(trial_data, indent=2)

    return f"""You are a **Clinical‑Trial Product Identifier** with full web‑search capabilities.

    Given the following clinical‑trial record in JSON, your goal is to determine
    whether a **proprietary / branded** therapy (e.g., “Remestemcel‑L”, “Prochymal”)
    is being tested, or whether the cells/devices are non‑proprietary.

    **How to decide**

    1. Parse titles, interventions, and sponsor information.
    2. Search the web (press releases, pipeline pages, PubMed) to confirm any
    suspected brand/trade name.
    3. Assign a **confidence score** (`0‒1`).  
    • If confidence ≥ 0.80 *and* a clear brand name is found → report that name.  
    • Otherwise → treat the therapy as **non‑proprietary**.

    **Return only this JSON**

    ```json
    {{
    "productName": "<brand name | Non‑proprietary (generic)>",
    "manufacturer": "<company | institution | Unknown>",
    "certainty": <float 0–1>,
    "source": "<URL or search query>",
    "method": "<one‑sentence rationale>"
    }}
    Here’s the trial:

    {trial_json}

    Provide only the JSON – no extra commentary.
    """


def create_cellularity_prompt(product_name: str, manufacturer: str) -> str:
    """
    Creates a prompt to classify whether a product is a cellular therapy.
    """
    return f'''
Determine if the following therapy is a cellular product (i.e., composed of living cells):

**Product Name:** "{product_name}"
**Manufacturer:** "{manufacturer}"

Return only "Yes" if it is a cellular therapy, or "No" if not.
'''


def analyze_cellularity(input_file: str, output_file: str):
    """
    Analyzes studies from an input JSON file to determine if products are cellular therapies.
    Only processes studies that have productIdentification data.
    """
    # Load the studies from the JSON file
    with open(input_file, 'r') as f:
        studies = json.load(f)

    print(f"Analyzing cellularity for studies with product identification from {len(studies)} total studies...")

    # Initialize the Gemini service
    try:
        gemini_service = GeminiLLMService()
    except ValueError as e:
        print(e)
        print("Please make sure you have a .env file with your GOOGLE_API_KEY.")
        print("You can copy .env.example to .env and fill in your API key.")
        return

    # Filter studies that have productIdentification
    studies_with_products = []
    studies_without_products = []
    
    for study in studies:
        if 'productIdentification' in study and study['productIdentification'] is not None:
            studies_with_products.append(study)
        else:
            studies_without_products.append(study)
    
    print(f"Found {len(studies_with_products)} studies with product identification")
    print(f"Found {len(studies_without_products)} studies without product identification")

    def analyze_single_study_cellularity(study):
        try:
            product_info = study['productIdentification']
            if isinstance(product_info, dict):
                product_name = product_info.get('productName', 'Unknown')
                manufacturer = product_info.get('manufacturer', 'Unknown')
                
                # Skip analysis for invalid/generic products
                if product_name.lower() in ['unknown', 'non-proprietary (generic)', 'error - invalid json response']:
                    study['productIdentification']['isCellular'] = None
                    return study
                
                # Create cellularity prompt
                cellularity_prompt = create_cellularity_prompt(product_name, manufacturer)
                
                # Use grounded search for better accuracy
                cellularity_response = gemini_service.analyze_with_grounding(cellularity_prompt)
                
                # Parse response to boolean
                is_cellular = None
                if cellularity_response:
                    response_lower = cellularity_response.lower().strip()
                    if 'yes' in response_lower:
                        is_cellular = True
                    elif 'no' in response_lower:
                        is_cellular = False
                
                # Add cellularity result to productIdentification
                study['productIdentification']['isCellular'] = is_cellular
                
            return study
        except Exception as e:
            print(f"Error analyzing cellularity for study {study.get('nctId', 'Unknown')}: {e}")
            if 'productIdentification' in study and study['productIdentification']:
                study['productIdentification']['isCellular'] = None
            return study

    # Analyze studies with products
    analyzed_studies = []
    total_with_products = len(studies_with_products)
    
    if total_with_products > 0:
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            future_to_idx = {executor.submit(analyze_single_study_cellularity, study): i 
                           for i, study in enumerate(studies_with_products)}
            
            for count, future in enumerate(concurrent.futures.as_completed(future_to_idx), 1):
                idx = future_to_idx[future]
                try:
                    analyzed_study = future.result()
                    analyzed_studies.append(analyzed_study)
                except Exception as exc:
                    print(f"Study {idx+1} generated an exception: {exc}")
                    # Add the original study even if analysis failed
                    analyzed_studies.append(studies_with_products[idx])
                
                print(f"Analyzed cellularity {count}/{total_with_products}", end='\r', flush=True)
        
        print(f"\nCellularity analysis complete for {len(analyzed_studies)} studies with products")
    
    # Combine analyzed studies with products and studies without products
    all_studies = analyzed_studies + studies_without_products
    
    # Create the output directory if it doesn't exist
    output_dir = os.path.dirname(output_file)
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    # Save the updated list of studies to a new JSON file
    with open(output_file, 'w') as f:
        json.dump(all_studies, f, indent=2)

    print(f"Cellularity analysis complete. Results saved to '{output_file}'")
    print(f"Total studies in output: {len(all_studies)}")


if __name__ == "__main__":
    # Define file paths
    output_json_path = "/workspaces/MSC_data/cleaned_data_v4/studies_analyzed.json"
    input_json_path = "/workspaces/MSC_data/cleaned_data_v4/studies.json"
    
    # Define paths for product-enriched data (contains productIdentification)
    input_product_enriched_path = "/workspaces/MSC_data/cleaned_data_v4/studies_product_enriched.json"
    output_cellularity_path = "/workspaces/MSC_data/cleaned_data_v4/studies_with_cellularity.json"
    
    # Ask user what type of analysis to run
    print("What type of analysis would you like to run?")
    print("1. Standard study analysis (MSC source category)")
    print("2. Cellularity analysis (for studies with product identification)")
    print("3. Both analyses")
    
    while True:
        try:
            choice = input("Enter your choice (1, 2, or 3): ").strip()
            if choice in ['1', '2', '3']:
                break
            else:
                print("Please enter 1, 2, or 3.")
        except KeyboardInterrupt:
            print("\nExiting...")
            exit()
    
    if choice in ['1', '3']:
        # Standard analysis
        # Get the number of studies to analyze from the user
        while True:
            try:
                n_str = input(f"How many studies would you like to analyze? (Total: {len(pd.read_json(input_json_path))}) > ")
                n = int(n_str)
                if n > 0:
                    break
                else:
                    print("Please enter a positive number.")
            except ValueError:
                print("Invalid input. Please enter a number.")
            except FileNotFoundError:
                print(f"Error: The input file was not found at '{input_json_path}'")
                exit() 

        # Run the standard analysis
        analyze_studies(input_json_path, output_json_path, n)
    
    if choice in ['2', '3']:
        # Cellularity analysis
        try:
            # Check if the product-enriched file exists
            if os.path.exists(input_product_enriched_path):
                print(f"Running cellularity analysis on {input_product_enriched_path}")
                analyze_cellularity(input_product_enriched_path, output_cellularity_path)
            else:
                print(f"Product-enriched file not found at {input_product_enriched_path}")
                print("Please run product identification analysis first.")
        except FileNotFoundError:
            print(f"Error: The product-enriched input file was not found at '{input_product_enriched_path}'")
        except Exception as e:
            print(f"Error during cellularity analysis: {e}")

    # Example of using the new grounded analysis function
    # This is for demonstration and can be integrated into the main logic as needed.
    if False:  # Set to True if you want to test the grounded analysis
        try:
            gemini_service_for_test = GeminiLLMService()

            product_info = {
                "productName": "Rexlemestrocel-L (also known as MPC-06-ID)",
                "manufacturer": "Mesoblast, Ltd.",
                "source": "https://www.adisinsight.com/search/product/Rexlemestrocel-L; https://www.mesoblast.com/product-candidates/spine-orthopedic-disorders/chronic-discogenic-low-back-pain",
                "method": "Inferred from sponsor (Mesoblast, Ltd.) pipeline and confirmed via web search identifying Rexlemestrocel-L and MPC-06-ID as their Mesenchymal Precursor Cell (MPC) product for chronic discogenic lumbar back pain, with direct links to the trial NCT01290367."
            }
            
            trial_data = {
                "nctId":"NCT01290367",
                "briefTitle":"Safety and Preliminary Efficacy Study of Mesenchymal Precursor Cells (MPCs) in Subjects With Lumbar Back Pain",
                "officialTitle":"A Prospective, Double Blind, Controlled Study Evaluating Safety and Preliminary Efficacy of a Single Injection of Adult Mesenchymal Precursor Cells (MPCs) Combined With Hyaluronan in Subjects With Chronic Discogenic Lumbar Back Pain",
                "orgStudyId":"MSB-DR001",
                "organizationFullName":"Mesoblast, Ltd.",
                "organizationClass":"INDUSTRY",
                "overallStatus":"COMPLETED",
                "startDate":"2011-08",
                "primaryCompletionDate":"2013-07",
                "completionDate":"2015-07",
                "studyType":"INTERVENTIONAL",
                "phases":"PHASE2",
                "enrollmentCount":100.0,
                "leadSponsorName":"Mesoblast, Ltd.",
                "responsiblePartyType":"SPONSOR",
                "healthyVolunteers":False,
                "sex":"ALL",
                "minimumAge":"18 Years",
                "stdAges":"ADULT, OLDER_ADULT",
                "hasResults":False,
                "referencesModule":None,
                "FDAOVERSIGHT":False,
                "LOCATIONS":[
                  "Australia",
                  "United States"
                ],
                "experimentalInterventionNames":[
                  "Single Dose MPCs Injection",
                  "Single Dose MPCs Injection"
                ]
            }
            
            question = create_product_identification_prompt(trial_data)
            #print(f"\nTesting grounded analysis with product identification prompt:\n{question}")

            question_1 = create_regulatory_response_prompt(trial_data, product_info)
            #print(f"\nTesting grounded analysis with regulatory response prompt:\n{question_1}")

            question_2 = create_compact_regulatory_prompt(trial_data, product_info)
            #print(f"\nTesting compact regulatory prompt:\n{question_2}")

            answer = gemini_service_for_test.analyze_with_grounding(question)
            print(f"Answer: {answer}")
            answer_1 = gemini_service_for_test.analyze_with_grounding(question_2)
            print(f"Answer: {answer_1}")
        except ValueError as e:
            print(e)
            print("Please make sure you have a .env file with your GOOGLE_API_KEY.")
            print("You can copy .env.example to .env and fill in your API key.")
