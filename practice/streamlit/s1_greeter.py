"""
🟢 EASY · Exercise S1: Greeter
Task: a name box + a language dropdown (English / Tamil / Hindi).
      The button shows a greeting in the chosen language.

1. TYPE the code from 03-PRACTICE.md, Exercise S1, below this box. Typing it (not pasting) is how you learn.
2. Run it (terminal in the practice/streamlit folder):
       streamlit run s1_greeter.py
3. "Your turn": make the change from the guide, so this file shows YOUR work.
4. Push your practice (see the end of 03-PRACTICE.md).
"""
# Type the code from the guide here (start with: import streamlit as st).
import streamlit as st

st.title("Multilingual Greeter")

# 1. Name input box
name = st.text_input("Enter your name:")

# 2. Language dropdown
language = st.selectbox("Choose a language:", ["English", "Tamil", "Hindi"])

# 3. Dictionary mapping languages to greetings
greetings = {
    "English": "Hello",
    "Tamil": "வணக்கம் (Vanakkam)",
    "Hindi": "नमस्ते (Namaste)",
}

# 4. Button to trigger the greeting
if st.button("Greet"):
    if name.strip():
        st.success(f"{greetings[language]}, {name.strip()}!")
    else:
        st.warning("Please enter your name first.")
        