# PDF Processing Feature

This document describes the PDF processing functionality added to the MSC Clinical Trials Dashboard.

## Overview

The PDF processing feature allows users to upload PDF documents and generate plain language summaries using Google's Gemini AI. This is particularly useful for:

- Converting complex research papers into accessible summaries
- Extracting key findings from clinical trial documents
- Making medical literature more understandable for patients and non-experts

## Features

### 1. PDF Upload

- Drag and drop or click to upload PDF files
- File validation ensures only PDF files are accepted
- Real-time upload status and progress feedback

### 2. Text Extraction

- Uses both PyPDF2 and pdfplumber for robust text extraction
- Handles various PDF formats and layouts
- Fallback mechanisms for different PDF types

### 3. AI-Powered Summarization

- Chunks large documents for optimal processing
- Uses Google Gemini API for intelligent summarization
- Generates both section-level and comprehensive summaries

### 4. User-Friendly Output

- Plain language summaries suitable for non-experts
- Document statistics and processing information
- Expandable sections for detailed analysis
- Preview of extracted text

## Technical Implementation

### Dependencies

- `google-generativeai`: Google Gemini API client
- `PyPDF2`: PDF text extraction
- `pdfplumber`: Enhanced PDF processing
- `python-dotenv`: Environment variable management

### Files Added/Modified

- `pdf_processor.py`: Core PDF processing functionality
- `callbacks.py`: Dash callbacks for PDF handling
- `layout_components.py`: UI components for PDF upload
- `requirements.txt`: Added PDF processing dependencies

## Usage

1. **Upload PDF**: Click or drag a PDF file to the upload area
2. **Processing**: The system will extract text and generate summaries
3. **Results**: View the plain language summary and additional details

## Configuration

### API Key Setup

1. Get a Google AI API key from https://ai.google.dev/
2. Create your environment file:
   ```bash
   cp .env.example .env
   ```

3. Update the `.env` file with your API key:
   ```
   GOOGLE_API_KEY=your_actual_api_key_here
   ```

### Environment Variables

- `GOOGLE_API_KEY`: Your Google Gemini API key (required)

## Error Handling

The system includes comprehensive error handling for:

- Invalid file types
- Corrupted PDF files
- API rate limits
- Network issues
- Text extraction failures

## Limitations

- PDF files only (no other document types)
- Large files may take longer to process
- API rate limits may apply
- Some PDF formats may not extract text properly

## Security Notes

- API keys are stored in environment variables
- No uploaded files are permanently stored
- Processing happens in memory only
- Sensitive documents should be handled with appropriate security measures

## Future Enhancements

Potential improvements include:

- Support for additional document formats (Word, PowerPoint, etc.)
- Batch processing of multiple documents
- Custom summary templates
- Integration with clinical trial database
- Export functionality for summaries
- User authentication and session management

## Troubleshooting

### Common Issues

1. **API Key Not Found**

   - Ensure `.env` file exists with correct API key (copy from `.env.example`)
   - Check that `python-dotenv` is installed

2. **PDF Upload Fails**

   - Verify file is a valid PDF
   - Check file size (very large files may timeout)
   - Ensure stable internet connection

3. **Processing Errors**
   - Check API quotas and limits
   - Verify PDF contains extractable text
   - Review error messages for specific issues

### Getting Help

If you encounter issues:

1. Check the error messages displayed in the interface
2. Review the console output for technical details
3. Verify all dependencies are installed correctly
4. Ensure the API key is valid and has quota remaining
