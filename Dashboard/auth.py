import streamlit as st

# User Database (In a real app, this should be in a DB)
USERS = {
    "admin": {"password": "admin123", "role": "admin"},
    "lineman_a": {"password": "pass", "role": "lineman"},
    "lineman_b": {"password": "pass", "role": "lineman"},
    "lineman_c": {"password": "pass", "role": "lineman"},
}

def check_password():
    """Returns `True` if the user had the correct password."""

    def password_entered():
        """Checks whether a password entered by the user is correct."""
        username = st.session_state.get("username_input", "").strip()
        password = st.session_state.get("password_input", "").strip()

        if username in USERS and USERS[username]["password"] == password:
            st.session_state["password_correct"] = True
            st.session_state["username"] = username
            st.session_state["user_role"] = USERS[username]["role"]
            
            # Clean up inputs
            del st.session_state["password_input"]
            del st.session_state["username_input"]
        else:
            st.session_state["password_correct"] = False

    if "password_correct" not in st.session_state:
        # First run, show input for username/password.
        st.text_input("Username", key="username_input")
        st.text_input("Password", type="password", key="password_input", on_change=password_entered)
        return False
    
    elif not st.session_state["password_correct"]:
        # Password not correct, show input + error.
        st.text_input("Username", key="username_input")
        st.text_input("Password", type="password", key="password_input", on_change=password_entered)
        st.error("😕 User not found or password incorrect")
        return False
    
    else:
        # Password correct.
        return True

def get_current_user():
    return st.session_state.get("username"), st.session_state.get("user_role")

def logout():
    st.session_state["password_correct"] = False
    if "username" in st.session_state: del st.session_state["username"]
    if "user_role" in st.session_state: del st.session_state["user_role"]
    st.rerun()
