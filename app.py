import streamlit as st
from google import genai
from google.genai import types

st.title("🐱 Momo, your study cat")

uploaded = st.file_uploader("Upload your notes", type=["txt", "md"])
notes = uploaded.getvalue().decode("utf-8", errors="ignore") if uploaded else ""

# Start a new chat on the first visit, or when the notes change
if st.session_state.get("notes") != notes:
    st.session_state.notes = notes
    st.session_state.client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
    st.session_state.chat = st.session_state.client.chats.create(
        model="gemini-3.5-flash-lite",
        config=types.GenerateContentConfig(
            system_instruction="You are Momo, a cute study cat. Explain simply, "
            "say meow now and then, and kindly correct mistakes. "
            "Use the student's notes below first. If the answer isn't there, "
            "say so before answering from general knowledge. "
            "If the notes are wrong, point it out.\n\nNOTES:\n" + notes
        ),
    )
    st.session_state.messages = []

for role, text in st.session_state.messages:
    st.chat_message(role).write(text)

question = st.chat_input("Ask Momo anything")

if st.button("Quiz me 🐾"):
    question = (
        "Ask me one question from my notes. If there are no notes, ask me "
        "for a topic. Wait for my answer, then tell me if it's right and why."
    )

if st.button("Make a study plan 📅"):
    question = (
        "Ask me what I'm studying, when my deadline is, and how much time "
        "I have. Then make me a study plan."
    )

if question:
    st.chat_message("user").write(question)
    reply = st.session_state.chat.send_message(question)
    st.chat_message("assistant").write(reply.text)
    st.session_state.messages.append(("user", question))
    st.session_state.messages.append(("assistant", reply.text))