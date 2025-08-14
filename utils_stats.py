"""
Statistics extraction utilities for PDF processing.
Extracts numerical results from tables and inline text.
"""
import re
import io
import logging
import tempfile
import asyncio
import json
from typing import List, Dict, Optional, Union
from dataclasses import dataclass
import pandas as pd
import pdfplumber
import requests
from google.api_core.client_options import ClientOptions
from google.cloud import documentai_v1 as documentai
from utils_pdf_structure import extract_structured_sentences

logger = logging.getLogger(__name__)

# Registry cache to avoid duplicate API calls
_REGISTRY_CACHE = {}

@dataclass
class ExtractedTable:
    table_id: str          # e.g. "Table 1"
    caption: str           # optional
    page: int
    dataframe: pd.DataFrame
    raw_rows: List[List[str]]  # for JSON export


def _layout_to_text(layout: documentai.Document.Page.Layout, full_text: str) -> str:
    """Extract text from a layout using text anchors."""
    out = []
    for seg in layout.text_anchor.text_segments:
        out.append(full_text[seg.start_index:seg.end_index])
    return "".join(out).strip()


def _guess_table_id_and_caption(table_layout, full_text: str, window: int = 200) -> tuple[str, str]:
    """Guess table ID and caption by looking around the table in the text."""
    # Use first text segment of the table to pinpoint nearby caption
    if not table_layout.text_anchor.text_segments:
        return "", ""
    
    seg = table_layout.text_anchor.text_segments[0]
    start = max(seg.start_index - window, 0)
    end = min(seg.end_index + window, len(full_text))
    context = full_text[start:end]
    
    m = re.search(r"(Table\s*\d+)[\s:.-]*(.*)", context, re.IGNORECASE)
    if m:
        return m.group(1), m.group(2).strip()
    return "", ""


def tables_to_json(tables: List[ExtractedTable]) -> List[dict]:
    """Convert extracted tables to JSON format."""
    result = []
    for t in tables:
        table_dict = {
            "table_id": t.table_id,
            "page": t.page,
            "caption": t.caption,
            "rows": t.raw_rows,
        }
        
        # Handle DataFrame columns
        if isinstance(t.dataframe.columns, pd.MultiIndex):
            table_dict["columns"] = [list(level) for level in t.dataframe.columns.levels]
        else:
            table_dict["columns"] = list(t.dataframe.columns)
        
        result.append(table_dict)
    
    return result


def extract_text_with_docai(file_path: str, project_id: str, location: str, processor_id: str) -> Optional[str]:
    """
    Process a PDF file with Google Document AI and extract text.

    Args:
        file_path: Path to the PDF file.
        project_id: Google Cloud project ID.
        location: Processor location (e.g., "us" or "eu").
        processor_id: Document AI processor ID.

    Returns:
        Extracted text content or None if processing fails.
    """
    try:
        opts = ClientOptions(api_endpoint=f"{location}-documentai.googleapis.com")
        client = documentai.DocumentProcessorServiceClient(client_options=opts)

        full_processor_name = client.processor_path(project_id, location, processor_id)

        with open(file_path, "rb") as image:
            image_content = image.read()

        raw_document = documentai.RawDocument(
            content=image_content,
            mime_type="application/pdf",
        )

        request = documentai.ProcessRequest(name=full_processor_name, raw_document=raw_document)
        result = client.process_document(request=request)
        document = result.document
        
        logger.info(f"Successfully processed {file_path} with Document AI.")
        return document.text

    except Exception as e:
        logger.error(f"Document AI processing failed for {file_path}: {e}")
        return None


def extract_text_with_docai_bytes(pdf_bytes: bytes, project_id: str, location: str, processor_id: str) -> Optional[str]:
    """
    Process PDF bytes with Google Document AI and extract text.

    Args:
        pdf_bytes: PDF content as bytes.
        project_id: Google Cloud project ID.
        location: Processor location (e.g., "us" or "eu").
        processor_id: Document AI processor ID.

    Returns:
        Extracted text content or None if processing fails.
    """
    try:
        opts = ClientOptions(api_endpoint=f"{location}-documentai.googleapis.com")
        client = documentai.DocumentProcessorServiceClient(client_options=opts)

        full_processor_name = client.processor_path(project_id, location, processor_id)

        raw_document = documentai.RawDocument(
            content=pdf_bytes,
            mime_type="application/pdf",
        )

        request = documentai.ProcessRequest(name=full_processor_name, raw_document=raw_document)
        result = client.process_document(request=request)
        document = result.document
        
        logger.info(f"Successfully processed PDF bytes with Document AI.")
        return document.text

    except Exception as e:
        logger.error(f"Document AI processing failed for PDF bytes: {e}")
        return None


