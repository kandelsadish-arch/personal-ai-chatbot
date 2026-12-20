
import streamlit as st
import requests

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

API_URL = "https://personal-ai-chatbot-p06s.onrender.com"

st.set_page_config(
    page_title="Sadish AI",
    page_icon="🤖",
    layout="wide"
)


# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

if "messages" not in st.session_state:
    st.session_state.messages = []

if "chat_id" not in st.session_state:
    st.session_state.chat_id = 1


# --------------------------------------------------
# BACKEND FUNCTIONS
# --------------------------------------------------

def check_backend():
    try:
        response = requests.get(
            f"{API_URL}/",
            timeout=20
        )
        response.raise_for_status()
        return True
    except requests.RequestException as error:
        print("Backend connection error:", error)
        return False


def get_chat_history():
    try:
        response = requests.get(
            f"{API_URL}/chat-history",
            timeout=10
        )

        response.raise_for_status()

        return response.json().get("history", [])

    except requests.RequestException:
        return []


def get_personal_info():
    try:
        response = requests.get(
            f"{API_URL}/personal-info",
            timeout=10
        )

        response.raise_for_status()

        return response.json().get("information", [])

    except requests.RequestException:
        return []


def ask_ai(question):
    try:
        response = requests.post(
            f"{API_URL}/chat",
            json={"question": question},
            timeout=120
        )

        response.raise_for_status()

        data = response.json()

        return data.get(
            "answer",
            "The AI did not return an answer."
        )

    except requests.RequestException as error:
        return f"Backend connection error: {error}"


def delete_chat_from_database():
    try:
        response = requests.delete(
            f"{API_URL}/delete-chat",
            timeout=10
        )

        response.raise_for_status()

        return True

    except requests.RequestException as error:
        st.error(f"Could not delete chat: {error}")
        return False


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

with st.sidebar:

    st.title("🤖 Sadish AI")

    st.caption("Your Personal AI Assistant")

    st.divider()

    # NEW CHAT
    if st.button(
        "➕ New Chat",
        use_container_width=True
    ):

        st.session_state.messages = []

        st.session_state.chat_id += 1

        st.rerun()

    # DELETE ALL CHAT HISTORY
    if st.button(
        "🗑️ Delete All Chat History",
        use_container_width=True
    ):

        st.session_state.confirm_delete = True

    # CONFIRM DELETION
    if st.session_state.get("confirm_delete", False):

        st.warning(
            "This will permanently delete all saved chat messages. "
            "Your PDF and personal information will remain."
        )

        col1, col2 = st.columns(2)

        with col1:

            if st.button(
                "Yes, Delete",
                use_container_width=True
            ):

                if delete_chat_from_database():

                    st.session_state.messages = []

                    st.session_state.confirm_delete = False

                    st.success("Chat history deleted!")

                    st.rerun()

        with col2:

            if st.button(
                "Cancel",
                use_container_width=True
            ):

                st.session_state.confirm_delete = False

                st.rerun()

    st.divider()

    # BACKEND STATUS
    st.subheader("System Status")

    if check_backend():

        st.success("Backend Connected")

    else:

        st.error("Backend Offline")

    st.caption("PDF + FAISS RAG enabled")

    st.divider()

    # CHAT HISTORY
    st.subheader("Recent Chat History")

    history = get_chat_history()

    user_messages = [
        item for item in history
        if item["role"] == "user"
    ]

    if user_messages:

        for index, item in enumerate(
            reversed(user_messages[-10:])
        ):

            st.markdown(
                f"**{index + 1}.** "
                f"{item['message'][:55]}"
            )

    else:

        st.caption("No previous messages.")


# --------------------------------------------------
# MAIN INTERFACE
# --------------------------------------------------

st.title("💬 Personal AI Chatbot")

st.caption(
    "Ask questions about your education, "
    "chess, projects, goals and experiences."
)

st.divider()


# --------------------------------------------------
# WELCOME SCREEN
# --------------------------------------------------

if not st.session_state.messages:

    st.markdown("### Welcome back!")

    st.write(
        "I'm your personal AI assistant. "
        "I can answer questions using your personal knowledge base."
    )

    st.markdown("### Try asking")

    suggestions = [
        "What is my chess rating?",
        "What AI projects have I built?",
        "What are my career goals?",
        "What technologies am I learning?"
    ]

    for suggestion in suggestions:

        if st.button(
            suggestion,
            use_container_width=True
        ):

            st.session_state.pending_question = suggestion

            st.rerun()


# --------------------------------------------------
# DISPLAY CHAT MESSAGES
# --------------------------------------------------

for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])


# --------------------------------------------------
# CHAT INPUT
# --------------------------------------------------

question = st.chat_input(
    "Ask something about yourself..."
)


# HANDLE SUGGESTED QUESTIONS

if "pending_question" in st.session_state:

    question = st.session_state.pending_question

    del st.session_state.pending_question


# --------------------------------------------------
# PROCESS QUESTION
# --------------------------------------------------

if question:

    # DISPLAY USER MESSAGE
    st.session_state.messages.append({
        "role": "user",
        "content": question
    })

    with st.chat_message("user"):

        st.markdown(question)

    # GENERATE AI ANSWER
    with st.chat_message("assistant"):

        with st.spinner(
            "Searching your personal knowledge..."
        ):

            answer = ask_ai(question)

        st.markdown(answer)

    # SAVE ANSWER IN SESSION
    st.session_state.messages.append({
        "role": "assistant",
        "content": answer
    })


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "Powered by FastAPI • Groq • SQLite • FAISS • RAG"
)

