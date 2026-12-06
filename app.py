import streamlit as st model
from google import genai

st.set_page_config(
    page_title="Tahir AI Assistant",
    page_icon="🤖",
    layout="wide"
)

st.title("🤖 Tahir AI Assistant")
st.subheader("Your Personal AI Research Dashboard")

api_key = st.secrets.get("GEMINI_API_KEY")

if not api_key:
    st.error("Gemini API Key missing. Check Streamlit Secrets.")
    st.stop()

client = genai.Client(api_key=api_key)

st.sidebar.title("AI Tools")

tool = st.sidebar.selectbox(
    "Choose a tool",
    [
        "AI Chatbot",
        "Blog Writer",
        "SEO Assistant",
        "YouTube Ideas",
        "Online Business"
    ]
)

instructions = {
    "AI Chatbot": "You are a helpful personal AI assistant.",
    "Blog Writer": "You are an expert SEO blog writer. Write quality articles.",
    "SEO Assistant": "You are an expert SEO specialist.",
    "YouTube Ideas": "Generate creative YouTube video ideas.",
    "Online Business": "Suggest practical online business ideas."
}

st.header("💬 " + tool)

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

question = st.chat_input("Ask your AI assistant...")

if question:
    st.session_state.messages.append(
        {"role": "user", "content": question}
    )

    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        try:
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=instructions[tool] + "\n" + question
            )

            answer = response.text
            st.markdown(answer)

            st.session_state.messages.append(
                {"role": "assistant", "content": answer}
            )

        except Exception as e:
            st.error(f"Error: {e}")

st.sidebar.divider()

if st.sidebar.button("Clear Chat"):
    st.session_state.messages = []
    st.rerun()
