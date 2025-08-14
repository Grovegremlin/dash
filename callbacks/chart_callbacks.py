"""
Chart-related callbacks for MSC Clinical Trials Dashboard
"""
from dash import Input, Output, State, no_update
from chart_generators import (
    create_start_date_chart,
    create_completion_date_chart,
    create_therapeutic_area_chart,
    create_geographic_chart,
    create_phase_chart,
    create_status_chart,
    create_cell_source_chart,
    create_product_identification_chart,
    create_product_analysis_breakdown_chart,
    create_product_identification_table
)
from data_filters import filter_dataframe


def register_chart_callbacks(app, df):
    """Register all chart-related callbacks"""
    
    @app.callback(
        Output('product-identification-container', 'style'),
        Input('fda-toggle', 'value')
    )
    def toggle_product_identification_chart(fda_toggle):
        """Toggle visibility of product identification chart based on FDA toggle"""
        if fda_toggle and 'fda_on' in fda_toggle:
            return {'display': 'block'}
        return {'display': 'none'}

    @app.callback(
        Output('product-identification-chart', 'figure'),
        Input('apply-filters', 'n_clicks'),
        State('min-enrollment-input', 'value'),
        State('cell-source-dropdown', 'value'),
        State('therapeutic-area-dropdown', 'value'),
        State('region-dropdown', 'value'),
        State('phase-dropdown', 'value'),
        State('status-dropdown', 'value'),
        State('fda-toggle', 'value')
    )
    def update_product_identification_chart(n_clicks, min_enrollment, cell_sources, therapeutic_areas, regions, phases, statuses, fda_toggle):
        """Update product identification chart based on filters"""
        df_filtered = filter_dataframe(df, min_enrollment, cell_sources, therapeutic_areas, regions, phases, statuses, fda_toggle)
        return create_product_identification_chart(df_filtered)

    @app.callback(
        Output('product-analysis-breakdown-chart', 'figure'),
        Input('apply-filters', 'n_clicks'),
        Input('remove-duplicates-checklist', 'value'),
        State('min-enrollment-input', 'value'),
        State('cell-source-dropdown', 'value'),
        State('therapeutic-area-dropdown', 'value'),
        State('region-dropdown', 'value'),
        State('phase-dropdown', 'value'),
        State('status-dropdown', 'value'),
        State('fda-toggle', 'value')
    )
    def update_product_analysis_breakdown_chart(n_clicks, remove_duplicates_value, min_enrollment, cell_sources, therapeutic_areas, regions, phases, statuses, fda_toggle):
        """Update product analysis breakdown chart based on filters and duplicate removal."""
        df_filtered = filter_dataframe(df, min_enrollment, cell_sources, therapeutic_areas, regions, phases, statuses, fda_toggle)
        return create_product_analysis_breakdown_chart(df_filtered, remove_duplicates_value)

    @app.callback(
        Output('start-date-chart', 'figure'),
        Input('start-date-chart', 'id'),
        Input('apply-filters', 'n_clicks'),
        State('min-enrollment-input', 'value'),
        State('cell-source-dropdown', 'value'),
        State('therapeutic-area-dropdown', 'value'),
        State('region-dropdown', 'value'),
        State('phase-dropdown', 'value'),
        State('status-dropdown', 'value'),
        State('fda-toggle', 'value')
    )
    def update_start_date_chart(_, n_clicks, min_enrollment, cell_sources, therapeutic_areas, regions, phases, statuses, fda_toggle):
        """Update start date chart based on filters"""
        df_filtered = filter_dataframe(df, min_enrollment, cell_sources, therapeutic_areas, regions, phases, statuses, fda_toggle)
        return create_start_date_chart(df_filtered)

    @app.callback(
        Output('completion-date-chart', 'figure'),
        Input('completion-date-chart', 'id'),
        Input('apply-filters', 'n_clicks'),
        State('min-enrollment-input', 'value'),
        State('cell-source-dropdown', 'value'),
        State('therapeutic-area-dropdown', 'value'),
        State('region-dropdown', 'value'),
        State('phase-dropdown', 'value'),
        State('status-dropdown', 'value'),
        State('fda-toggle', 'value')
    )
    def update_completion_date_chart(_, n_clicks, min_enrollment, cell_sources, therapeutic_areas, regions, phases, statuses, fda_toggle):
        """Update completion date chart based on filters"""
        df_filtered = filter_dataframe(df, min_enrollment, cell_sources, therapeutic_areas, regions, phases, statuses, fda_toggle)
        return create_completion_date_chart(df_filtered)

    @app.callback(
        Output('therapeutic-area-chart', 'figure'),
        Input('therapeutic-area-chart', 'id'),
        Input('apply-filters', 'n_clicks'),
        State('min-enrollment-input', 'value'),
        State('cell-source-dropdown', 'value'),
        State('therapeutic-area-dropdown', 'value'),
        State('region-dropdown', 'value'),
        State('phase-dropdown', 'value'),
        State('status-dropdown', 'value'),
        State('fda-toggle', 'value')
    )
    def update_therapeutic_area_chart(_, n_clicks, min_enrollment, cell_sources, therapeutic_areas, regions, phases, statuses, fda_toggle):
        """Update therapeutic area chart based on filters"""
        df_filtered = filter_dataframe(df, min_enrollment, cell_sources, therapeutic_areas, regions, phases, statuses, fda_toggle)
        return create_therapeutic_area_chart(df_filtered)

    @app.callback(
        Output('geographic-chart', 'figure'),
        Input('geographic-chart', 'id'),
        Input('apply-filters', 'n_clicks'),
        State('min-enrollment-input', 'value'),
        State('cell-source-dropdown', 'value'),
        State('therapeutic-area-dropdown', 'value'),
        State('region-dropdown', 'value'),
        State('phase-dropdown', 'value'),
        State('status-dropdown', 'value'),
        State('fda-toggle', 'value')
    )
    def update_geographic_chart(_, n_clicks, min_enrollment, cell_sources, therapeutic_areas, regions, phases, statuses, fda_toggle):
        """Update geographic chart based on filters"""
        df_filtered = filter_dataframe(df, min_enrollment, cell_sources, therapeutic_areas, regions, phases, statuses, fda_toggle)
        return create_geographic_chart(df_filtered)

    @app.callback(
        Output('phase-chart', 'figure'),
        Input('phase-chart', 'id'),
        Input('apply-filters', 'n_clicks'),
        State('min-enrollment-input', 'value'),
        State('cell-source-dropdown', 'value'),
        State('therapeutic-area-dropdown', 'value'),
        State('region-dropdown', 'value'),
        State('phase-dropdown', 'value'),
        State('status-dropdown', 'value'),
        State('fda-toggle', 'value')
    )
    def update_phase_chart(_, n_clicks, min_enrollment, cell_sources, therapeutic_areas, regions, phases, statuses, fda_toggle):
        """Update phase chart based on filters"""
        df_filtered = filter_dataframe(df, min_enrollment, cell_sources, therapeutic_areas, regions, phases, statuses, fda_toggle)
        return create_phase_chart(df_filtered)

    @app.callback(
        Output('status-chart', 'figure'),
        Input('status-chart', 'id'),
        Input('apply-filters', 'n_clicks'),
        State('min-enrollment-input', 'value'),
        State('cell-source-dropdown', 'value'),
        State('therapeutic-area-dropdown', 'value'),
        State('region-dropdown', 'value'),
        State('phase-dropdown', 'value'),
        State('status-dropdown', 'value'),
        State('fda-toggle', 'value')
    )
    def update_status_chart(_, n_clicks, min_enrollment, cell_sources, therapeutic_areas, regions, phases, statuses, fda_toggle):
        """Update status chart based on filters"""
        df_filtered = filter_dataframe(df, min_enrollment, cell_sources, therapeutic_areas, regions, phases, statuses, fda_toggle)
        return create_status_chart(df_filtered)


    @app.callback(
        Output('canonical-source-chart', 'figure'),
        Input('canonical-source-chart', 'id'),
        Input('apply-filters', 'n_clicks'),
        State('min-enrollment-input', 'value'),
        State('cell-source-dropdown', 'value'),
        State('therapeutic-area-dropdown', 'value'),
        State('region-dropdown', 'value'),
        State('phase-dropdown', 'value'),
        State('status-dropdown', 'value'),
        State('fda-toggle', 'value')
    )
    def update_canonical_source_chart(_, n_clicks, min_enrollment, cell_sources, therapeutic_areas, regions, phases, statuses, fda_toggle):
        """Update canonical source chart based on filters"""
        df_filtered = filter_dataframe(df, min_enrollment, cell_sources, therapeutic_areas, regions, phases, statuses, fda_toggle)
        from chart_generators import create_canonical_source_chart
        return create_canonical_source_chart(df_filtered)

    @app.callback(
        Output('donor-attributes-chart', 'figure'),
        Input('donor-attributes-chart', 'id'),
        Input('apply-filters', 'n_clicks'),
        State('min-enrollment-input', 'value'),
        State('cell-source-dropdown', 'value'),
        State('therapeutic-area-dropdown', 'value'),
        State('region-dropdown', 'value'),
        State('phase-dropdown', 'value'),
        State('status-dropdown', 'value'),
        State('fda-toggle', 'value')
    )
    def update_donor_attributes_chart(_, n_clicks, min_enrollment, cell_sources, therapeutic_areas, regions, phases, statuses, fda_toggle):
        """Update donor-relationship attributes chart based on filters"""
        df_filtered = filter_dataframe(df, min_enrollment, cell_sources, therapeutic_areas, regions, phases, statuses, fda_toggle)
        from chart_generators import create_donor_attributes_chart
        return create_donor_attributes_chart(df_filtered)

    @app.callback(
        Output('total-trials-display', 'children'),
        Input('apply-filters', 'n_clicks'),
        State('min-enrollment-input', 'value'),
        State('cell-source-dropdown', 'value'),
        State('therapeutic-area-dropdown', 'value'),
        State('region-dropdown', 'value'),
        State('phase-dropdown', 'value'),
        State('status-dropdown', 'value'),
        State('fda-toggle', 'value')
    )
    def update_total_trials(n_clicks, min_enrollment, cell_sources, therapeutic_areas, regions, phases, statuses, fda_toggle):
        """Update total trials count based on filters"""
        df_filtered = filter_dataframe(df, min_enrollment, cell_sources, therapeutic_areas, regions, phases, statuses, fda_toggle)
        return f"Total Trials: {len(df_filtered)}"
