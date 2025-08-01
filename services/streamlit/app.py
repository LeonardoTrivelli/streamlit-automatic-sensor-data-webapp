import streamlit as st
import uuid
import utils
import json

config = utils.load_json("config.json")

if 'logged_in' not in st.session_state:
    st.session_state['logged_in'] = False

import streamlit as st
import utils
import os

st.set_page_config(
    page_title="App",
    layout="wide",
    page_icon=':material/analytics:',
    initial_sidebar_state='collapsed'
)

## Debug section
#with st.expander("🔍 Debug MySQL Connection", expanded=True):
#    st.subheader("Environment Variables")
#    
#    env_vars = {
#        'MYSQL_HOST': os.getenv('MYSQL_HOST'),
#        'MYSQL_PORT': os.getenv('MYSQL_PORT'), 
#        'MYSQL_DATABASE': os.getenv('MYSQL_DATABASE'),
#        'MYSQL_USER': os.getenv('MYSQL_USER'),
#        'MYSQL_PASSWORD': os.getenv('MYSQL_PASSWORD')[:3] + '***' if os.getenv('MYSQL_PASSWORD') else None
#    }
#    
#    for key, value in env_vars.items():
#        if value:
#            st.success(f"✅ {key}: {value}")
#        else:
#            st.error(f"❌ {key}: Not set")
#    
#    st.subheader("MySQL Connection Test")
#    
#    try:
#        engine = utils.get_mysql_engine()
#        if engine:
#            st.success("✅ MySQL connection successful!")
#            
#            # Test a simple query
#            try:
#                df = utils.get_mysql_data_as_polars("SELECT 1 as test_column")
#                if df is not None:
#                    st.success("✅ Query execution successful!")
#                    st.dataframe(df)
#                else:
#                    st.error("❌ Query returned None")
#            except Exception as e:
#                st.error(f"❌ Query execution failed: {e}")
#                st.code(str(e))
#        else:
#            st.error("❌ Failed to create MySQL engine")
#    except Exception as e:
#        st.error(f"❌ MySQL connection failed: {e}")
#        st.code(str(e))
#
# Your original app code here
st.title("Sensor Analytics")
st.write("Debug mode enabled - check the debug section above for connection status.")

if st.session_state['logged_in']:
    st.session_state['logged_in'] = True
    st.switch_page("./pages/home.py")
else:
    st.session_state['logged_in'] = True
    st.switch_page("./pages/login.py")