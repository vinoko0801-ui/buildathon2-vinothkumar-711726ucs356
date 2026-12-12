

import streamlit as st

st.title("📊 Marks Table")

col1, col2, col3 = st.columns(3)
maths = col1.number_input("Maths", min_value=0, max_value=100, value=80)

# TODO 1: two more number inputs in col2 and col3
physics = col2.number_input("Physics", min_value=0, max_value=100, value=80)
chemistry = col3.number_input("Chemistry", min_value=0, max_value=100, value=80)

# TODO 2: calculate the average of the three marks
average = (maths + physics + chemistry) / 3

# TODO 3: show the average with st.metric
st.metric("Average", f"{average:.1f}")

# TODO 4: show a bar chart of the three marks
data = {
    "Subject": ["Maths", "Physics", "Chemistry"],
    "Marks": [maths, physics, chemistry],
}
st.bar_chart(data, x="Subject", y="Marks")

# TODO 5 (extra): if the average is 75 or more, show st.success("🏆 Distinction!")
if average >= 75:
    st.success("🏆 Distinction!")