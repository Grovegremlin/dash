"""
PDF processing functionality for MSC Clinical Trials Dashboard
Extracts text from PDFs and generates plain language summaries using Gemini API
"""
import os
import base64
import io
from google import genai
from google.genai.types import GenerateContentConfig
from dotenv import load_dotenv
import PyPDF2
import pdfplumber
import textwrap
from typing import List, Optional
import logging
import json
import re
from utils_pdf_structure import extract_structured_sentences, TARGET_SECTIONS, normalize_heading
""" from utils_stats import (extract_tables, find_inline_stats, fetch_registry_meta, 
                        augment_with_registry, parse_table, normalize_number_percent_pairs,
                        consolidate_ci_ranges, deduplicate_stats, stats_to_dataframe,
                        propagate_denominator) """

logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Constants
MAX_ASSERTION_CHUNK = 5000

#REMOVED = 2. No numerical data, p‑value, figure/table reference, or citation
#   *within this same chunk* directly supports the statement.

# Assertion detection prompt template
PROMPT_TMPL = """
You are an *assertion‑auditor* for clinical papers.

▶︎ TASK
Identify **up to five** sentences in the CHUNK below that satisfy **both**:
1. They are a strong claim, assumption, or definitive statement about
   efficacy, mechanism, or safety.


Ignore acknowledgements, reference lists, author biographies, and any
sentence that is purely descriptive (e.g., methods or baseline stats).

▶︎ OUTPUT
Return **ONLY** valid JSON in exactly this schema ‑‑ no markdown fences,
no extra keys, no trailing commas:

{{
  "assertions": [
    {{ "text": "<sentence>", "type": "efficacy|mechanism|safety" }}
  ]
}}

If no sentences meet the criteria, return:
{{ "assertions": [] }}

[SECTION = {section_name}]
CHUNK (chars {start_idx}–{end_idx}):
\"\"\"{chunk}\"\"\"
"""

