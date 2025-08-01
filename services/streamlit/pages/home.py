import streamlit as st
import utils
import datetime
import polars as pl

st.set_page_config(
    page_title="Home - Sensor Analytics",
    layout="wide",
    page_icon=':material/analytics:',
    initial_sidebar_state='expanded'
)

if 'logged_in' not in st.session_state:
    st.session_state['logged_in'] = False

if not st.session_state['logged_in']:
    st.switch_page("./pages/login.py")

st.title("Sensor Data Overview")
st.write("This page displays the latest sensor data from the database.")

# Initialize date filter if not exists
if 'date_filter' not in st.session_state:
    st.session_state['date_filter'] = (
        datetime.datetime.now().date() - datetime.timedelta(days=2), 
        datetime.datetime.now().date()
    )

# Display current filter status
if 'date_filter' in st.session_state:
    date_range = st.session_state['date_filter']

with st.sidebar:
    st.header("Filters :material/filter_alt:")

    with st.form(key="filter_form"):
        # Uncomment and enable the date input
        filter_date_input = st.date_input(
            label="Select Date Range",
            value=(
                datetime.datetime.now().date() - datetime.timedelta(days=7),
                datetime.datetime.now().date()
            ),
            key="filter_timestamp"
        )

        # The submit button MUST be inside the form
        apply_filter_button = st.form_submit_button("Apply Filters")

        # Form logic MUST also be inside the form
        if apply_filter_button:
            st.success("Filters applied successfully!")
            # Store the selected date range in session state
            st.session_state['date_filter'] = filter_date_input
            # Force data reload with new filters
            if 'df' in st.session_state:
                del st.session_state['df']
    st.markdown("""
    ### Mapping of Sensor Data
    The following sensors are available in the database:
    - **PK1**: Temperature Outlet
    - **PK2**: Temperature Storage
    - **PK3**: Temperature Storage Core
    - **PK4**: Temperature Storage 2
    - **PK5**: Air Inlet Temperature
    - **PK6**: Air Speed (m/s)
    - **PK7**: Technical Storage Current
    - **PK8**: Solar Panel Voltage
    """)


# Load data if not already done
if 'df' not in st.session_state:
    # Get date range from session state
    date_range = st.session_state['date_filter']
    
    # Handle single date vs date range
    if isinstance(date_range, tuple) and len(date_range) == 2:
        start_date, end_date = date_range
    elif isinstance(date_range, list) and len(date_range) == 2:
        start_date, end_date = date_range[0], date_range[1]
    else:
        # Single date selected
        start_date = end_date = date_range
    
    st.session_state['df'] = utils.get_mysql_data_as_polars(
        query=f"""
        SELECT 
            CAST(DATE_FORMAT(DATE, '%Y-%m-%d %H:%i:%s') AS DATETIME) AS TIMESTAMP,
            PK1 AS TEMPERATURE_OUTLET,
            PK2 AS TEMPERATURE_STORAGE,
            PK3 AS TEMPERATURE_STORAGE_CORE,
            PK4 AS TEMPERATURE_STORAGE_2,
            PK5 AS AIR_INLET_TEMPERATURE,
            PK6 AS AIR_SPEED_MPS,
            PK7 AS TECHNICAL_STORAGE_CURRENT,
            PK8 AS SOLAR_PANEL_VOLTAGE
        FROM myapp.sensor_data
        WHERE DATE >= '{start_date}' AND DATE <= '{end_date} 23:59:59'
        ORDER BY DATE
        """
    )

try:
    # Unpivot all sensor columns into a single column
    unpivoted_df = st.session_state['df'].unpivot(
        index=['TIMESTAMP'],  # Keep timestamp as identifier
        on=[
            'TEMPERATURE_OUTLET',
            'TEMPERATURE_STORAGE', 
            'TEMPERATURE_STORAGE_CORE',
            'TEMPERATURE_STORAGE_2',
            'AIR_INLET_TEMPERATURE',
            'AIR_SPEED_MPS',
            'TECHNICAL_STORAGE_CURRENT',
            'SOLAR_PANEL_VOLTAGE'
        ],  # Columns to unpivot
        variable_name='SENSOR_TYPE',  # Name for the new column containing column names
        value_name='SENSOR_VALUE'     # Name for the new column containing values
    )
    
    # Calculate daily statistics
    daily_stats = unpivoted_df.with_columns([
        pl.col('TIMESTAMP').dt.date().alias('DATE')
    ]).group_by(['DATE', 'SENSOR_TYPE']).agg([
        pl.col('SENSOR_VALUE').max().alias('MAX_VALUE'),
        pl.col('SENSOR_VALUE').min().alias('MIN_VALUE'),
        pl.col('SENSOR_VALUE').median().alias('MEDIAN_VALUE'),
        pl.col('SENSOR_VALUE').mean().alias('MEAN_VALUE'),
        pl.col('SENSOR_VALUE').count().alias('READINGS_COUNT')
    ]).sort(['DATE', 'SENSOR_TYPE'])
    