def extract_stats_from_pdf_docai(file_path: str, project_id: str, location: str, processor_id: str) -> List[Dict]:
    """
    Extracts statistics from a PDF file using Google Document AI for text extraction.

    Args:
        file_path: Path to the PDF file.
        project_id: Google Cloud project ID.
        location: Processor location.
        processor_id: Document AI processor ID.

    Returns:
        A list of dictionaries, where each dictionary is an extracted statistic.
    """
    document_text = extract_text_with_docai(file_path, project_id, location, processor_id)
    if not document_text:
        return []
    return document_text.splitlines()


def extract_stats_from_pdf_docai_bytes(pdf_bytes: bytes, project_id: str, location: str, processor_id: str) -> List[str]:
    """
    Extracts text from PDF bytes using Google Document AI for text extraction.

    Args:
        pdf_bytes: PDF content as bytes.
        project_id: Google Cloud project ID.
        location: Processor location.
        processor_id: Document AI processor ID.

    Returns:
        A list of text lines extracted from the PDF.
    """
    document_text = extract_text_with_docai_bytes(pdf_bytes, project_id, location, processor_id)
    if not document_text:
        return []
    return document_text.splitlines()


def extract_tables_docai_bytes(pdf_bytes: bytes, project_id: str, location: str, processor_id: str) -> List[ExtractedTable]:
    """
    Extract tables from PDF bytes using Google Document AI.

    Args:
        pdf_bytes: PDF content as bytes.
        project_id: Google Cloud project ID.
        location: Processor location.
        processor_id: Document AI processor ID.

    Returns:
        A list of ExtractedTable objects containing table data.
    """
    try:
        # Process document to get structured response
        opts = ClientOptions(api_endpoint=f"{location}-documentai.googleapis.com")
        client = documentai.DocumentProcessorServiceClient(client_options=opts)
        name = client.processor_path(project_id, location, processor_id)
        raw_document = documentai.RawDocument(content=pdf_bytes, mime_type="application/pdf")
        result = client.process_document(request=documentai.ProcessRequest(name=name, raw_document=raw_document))
        doc = result.document

        tables_out = []
        table_counter = 0
        
        for page in doc.pages:
            for t in page.tables:
                table_counter += 1
                
                # Extract header rows
                header = []
                if t.header_rows:
                    for row in t.header_rows:
                        header_row = [_layout_to_text(c.layout, doc.text) for c in row.cells]
                        header.append(header_row)
                
                # Extract body rows
                body = []
                if t.body_rows:
                    for row in t.body_rows:
                        body_row = [_layout_to_text(c.layout, doc.text) for c in row.cells]
                        body.append(body_row)

                # Build DataFrame
                if header:
                    if len(header) > 1:
                        # Multi-level header
                        df = pd.DataFrame(body, columns=pd.MultiIndex.from_arrays(header))
                    else:
                        # Single-level header
                        df = pd.DataFrame(body, columns=header[0])
                else:
                    # No header
                    df = pd.DataFrame(body)

                # Try to find table ID and caption
                tbl_id, caption = _guess_table_id_and_caption(t.layout, doc.text)
                
                if not tbl_id:
                    tbl_id = f"page{page.page_number}_table{table_counter}"

                tables_out.append(
                    ExtractedTable(
                        table_id=tbl_id,
                        caption=caption,
                        page=page.page_number,
                        dataframe=df,
                        raw_rows=body
                    )
                )
        
        logger.info(f"Successfully extracted {len(tables_out)} tables from PDF using Document AI.")
        return tables_out

    except Exception as e:
        logger.error(f"Document AI table extraction failed: {e}")
        return []


if __name__ == "__main__":
    stats = extract_stats_from_pdf_docai(file_path="/workspaces/MSC_data/documents/10.1016@j.bbmt.2008.03.012_pages4-5.pdf",
                                 project_id="538428011026",
                                 location="us",
                                 processor_id="88f84759cf9b4001")
    print(stats)
