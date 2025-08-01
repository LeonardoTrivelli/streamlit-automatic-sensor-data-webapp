import datetime
import requests
from dotenv import load_dotenv
import pandas as pd
from sqlalchemy import create_engine, text, MetaData, Table, Column, Integer, String, DateTime, Float, Boolean
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.dialects.mysql import insert
import logging
from typing import Optional, Dict, Any
import polars as pl
import polars.selectors as cs
import os

# Load environment variables
load_dotenv()

# Set up professional logging configuration
def setup_logger():
    """Setup professional logging with file and console handlers."""
    logger = logging.getLogger(__name__)
    logger.setLevel(logging.INFO)
    
    # Prevent duplicate logs if logger already configured
    if logger.handlers:
        return logger
    
    # Create formatters
    detailed_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    simple_formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%H:%M:%S'
    )
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(simple_formatter)
    
    # File handler (optional - logs to /app/logs if directory exists)
    log_dir = '/app/logs'
    if os.path.exists(log_dir) or os.makedirs(log_dir, exist_ok=True):
        file_handler = logging.FileHandler(f'{log_dir}/scheduler.log')
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(detailed_formatter)
        logger.addHandler(file_handler)
    
    # Add handlers to logger
    logger.addHandler(console_handler)
    
    return logger

logger = setup_logger()


def get_mysql_engine():
    """
    Create and return a SQLAlchemy engine using environment variables.
    """
    try:
        host = os.getenv('MYSQL_HOST', 'mysql')
        port = int(os.getenv('MYSQL_PORT', 3306))
        database = os.getenv('MYSQL_DATABASE', '')
        user = os.getenv('MYSQL_USER', '')
        password = os.getenv('MYSQL_PASSWORD', '')
        
        # Debug logging to see what values we're actually getting
        logger.info(f"Connecting to MySQL with:")
        logger.info(f"  Host: {host}")
        logger.info(f"  Port: {port}")
        logger.info(f"  Database: {database}")
        logger.info(f"  User: {user}")
        logger.info(f"  Password length: {len(str(password))} chars")
        
        # Validate that we have the required environment variables
        if not all([host, port, database, user, password]):
            raise ValueError("Missing required MySQL environment variables")
        
        # Create connection string using PyMySQL driver
        connection_string = f"mysql+pymysql://{user}:{password}@{host}:{port}/{database}"
        
        engine = create_engine(connection_string, echo=False, pool_pre_ping=True)
        
        # Test connection with better error handling
        try:
            with engine.connect() as conn:
                result = conn.execute(text("SELECT 1"))
                logger.info("✅ MySQL connection test successful")
        except Exception as conn_error:
            logger.error(f"❌ Connection test failed: {conn_error}")
            # Try to connect without specifying database to check if user exists
            try:
                test_engine = create_engine(f"mysql+pymysql://{user}:{password}@{host}:{port}/", echo=False)
                with test_engine.connect() as conn:
                    logger.info("✅ User authentication successful, but database might not exist")
            except Exception as auth_error:
                logger.error(f"❌ User authentication failed: {auth_error}")
            raise conn_error
            
        logger.info("Successfully connected to MySQL database")
        return engine
            
    except SQLAlchemyError as e:
        logger.error(f"Error while connecting to MySQL: {e}")
        logger.error(f"Connection details - Host: {host}, User: {user}, Database: {database}")
        raise
    
    return None


def create_table_from_dataframe(engine, table_name: str, df: pd.DataFrame, primary_key: Optional[str] = None):
    """
    Create a table based on DataFrame structure if it doesn't exist.
    """
    # Map pandas dtypes to SQLAlchemy types
    type_mapping = {
        'object': String(255),
        'int64': Integer,
        'float64': Float,
        'bool': Boolean,
        'datetime64[ns]': DateTime
    }
    
    columns = []
    for col_name, dtype in df.dtypes.items():
        sqlalchemy_type = type_mapping.get(str(dtype), String(255))
        if primary_key and col_name == primary_key:
            columns.append(Column(col_name, sqlalchemy_type, primary_key=True))
        else:
            columns.append(Column(col_name, sqlalchemy_type))
    
    try:
        metadata = MetaData()
        table = Table(table_name, metadata, *columns)
        metadata.create_all(engine, checkfirst=True)
        logger.info(f"Table '{table_name}' created or already exists")
        return table
    except SQLAlchemyError as e:
        logger.error(f"Error creating table: {e}")
        raise


