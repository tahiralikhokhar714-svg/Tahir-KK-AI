
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="My Personal AI",
    page_icon="🤖",
    layout="wide"
)

st.title("🤖 My Personal AI Assistant")
st.subheader("Your Personal Research Dashboard")

st.write("Welcome! Your AI assistant is getting ready.")

st.divider()

st.header("🌍 Explore Your Interests")

topics = [
    "Technology",
    "Latest AI Tools",
    "YouTube Trends",
    "Facebook Trends",
    "Online Business",
    "Blogging",
    "SEO"
]

for topic in topics:
    st.write("📌 " + topic)

st.success("Your first AI dashboard is working!")
