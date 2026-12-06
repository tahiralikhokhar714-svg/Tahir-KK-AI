
import streamlit as st
import hashlib
import json
from google import genai
from google.genai import types

st.set_page_config(
    page_title="Tahir AI Assistant",
    page_icon="🤖",
    layout="centered"
)

st.title("🤖 Tahir AI Assistant")
st.caption("Your personal AI assistant — Text and Voice")

api_key = st.secrets.get("GEMINI_API_KEY")

if not api_key:
    st.error("GEMINI_API_KEY is missing. Add it in Streamlit Secrets.")
    st.stop()

client = genai.Client(api_key=api_key)

if "messages" not in st.session_state:
    st.session_state.messages = []

st.sidebar.title("Settings")
voice_output = st.sidebar.toggle("🔊 Speak AI replies", value=True)
language = st.sidebar.selectbox(
    "Voice language",
    ["Urdu", "English", "Hindi"]
)

language_codes = {
    "Urdu": "ur-PK",
    "English": "en-US",
    "Hindi": "hi-IN"
}

if st.sidebar.button("🗑️ Clear Chat"):
    st.session_state.messages = []
    st.rerun()

def ask_ai(question):
    history = []
    for msg in st.session_state.messages[-10:]:
        history.append(
            f"{msg['role']}: {msg['content']}"
        )

    prompt = (
        "You are Tahir AI, a helpful personal assistant. "
        "Reply naturally and clearly. Understand Urdu, "
        "Roman Urdu and English. Prefer the language used "
        "by the user.\n\n"
        + "\n".join(history)
        + "\nuser: " + question
    )

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt
    )
    return response.text or "Sorry, I could not generate a reply."

def ask_ai_voice(audio_bytes):
    audio_part = types.Part.from_bytes(
        data=audio_bytes,
        mime_type="audio/wav"
    )

    response = client.models.generate_content(
        model="gemini-3.8-flash",
        contents=[
            types.Content(
                role="user",
                parts=[
                    types.Part(
                        text=(
                            "Listen to the user's audio. "
                            "Understand the spoken question in "
                            "Urdu, Roman Urdu, Hindi or English. "
                            "Answer the question directly. "
                            "Do not merely transcribe it."
                        )
                    ),
                    audio_part
                ]
            )
        ]
    )
    return response.text or "Sorry, I could not understand the audio."

# Show previous messages
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Text chat
question = st.chat_input("Type your message here...")

if question:
    st.session_state.messages.append(
        {"role": "user", "content": question}
    )

    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                answer = ask_ai(question)
                st.markdown(answer)
                st.session_state.messages.append(
                    {"role": "assistant", "content": answer}
                )
            except Exception as e:
                st.error(f"Error: {e}")

    st.rerun()

st.divider()
st.subheader("🎙️ Talk to Tahir AI")
st.write("Record your voice and send your question.")

audio = st.audio_input(
    "Press the microphone and speak",
    sample_rate=16000,
    key="voice_recorder"
)

if audio:
    audio_bytes = audio.getvalue()
    audio_hash = hashlib.sha256(audio_bytes).hexdigest()

    if st.session_state.get("last_audio_hash") != audio_hash:
        st.session_state.last_audio_hash = audio_hash

        with st.spinner("Listening to your voice..."):
            try:
                st.session_state.messages.append(
                    {"role": "user", "content": "🎙️ Voice message"}
                )

                answer = ask_ai_voice(audio_bytes)

                st.session_state.messages.append(
                    {"role": "assistant", "content": answer}
                )

                st.success("AI has replied!")
                st.markdown("### 🤖 Tahir AI:")
                st.write(answer)

                st.rerun()

            except Exception as e:
                st.error(f"Voice error: {e}")

# Voice playback for the latest AI answer
if voice_output and st.session_state.messages:
    last_msg = st.session_state.messages[-1]

    if last_msg["role"] == "assistant":
        speech_text = json.dumps(last_msg["content"])
        voice_code = json.dumps(language_codes[language])

        st.components.v1.html(
            f"""
            <div style="font-family:Arial;padding:8px">
              <button id="speak"
                style="padding:12px 20px;border:0;border-radius:10px;
                background:#2563eb;color:white;font-size:16px;
                cursor:pointer">
                🔊 Listen to AI Reply
              </button>
              <button id="stop"
                style="padding:12px 20px;border:0;border-radius:10px;
                background:#555;color:white;font-size:16px;
                cursor:pointer">
                ⏹ Stop
              </button>
            </div>
            <script>
              const text = {speech_text};
              const lang = {voice_code};

              document.getElementById("speak").onclick = () => {{
                window.speechSynthesis.cancel();
                const msg = new SpeechSynthesisUtterance(text);
                msg.lang = lang;
                msg.rate = 1;
                window.speechSynthesis.speak(msg);
              }};

              document.getElementById("stop").onclick = () => {{
                window.speechSynthesis.cancel();
              }};
            </script>
            """,
            height=75
        )
