import json
import os
import polars as pl
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from dotenv import load_dotenv
from sqlalchemy import text
from typing import Optional, Union, List
from sqlalchemy import create_engine, text, MetaData, Table, Column, Integer, String, DateTime, Float, Boolean
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.dialects.mysql import insert
import logging

load_dotenv()

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_mysql_engine():
    """
    Create and return a SQLAlchemy engine using environment variables.
    """
    try:
        # Get environment variables with debug logging
        host = os.getenv('MYSQL_HOST', 'mysql')
        port = int(os.getenv('MYSQL_PORT', 3306))
        database = os.getenv('MYSQL_DATABASE', '')
        user = os.getenv('MYSQL_USER', '')
        password = os.getenv('MYSQL_PASSWORD', '')
        
        # Debug logging (without exposing password)
        logger.info(f"Attempting MySQL connection to {host}:{port}, database: {database}, user: {user}")
        
        # Create connection string using PyMySQL driver
        connection_string = f"mysql+pymysql://{user}:{password}@{host}:{port}/{database}"
        
        engine = create_engine(
            connection_string, 
            echo=False,
            connect_args={
                "connect_timeout": 30,
                "read_timeout": 30,
                "write_timeout": 30
            }
        )
        
        # Test connection with timeout
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1 as test"))
            test_value = result.fetchone()[0]
            if test_value == 1:
                logger.info("Successfully connected to MySQL database")
                return engine
            else:
                logger.error("MySQL connection test failed")
                return None
            
    except SQLAlchemyError as e:
        logger.error(f"SQLAlchemy error while connecting to MySQL: {e}")
        return None
    except Exception as e:
        logger.error(f"Unexpected error while connecting to MySQL: {e}")
        return None


def load_json(file_path) -> dict:
    """Load a JSON file and return its content."""
    try:
        with open(file_path, 'r') as file:
            return json.load(file)
    except FileNotFoundError:
        print(f"Error: The file {file_path} does not exist.")
        return None
    except json.JSONDecodeError:
        print(f"Error: The file {file_path} is not a valid JSON file.")
        return None

def get_connection_string() -> str:
    """Get the database connection string from environment variables."""
    return os.getenv("DATABASE_URL", "sqlite:///default.db")


def get_mysql_data_as_polars(query: str, table_name: Optional[str] = None) -> Optional[pl.DataFrame]:
    """
    Execute a MySQL query and return the result as a Polars DataFrame.
    
    Args:
        query (str): SQL query to execute. If not provided, table_name must be specified.
        table_name (str, optional): Name of table to select all data from. 
                                   Used only if query is None.
    
    Returns:
        pl.DataFrame: Query results as a Polars DataFrame, or None if error occurs.
    
    Examples:
        # Using a custom query
        df = get_mysql_data_as_polars("SELECT * FROM sensors WHERE temperature > 25")
        
        # Getting all data from a table
        df = get_mysql_data_as_polars(table_name="sensor_data")
        
        # Complex query with joins
        query = '''
            SELECT s.*, l.location_name 
            FROM sensors s 
            JOIN locations l ON s.location_id = l.id 
            WHERE s.created_at >= '2024-01-01'
        '''
        df = get_mysql_data_as_polars(query)
    """
    try:
        # Get MySQL engine
        engine = get_mysql_engine()
        if engine is None:
            print("Error: Could not establish MySQL connection")
            return None
        
        # If no query provided, use table_name
        if not query and table_name:
            query = f"SELECT * FROM {table_name}"
        elif not query:
            print("Error: Either query or table_name must be provided")
            return None
        
        # Execute query and get pandas DataFrame
        with engine.connect() as conn:
            df_pandas = pd.read_sql(text(query), conn)
        
        # Convert pandas DataFrame to Polars DataFrame
        df_polars = pl.from_pandas(df_pandas)
        
        print(f"Successfully loaded {df_polars.height} rows and {df_polars.width} columns from MySQL")
        return df_polars
        
    except Exception as e:
        print(f"Error executing MySQL query: {e}")
        return None


def get_mysql_table_as_polars(table_name: str) -> Optional[pl.DataFrame]:
    """
    Get all data from a MySQL table as a Polars DataFrame.
    
    Args:
        table_name (str): Name of the table to query
    
    Returns:
        pl.DataFrame: All table data as a Polars DataFrame, or None if error occurs.
    """
    return get_mysql_data_as_polars(query=f"SELECT * FROM {table_name}")