except Exception as e:
    st.error(f"Error processing data: {e}")
    unpivoted_df = None
    daily_stats = None


tab1, tab2, tab3, tab4 = st.tabs(['Real-time Data', 'Daily Statistics', 'All Sensors Overview', 'Conjoint Analysis'])
with tab1:
    try:
        st.subheader(f"📊 Real-time Sensor Data (last update {st.session_state['df'].select(MAX = pl.max('TIMESTAMP')).to_series().to_list()[0]}):")
    except Exception as e:
        st.error(f"Error displaying last update: {e}")
        
    if unpivoted_df is not None:

         #for sensor in unpivoted_df['SENSOR_TYPE'].unique().to_list():
         #    st.subheader(f"📈 {sensor} Data")
         #    sensor_data = unpivoted_df.filter(pl.col('SENSOR_TYPE') == sensor)
 #
        st.line_chart(unpivoted_df, x="TIMESTAMP", y="SENSOR_VALUE", color="SENSOR_TYPE", use_container_width=True)

            ## Create line plot for each sensor
            #utils.create_streamlit_lineplot(
            #    df=sensor_data,
            #    x_column='TIMESTAMP',
            #    y_column='SENSOR_VALUE',
            #    title=f'{sensor} Trends',
            #    group_by_column=None,  # No grouping needed for single sensor
            #)
#
            #utils.create_streamlit_lineplot(
            #    df=st.session_state['df'],
            #    x_column='TIMESTAMP',
            #    y_column=sensor,
            #    title=f'Daily Statistics for {sensor}',
            #    line_colors=['blue']
            #)
    else:
        st.error("No data available for plotting")


# Daily Statistics Section
with tab2:
    st.subheader("📊 Daily Statistics (Max, Min, Median)")

    if daily_stats is not None:
        # Sensor selection for statistics
        available_sensors = daily_stats['SENSOR_TYPE'].unique().to_list()
        selected_sensor = st.selectbox(
            "Select Sensor for Daily Statistics:",
            options=available_sensors,
            index=0 if available_sensors else None
        )
        
        if selected_sensor:
            # Filter data for selected sensor
            sensor_stats = daily_stats.filter(pl.col('SENSOR_TYPE') == selected_sensor)
            
            # Display statistics table
            st.dataframe(
                sensor_stats.select(['DATE', 'MIN_VALUE', 'MEDIAN_VALUE', 'MAX_VALUE', 'MEAN_VALUE', 'READINGS_COUNT']),
                use_container_width=True,
                column_config={
                    'DATE': st.column_config.DateColumn('Date'),
                    'MIN_VALUE': st.column_config.NumberColumn('Min Value', format="%.2f"),
                    'MEDIAN_VALUE': st.column_config.NumberColumn('Median Value', format="%.2f"),
                    'MAX_VALUE': st.column_config.NumberColumn('Max Value', format="%.2f"),
                    'MEAN_VALUE': st.column_config.NumberColumn('Mean Value', format="%.2f"),
                    'READINGS_COUNT': st.column_config.NumberColumn('# Readings', format="%d")
                }
            )
            
            # Create daily statistics plot
            stats_melted = sensor_stats.unpivot(
                index=['DATE'],
                on=['MIN_VALUE', 'MEDIAN_VALUE', 'MAX_VALUE', 'MEAN_VALUE'],
                variable_name='STATISTIC',
                value_name='VALUE'
            )
            
            utils.create_streamlit_lineplot(
                df=stats_melted,
                x_column='DATE',
                y_column='VALUE',
                title=f'Daily Statistics for {selected_sensor}',
                group_by_column='STATISTIC',
                line_colors=['blue', 'green', 'red', 'orange']
            )
            
            # Summary metrics for the selected period
            st.subheader(f"📋 Summary for {selected_sensor}")
            
            col1, col2, col3, col4 = st.columns(4)
            
            overall_min = sensor_stats['MIN_VALUE'].min()
            overall_max = sensor_stats['MAX_VALUE'].max()
            avg_median = sensor_stats['MEDIAN_VALUE'].mean()
            total_readings = sensor_stats['READINGS_COUNT'].sum()
            
            with col1:
                st.metric("Overall Min", f"{overall_min:.2f}")
            with col2:
                st.metric("Overall Max", f"{overall_max:.2f}")
            with col3:
                st.metric("Avg Median", f"{avg_median:.2f}")
            with col4:
                st.metric("Total Readings", f"{total_readings:,}")

    else:
        st.error("No statistical data available")

