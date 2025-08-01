import streamlit as st
import uuid
import utils
import json
import time

config = utils.load_json("config.json")

if 'logged_in' not in st.session_state:
    st.session_state['logged_in'] = False

st.set_page_config(
    page_title="Login",
    layout="wide",
    page_icon=':material/analytics:',
    initial_sidebar_state='collapsed'
)


# Custom CSS for styling
st.markdown("""
<style>
    /* Main container styling */
    .main-container {
        padding: 2rem;
        margin: 2rem auto;
        max-width: 500px;
    }
    
    /* Title styling */
    .login-title {
        text-align: center;
        color: #333;
        font-size: 2.5rem;
        font-weight: 700;
        margin-bottom: 2rem;
        text-shadow: none;
    }
    
    /* Form styling */
    .stForm {
        background: rgba(255, 255, 255, 0.95);
        padding: 2rem;
        border-radius: 12px;
        backdrop-filter: blur(10px);
        box-shadow: 0 8px 32px rgba(0,0,0,0.1);
    }
    
    /* Input field styling */
    .stTextInput > div > div > input {
        background-color: #f8f9fa;
        border: 2px solid #e9ecef;
        border-radius: 8px;
        padding: 12px;
        font-size: 16px;
        transition: all 0.3s ease;
    }
    
    .stTextInput > div > div > input:focus {
        border-color: #667eea;
        box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
    }
    
    /* Button styling */
    .stButton > button {
        background: linear-gradient(45deg, #667eea, #764ba2);
        color: white;
        border: none;
        padding: 12px 32px;
        border-radius: 25px;
        font-weight: 600;
        font-size: 16px;
        transition: all 0.3s ease;
        box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3);
        width: 100%;
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 20px rgba(102, 126, 234, 0.4);
    }
    
    /* Welcome message styling */
    .welcome-message {
        text-align: center;
        color: #333;
        font-size: 1.2rem;
        margin-top: 2rem;
        padding: 1rem;
        background: rgba(102, 126, 234, 0.1);
        border-radius: 8px;
        border: 1px solid rgba(102, 126, 234, 0.2);
    }
    
    /* Hide Streamlit default elements */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
</style>
""", unsafe_allow_html=True)

# Create centered container
st.markdown('<div class="main-container">', unsafe_allow_html=True)

# Title with custom styling
st.markdown('<h1 class="login-title">📊 Welcome Back</h1>', unsafe_allow_html=True)

# Login form with improved styling
with st.form(key='form_key'):
    st.markdown("### 👤 Please login to continue")

    # Username field
    str_username = st.text_input(
        label='Username',
        key='text_input_username',
        type='default',
        placeholder="Enter your username",
        help="Your account username"
    )
    
    # Password field  
    str_password = st.text_input(
        label='Password',
        key='text_input_password',
        type='password',
        placeholder="Enter your password",
        help="Your account password"
    )
    
    # Login button centered
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        login_button = st.form_submit_button(
            label='🚀 login',
            use_container_width=True
        )

    if str_username != '' and str_password != '':
        int_success = 0
        for user in config['users']:
            if user['username'] == str_username and user['password'] == str_password:
                st.success("Login successful! Redirecting...")
                st.session_state['logged_in'] = True
                int_success += 1

                time.sleep(1)  # Simulate a short delay for better UX
                st.switch_page("./pages/home.py")
        if int_success == 0:
            st.error("Invalid username or password. Please try again.")


st.markdown('</div>', unsafe_allow_html=True)
