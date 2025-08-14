# MSC Clinical Trials Dashboard - Modular Structure

This project has been refactored into a modular structure to improve maintainability, extensibility, and code organization.

## File Structure

```
MSC_PROJECT/
├── app.py                      # Main application entry point
├── config.py                   # Configuration settings
├── data_loader.py              # Data loading and preprocessing
├── data_filters.py             # Data filtering utilities
├── chart_generators.py         # Chart generation functions
├── layout_components.py        # UI layout components
├── callbacks.py                # Dash callback functions
├── references_search.py        # References search functionality
├── utils.py                    # General utility functions
├── analysis_functions.py       # Advanced analysis functions
├── requirements.txt            # Python dependencies
└── msc_dashboard_plotly.py     # Original monolithic file (preserved)
```

## Module Descriptions

### Core Modules

- **`app.py`** - Main application entry point. Initializes the Dash app, loads data, and starts the server.
- **`config.py`** - Central configuration for file paths, styling, and app settings.
- **`data_loader.py`** - Functions for loading and preprocessing data from JSON files.
- **`data_filters.py`** - Data filtering logic and dropdown option generation.

### UI and Visualization

- **`layout_components.py`** - UI layout components and styling.
- **`chart_generators.py`** - Individual chart generation functions.
- **`callbacks.py`** - All Dash callback functions for interactivity.

### Features

- **`references_search.py`** - References search functionality.
- **`analysis_functions.py`** - Advanced analysis functions for future features.
- **`utils.py`** - General utility functions for data processing.

## Benefits of Modular Structure

### 1. **Separation of Concerns**

- Data processing logic separated from UI logic
- Chart generation isolated from callback handling
- Configuration centralized in one place

### 2. **Maintainability**

- Easier to locate and fix bugs
- Smaller, focused files are easier to understand
- Changes to one aspect don't affect others

### 3. **Extensibility**

- Easy to add new charts by extending `chart_generators.py`
- New analysis functions can be added to `analysis_functions.py`
- New UI components can be added to `layout_components.py`

### 4. **Reusability**

- Functions can be reused across different parts of the application
- Utility functions are available to all modules
- Chart generators can be used in other applications

### 5. **Testing**

- Individual modules can be tested in isolation
- Easier to write unit tests for specific functionality
- Mock data can be used for testing individual components

## Running the Application

### Using the New Modular Structure

```bash
python app.py
```

### Using the Original File (for comparison)

```bash
python msc_dashboard_plotly.py
```

## Adding New Features

### Adding a New Chart

1. Create the chart function in `chart_generators.py`
2. Add the chart to the layout in `layout_components.py`
3. Add the callback in `callbacks.py`
4. Update the imports as needed

### Adding New Analysis

1. Add analysis functions to `analysis_functions.py`
2. Create corresponding chart generators if needed
3. Add UI components to display the analysis
4. Wire up with callbacks

### Adding New Filters

1. Add filter logic to `data_filters.py`
2. Add UI components to `layout_components.py`
3. Update callbacks to handle the new filter
4. Update the `filter_dataframe` function

## Configuration

Edit `config.py` to change:

- Data file paths
- App settings (port, debug mode)
- Styling and colors
- Default filter values

## Future Enhancements

The modular structure makes it easy to add:

- **Export functionality** - Add to `utils.py`
- **Data caching** - Add to `data_loader.py`
- **Advanced filters** - Extend `data_filters.py`
- **User authentication** - Add new module
- **Database integration** - Extend `data_loader.py`
- **API endpoints** - Add new module
- **Automated reports** - Add to `analysis_functions.py`

## Dependencies

All required packages are listed in `requirements.txt`. The main dependencies are:

- dash
- plotly
- pandas
- dash-bootstrap-components (optional, for enhanced styling)

## Notes

- The original `msc_dashboard_plotly.py` file is preserved for reference
- All functionality from the original file is maintained
- The modular structure is backward-compatible
- Import errors in the individual modules are expected until packages are installed