def get_mysql_data_filtered_as_polars(
    table_name: str, 
    where_clause: str = "", 
    columns: str = "*",
    order_by: str = "",
    limit: Optional[int] = None
) -> Optional[pl.DataFrame]:
    """
    Get filtered data from a MySQL table as a Polars DataFrame with flexible options.
    
    Args:
        table_name (str): Name of the table to query
        where_clause (str): WHERE clause conditions (without 'WHERE' keyword)
        columns (str): Columns to select (default: "*")
        order_by (str): ORDER BY clause (without 'ORDER BY' keyword)
        limit (int, optional): Limit number of rows returned
    
    Returns:
        pl.DataFrame: Filtered table data as a Polars DataFrame, or None if error occurs.
    
    Examples:
        # Get recent sensor readings
        df = get_mysql_data_filtered_as_polars(
            table_name="sensor_readings",
            where_clause="temperature > 20 AND humidity < 80",
            columns="sensor_id, temperature, humidity, timestamp",
            order_by="timestamp DESC",
            limit=1000
        )
    """
    try:
        # Build the query
        query = f"SELECT {columns} FROM {table_name}"
        
        if where_clause:
            query += f" WHERE {where_clause}"
        
        if order_by:
            query += f" ORDER BY {order_by}"
        
        if limit:
            query += f" LIMIT {limit}"
        
        return get_mysql_data_as_polars(query)
        
    except Exception as e:
        print(f"Error building filtered query: {e}")
        return None


def create_streamlit_lineplot(
    df: Union[pl.DataFrame, pd.DataFrame],
    x_column: str,
    y_column: str,
    title: str = "Line Plot",
    group_by_column: Optional[str] = None,
    width: int = 800,
    height: int = 500,
    line_colors: Optional[List[str]] = None,
    show_markers: bool = True,
    x_title: Optional[str] = None,
    y_title: Optional[str] = None
) -> None:
    """
    Create a line plot using Plotly and display it in Streamlit.
    Supports multiple lines with different colors when group_by_column is specified.
    
    Args:
        df (Union[pl.DataFrame, pd.DataFrame]): DataFrame containing the data
        x_column (str): Column name for x-axis
        y_column (str): Column name for y-axis
        title (str): Plot title (default: "Line Plot")
        group_by_column (str, optional): Column to group by for multiple lines
        width (int): Plot width in pixels (default: 800)
        height (int): Plot height in pixels (default: 500)
        line_colors (List[str], optional): Custom colors for lines
        show_markers (bool): Whether to show markers on lines (default: True)
        x_title (str, optional): Custom x-axis title
        y_title (str, optional): Custom y-axis title
    
    Returns:
        None: Displays the plot directly in Streamlit
    
    Examples:
        # Simple line plot
        create_streamlit_lineplot(df, 'timestamp', 'temperature', 'Temperature Over Time')
        
        # Multiple lines by sensor
        create_streamlit_lineplot(
            df, 'timestamp', 'temperature', 
            title='Temperature by Sensor',
            group_by_column='sensor_id',
            line_colors=['red', 'blue', 'green']
        )
    """
    try:
        # Validate input data
        if df is None or df.is_empty() if isinstance(df, pl.DataFrame) else df.empty:
            st.error('No data')
            return
        
        # Convert Polars to Pandas if needed (Plotly works better with Pandas)
        if isinstance(df, pl.DataFrame):
            df_plot = df.to_pandas()
        else:
            df_plot = df.copy()
        
        # Validate required columns exist
        if x_column not in df_plot.columns:
            st.error(f'Column "{x_column}" not found in data')
            return
        
        if y_column not in df_plot.columns:
            st.error(f'Column "{y_column}" not found in data')
            return
        
        if group_by_column and group_by_column not in df_plot.columns:
            st.error(f'Group column "{group_by_column}" not found in data')
            return
        
        # Set default axis titles
        x_title = x_title or x_column.replace('_', ' ').title()
        y_title = y_title or y_column.replace('_', ' ').title()
        
        # Create the plot
        if group_by_column:
            # Multiple lines plot
            fig = px.line(
                df_plot,
                x=x_column,
                y=y_column,
                color=group_by_column,
                title=title,
                markers=show_markers,
                color_discrete_sequence=line_colors
            )
        else:
            # Single line plot
            fig = px.line(
                df_plot,
                x=x_column,
                y=y_column,
                title=title,
                markers=show_markers
            )
            
            # Apply custom color if provided for single line
            if line_colors and len(line_colors) > 0:
                fig.update_traces(line=dict(color=line_colors[0]))
        
        # Update layout
        fig.update_layout(
            width=width,
            height=height,
            title=dict(
                text=title,
                x=0.5,
                xanchor='center',
                font=dict(size=16, family="Arial, sans-serif")
            ),
            xaxis_title=x_title,
            yaxis_title=y_title,
            template="plotly_white",
            hovermode='x unified',
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1
            )
        )
        
        # Update traces for better styling
        fig.update_traces(
            line=dict(width=2),
            marker=dict(size=4) if show_markers else None,
            hovertemplate='<b>%{fullData.name}</b><br>' +
                         f'{x_title}: %{{x}}<br>' +
                         f'{y_title}: %{{y}}<extra></extra>'
        )
        
        # Display in Streamlit
        st.plotly_chart(fig, use_container_width=True)
        
    except Exception as e:
        st.error('No data')
        print(f"Error creating line plot: {e}")


