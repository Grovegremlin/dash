# MSC Clinical Trials Dashboard

A comprehensive dashboard for analyzing mesenchymal stem cell (MSC) clinical trials data with AI-powered analysis capabilities.

## Quick Start

1. **Clone the repository**
   ```bash
   git clone <your-repo-url>
   cd MSC_data
   ```

2. **Set up environment**
   ```bash
   # Create virtual environment
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   
   # Install dependencies
   pip install -r requirements.txt
   ```

3. **Configure environment variables**
   ```bash
   # Copy the example environment file
   cp .env.example .env
   
   # Edit .env and add your Google Gemini API key
   # Get your API key from: https://ai.google.dev/
   ```

4. **Run the application**
   ```bash
   python app.py
   ```

## Environment Variables

The application requires the following environment variables (see `.env.example`):

- `GOOGLE_API_KEY`: Your Google Gemini API key (required for AI features)
- `DATA_DIR`: Path to data directory (optional, defaults to `./cleaned_data_v4`)
- `ANALYSIS_OUTPUT_DIR`: Path for analysis outputs (optional, defaults to `./pdf_analysis_output`)

## Features

- Interactive dashboard with filterable clinical trial data
- AI-powered PDF analysis and assertion testing
- Custom prompt analysis with chart/table data
- Trial notes and selection management
- Product identification and regulatory analysis
- Advanced sponsor discovery tools

## Data Structure

The application expects data in the following structure: I have left this is there for you. But you can rerun to gather your own data.
```
cleaned_data_v4/
├── studies_canonicalized.json
├── conditions.json
└── ...
```

## Documentation

Some detailed documentation is available in the `documents/` directory:
- [PDF Processing](documents/README_PDF_PROCESSING.md)
- [Assertion Testing](documents/README_ASSERTION_TESTING.md)

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

[Specify your license here]

## Support

For issues and questions, please open an issue on GitHub.