def upsert_excel_to_mysql(
    excel_file_path: str, 
    table_name: str, 
    sheet_name: Optional[str] = None,
    primary_key: Optional[str] = None,
    engine = None
):
    """
    Read Excel file and upsert data into MySQL table using SQLAlchemy.
    
    Args:
        excel_file_path (str): Path to the Excel file
        table_name (str): Name of the MySQL table
        sheet_name (str, optional): Name of the Excel sheet to read. If None, reads the first sheet
        primary_key (str, optional): Primary key column for upsert operation
        engine: Existing SQLAlchemy engine. If None, creates a new one
    
    Returns:
        dict: Summary of the operation
    """
    
    # Use provided engine or create a new one
    if engine is None:
        engine = get_mysql_engine()
    
    try:
        # Read Excel file
        logger.info(f"Reading Excel file: {excel_file_path}")
        if sheet_name:
            df = pd.read_excel(excel_file_path, sheet_name=sheet_name)
        else:
            # if file is a csv
            if excel_file_path.endswith('.csv'):
                df = pd.read_csv(
                    excel_file_path, 
                    sep=';',
                    decimal=',',  # Handle European decimal format
                    thousands=' ',  # Handle space as thousands separator
                    skipinitialspace=True,  # Remove leading spaces
                    encoding='utf-8'
                )
                # Clean up numeric columns by removing extra spaces and converting
                numeric_cols = [col for col in df.columns if col.startswith('PK')]
                for col in numeric_cols:
                    if col in df.columns:
                        # Remove extra spaces and convert to float
                        df[col] = df[col].astype(str).str.strip().str.replace(',', '.').astype(float)
            else:
                df = pd.read_excel(excel_file_path)
        
        logger.info(f"Read {len(df)} rows and {len(df.columns)} columns from Excel")
        
        # Clean column names (remove spaces, special characters)
        df.columns = df.columns.str.replace(' ', '_').str.replace('[^a-zA-Z0-9_]', '', regex=True)
        
        # Handle NaN values
        df = df.fillna('')
        
        # Create table if it doesn't exist
        table = create_table_from_dataframe(engine, table_name, df, primary_key)
        
        # Convert DataFrame to records for upsert
        records = df.to_dict('records')
        
        with engine.begin() as conn:
            if primary_key and primary_key in df.columns:
                # Use ON DUPLICATE KEY UPDATE for upsert
                stmt = insert(table).values(records)
                update_dict = {col.name: stmt.inserted[col.name] for col in table.columns if col.name != primary_key}
                stmt = stmt.on_duplicate_key_update(**update_dict)
                result = conn.execute(stmt)
            else:
                # Use replace for upsert (delete and insert)
                # First delete existing data
                conn.execute(text(f"DELETE FROM {table_name}"))
                # Then insert new data
                df.to_sql(table_name, conn, if_exists='append', index=False, method='multi')
                result = conn.execute(text(f"SELECT ROW_COUNT() as affected_rows"))
        
        rows_affected = len(records) if primary_key else len(records)
        logger.info(f"Upsert completed. Rows processed: {len(records)}")
        
        return {
            'success': True,
            'rows_processed': len(records),
            'rows_affected': rows_affected,
            'table_name': table_name,
            'columns': list(df.columns)
        }
        
    except Exception as e:
        logger.error(f"Error during upsert operation: {e}")
        raise
        
    finally:
        # Engine will be closed by context manager or when garbage collected
        pass

