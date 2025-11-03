import streamlit as st
import httpx
from websocket import create_connection
from threading import Thread, Event
import json

# ----------------------------
# Config
# ----------------------------
API_BASE = "http://localhost:8000"

st.sidebar.title("LinkedIn Messaging Demo")

if "username" not in st.session_state:
    st.session_state["username"] = ""

username = st.sidebar.text_input("Username", st.session_state["username"])
login_btn = st.sidebar.button("Login")

if login_btn and username.strip():
    st.session_state["username"] = username.strip()
    st.rerun()

if not st.session_state["username"]:
    st.warning("Please enter a username to start chatting.")
    st.stop()

my_user = st.session_state["username"]
AUTH_TOKEN = f"user:{my_user}"
st.sidebar.write(f"Logged in as **{my_user}**")

if not hasattr(st, "rerun"):
    st.rerun = st.experimental_rerun  # compatibility shim

# ----------------------------
# Helper functions
# ----------------------------
def fetch_conversations():
    r = httpx.get(f"{API_BASE}/conversations", headers={"Authorization": AUTH_TOKEN})
    if r.status_code == 200:
        return r.json().get("conversations", [])
    st.error(f"Error {r.status_code}: {r.text}")
    return []

def fetch_messages(conv_id):
    r = httpx.get(f"{API_BASE}/messages/{conv_id}", headers={"Authorization": AUTH_TOKEN})
    if r.status_code == 200:
        return r.json().get("messages", [])
    st.error(f"Error {r.status_code}: {r.text}")
    return []

def send_message(conv_id, text):
    payload = {"conversation_id": conv_id, "text": text}
    r = httpx.post(f"{API_BASE}/messages", json=payload, headers={"Authorization": AUTH_TOKEN})
    return r.status_code == 200


with st.sidebar.form("create_conversation_form", clear_on_submit=True):
    st.subheader("New Conversation")
    to = st.text_input("Participants (comma separated, e.g. bob, charlie)")
    create_btn = st.form_submit_button("Create")
    if create_btn and to.strip():
        ids = [i.strip() for i in to.split(",") if i.strip()]
        if my_user not in ids:
            ids.append(my_user)
        payload = {"participant_ids": ids}
        r = httpx.post(f"{API_BASE}/conversations", json=payload, headers={"Authorization": AUTH_TOKEN})
        if r.status_code == 200:
            st.success("Conversation created!")
            st.rerun()
        else:
            st.error(f"Error {r.status_code}: {r.text}")

# ----------------------------
# Main area
# ----------------------------
st.header("Your Conversations")
conversations = fetch_conversations()
conv_map = {c["_id"]: c for c in conversations}

if not conversations:
    st.info("No conversations yet. Create one from the sidebar.")
else:
    conv_id = st.selectbox(
        "Select a conversation:",
        options=list(conv_map.keys()),
        format_func=lambda x: ", ".join([p for p in conv_map[x]["participant_ids"] if p != my_user])
    )

    if conv_id:
        messages = fetch_messages(conv_id)
        st.subheader("Messages")
        for m in messages:
            sender = m["sender_id"]
            st.markdown(f"**{sender}**: {m['text']}")

        new_text = st.text_input("Type your message:")
        if st.button("Send"):
            if new_text.strip():
                if send_message(conv_id, new_text):
                    st.rerun()
                else:
                    st.error("Failed to send message")

# ----------------------------
# Background WebSocket listener
# ----------------------------
stop_event = Event()
def ws_listener():
    ws_url = API_BASE.replace("http", "ws") + "/ws?token=" + AUTH_TOKEN
    try:
        ws = create_connection(ws_url)
        while not stop_event.is_set():
            msg = ws.recv()
            if msg:
                data = json.loads(msg)
                print("Received WS message:", data)
    except Exception as e:
        print("WebSocket error:", e)

if "ws_started" not in st.session_state:
    t = Thread(target=ws_listener, daemon=True)
    t.start()
    st.session_state["ws_started"] = True
