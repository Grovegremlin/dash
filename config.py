"""
Configuration settings for MSC Clinical Trials Dashboard
"""
import os

# Data file paths
DATA_DIR = '/workspaces/MSC_data/cleaned_data_v3'
STUDIES_FILE = os.path.join(DATA_DIR, 'studies_analyzed.json')
CONDITIONS_FILE = os.path.join(DATA_DIR, 'conditions.json')

# App settings
APP_PORT = 8050
DEBUG_MODE = True
APP_HOST = '127.0.0.1'

# Chart styling
CHART_COLORS = {
    'primary': '#3498db',
    'secondary': '#e74c3c',
    'success': '#2ecc71',
    'warning': '#f39c12',
    'dark': '#2c3e50',
    'light': '#ecf0f1'
}

# Layout styling
LAYOUT_STYLE = {
    'header': {
        'text-align': 'center',
        'color': CHART_COLORS['dark'],
        'margin-bottom': '30px'
    },
    'filter_section': {
        'margin-bottom': '20px'
    },
    'chart_section': {
        'margin-bottom': '40px'
    }
}

# Filter default values
DEFAULT_FILTERS = {
    'min_enrollment': None,
    'cell_sources': [],
    'therapeutic_areas': [],
    'regions': [],
    'phases': [],
    'statuses': []
}