def upsert_dataframe_to_mysql(df: pd.DataFrame, table_name: str, primary_key: Optional[str] = None, engine=None):
    """
    Upsert a pandas DataFrame directly to MySQL table using SQLAlchemy.
    
    Args:
        df (pd.DataFrame): DataFrame to upsert
        table_name (str): Name of the MySQL table
        primary_key (str, optional): Primary key column for upsert operation
        engine: Existing SQLAlchemy engine. If None, creates a new one
    
    Returns:
        dict: Summary of the operation
    """
    
    # Use provided engine or create a new one
    if engine is None:
        engine = get_mysql_engine()
    
    try:
        logger.info(f"Processing DataFrame with {len(df)} rows and {len(df.columns)} columns")
        
        # Clean column names (remove spaces, special characters)
        df = df.copy()
        df.columns = df.columns.str.replace(' ', '_').str.replace('[^a-zA-Z0-9_]', '', regex=True)
        
        # Handle NaN values
        df = df.fillna('')
        
        # Create table if it doesn't exist
        table = create_table_from_dataframe(engine, table_name, df, primary_key)
        
        # Convert DataFrame to records for upsert
        records = df.to_dict('records')
        
        with engine.begin() as conn:
            if primary_key and primary_key in df.columns:
                # Use ON DUPLICATE KEY UPDATE for upsert
                stmt = insert(table).values(records)
                update_dict = {col.name: stmt.inserted[col.name] for col in table.columns if col.name != primary_key}
                stmt = stmt.on_duplicate_key_update(**update_dict)
                result = conn.execute(stmt)
            else:
                # Use replace for upsert (delete and insert)
                # First delete existing data
                conn.execute(text(f"DELETE FROM {table_name}"))
                # Then insert new data
                df.to_sql(table_name, conn, if_exists='append', index=False, method='multi')
        
        logger.info(f"Upsert completed. Rows processed: {len(records)}")
        
        return {
            'success': True,
            'rows_processed': len(records),
            'rows_affected': len(records),
            'table_name': table_name,
            'columns': list(df.columns)
        }
        
    except Exception as e:
        logger.error(f"Error during DataFrame upsert operation: {e}")
        raise


def download_google_sheet(sheet_id: str, local_filename: str):
    """
    Downloads a public Google Sheet as an .xlsx file.

    To use this function, the Google Sheet's sharing permission must be set to
    "Anyone with the link can view" or "Public on the web".

    Args:
        sheet_id (str): The unique ID of the Google Sheet. You can find this
                        in the sheet's URL. For example, in the URL
                        "https://docs.google.com/spreadsheets/d/1-ABCDEFG_12345/edit#gid=0",
                        the sheet_id is "1-ABCDEFG_12345".
        local_filename (str): The local path where the .xlsx file will be
                              saved (e.g., "my_sheet.xlsx"). The directory
                              will be created if it doesn't exist.
    """
    # Construct the specific URL needed for exporting the sheet as .xlsx
    url = f'https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=xlsx'

    print(f"Attempting to download from: {url}")

    try:
        # Send a GET request to the export URL
        response = requests.get(url, stream=True)

        # Check if the request was successful (HTTP status code 200)
        if response.status_code == 200:
            # Ensure the directory for the file exists
            directory = os.path.dirname(local_filename)
            if directory and not os.path.exists(directory):
                os.makedirs(directory)
                print(f"Created directory: {directory}")

            # Write the content of the response to a local file in binary mode
            with open(local_filename, 'wb') as f:
                f.write(response.content)
            print(f"Successfully downloaded and saved to '{local_filename}'")
        else:
            # Handle cases where the sheet is not found or permissions are wrong
            print(f"Error: Failed to download file. Status code: {response.status_code}")
            print("Please check the following:")
            print("1. The 'sheet_id' is correct.")
            print("2. The Google Sheet's sharing permissions are set to 'Anyone with the link can view' or 'Public'.")

    except requests.exceptions.RequestException as e:
        # Handle potential network errors
        print(f"An error occurred during the download: {e}")

import requests
import polars as pl
import pandas as pd

def download_gdrive_file(file_id, destination):
    """
    Downloads a publicly shared file from Google Drive.

    Args:
        file_id (str): The unique ID of the file in Google Drive. 
                       You can find this in the shareable link: 
                       https://drive.google.com/file/d/FILE_ID/view?usp=sharing
        destination (str): The local path where the file will be saved (e.g., 'my_downloaded_file.csv').
    """
    URL = "https://docs.google.com/uc?export=download"

    # Use a session object to persist parameters between requests
    session = requests.Session()

    try:
        # Initial request to get the file, might be redirected for large files
        response = session.get(URL, params={'id': file_id}, stream=True)
        
        # Check if the response contains a confirmation token for large files
        token = get_confirm_token(response)

        # If a token is found, a second request is needed with the token
        if token:
            params = {'id': file_id, 'confirm': token}
            response = session.get(URL, params=params, stream=True)

        # Save the content of the response to the destination file
        save_response_content(response, destination)
        print(f"File successfully downloaded to: {destination}")

    except requests.exceptions.RequestException as e:
        print(f"An error occurred during download: {e}")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")


