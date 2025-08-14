def create_canonical_source_chart(df_filtered):
    """Create horizontal bar chart for canonical source distribution."""
    if 'canonical_source' not in df_filtered.columns:
        return px.bar(title="No canonical_source data available")
    df_clean = df_filtered.dropna(subset=['canonical_source'])
    source_counts = df_clean['canonical_source'].value_counts().sort_values()
    chart_data = pd.DataFrame({
        'canonical_source': source_counts.index,
        'count': source_counts.values
    })
    fig = px.bar(
        chart_data,
        x='count',
        y='canonical_source',
        orientation='h',
        title='Distribution Of Canonical Cell Sources',
        labels={'canonical_source': 'Canonical Source', 'count': 'Number of Trials'},
        color='count',
        color_continuous_scale='plasma',
        template='plotly_white'
    )
    fig.update_layout(
        height=500,
        showlegend=False,
        yaxis={'categoryorder':'total ascending'}
    )
    return fig

def create_donor_attributes_chart(df_filtered):
    """Create horizontal bar chart for donor-relationship attributes."""
    donor_cols = [
        'donor_autologous', 'donor_allogeneic', 'donor_donor_derived',
        'donor_related_donor', 'donor_family_donor', 'donor_recipient_derived',
        'donor_haploidentical', 'donor_mobilised'
    ]
    available_cols = [col for col in donor_cols if col in df_filtered.columns]
    if not available_cols:
        return px.bar(title="No donor attribute data available")
    # Count number of True for each attribute
    counts = {col: int(df_filtered[col].sum()) for col in available_cols}
    chart_data = pd.DataFrame({
        'attribute': [col.replace('donor_', '').replace('_', ' ').capitalize() for col in counts.keys()],
        'count': list(counts.values())
    })
    chart_data = chart_data.sort_values('count', ascending=True)
    fig = px.bar(
        chart_data,
        x='count',
        y='attribute',
        orientation='h',
        title='Donor‑relationship attributes',
        labels={'attribute': 'Donor Attribute', 'count': 'Number of Trials'},
        color='count',
        color_continuous_scale='viridis',
        template='plotly_white'
    )
    fig.update_layout(
        height=500,
        showlegend=False,
        yaxis={'categoryorder':'total ascending'}
    )
    return fig
"""
Chart generation functions for MSC Clinical Trials Dashboard
"""
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd


def create_start_date_chart(df_filtered):
    """Create chart showing clinical trials start dates"""
    df_filtered = df_filtered.dropna(subset=['startYear'])
    yearly_counts = df_filtered.groupby('startYear').size().reset_index(name='count')
    yearly_counts['cumulative'] = yearly_counts['count'].cumsum()
    
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=yearly_counts['startYear'],
        y=yearly_counts['count'],
        name='New Trials',
        marker_color='lightblue',
        yaxis='y'
    ))
    fig.add_trace(go.Scatter(
        x=yearly_counts['startYear'],
        y=yearly_counts['cumulative'],
        mode='lines+markers',
        name='Cumulative Trials',
        line=dict(color='red', width=3),
        yaxis='y2'
    ))
    fig.update_layout(
        title='Clinical Trials Start Date',
        xaxis_title='Year',
        yaxis=dict(title='New Trials', side='left'),
        yaxis2=dict(title='Cumulative Trials', side='right', overlaying='y'),
        hovermode='x unified',
        height=500
    )
    return fig