def create_advanced_lineplot(
    df: Union[pl.DataFrame, pd.DataFrame],
    x_column: str,
    y_columns: List[str],
    title: str = "Multi-Line Plot",
    group_by_column: Optional[str] = None,
    subplot_titles: Optional[List[str]] = None,
    width: int = 800,
    height: int = 600,
    line_colors: Optional[List[str]] = None
) -> None:
    """
    Create an advanced line plot with multiple y-columns, optionally as subplots.
    
    Args:
        df (Union[pl.DataFrame, pd.DataFrame]): DataFrame containing the data
        x_column (str): Column name for x-axis
        y_columns (List[str]): List of column names for y-axis
        title (str): Plot title
        group_by_column (str, optional): Column to group by for multiple lines
        subplot_titles (List[str], optional): Titles for subplots (creates subplots if provided)
        width (int): Plot width in pixels
        height (int): Plot height in pixels
        line_colors (List[str], optional): Custom colors for lines
    
    Returns:
        None: Displays the plot directly in Streamlit
    
    Examples:
        # Multiple metrics on same plot
        create_advanced_lineplot(
            df, 'timestamp', ['temperature', 'humidity'],
            title='Sensor Metrics Over Time'
        )
        
        # Multiple metrics as subplots
        create_advanced_lineplot(
            df, 'timestamp', ['temperature', 'humidity'],
            title='Sensor Metrics',
            subplot_titles=['Temperature (°C)', 'Humidity (%)']
        )
    """
    try:
        # Validate input data
        if df is None or df.is_empty() if isinstance(df, pl.DataFrame) else df.empty:
            st.error('No data')
            return
        
        # Convert Polars to Pandas if needed
        if isinstance(df, pl.DataFrame):
            df_plot = df.to_pandas()
        else:
            df_plot = df.copy()
        
        # Validate columns
        missing_cols = [col for col in [x_column] + y_columns if col not in df_plot.columns]
        if missing_cols:
            st.error(f'Columns not found: {", ".join(missing_cols)}')
            return
        
        # Create subplots if subplot_titles provided
        if subplot_titles and len(subplot_titles) == len(y_columns):
            fig = make_subplots(
                rows=len(y_columns), cols=1,
                subplot_titles=subplot_titles,
                shared_xaxes=True,
                vertical_spacing=0.1
            )
            
            for i, y_col in enumerate(y_columns):
                if group_by_column:
                    # Multiple lines per subplot
                    groups = df_plot[group_by_column].unique()
                    for j, group in enumerate(groups):
                        group_data = df_plot[df_plot[group_by_column] == group]
                        color = line_colors[j % len(line_colors)] if line_colors else None
                        
                        fig.add_trace(
                            go.Scatter(
                                x=group_data[x_column],
                                y=group_data[y_col],
                                mode='lines+markers',
                                name=f'{group} - {y_col}',
                                line=dict(color=color) if color else None
                            ),
                            row=i+1, col=1
                        )
                else:
                    # Single line per subplot
                    color = line_colors[i % len(line_colors)] if line_colors else None
                    fig.add_trace(
                        go.Scatter(
                            x=df_plot[x_column],
                            y=df_plot[y_col],
                            mode='lines+markers',
                            name=y_col,
                            line=dict(color=color) if color else None
                        ),
                        row=i+1, col=1
                    )
        else:
            # Single plot with multiple lines
            fig = go.Figure()
            
            for i, y_col in enumerate(y_columns):
                if group_by_column:
                    # Use Plotly Express for grouped data
                    temp_fig = px.line(
                        df_plot, x=x_column, y=y_col, color=group_by_column,
                        color_discrete_sequence=line_colors
                    )
                    for trace in temp_fig.data:
                        trace.name = f'{trace.name} - {y_col}'
                        fig.add_trace(trace)
                else:
                    color = line_colors[i % len(line_colors)] if line_colors else None
                    fig.add_trace(
                        go.Scatter(
                            x=df_plot[x_column],
                            y=df_plot[y_col],
                            mode='lines+markers',
                            name=y_col,
                            line=dict(color=color) if color else None
                        )
                    )
        
        # Update layout
        fig.update_layout(
            title=dict(text=title, x=0.5, xanchor='center'),
            width=width,
            height=height,
            template="plotly_white",
            hovermode='x unified'
        )
        
        # Display in Streamlit
        st.plotly_chart(fig, use_container_width=True)
        
    except Exception as e:
        st.error('No data')
        print(f"Error creating advanced line plot: {e}")