def get_confirm_token(response):
    """
    Extracts the confirmation token from Google Drive's response cookies
    for handling large file download warnings.

    Args:
        response: The response object from the initial requests.get call.

    Returns:
        The confirmation token string, or None if not found.
    """
    for key, value in response.cookies.items():
        if key.startswith('download_warning'):
            return value
    return None


def save_response_content(response, destination):
    """
    Saves the content of a requests response to a file, handling large files
    efficiently by writing in chunks.

    Args:
        response: The final response object from requests.
        destination (str): The local file path to save the content to.
    """
    CHUNK_SIZE = 32768

    # Use a try-except block for file writing operations
    try:
        with open(destination, "wb") as f:
            # Iterate over the response data in chunks
            for chunk in response.iter_content(CHUNK_SIZE):
                if chunk:  # filter out keep-alive new chunks
                    f.write(chunk)
    except IOError as e:
        print(f"Error writing to file {destination}: {e}")
        raise # Re-raise the exception to be caught by the main function's handler


def main():
    """Main execution function with proper error handling and logging."""
    try:
        logger.info("=" * 60)
        logger.info("Starting Google Sheet to MySQL data pipeline")
        logger.info("=" * 60)
        
        # Get configuration
        sheet_id = os.environ.get('GOOGLE_SHEET_ID', "")
        if not sheet_id:
            logger.error("GOOGLE_SHEET_ID environment variable not found")
            return False
            
        logger.info(f"Processing Google Sheet ID: {sheet_id[:10]}...")
        
        # Download Google Sheet
        logger.info("Step 1: Downloading Google Sheet")
        download_gdrive_file(sheet_id, "/app/data/google_sheet_export.csv")
        logger.info("✅ Google Sheet downloaded successfully")
        
        # Process data with Polars
        logger.info("Step 2: Processing data with Polars")
        try:
            churn_reader = pd.read_csv(
                "/app/data/google_sheet_export.csv", 
                sep=';',
                decimal=',',  # Handle European decimal format
                thousands=' ',  # Handle space as thousands separator
                skipinitialspace=True,  # Remove leading spaces
                encoding='utf-8',
                skiprows=1,
                dtype={'DATE': str, 'TIME': str, 'PK1': str, 'PK2': str,
                    'PK3': str, 'PK4': str, 'PK5': str,
                    'PK6': str, 'PK7': str, 'PK8': str},
                chunksize=1000  # Read in chunks of 1000 rows
            )

            for i, chunk in enumerate(churn_reader):
                chunk['DATE'] = chunk['DATE'].str.cat(chunk['TIME'], sep=' ').str.slice(0, 19)
                chunk['DATE'] = pd.to_datetime(chunk['DATE'], format='%d/%m/%Y %H:%M:%S')
                for idx in range(1, 9):
                    chunk[f'PK{idx}'] = chunk[f'PK{idx}'].str.strip().str.replace(',', '.').astype(float)
                chunk = chunk[['DATE'] + [f'PK{i}' for i in range(1, 9)]]

                logger.info(f"✅ Data processed: {len(chunk)} rows, {len(chunk.columns)} columns")
                logger.debug(f"Columns: {list(chunk.columns)}")

                # Upsert to MySQL
                logger.info("Step 3: Upserting data to MySQL")
                result = upsert_dataframe_to_mysql(
                    df=chunk,
                    table_name="sensor_data",
                    primary_key="DATE"
                )

        except Exception as e:
            logger.error(f"Failed to process data: {e}")
            return False
        
    except Exception as e:
        logger.error(f"An error occurred in the main function: {e}")
        return False
    
    finally:
        logger.info("=" * 60)
        logger.info("Data pipeline execution completed")
        logger.info("=" * 60)

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)


