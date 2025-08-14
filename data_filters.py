"""
Data filtering utilities for MSC Clinical Trials Dashboard
"""
import pandas as pd


def apply_fda_criteria(df):
    """Apply FDA-focused filtering criteria"""
    df_fda = df.copy()
    
    # 1. FDA oversight only
    df_fda = df_fda[df_fda['FDAOVERSIGHT'] == True]
    
    # 2. Interventional design
    df_fda = df_fda[df_fda['studyType'] == 'INTERVENTIONAL']

    df_fda = df_fda[df_fda['cellSource'] != 'Unspecified']

    # 3. Require BOTH cellular product AND Phase 2+
    def is_cellular_product(row):
        """Check if the study involves a cellular product"""
        try:
            if 'productIdentification' in row and row['productIdentification'] is not None:
                if isinstance(row['productIdentification'], dict):
                    return row['productIdentification'].get('isCellular') == True
            return False
        except (TypeError, KeyError, AttributeError):
            return False
    
    def has_phase_2_or_higher(phases_str):
        if pd.isna(phases_str) or phases_str == 'NA':
            return False
        phases = str(phases_str).upper()
        # Check if it has Phase 2, 3, or 4
        if any(phase in phases for phase in ['PHASE2', 'PHASE3', 'PHASE4']):
            return True
        # If only Phase 1, exclude it
        if 'PHASE1' in phases and not any(phase in phases for phase in ['PHASE2', 'PHASE3', 'PHASE4']):
            return False
        # For non-standard phases (like 'NA', 'NOT_APPLICABLE'), include them
        return 'PHASE1' not in phases
    
    # Require studies to be BOTH cellular AND meet phase 2+ criteria
    df_fda['is_cellular'] = df_fda.apply(is_cellular_product, axis=1)
    df_fda['meets_phase_criteria'] = df_fda['phases'].apply(has_phase_2_or_higher)
    df_fda = df_fda[df_fda['is_cellular'] & df_fda['meets_phase_criteria']]
    
    # Clean up temporary columns
    df_fda = df_fda.drop(['is_cellular', 'meets_phase_criteria'], axis=1)
    
    # 4. U.S. presence - at least one location matches US variants
    def has_us_location(locations_list):
        # Handle None/null values first
        if locations_list is None:
            return False
            
        # Handle pandas NA values safely
        try:
            if pd.isna(locations_list):
                return False
        except (ValueError, TypeError):
            # If pd.isna fails, continue with other checks
            pass
        
        # If it's a string, try to parse it as a list
        if isinstance(locations_list, str):
            if locations_list.strip() == '' or locations_list.strip() == '[]':
                return False
            try:
                import ast
                locations_list = ast.literal_eval(locations_list)
            except:
                return False
        
        # Handle empty lists/arrays more safely
        try:
            if hasattr(locations_list, '__len__') and len(locations_list) == 0:
                return False
        except (TypeError, ValueError):
            return False
        
        # Handle numpy arrays or other array-like objects
        try:
            if hasattr(locations_list, 'size') and locations_list.size == 0:
                return False
        except (AttributeError, TypeError):
            pass
        
        # If we can't iterate over it, return False
        try:
            iter(locations_list)
        except TypeError:
            return False
        
        us_variants = ['United States', 'USA', 'America', 'U.S.']
        try:
            for location in locations_list:
                location_str = str(location).strip()
                if any(variant.lower() in location_str.lower() for variant in us_variants):
                    return True
        except (TypeError, ValueError):
            return False
            
        return False
    
    # df_fda = df_fda[df_fda['LOCATIONS'].apply(has_us_location)]
    
    return df_fda


def filter_dataframe(df, min_enrollment, cell_sources, therapeutic_areas, regions, phases, statuses, fda_toggle=None):
    """Apply all filters to the dataframe"""
    df_filtered = df.copy()
    
    # Apply FDA criteria first if toggle is on
    if fda_toggle and 'fda_on' in fda_toggle:
        df_filtered = apply_fda_criteria(df_filtered)
    
    # Filter by enrollment count
    if min_enrollment is not None:
        df_filtered = df_filtered[pd.to_numeric(df_filtered['enrollmentCount'], errors='coerce').notnull()]
        df_filtered = df_filtered[df_filtered['enrollmentCount'].astype(float) >= float(min_enrollment)]
    else:
        df_filtered = df_filtered[pd.to_numeric(df_filtered['enrollmentCount'], errors='coerce').notnull()]
    
    # Filter by cell sources
    if cell_sources:
        df_filtered = df_filtered[df_filtered['cellSource'].isin(cell_sources)]
    
    # Filter by therapeutic areas
    if therapeutic_areas:
        df_filtered = df_filtered[df_filtered['therapeuticArea'].isin(therapeutic_areas)]
    
    # Filter by regions
    if regions:
        df_filtered = df_filtered[df_filtered['country'].isin(regions)]
    
    # Filter by phases
    if phases:
        df_filtered = df_filtered[df_filtered['phases'].isin(phases)]
    
    # Filter by statuses
    if statuses:
        df_filtered = df_filtered[df_filtered['overallStatus'].isin(statuses)]
    
    return df_filtered


def get_dropdown_options(df):
    """Generate dropdown options for all filters"""
    cell_source_options = [{'label': val, 'value': val} for val in sorted(df['cellSource'].unique())]
    therapeutic_area_options = [{'label': val, 'value': val} for val in sorted(df['therapeuticArea'].unique())]
    region_options = [{'label': val, 'value': val} for val in sorted(df['country'].unique())]
    phase_options = [{'label': val, 'value': val} for val in sorted(df['phases'].unique())]
    status_options = [{'label': val, 'value': val} for val in sorted(df['overallStatus'].unique())]
    
    return {
        'cell_source': cell_source_options,
        'therapeutic_area': therapeutic_area_options,
        'region': region_options,
        'phase': phase_options,
        'status': status_options
    }


def get_sponsor_options(df):
    """Generate dropdown options for lead sponsors with references"""
    # Filter to only trials that have references
    df_with_refs = df[df['referencesModule'].notnull()]
    
    # Get unique sponsors and sort them
    sponsors = df_with_refs['leadSponsorName'].dropna().unique()
    sponsor_options = [{'label': sponsor, 'value': sponsor} for sponsor in sorted(sponsors)]
    
    return sponsor_options


def filter_by_sponsors(df, sponsors):
    """Filter dataframe by selected lead sponsors"""
    if not sponsors:
        return df
    
    return df[df['leadSponsorName'].isin(sponsors)]
