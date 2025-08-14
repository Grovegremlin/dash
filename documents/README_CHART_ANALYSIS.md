# Chart Analysis Feature Documentation

## Overview

The Chart Analysis feature provides a comprehensive 5-step workflow for extracting, analyzing, and standardizing chart data from research PDFs. This feature integrates with the MSC Clinical Trials Dashboard's PDF processing system to preserve chart analysis results with proper NCT ID linking.

## Feature Location

The Chart Analysis feature is accessible through:
- **Path**: Search References → Upload PDF for Analysis → Chart Analysis button
- **UI Location**: Research tab within the per-citation PDF analysis section
- **Button Color**: Purple (`#8b5cf6`) to distinguish from other analysis types

## 5-Step Workflow

### Step 1: Creating Directories and Overview
**Purpose**: Organize the analysis process and prepare file structure.

**Instructions**:
- Create a working directory (e.g., `mkdir analysis`)
- Create a markdown file for tracking (e.g., `touch breakdown.md`)
- Use the provided YAML structure to organize identified figures:

```yaml
figures:
  - fig_id: P1
    label: "plot 1"
    images: ["image.png", "image-1.png"]
    caption: null
    output: P1.json
  - fig_id: P2
    label: "plot 2"
    images: ["image-2.png", "image-3.png"]
    caption: null
    output: P2.json
```

### Step 2: Automatic Cutting of Plots with ChatGPT
**Purpose**: Extract chart figures from PDF using AI-assisted image processing.

**Tool**: ChatGPT o4 (or o4-mini-high) with vision capabilities

**Process**:
1. Use the provided prompt to instruct ChatGPT to detect and crop chart figures
2. ChatGPT will identify scatter plots, histograms, line graphs, etc.
3. Ignore tables and extract only graphical charts
4. Output high-resolution cropped images named `page{N}_figure{M}.png`

### Step 3: Paste in the PDF
**Purpose**: Upload the PDF to ChatGPT for processing.

**Instructions**:
- Wait for ChatGPT confirmation that it's ready
- Upload the research PDF to ChatGPT
- Allow processing to complete

### Step 4: Figure Analysis by ChatGPT
**Purpose**: Convert chart images to standardized JSON format.

**Process**:
1. For each figure identified in Step 1, paste the corresponding images into ChatGPT
2. Use the comprehensive JSON schema prompt provided
3. ChatGPT will analyze each chart and return standardized JSON data
4. Repeat for all identified figures

**JSON Schema**: The output follows a strict schema including:
- Figure metadata (title, caption, source location)
- Panel information (chart type, description)
- Axes definitions (scales, units, ranges)
- Data series (points, confidence intervals, sample sizes)
- Statistical comparisons (p-values, effect sizes)
- Quality assessment (confidence scores, issues noted)

### Step 5: Save Analysis Results
**Purpose**: Preserve the analysis results in the MSC dashboard system.

**Process**:
1. Copy the JSON output from Step 4
2. Paste into the web application's text area
3. Click "Save Chart Analysis" button
4. Results are automatically saved with NCT ID linking

## Data Storage

### File Location
- **Directory**: `./pdf_analysis_output/`
- **File Pattern**: `{NCT_ID}_chart_analysis_{TIMESTAMP}.json`
- **Example**: `12345678_chart_analysis_20250728_143022.json`

### File Structure
```json
{
  "analysis_metadata": {
    "nct_id": "NCT12345678",
    "analysis_type": "chart_analysis",
    "analysis_timestamp": "20250728_143022",
    "source": "manual_input_workflow"
  },
  "chart_analysis": {
    "workflow_steps": [
      "Step 1: Automatic chart extraction from PDF",
      "Step 2: Manual JSON standardization via LLM",
      "Step 3: Data preservation and storage"
    ],
    "data": {
      // User's chart analysis JSON data
    }
  }
}
```

## User Interface Features

### Collapsible Steps
- Each step is presented in a collapsible `<details>` element
- Users can expand/collapse sections as needed
- Clear visual hierarchy with emoji icons and consistent styling

### Content Formatting
- **Instructions**: Green-tinted boxes (📋 Instructions)
- **Prompts**: Red-tinted boxes (💬 Prompt for ChatGPT)
- **Copy Buttons**: Available for prompt sections
- **Syntax Highlighting**: Monospace font for technical content