def create_completion_date_chart(df_filtered):
    """Create chart showing completed clinical trials completion dates"""
    # Filter for only COMPLETED trials and extract completion year from completionDate
    df_filtered = df_filtered[df_filtered['overallStatus'] == 'COMPLETED'].copy()
    df_filtered = df_filtered.dropna(subset=['completionDate'])
    df_filtered['completionYear'] = df_filtered['completionDate'].dt.year
    df_filtered = df_filtered.dropna(subset=['completionYear'])
    
    yearly_counts = df_filtered.groupby('completionYear').size().reset_index(name='count')
    yearly_counts['cumulative'] = yearly_counts['count'].cumsum()
    
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=yearly_counts['completionYear'],
        y=yearly_counts['count'],
        name='Completed Trials',
        marker_color='lightgreen',
        yaxis='y'
    ))
    fig.add_trace(go.Scatter(
        x=yearly_counts['completionYear'],
        y=yearly_counts['cumulative'],
        mode='lines+markers',
        name='Cumulative Completed',
        line=dict(color='darkgreen', width=3),
        yaxis='y2'
    ))
    fig.update_layout(
        title='Completed Clinical Trials Finish Date',
        xaxis_title='Year',
        yaxis=dict(title='Completed Trials', side='left'),
        yaxis2=dict(title='Cumulative Completed', side='right', overlaying='y'),
        hovermode='x unified',
        height=500
    )
    return fig


def create_therapeutic_area_chart(df_filtered):
    """Create bar chart for therapeutic area distribution"""
    # Clean and prepare the data
    df_clean = df_filtered.dropna(subset=['therapeuticArea'])
    area_counts = df_clean['therapeuticArea'].value_counts()
    
    # Create a simple dataframe for plotly
    chart_data = pd.DataFrame({
        'therapeuticArea': area_counts.index,
        'count': area_counts.values
    })
    
    # Create the bar chart with explicit template to avoid pattern issues
    fig = px.bar(
        chart_data,
        x='therapeuticArea',
        y='count',
        title='Distribution of Trials by Therapeutic Area',
        labels={'therapeuticArea': 'Therapeutic Area', 'count': 'Number of Trials'},
        color='count',
        color_continuous_scale='viridis',
        template='plotly_white'
    )
    fig.update_layout(
        xaxis_tickangle=-45,
        height=500,
        showlegend=False
    )
    return fig


def create_geographic_chart(df_filtered):
    """Create pie chart for geographic distribution"""
    country_counts = df_filtered['country'].value_counts()
    fig = px.pie(
        values=country_counts.values,
        names=country_counts.index,
        title='Geographic Distribution of MSC Trials',
        color_discrete_sequence=px.colors.qualitative.Set3
    )
    fig.update_traces(
        textposition='inside',
        textinfo='percent+label',
        hovertemplate='<b>%{label}</b><br>Trials: %{value}<br>Percentage: %{percent}<extra></extra>'
    )
    fig.update_layout(height=500)
    return fig


def create_phase_chart(df_filtered):
    """Create pie chart for phase distribution"""
    phase_counts = df_filtered['phases'].value_counts()
    fig = px.pie(
        values=phase_counts.values,
        names=phase_counts.index,
        title='Distribution by Phase',
        color_discrete_sequence=px.colors.qualitative.Pastel
    )
    fig.update_traces(
        textposition='inside',
        textinfo='percent+label',
        hovertemplate='<b>%{label}</b><br>Trials: %{value}<br>Percentage: %{percent}<extra></extra>'
    )
    fig.update_layout(height=400)
    return fig


def create_status_chart(df_filtered):
    """Create pie chart for status distribution"""
    status_counts = df_filtered['overallStatus'].value_counts()
    fig = px.pie(
        values=status_counts.values,
        names=status_counts.index,
        title='Distribution by Status',
        color_discrete_sequence=px.colors.qualitative.Set2
    )
    fig.update_traces(
        textposition='inside',
        textinfo='percent+label',
        hovertemplate='<b>%{label}</b><br>Trials: %{value}<br>Percentage: %{percent}<extra></extra>'
    )
    fig.update_layout(height=400)
    return fig