def create_streamlit_contour_plot(
    df: Union[pl.DataFrame, pd.DataFrame],
    x_column: str,
    y_column: str,
    z_column: Optional[str] = None,
    title: str = "2D Histogram Contour Plot",
    group_by_column: Optional[str] = None,
    width: int = 800,
    height: int = 600,
    colorscale: str = "Viridis",
    nbinsx: int = 20,
    nbinsy: int = 20,
    show_histogram: bool = True,
    contour_lines: bool = True,
    x_title: Optional[str] = None,
    y_title: Optional[str] = None,
    z_title: Optional[str] = None
) -> None:
    """
    Create a 2D histogram contour plot using Plotly and display it in Streamlit.
    Supports both density plots and value-based contours with optional grouping.
    
    Args:
        df (Union[pl.DataFrame, pd.DataFrame]): DataFrame containing the data
        x_column (str): Column name for x-axis
        y_column (str): Column name for y-axis
        z_column (str, optional): Column name for z-values (if None, uses density)
        title (str): Plot title (default: "2D Histogram Contour Plot")
        group_by_column (str, optional): Column to group by for multiple subplots
        width (int): Plot width in pixels (default: 800)
        height (int): Plot height in pixels (default: 600)
        colorscale (str): Colorscale for contours (default: "Viridis")
        nbinsx (int): Number of bins for x-axis (default: 20)
        nbinsy (int): Number of bins for y-axis (default: 20)
        show_histogram (bool): Whether to show underlying histogram (default: True)
        contour_lines (bool): Whether to show contour lines (default: True)
        x_title (str, optional): Custom x-axis title
        y_title (str, optional): Custom y-axis title
        z_title (str, optional): Custom z-axis/colorbar title
    
    Returns:
        None: Displays the plot directly in Streamlit
    
    Examples:
        # Simple density contour plot
        create_streamlit_contour_plot(df, 'temperature', 'humidity', title='Temperature vs Humidity Density')
        
        # Value-based contour plot
        create_streamlit_contour_plot(
            df, 'temperature', 'humidity', 'pressure',
            title='Pressure Distribution by Temperature and Humidity'
        )
        
        # Multiple contour plots by sensor
        create_streamlit_contour_plot(
            df, 'temperature', 'humidity',
            title='Temperature vs Humidity by Sensor',
            group_by_column='sensor_id'
        )
    """
    try:
        # Validate input data
        if df is None or df.is_empty() if isinstance(df, pl.DataFrame) else df.empty:
            st.error('No data')
            return
        
        # Convert Polars to Pandas if needed
        if isinstance(df, pl.DataFrame):
            df_plot = df.to_pandas()
        else:
            df_plot = df.copy()
        
        # Validate required columns exist
        required_cols = [x_column, y_column]
        if z_column:
            required_cols.append(z_column)
        if group_by_column:
            required_cols.append(group_by_column)
            
        missing_cols = [col for col in required_cols if col not in df_plot.columns]
        if missing_cols:
            st.error(f'Columns not found: {", ".join(missing_cols)}')
            return
        
        # Set default axis titles
        x_title = x_title or x_column.replace('_', ' ').title()
        y_title = y_title or y_column.replace('_', ' ').title()
        z_title = z_title or (z_column.replace('_', ' ').title() if z_column else 'Density')
        
        # Create subplots if grouping is specified
        if group_by_column:
            groups = df_plot[group_by_column].unique()
            n_groups = len(groups)
            
            # Calculate subplot layout
            cols = min(2, n_groups)
            rows = (n_groups + cols - 1) // cols
            
            fig = make_subplots(
                rows=rows, cols=cols,
                subplot_titles=[f'{group_by_column}: {group}' for group in groups],
                shared_xaxes=True,
                shared_yaxes=True,
                vertical_spacing=0.1,
                horizontal_spacing=0.1
            )
            
            for i, group in enumerate(groups):
                row = i // cols + 1
                col = i % cols + 1
                
                group_data = df_plot[df_plot[group_by_column] == group]
                
                if z_column:
                    # Value-based contour
                    fig.add_trace(
                        go.Histogram2dContour(
                            x=group_data[x_column],
                            y=group_data[y_column],
                            z=group_data[z_column],
                            colorscale=colorscale,
                            contours=dict(showlines=contour_lines),
                            nbinsx=nbinsx,
                            nbinsy=nbinsy,
                            name=f'{group}',
                            showscale=(i == 0),  # Only show colorbar for first subplot
                            colorbar=dict(title=z_title) if i == 0 else None
                        ),
                        row=row, col=col
                    )
                    
                    if show_histogram:
                        fig.add_trace(
                            go.Histogram2d(
                                x=group_data[x_column],
                                y=group_data[y_column],
                                z=group_data[z_column],
                                colorscale=colorscale,
                                nbinsx=nbinsx,
                                nbinsy=nbinsy,
                                opacity=0.3,
                                showscale=False,
                                name=f'{group} hist'
                            ),
                            row=row, col=col
                        )
                else:
                    # Density contour
                    fig.add_trace(
                        go.Histogram2dContour(
                            x=group_data[x_column],
                            y=group_data[y_column],
                            colorscale=colorscale,
                            contours=dict(showlines=contour_lines),
                            nbinsx=nbinsx,
                            nbinsy=nbinsy,
                            name=f'{group}',
                            showscale=(i == 0),
                            colorbar=dict(title=z_title) if i == 0 else None
                        ),
                        row=row, col=col
                    )
                    
                    if show_histogram:
                        fig.add_trace(
                            go.Histogram2d(
                                x=group_data[x_column],
                                y=group_data[y_column],
                                colorscale=colorscale,
                                nbinsx=nbinsx,
                                nbinsy=nbinsy,
                                opacity=0.3,
                                showscale=False,
                                name=f'{group} hist'
                            ),
                            row=row, col=col
                        )
        else:
            # Single contour plot
            fig = go.Figure()
            
            if z_column:
                # Value-based contour
                fig.add_trace(
                    go.Histogram2dContour(
                        x=df_plot[x_column],
                        y=df_plot[y_column],
                        z=df_plot[z_column],
                        colorscale=colorscale,
                        contours=dict(showlines=contour_lines),
                        nbinsx=nbinsx,
                        nbinsy=nbinsy,
                        colorbar=dict(title=z_title)
                    )
                )
                
                if show_histogram:
                    fig.add_trace(
                        go.Histogram2d(
                            x=df_plot[x_column],
                            y=df_plot[y_column],
                            z=df_plot[z_column],
                            colorscale=colorscale,
                            nbinsx=nbinsx,
                            nbinsy=nbinsy,
                            opacity=0.3,
                            showscale=False
                        )
                    )
            else:
                # Density contour
                fig.add_trace(
                    go.Histogram2dContour(
                        x=df_plot[x_column],
                        y=df_plot[y_column],
                        colorscale=colorscale,
                        contours=dict(showlines=contour_lines),
                        nbinsx=nbinsx,
                        nbinsy=nbinsy,
                        colorbar=dict(title=z_title)
                    )
                )
                
                if show_histogram:
                    fig.add_trace(
                        go.Histogram2d(
                            x=df_plot[x_column],
                            y=df_plot[y_column],
                            colorscale=colorscale,
                            nbinsx=nbinsx,
                            nbinsy=nbinsy,
                            opacity=0.3,
                            showscale=False
                        )
                    )
        
        # Update layout
        fig.update_layout(
            title=dict(
                text=title,
                x=0.5,
                xanchor='center',
                font=dict(size=16, family="Arial, sans-serif")
            ),
            width=width,
            height=height,
            template="plotly_white",
            showlegend=False  # Contour plots don't need legends
        )
        
        # Update axes labels
        if group_by_column:
            # For subplots, update all x and y axes
            for i in range(1, len(groups) + 1):
                fig.update_xaxes(title_text=x_title, row=(i-1)//2+1, col=(i-1)%2+1)
                fig.update_yaxes(title_text=y_title, row=(i-1)//2+1, col=(i-1)%2+1)
        else:
            fig.update_xaxes(title_text=x_title)
            fig.update_yaxes(title_text=y_title)
        
        # Display in Streamlit
        st.plotly_chart(fig, use_container_width=True)
        
    except Exception as e:
        st.error('No data')
        print(f"Error creating contour plot: {e}")


def create_streamlit_density_plot(
    df: Union[pl.DataFrame, pd.DataFrame],
    x_column: str,
    y_column: str,
    title: str = "2D Density Plot",
    width: int = 800,
    height: int = 600,
    colorscale: str = "Blues",
    nbinsx: int = 30,
    nbinsy: int = 30,
    x_title: Optional[str] = None,
    y_title: Optional[str] = None
) -> None:
    """
    Create a simple 2D density plot (histogram2d) using Plotly and display it in Streamlit.
    
    Args:
        df (Union[pl.DataFrame, pd.DataFrame]): DataFrame containing the data
        x_column (str): Column name for x-axis
        y_column (str): Column name for y-axis
        title (str): Plot title
        width (int): Plot width in pixels
        height (int): Plot height in pixels
        colorscale (str): Colorscale for the density plot
        nbinsx (int): Number of bins for x-axis
        nbinsy (int): Number of bins for y-axis
        x_title (str, optional): Custom x-axis title
        y_title (str, optional): Custom y-axis title
    
    Returns:
        None: Displays the plot directly in Streamlit
    
    Examples:
        # Simple density plot
        create_streamlit_density_plot(df, 'temperature', 'humidity', 'Temperature vs Humidity Density')
    """
    try:
        # Validate input data
        if df is None or df.is_empty() if isinstance(df, pl.DataFrame) else df.empty:
            st.error('No data')
            return
        
        # Convert Polars to Pandas if needed
        if isinstance(df, pl.DataFrame):
            df_plot = df.to_pandas()
        else:
            df_plot = df.copy()
        
        # Validate columns
        if x_column not in df_plot.columns or y_column not in df_plot.columns:
            st.error(f'Columns "{x_column}" or "{y_column}" not found in data')
            return
        
        # Set default axis titles
        x_title = x_title or x_column.replace('_', ' ').title()
        y_title = y_title or y_column.replace('_', ' ').title()
        
        # Create density plot
        fig = go.Figure(data=go.Histogram2d(
            x=df_plot[x_column],
            y=df_plot[y_column],
            colorscale=colorscale,
            nbinsx=nbinsx,
            nbinsy=nbinsy,
            colorbar=dict(title="Count")
        ))
        
        # Update layout
        fig.update_layout(
            title=dict(text=title, x=0.5, xanchor='center'),
            xaxis_title=x_title,
            yaxis_title=y_title,
            width=width,
            height=height,
            template="plotly_white"
        )
        
        # Display in Streamlit
        st.plotly_chart(fig, use_container_width=True)
        
    except Exception as e:
        st.error('No data')
        print(f"Error creating density plot: {e}")

