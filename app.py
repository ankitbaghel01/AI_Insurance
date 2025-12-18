# app.py
import streamlit as st
import requests
import hashlib

st.set_page_config(page_title="Insurance & Servicing Support", layout="centered")
st.title("🛡️ Bike & Car Insurance Support Chat")

API_URL = "http://localhost:8000"

if "verified" not in st.session_state:
    st.session_state.verified = False
    st.session_state.name = ""
    st.session_state.email = ""
    st.session_state.thread_id = ""
    st.session_state.messages = []

# Pre-chat Verification
if not st.session_state.verified:
    st.markdown("### Please verify your email to start secure chat")

    with st.form("auth_form"):
        name = st.text_input("Full Name")
        email = st.text_input("Email Address")
        submitted = st.form_submit_button("Send OTP")

        if submitted:
            if name and email:
                with st.spinner("Sending OTP..."):
                    resp = requests.post(f"{API_URL}/send-otp", json={"name": name, "email": email})
                if resp.status_code == 200:
                    st.success("OTP sent! Check your inbox.")
                    st.session_state.temp_name = name
                    st.session_state.temp_email = email
                else:
                    st.error("Failed to send OTP. Try again.")
            else:
                st.warning("Both fields are required.")

    if "temp_email" in st.session_state:
        st.markdown("#### Enter OTP")
        otp = st.text_input("6-digit OTP", type="password")
        if st.button("Verify & Start Chat"):
            with st.spinner("Verifying..."):
                resp = requests.post(f"{API_URL}/verify-otp", json={"email": st.session_state.temp_email, "otp": otp})
            if resp.status_code == 200:
                data = resp.json()
                st.session_state.verified = True
                st.session_state.name = data["name"]
                st.session_state.email = data["email"]
                st.session_state.thread_id = hashlib.md5(data["email"].encode()).hexdigest()
                st.session_state.messages = [
                    {"role": "assistant", "content": f"Hello {data['name']}! How can I assist you with bike/car insurance or servicing today?"}
                ]
                st.rerun()
            else:
                st.error("Invalid or expired OTP")

# Main Chat Interface
else:
    st.success(f"Verified: {st.session_state.name} ({st.session_state.email})")

    # Display messages
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # User input
    if prompt := st.chat_input("Type your message..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                resp = requests.post(f"{API_URL}/chat", json={
                    "thread_id": st.session_state.thread_id,
                    "message": prompt
                })
                if resp.status_code == 200:
                    reply = resp.json()["response"]
                    st.markdown(reply)
                    st.session_state.messages.append({"role": "assistant", "content": reply})
                else:
                    st.error("Chat error. Please try again.")