with tab3:
    # All Sensors Daily Overview
    st.subheader("🗂️ All Sensors Daily Overview")

    if daily_stats is not None:
        # Pivot table showing all sensors by date
        pivot_table = daily_stats.pivot(
            index='DATE',
            columns='SENSOR_TYPE',
            values='MEDIAN_VALUE'
        )
        
        st.dataframe(pivot_table, use_container_width=True)
        
        # Heatmap-style visualization
        st.subheader("🔥 Daily Median Values Heatmap")
        
        # Create a more detailed comparison
        comparison_stats = daily_stats.select([
            'DATE', 'SENSOR_TYPE', 'MIN_VALUE', 'MEDIAN_VALUE', 'MAX_VALUE'
        ]).with_columns([
            (pl.col('MAX_VALUE') - pl.col('MIN_VALUE')).alias('DAILY_RANGE')
        ])
        
        st.dataframe(
            comparison_stats,
            use_container_width=True,
            column_config={
                'DATE': st.column_config.DateColumn('Date'),
                'SENSOR_TYPE': st.column_config.TextColumn('Sensor'),
                'MIN_VALUE': st.column_config.NumberColumn('Min', format="%.2f"),
                'MEDIAN_VALUE': st.column_config.NumberColumn('Median', format="%.2f"),
                'MAX_VALUE': st.column_config.NumberColumn('Max', format="%.2f"),
                'DAILY_RANGE': st.column_config.NumberColumn('Range', format="%.2f")
            }
        )

    else:
        st.error("No data available for daily overview")

with st.expander("Raw Data", expanded=False):
    try:
        st.dataframe(st.session_state['df'], use_container_width=True)
    except Exception as e:
        st.error("No raw data available")

with tab4:
    st.subheader("🔍 Conjoint Analysis")
    
    # Fix: Move available_sensors definition here since it's used in this tab
    if daily_stats is not None:
        available_sensors = daily_stats['SENSOR_TYPE'].unique().to_list()
    else:
        available_sensors = [
            'TEMPERATURE_OUTLET',
            'TEMPERATURE_STORAGE', 
            'TEMPERATURE_STORAGE_CORE',
            'TEMPERATURE_STORAGE_2',
            'AIR_INLET_TEMPERATURE',
            'AIR_SPEED_MPS',
            'TECHNICAL_STORAGE_CURRENT',
            'SOLAR_PANEL_VOLTAGE'
        ]
    
    kpi_1 = st.selectbox(
        "Select KPI 1",
        options=available_sensors,
        index=0 if available_sensors else None
    )
    
    kpi_2 = st.selectbox(
        "Select KPI 2",
        options=available_sensors,
        index=1 if len(available_sensors) > 1 else None
    )

    kpi_3 = st.selectbox(
        "Select KPI 3",
        options=available_sensors,
        index=2 if len(available_sensors) > 2 else None  # Fix: Changed to index 2
    )
    
    if kpi_1 and kpi_2 and kpi_3:
        st.write(f"Comparing {kpi_1}, {kpi_2}, and {kpi_3}...")
        
        # Fix: Added missing comma between kpi_2 and kpi_3
        utils.create_streamlit_contour_plot(
            st.session_state['df'], kpi_1, kpi_2, kpi_3,
            title=f'{kpi_1} by {kpi_2} (colored by {kpi_3})',
            colorscale='Plasma'
        )
        
        col11, col12 = st.columns(2)
        # High-resolution contour with custom styling
        with col11:
            utils.create_streamlit_contour_plot(
                st.session_state['df'], kpi_1, kpi_2,
                title=f'{kpi_1} by {kpi_2}',
                nbinsx=30, nbinsy=30,
                colorscale='Viridis',
                show_histogram=True,
                contour_lines=True
            )
        with col12:
            utils.create_streamlit_contour_plot(
                st.session_state['df'], kpi_2, kpi_3,
                title=f"{kpi_2} by {kpi_3}",
                nbinsx=30, nbinsy=30,
                colorscale='Viridis',
                show_histogram=True,
                contour_lines=True
            )
        
        # Fix: Changed to 1 column since you only have one plot
        col31 = st.columns(1)[0]
        with col31:
            utils.create_streamlit_contour_plot(
                st.session_state['df'], kpi_1, kpi_3,
                title=f'{kpi_1} by {kpi_3}',
                nbinsx=30, nbinsy=30,
                colorscale='Viridis',
                show_histogram=True,
                contour_lines=True
            )
    else:
        st.error("Please select all three KPIs to perform the analysis.")