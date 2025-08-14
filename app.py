"""
Main application file for MSC Clinical Trials Dashboard
Modular version with separated concerns
"""
import dash
from data_loader import load_studies_data, load_conditions_data, preprocess_data
from data_filters import get_dropdown_options
from layout_components import create_main_layout
from callbacks import register_callbacks
from config import APP_PORT, DEBUG_MODE, APP_HOST
import logging


def main():
    """Main application entry point"""
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    # Initialize the Dash app with enhanced styling
    app = dash.Dash(
        __name__,
        external_stylesheets=[
            'https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap'
        ],
        meta_tags=[
            {"name": "viewport", "content": "width=device-width, initial-scale=1.0"},
            {"name": "description", "content": "MSC Clinical Trials Dashboard with Enhanced Scrolling"}
        ]
    )
    
    # Add custom CSS for enhanced scrollbars
    app.index_string = '''
    <!DOCTYPE html>
    <html>
        <head>
            {%metas%}
            <title>MSC Clinical Trials Dashboard</title>
            {%favicon%}
            {%css%}
            <style>
                * {
                    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', system-ui, sans-serif;
                }
                
                html {
                    scroll-behavior: smooth;
                }
            </style>
        </head>
        <body>
            {%app_entry%}
            <footer>
                {%config%}
                {%scripts%}
                {%renderer%}
            </footer>
        </body>
    </html>
    '''
    
    # Load and preprocess data
    print("Loading data...")
    df = load_studies_data()
    conditions_dict = load_conditions_data()
    df = preprocess_data(df, conditions_dict)
    print(f"Loaded {len(df)} trials")
    
    # Get dropdown options
    dropdown_options = get_dropdown_options(df)
    
    # Set up layout
    app.layout = create_main_layout(dropdown_options)
    
    # Register callbacks
    register_callbacks(app, df)
    
    # Run the app
    print(f"Starting dashboard on http://{APP_HOST}:{APP_PORT}")
    app.run(debug=DEBUG_MODE, port=APP_PORT, host=APP_HOST)


if __name__ == '__main__':
    main()