class PDFProcessor:
    """Handles PDF text extraction and summarization using Gemini API"""
    
    def __init__(self):
        """Initialize the PDF processor with Gemini API"""
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError("GOOGLE_API_KEY not found in environment variables")
        
        self.client = genai.Client(api_key=api_key)
        #self.model = genai.GenerativeModel('gemini-2.0-flash-exp')
    
    CODE_FENCE_RE = re.compile(r"^\s*```[a-zA-Z]*\s*|\s*```$", re.MULTILINE)
    
    def extract_text_pypdf2(self, pdf_content: bytes) -> str:
        """Extract text from PDF using PyPDF2"""
        try:
            text = []
            pdf_reader = PyPDF2.PdfReader(io.BytesIO(pdf_content))
            
            for page in pdf_reader.pages:
                text.append(page.extract_text())
            
            return "\n".join(text)
        except Exception as e:
            raise Exception(f"Error extracting text with PyPDF2: {str(e)}")
    
    def extract_text_pdfplumber(self, pdf_content: bytes) -> str:
        """Extract text from PDF using pdfplumber (more robust)"""
        try:
            text = []
            with pdfplumber.open(io.BytesIO(pdf_content)) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text.append(page_text)
            
            return "\n".join(text)
        except Exception as e:
            raise Exception(f"Error extracting text with pdfplumber: {str(e)}")
    
    def extract_text(self, pdf_content: bytes, method: str = "pdfplumber") -> str:
        """Extract text from PDF using specified method"""
        if method == "pdfplumber":
            return self.extract_text_pdfplumber(pdf_content)
        elif method == "pypdf2":
            return self.extract_text_pypdf2(pdf_content)
        else:
            raise ValueError("Method must be 'pdfplumber' or 'pypdf2'")
    
    def chunk_text(self, text: str, max_chars: int = 15000) -> List[str]:
        """Split text into chunks for processing"""
        paragraphs = text.split("\n\n")
        chunks = []
        current_chunk = ""
        
        for para in paragraphs:
            if len(current_chunk) + len(para) <= max_chars:
                current_chunk += para + "\n\n"
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = para + "\n\n"
        
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks
    
    def summarize_chunk(self, chunk: str) -> str:
        """Generate a plain language summary for a text chunk"""
        prompt = (
            "You are a science communicator specializing in medical research. "
            "Please provide a concise, plain-language summary of the following text "
            "for a non-expert audience. Focus on the main findings, methodology, and "
            "clinical implications if relevant:\n\n"
            f"{chunk}\n\n"
            "Plain language summary:"
        )
        
        try:
            response = self.client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
                config=GenerateContentConfig(
                    system_instruction="You are a concise summarizer.",
                    max_output_tokens=1000,
                    temperature=0.3
                )
            )
            if response is None or not hasattr(response, 'text') or response.text is None:
                return "Unable to generate summary for this section due to API response issue."
            return response.text.strip()
        except Exception as e:
            raise Exception(f"Error generating summary: {str(e)}")
    
    def generate_final_summary(self, chunk_summaries: List[str]) -> str:
        """Generate final cohesive summary from chunk summaries"""
        combined = "\n\n".join(chunk_summaries)
        
        final_prompt = (
            "You are a science communicator. "
            "Below are intermediate summaries of a research document. "
            "Please merge them into one coherent plain-language overview "
            "that would be suitable for patients, investors, or the general public. "
            "Focus on the key findings, clinical significance, and practical implications:\n\n"
            f"{combined}\n\n"
            "Final plain language summary:"
        )
        
        try:
            response = self.client.models.generate_content(
                model="gemini-2.5-flash",
                contents=final_prompt,
                config=GenerateContentConfig(
                    system_instruction="You are a concise summarizer.",
                    max_output_tokens=1500,
                    temperature=0.3
                )
            )
            if response is None or not hasattr(response, 'text') or response.text is None:
                return "Unable to generate final summary due to API response issue."
            return response.text.strip()
        except Exception as e:
            raise Exception(f"Error generating final summary: {str(e)}")

    def flag_assertions(self, pdf_bytes: bytes) -> List[dict]:
        """
        Extract assertions from PDF using structural analysis.
        Takes raw PDF bytes and filters to target sections before LLM processing.
        """
        try:
            # 🔸 1. Get structured sentences
            logger.info("Extracting structured sentences from PDF...")
            sents = extract_structured_sentences(pdf_bytes)
            logger.info(f"Extracted {len(sents)} sentences from PDF")
            
            # Step 1: Section extraction - log first 50 section labels
            section_labels = [s["section"] for s in sents]
            unique_sections = list(dict.fromkeys(section_labels))  # preserve order, remove duplicates
            first_50_sections = unique_sections[:50]
            logger.info(f"Step 1 - Section extraction check: First 50 section labels: {first_50_sections}")
            logger.info(f"Target sections found: RESULTS={any('RESULTS' in s.upper() for s in first_50_sections)}, "
                       f"DISCUSSION={any('DISCUSSION' in s.upper() for s in first_50_sections)}, "
                       f"CONCLUSION={any('CONCLUSION' in s.upper() for s in first_50_sections)}")
            
            # 🔸 2. Keep only target sections and sentences near captions
            target_sentences = [
                s for s in sents
                if normalize_heading(s["section"]) in TARGET_SECTIONS or s.get("near_caption", False)
            ]
            
            logger.info(f"Filtered to {len(target_sentences)} sentences from target sections or near captions")
            
            # Group sentences by section for better context
            sections_text = {}
            for s in target_sentences:
                # Use normalized section name for grouping
                section = normalize_heading(s["section"])
                if section not in sections_text:
                    sections_text[section] = []
                sections_text[section].append(s["sentence"])
            
            # 🔸 3. Process each section separately to maintain context
            all_assertions = []
            seen_texts = set()
            
            for section_name, sentences in sections_text.items():
                section_text = "\n".join(sentences)
                if not section_text.strip():
                    continue
                    
                logger.info(f"Processing section '{section_name}' with {len(section_text)} characters")
                section_assertions = self._flag_on_raw_text(section_text, section_name)
                
                # Dedupe across sections
                for assertion in section_assertions:
                    txt = assertion.get("text", "").strip()
                    if txt and txt not in seen_texts:
                        seen_texts.add(txt)
                        assertion["section"] = section_name  # Add section context
                        all_assertions.append(assertion)
            
            logger.info(f"Found {len(all_assertions)} unique assertions across all sections")
            return all_assertions
            
        except Exception as e:
            logger.error(f"Error in flag_assertions: {str(e)}")
            return []

    def _flag_on_raw_text(self, text: str, section_name: str = "UNKNOWN") -> List[dict]:
        """
        Private helper that keeps your current chunk→LLM→dedupe code.
        Now includes section context in the prompt.
        """
        # 1) build chunks
        slices = [
            text[i : i + MAX_ASSERTION_CHUNK]
            for i in range(0, len(text), MAX_ASSERTION_CHUNK)
        ]

        all_assertions = []

        logger.info(f"Flagging assertions in section '{section_name}': {len(slices)} chunk(s) to process, total text length: {len(text)} chars")

        for idx, snippet in enumerate(slices, 1):
            start_idx = (idx - 1) * MAX_ASSERTION_CHUNK
            end_idx = start_idx + len(snippet)
            logger.info(f"→ flagging assertions in section '{section_name}' chunk {idx}/{len(slices)} (chars {start_idx}–{end_idx})")
            
            # Step 2: Text passed to LLM - log first 500 chars of snippet
            logger.info(f"Step 2 - Text passed to LLM check: Section '{section_name}' chunk {idx} snippet (first 500 chars): {snippet[:500]!r}")
            
            prompt = PROMPT_TMPL.format(
                section_name=section_name,
                chunk=snippet,
                start_idx=start_idx,
                end_idx=end_idx
            )
            logger.info(f"Section '{section_name}' chunk {idx} prompt (first 300 chars): {prompt[:300]!r}")
            
            try:
                resp = self.client.models.generate_content(
                    model="gemini-2.0-flash",
                    contents=prompt,
                    config=GenerateContentConfig(
                        system_instruction="You detect unsupported assertions. "
                                           "Return only JSON exactly as specified.",
                        response_mime_type="application/json",   
                        max_output_tokens=1024,
                        temperature=0.0
                    )
                )
                raw = resp.text or ""
                logger.info(f"Section '{section_name}' chunk {idx} LLM raw output (first 300 chars): {raw[:300]!r}")
                logger.info(f"Section '{section_name}' chunk {idx} LLM output size: {len(raw)} chars")
                
                # 1️⃣  remove ```json … ``` so we can parse
                json_text = self.CODE_FENCE_RE.sub("", raw).strip()
                
                try:
                    data = json.loads(json_text)
                except json.JSONDecodeError as e:
                    logger.error("Section '%s' chunk %d JSON decode error: %s", section_name, idx, e)
                    continue

                # 2️⃣  collect assertions - handle both array and object formats
                assertions_list = []
                if isinstance(data, list):
                    # Direct array format: [{"text": "...", "type": "..."}]
                    assertions_list = data
                elif isinstance(data, dict):
                    # Object format: {"assertions": [{"text": "...", "type": "..."}]}
                    assertions_list = data.get("assertions", [])
                else:
                    logger.error(f"Section '{section_name}' chunk {idx}: Unexpected data type {type(data)}")
                    continue

                for a in assertions_list:
                    if isinstance(a, dict):
                        txt = a.get("text", "").strip()
                        if txt:
                            all_assertions.append(a)
                    else:
                        logger.warning(f"Section '{section_name}' chunk {idx}: Skipping non-dict assertion: {a}")
                        
            except Exception as e:
                logger.error(f"Error processing section '{section_name}' chunk {idx}: {str(e)}")
                continue

        return all_assertions
    
    """ def extract_stats(self, pdf_bytes: bytes, *, nct_id: Optional[str] = None, use_registry: bool = False) -> List[dict]:
        
        try:
            logger.info("Starting statistics extraction from PDF")
            
            # Extract tables
            logger.info("Extracting tables...")
            tables_data = extract_tables(pdf_bytes)
            table_stats = []
            
            for table_data in tables_data:
                table_stats.extend(parse_table(table_data))
            
            logger.info(f"Extracted {len(table_stats)} statistics from {len(tables_data)} tables")
            
            # Extract inline statistics
            logger.info("Extracting inline statistics...")
            structured_sentences = extract_structured_sentences(pdf_bytes)
            inline_stats = find_inline_stats(structured_sentences)
            
            logger.info(f"Extracted {len(inline_stats)} statistics from {len(structured_sentences)} sentences")
            
            # Combine all statistics
            all_stats = table_stats + inline_stats
            
            # Apply post-processing improvements
            logger.info("Applying post-processing improvements...")
            
            # Normalize number-percent pairs
            all_stats = normalize_number_percent_pairs(all_stats)
            
            # Consolidate CI ranges
            all_stats = consolidate_ci_ranges(all_stats)
            
            # Propagate denominators
            all_stats = propagate_denominator(all_stats)

            # Deduplicate statistics
            all_stats = deduplicate_stats(all_stats)
            
            logger.info(f"After post-processing: {len(all_stats)} statistics")
            
            # Registry augmentation if requested
            if use_registry and nct_id:
                logger.info(f"Augmenting statistics with registry data for {nct_id}")
                registry_meta = fetch_registry_meta(nct_id)
                all_stats = augment_with_registry(all_stats, registry_meta)
            
            logger.info(f"Final statistics count: {len(all_stats)}")
            return all_stats
            
        except Exception as e:
            logger.error(f"Error in extract_stats: {str(e)}")
            return []
    
    def extract_stats_dataframe(self, pdf_bytes: bytes, *, nct_id: Optional[str] = None, use_registry: bool = False):

        try:
            # Extract text
            print(f"Extracting text from {filename}...")
            text = self.extract_text(pdf_content)
            logger.info(f"Extracted {len(text)} characters from {filename}")
            logger.info(f"the full text is: {text[:1000]}...")  # Log first 1000 characters 
            
            if not text.strip():
                return {
                    'success': False,
                    'error': 'No text could be extracted from the PDF'
                }
            
            # Chunk text
            print("Chunking text...")
            chunks = self.chunk_text(text)
            
            # Generate summaries for each chunk
            print(f"Generating summaries for {len(chunks)} chunks...")
            chunk_summaries = []
            for i, chunk in enumerate(chunks):
                try:
                    summary = self.summarize_chunk(chunk)
                    chunk_summaries.append(summary)
                    print(f"Processed chunk {i+1}/{len(chunks)}")
                except Exception as e:
                    print(f"Error processing chunk {i+1}: {str(e)}")
                    chunk_summaries.append(f"Error processing this section: {str(e)}")
            
            # Generate final summary
            print("Generating final summary...")
            final_summary = self.generate_final_summary(chunk_summaries)
            
            return {
                'success': True,
                'filename': filename,
                'text_length': len(text),
                'num_chunks': len(chunks),
                'chunk_summaries': chunk_summaries,
                'final_summary': final_summary,
                'extracted_text': text[:1000] + "..." if len(text) > 1000 else text
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            } """

    def process_pdf(self, pdf_content: bytes, filename: str) -> dict:
        """
        Process PDF content and return basic analysis results
        
        Args:
            pdf_content: Raw PDF bytes
            filename: Name of the PDF file
            
        Returns:
            Dictionary with analysis results including:
            - text_length: Length of extracted text
            - num_chunks: Number of text chunks created
            - success: Whether processing was successful
            - final_summary: Final combined summary
            - chunk_summaries: List of individual chunk summaries
            - extracted_text: Full extracted text
            - error: Error message if processing failed
        """
        try:
            # Extract text from PDF
            extracted_text = self.extract_text(pdf_content)
            
            if not extracted_text or not extracted_text.strip():
                return {
                    'text_length': 0,
                    'num_chunks': 0,
                    'success': False,
                    'filename': filename,
                    'final_summary': '',
                    'chunk_summaries': [],
                    'extracted_text': '',
                    'error': 'No text could be extracted from the PDF'
                }
            
            # Split text into chunks
            chunks = self.chunk_text(extracted_text)
            
            # Generate summaries for each chunk
            chunk_summaries = []
            for i, chunk in enumerate(chunks):
                try:
                    summary = self.summarize_chunk(chunk)
                    chunk_summaries.append(summary)
                except Exception as chunk_error:
                    logger.warning(f"Failed to summarize chunk {i+1}: {chunk_error}")
                    chunk_summaries.append(f"Error summarizing chunk {i+1}: {str(chunk_error)}")
            
            # Generate final summary from chunk summaries
            final_summary = ""
            if chunk_summaries:
                try:
                    final_summary = self.generate_final_summary(chunk_summaries)
                except Exception as final_error:
                    logger.warning(f"Failed to generate final summary: {final_error}")
                    final_summary = f"Error generating final summary: {str(final_error)}"
            
            return {
                'text_length': len(extracted_text),
                'num_chunks': len(chunks),
                'success': True,
                'filename': filename,
                'final_summary': final_summary,
                'chunk_summaries': chunk_summaries,
                'extracted_text': extracted_text,
                'error': None
            }
            
        except Exception as e:
            logger.error(f"Error processing PDF {filename}: {str(e)}")
            return {
                'text_length': 0,
                'num_chunks': 0,
                'success': False,
                'filename': filename,
                'final_summary': '',
                'chunk_summaries': [],
                'extracted_text': '',
                'error': str(e)
            }


def decode_pdf_content(contents: str) -> bytes:
    """Decode base64 PDF content from Dash upload"""
    try:
        content_type, content_string = contents.split(',')
        return base64.b64decode(content_string)
    except Exception as e:
        raise Exception(f"Error decoding PDF content: {str(e)}")


# Global processor instance
pdf_processor = PDFProcessor()