def create_product_identification_chart(df_filtered):
    """Create a single-value indicator for product identification coverage."""
    
    # Ensure productIdentification column exists
    if 'productIdentification' not in df_filtered.columns:
        return go.Figure(go.Indicator(
            mode="number",
            value=0,
            title={"text": "% Trials with Product Identified"},
            number={'suffix': '%'}
        )).update_layout(height=400)

    # Filter out rows where productIdentification is null/NaN
    identified = df_filtered.dropna(subset=['productIdentification'])
    
    # Exclude specific product names and manufacturers
    def is_valid_product(x):
        if not isinstance(x, dict):
            return False
        
        product_name = x.get('productName', '').lower().strip()
        manufacturer = x.get('manufacturer', '').lower().strip()
        
        # Exclude invalid product names
        invalid_product_names = [
            "error - invalid json response",
            "non-proprietary (generic)",
            "non\u2011proprietary (generic)",  # Unicode variant
            "generic",
            "unknown",
            "not specified",
            "n/a",
            ""
        ]
        
        # Exclude invalid manufacturers
        invalid_manufacturers = [
            "unknown",
            "not specified",
            "n/a",
            ""
        ]
        
        if product_name in invalid_product_names or manufacturer in invalid_manufacturers:
            return False
            
        return True
    
    identified = identified[identified['productIdentification'].apply(is_valid_product)]
    
    total_trials = len(df_filtered)
    if total_trials == 0:
        percentage = 0
    else:
        percentage = (len(identified) / total_trials) * 100
        
    fig = go.Figure(go.Indicator(
        mode="number+gauge",
        value=percentage,
        title={"text": "% Trials with Product Identified"},
        number={'suffix': '%', 'font': {'size': 40}},
        gauge={
            'axis': {'range': [None, 100]},
            'bar': {'color': "darkblue"},
        },
        domain={'x': [0, 1], 'y': [0, 1]}
    ))
    
    fig.update_layout(
        height=400,
        title={
            'text': '% Trials with Product Identified',
            'y':0.9,
            'x':0.5,
            'xanchor': 'center',
            'yanchor': 'top'
        }
    )
    
    return fig


def create_cell_source_chart(df_filtered):
    """Create bar chart for cell source distribution"""
    # Clean and prepare the data
    df_clean = df_filtered.dropna(subset=['cellSource'])
    source_counts = df_clean['cellSource'].value_counts()
    
    # Create a simple dataframe for plotly
    chart_data = pd.DataFrame({
        'cellSource': source_counts.index,
        'count': source_counts.values
    })
    
    # Create the bar chart with explicit template to avoid pattern issues
    fig = px.bar(
        chart_data,
        x='cellSource',
        y='count',
        title='Distribution by Cell Source',
        labels={'cellSource': 'Cell Source', 'count': 'Number of Trials'},
        color='count',
        color_continuous_scale='plasma',
        template='plotly_white'
    )
    fig.update_layout(
        xaxis_tickangle=-45,
        height=500,
        showlegend=False
    )
    return fig


