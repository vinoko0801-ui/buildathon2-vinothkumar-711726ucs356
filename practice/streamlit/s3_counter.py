import streamlit as st

st.title("🔢 Counter with Reset")

# 1. Initialize count in session_state only once
if "count" not in st.session_state:
    st.session_state.count = 0

# 2. Buttons side by side
col1, col2 = st.columns(2)

if col1.button("+1"):
    st.session_state.count += 1

if col2.button("Reset"):
    st.session_state.count = 0

# 3. Display the persistent count
st.metric("Count", st.session_state.count)
st.title("🔢 Counter with Reset")

