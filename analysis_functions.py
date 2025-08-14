"""
Additional analysis functions for MSC Clinical Trials Dashboard
These functions can be used to create new charts and analyses
"""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from utils import calculate_trial_duration, get_data_summary


def analyze_trial_duration(df):
    """Analyze trial duration patterns"""
    df['duration_days'] = df.apply(
        lambda row: calculate_trial_duration(row['startDate'], row['completionDate']), 
        axis=1
    )
    
    # Filter out unrealistic durations
    df_duration = df[
        (df['duration_days'].notnull()) & 
        (df['duration_days'] > 0) & 
        (df['duration_days'] < 3650)  # Less than 10 years
    ]
    
    return df_duration


def create_duration_analysis_chart(df):
    """Create chart showing trial duration by therapeutic area"""
    df_duration = analyze_trial_duration(df)
    
    if len(df_duration) == 0:
        return px.bar(title="No duration data available")
    
    fig = px.box(
        df_duration,
        x='therapeuticArea',
        y='duration_days',
        title='Trial Duration by Therapeutic Area',
        labels={'duration_days': 'Duration (Days)', 'therapeuticArea': 'Therapeutic Area'}
    )
    fig.update_layout(xaxis_tickangle=-45, height=500)
    return fig


def analyze_enrollment_patterns(df):
    """Analyze enrollment patterns across different dimensions"""
    df_enrollment = df[pd.to_numeric(df['enrollmentCount'], errors='coerce').notnull()].copy()
    df_enrollment['enrollmentCount'] = df_enrollment['enrollmentCount'].astype(float)
    
    enrollment_stats = {
        'by_therapeutic_area': df_enrollment.groupby('therapeuticArea')['enrollmentCount'].agg(['mean', 'median', 'std']),
        'by_phase': df_enrollment.groupby('phases')['enrollmentCount'].agg(['mean', 'median', 'std']),
        'by_country': df_enrollment.groupby('country')['enrollmentCount'].agg(['mean', 'median', 'std']),
        'by_year': df_enrollment.groupby('startYear')['enrollmentCount'].agg(['mean', 'median', 'std'])
    }
    
    return enrollment_stats


def create_enrollment_trends_chart(df):
    """Create chart showing enrollment trends over time"""
    df_enrollment = df[pd.to_numeric(df['enrollmentCount'], errors='coerce').notnull()].copy()
    df_enrollment['enrollmentCount'] = df_enrollment['enrollmentCount'].astype(float)
    
    yearly_enrollment = df_enrollment.groupby('startYear')['enrollmentCount'].agg(['mean', 'sum']).reset_index()
    
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=yearly_enrollment['startYear'],
        y=yearly_enrollment['mean'],
        mode='lines+markers',
        name='Average Enrollment',
        line=dict(color='blue')
    ))
    
    fig.add_trace(go.Scatter(
        x=yearly_enrollment['startYear'],
        y=yearly_enrollment['sum'],
        mode='lines+markers',
        name='Total Enrollment',
        yaxis='y2',
        line=dict(color='red')
    ))
    
    fig.update_layout(
        title='Enrollment Trends Over Time',
        xaxis_title='Year',
        yaxis=dict(title='Average Enrollment', side='left'),
        yaxis2=dict(title='Total Enrollment', side='right', overlaying='y'),
        height=500
    )
    return fig


def analyze_success_rates(df):
    """Analyze trial success rates by status"""
    status_counts = df['overallStatus'].value_counts()
    
    # Define success criteria
    success_statuses = ['COMPLETED', 'ACTIVE_NOT_RECRUITING']
    failure_statuses = ['TERMINATED', 'WITHDRAWN', 'SUSPENDED']
    
    success_rate = (
        status_counts[status_counts.index.isin(success_statuses)].sum() / 
        len(df) * 100
    )
    
    failure_rate = (
        status_counts[status_counts.index.isin(failure_statuses)].sum() / 
        len(df) * 100
    )
    
    return {
        'success_rate': success_rate,
        'failure_rate': failure_rate,
        'status_distribution': status_counts
    }


def create_success_analysis_chart(df):
    """Create chart showing success rates by therapeutic area"""
    success_data = []
    
    for area in df['therapeuticArea'].unique():
        area_df = df[df['therapeuticArea'] == area]
        success_analysis = analyze_success_rates(area_df)
        success_data.append({
            'Therapeutic Area': area,
            'Success Rate': success_analysis['success_rate'],
            'Failure Rate': success_analysis['failure_rate'],
            'Total Trials': len(area_df)
        })
    
    success_df = pd.DataFrame(success_data)
    
    fig = px.bar(
        success_df,
        x='Therapeutic Area',
        y='Success Rate',
        title='Trial Success Rates by Therapeutic Area',
        labels={'Success Rate': 'Success Rate (%)'}
    )
    fig.update_layout(xaxis_tickangle=-45, height=500)
    return fig
