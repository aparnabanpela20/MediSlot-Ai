import streamlit as st
import requests
import json

API_URL = "http://127.0.0.1:8888/execute"

st.set_page_config(
    page_title="Doctor Appointment System",
    page_icon="🩺",
    layout="centered"
)

st.title("🩺 Doctor Appointment System")
st.markdown("*Powered by Multi-Agent AI — Book, Check Availability, or Cancel Appointments*")
st.divider()

with st.sidebar:
    st.header("📋 How to Use")
    st.markdown("""
    1. Enter your **Patient ID** (7-8 digit number)
    2. Type your question or request
    3. Click **Submit Query**
    
    **Example queries:**
    - "Check if Dr. John Doe is available on 05-08-2024"
    - "Book an appointment with John Doe on 05-08-2024 at 09:00"
    - "Cancel my appointment with John Doe on 05-08-2024 at 09:00"
    - "Reschedule my appointment with John Doe from 05-08-2024 09:00 to 06-08-2024 10:00"
    
    **Available Doctors:**
    - John Doe, Jane Smith, Emily Johnson
    - Kevin Anderson, Robert Martinez, Susan Davis
    - Daniel Miller, Sarah Wilson, Michael Green, Lisa Brown
    """)
    st.divider()
    st.caption("Note: Year 2024 is used for all appointments.")

col1, col2 = st.columns([1, 2])
with col1:
    user_id = st.text_input("🪪 Patient ID", placeholder="e.g. 1000082", key="user_id")
with col2:
    query = st.text_area(
        "💬 Your Query",
        placeholder="e.g. Check availability for Dr. John Doe on 05-08-2024",
        height=100,
        key="query"
    )

if st.button("🚀 Submit Query", type="primary", use_container_width=True):
    if user_id and query:
        with st.spinner("🤖 AI agents are processing your request..."):
            try:
                response = requests.post(
                    API_URL,
                    json={'messages': query, 'id_number': int(user_id)},
                    verify=False,
                    timeout=120
                )
                if response.status_code == 200:
                    data = response.json()
                    messages = data.get("messages", [])
                    
                    st.success("✅ Response Received")
                    st.divider()
                    
                    # Display messages in a clean format
                    for msg in messages:
                        msg_type = msg.get("type", "")
                        content = msg.get("content", "")
                        name = msg.get("name", "")
                        
                        if not content or content.strip() == "":
                            continue
                        
                        if msg_type == "human":
                            with st.chat_message("user"):
                                st.write(f"**You:** {content}")
                        elif msg_type == "ai" or msg_type == "AIMessage":
                            if name == "information_node":
                                with st.chat_message("assistant", avatar="ℹ️"):
                                    st.write(f"**Information Agent:**\n\n{content}")
                            elif name == "booking_node":
                                with st.chat_message("assistant", avatar="📅"):
                                    st.write(f"**Booking Agent:**\n\n{content}")
                            else:
                                if content and len(content) > 5:
                                    with st.chat_message("assistant"):
                                        st.write(content)
                else:
                    st.error(f"❌ Error {response.status_code}: Could not process the request.")
                    st.code(response.text)
            except requests.exceptions.Timeout:
                st.error("⏱️ Request timed out. The AI is taking too long. Please try again.")
            except Exception as e:
                st.error(f"❌ Exception occurred: {e}")
    else:
        st.warning("⚠️ Please enter both Patient ID and your query.")

st.divider()
st.caption("Doctor Appointment Multi-Agent System | For demonstration purposes only.")