### Error Handling
- JSON validation with clear error messages
- File validation (PDF only)
- Graceful fallbacks for missing dependencies
- User-friendly error reporting

## Technical Implementation

### Integration Points
- **Module**: `callbacks/pdf_callbacks/research_pdf_callbacks.py`
- **Function**: `_handle_chart_analysis()`
- **Callback**: `handle_chart_analysis_save()`
- **Dependencies**: 
  - Dash components (`html`, `dcc`)
  - JSON processing
  - File I/O operations

### Workflow Components
1. **Content Parser**: Reads `prompt_for_llm.md` and parses into structured sections
2. **UI Generator**: Creates collapsible interface with formatted content
3. **Save Handler**: Validates JSON input and saves to standardized file format
4. **Error Management**: Provides user feedback for validation and processing issues

## Data Quality Features

### JSON Validation
- Real-time JSON syntax validation
- Clear error messages for malformed input
- Prevents saving of invalid data

### Metadata Consistency
- Automatic NCT ID extraction and linking
- Timestamp generation for tracking
- Standardized file naming conventions
- Integration with existing PDF analysis infrastructure

### Quality Assessment
The JSON schema includes built-in quality assessment fields:
- **Confidence scores** (0-1 scale)
- **Issues array** for noting problems
- **Digitization metadata** for tracking extraction method
- **Estimation flags** for uncertain values

## Benefits

### Research Workflow Integration
- Seamless integration with existing PDF analysis tools
- Consistent NCT ID linking across all analysis types
- Preserved analysis history for future reference

### Data Standardization
- Uniform JSON schema for all chart types
- Consistent metadata structure
- Traceable workflow documentation

### User Experience
- Step-by-step guidance through complex workflow
- Clear visual distinction between instructions and prompts
- Copy-paste functionality for ChatGPT prompts
- Immediate feedback on save operations

## Supported Chart Types

The analysis workflow supports comprehensive chart type detection:
- **Scatter plots**: Including time series and dose-response curves
- **Line graphs**: With confidence intervals and error bars
- **Bar charts**: Comparative and grouped presentations
- **Histograms**: Distribution analyses
- **Box/Violin plots**: Statistical distribution summaries
- **Kaplan-Meier curves**: Survival analysis plots
- **Bland-Altman plots**: Method comparison analyses
- **Heatmaps**: Correlation and expression data

## Future Enhancements

### Potential Improvements
- **Batch Processing**: Handle multiple PDFs simultaneously
- **Direct Integration**: API integration with ChatGPT for automated processing
- **Template Management**: Custom JSON schemas for specific research domains
- **Export Options**: Generate reports from saved chart analyses
- **Visualization**: Built-in chart reconstruction from JSON data

### Extensibility
- **Custom Analysis Types**: Framework supports additional analysis workflows
- **Enhanced Validation**: More sophisticated JSON schema validation
- **Collaboration Features**: Shared analysis results and team workflows
- **API Integration**: Connect with external chart analysis services

## Troubleshooting

### Common Issues

1. **Empty Content Sections**
   - **Issue**: Blank instruction or prompt boxes appearing
   - **Solution**: Fixed with content validation in `_create_step_content()`

2. **JSON Validation Errors**
   - **Issue**: Malformed JSON input
   - **Solution**: Use provided error messages to identify syntax issues

3. **File Save Failures**
   - **Issue**: Permission or path errors
   - **Solution**: Check directory permissions and available disk space

4. **ChatGPT Processing Issues**
   - **Issue**: Inconsistent or incomplete chart analysis
   - **Solution**: Ensure high-quality image uploads and complete prompt usage

### Getting Help

For technical issues:
1. Check console output for detailed error messages
2. Verify JSON format using online validators
3. Ensure proper NCT ID formatting
4. Review saved files in `/pdf_analysis_output/` directory

## Related Documentation

- **PDF Processing**: `README_PDF_PROCESSING.md`
- **Modular Architecture**: `pdf_callbacks/README.md`
- **Refactoring Summary**: `pdf_callbacks/REFACTORING_SUMMARY.md`
- **Application Setup**: `../README.md`

## Version History

- **v1.0** (July 2025): Initial implementation with 5-step workflow
  - Collapsible UI sections
  - JSON validation and saving
  - NCT ID linking integration
  - Content parsing from markdown prompts
