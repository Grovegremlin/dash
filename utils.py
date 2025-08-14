"""
Utility functions for MSC Clinical Trials Dashboard
"""
import pandas as pd
import json
from datetime import datetime


def safe_json_loads(json_str):
    """Safely load JSON string with error handling"""
    try:
        if isinstance(json_str, str):
            return json.loads(json_str)
        return json_str
    except (json.JSONDecodeError, TypeError):
        return None


def safe_date_parse(date_str):
    """Safely parse date string with error handling"""
    try:
        return pd.to_datetime(date_str, errors='coerce')
    except:
        return None


def calculate_trial_duration(start_date, end_date):
    """Calculate trial duration in days"""
    if pd.isna(start_date) or pd.isna(end_date):
        return None
    try:
        return (end_date - start_date).days
    except:
        return None


def clean_text(text):
    """Clean and normalize text data"""
    if pd.isna(text):
        return ''
    return str(text).strip()


def extract_keywords(text, keyword_list):
    """Extract keywords from text"""
    if pd.isna(text):
        return []
    
    text_lower = text.lower()
    found_keywords = []
    
    for keyword in keyword_list:
        if keyword.lower() in text_lower:
            found_keywords.append(keyword)
    
    return found_keywords


def format_number(num):
    """Format number with thousands separator"""
    if pd.isna(num):
        return 'N/A'
    try:
        return f"{int(num):,}"
    except:
        return str(num)


def get_data_summary(df):
    """Get summary statistics about the dataset"""
    summary = {
        'total_trials': len(df),
        'date_range': {
            'earliest': df['startDate'].min(),
            'latest': df['startDate'].max()
        },
        'countries': df['country'].nunique(),
        'therapeutic_areas': df['therapeuticArea'].nunique(),
        'phases': df['phases'].nunique(),
        'statuses': df['overallStatus'].nunique()
    }
    return summary