def create_product_analysis_breakdown_chart(df_filtered, remove_duplicates_value=None):
    """Create a bar chart for Product Analysis Breakdown by manufacturer."""
    # Ensure productIdentification column exists
    if 'productIdentification' not in df_filtered.columns:
        return px.bar(title="Product Analysis Breakdown - No Data Available")

    # Filter out rows where productIdentification is null/NaN and exclude invalid entries
    identified = df_filtered.dropna(subset=['productIdentification'])
    
    def is_valid_product(x):
        if not isinstance(x, dict):
            return False
        
        product_name = x.get('productName', '').lower().strip()
        manufacturer = x.get('manufacturer', '').lower().strip()
        
        # Exclude invalid product names
        invalid_product_names = [
            "error - invalid json response",
            "non-proprietary (generic)",
            "non\u2011proprietary (generic)",  # Unicode variant
            "generic",
            "unknown",
            "not specified",
            "n/a",
            ""
        ]
        
        # Exclude invalid manufacturers
        invalid_manufacturers = [
            "unknown",
            "not specified",
            "n/a",
            ""
        ]
        
        if product_name in invalid_product_names or manufacturer in invalid_manufacturers:
            return False
            
        return True
    
    identified = identified[identified['productIdentification'].apply(is_valid_product)]
    
    if len(identified) == 0:
        return px.bar(title="Product Analysis Breakdown - No Valid Product Data")
    
    # Collect manufacturer and product data
    breakdown_data = []
    
    for _, trial in identified.iterrows():
        product_info = trial['productIdentification']
        if isinstance(product_info, dict):
            manufacturer = product_info.get('manufacturer', 'Unknown')
            product_name = product_info.get('productName', 'Unknown Product')

            breakdown_data.append({
                'Manufacturer': manufacturer,
                'ProductName': product_name
            })
    
    if not breakdown_data:
        return px.bar(title="Product Analysis Breakdown - No Data to Display")

    breakdown_df = pd.DataFrame(breakdown_data)
    
    # Check if duplicates should be removed
    if remove_duplicates_value and 'remove_duplicates' in remove_duplicates_value:
        # Convert product names to lowercase for case-insensitive comparison
        breakdown_df['ProductName_lower'] = breakdown_df['ProductName'].str.lower()
        # Count unique products per manufacturer
        grouped = breakdown_df.drop_duplicates(subset=['Manufacturer', 'ProductName_lower']).groupby('Manufacturer').size().reset_index(name='Count')
        chart_title = 'Product Analysis Breakdown (Unique Products)'
        yaxis_title = 'Number of Unique Products'
    else:
        # Count all trials per manufacturer
        grouped = breakdown_df.groupby('Manufacturer').size().reset_index(name='Count')
        chart_title = 'Product Analysis Breakdown (All Trials)'
        yaxis_title = 'Number of Trials'
    
    # Create bar chart with Manufacturer on X-axis
    fig = px.bar(
        grouped,
        x='Manufacturer',
        y='Count',
        title=chart_title,
        labels={'Count': yaxis_title, 'Manufacturer': 'Manufacturer'},
    )
    
    fig.update_layout(
        xaxis_tickangle=-45,
        height=500
    )
    
    return fig


def create_product_identification_table(df_filtered):
    """Create table for Product Identification Details"""
    # Ensure productIdentification column exists
    if 'productIdentification' not in df_filtered.columns:
        return pd.DataFrame()

    # Filter out rows where productIdentification is null/NaN and exclude invalid entries
    identified = df_filtered.dropna(subset=['productIdentification'])
    
    def is_valid_product(x):
        if not isinstance(x, dict):
            return False
        
        product_name = x.get('productName', '').lower().strip()
        manufacturer = x.get('manufacturer', '').lower().strip()
        
        # Exclude invalid product names
        invalid_product_names = [
            "error - invalid json response",
            "non-proprietary (generic)",
            "non\u2011proprietary (generic)",  # Unicode variant
            "generic",
            "unknown",
            "not specified",
            "n/a",
            ""
        ]
        
        # Exclude invalid manufacturers
        invalid_manufacturers = [
            "unknown",
            "not specified",
            "n/a",
            ""
        ]
        
        if product_name in invalid_product_names or manufacturer in invalid_manufacturers:
            return False
            
        return True
    
    identified = identified[identified['productIdentification'].apply(is_valid_product)]
    
    if len(identified) == 0:
        return pd.DataFrame()
    
    # Flatten productIdentification objects
    flattened_data = []
    
    for _, trial in identified.iterrows():
        if isinstance(trial['productIdentification'], dict):
            row_data = {'nctId': trial['nctId']}
            
            # Flatten all keys from productIdentification
            for key, value in trial['productIdentification'].items():
                row_data[key] = value
            
            flattened_data.append(row_data)
    
    table_df = pd.DataFrame(flattened_data)
    
    if len(table_df) == 0:
        return pd.DataFrame()
    
    # Sort by certainty descending if it exists
    if 'certainty' in table_df.columns:
        table_df = table_df.sort_values('certainty', ascending=False)
    
    return table_df
