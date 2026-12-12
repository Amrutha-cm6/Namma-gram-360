import streamlit as st
import sqlite3
import json
import pandas as pd
from PIL import Image
from google import genai
from google.genai import types

# 1. Setup Gemini Client (Replace with your actual API key)
k1 = "AQ.Ab8RN6KqKb7VteVcIPq1C819"
k2 = "LJPi2KRRZvnKfjjkcJ1MqOWsEA"
client = genai.Client(api_key=k1 + k2)
# 2. Initialize SQLite Database
conn = sqlite3.connect("nammagram.db", check_same_thread=False)
c = conn.cursor()
c.execute('''CREATE TABLE IF NOT EXISTS issues 
             (id INTEGER PRIMARY KEY AUTOINCREMENT, ward TEXT, description TEXT, 
              category TEXT, urgency TEXT, action TEXT, scheme TEXT, status TEXT, 
              lat REAL, lon REAL)''')
conn.commit()

# Pre-defined Ward Coordinates
WARDS= {
        "Ward 1 - Temple Street": (12.9716, 77.5946),
        "Ward 2 - Main Tank Area": (12.9750, 77.5980),
        "Ward 3 - Farm Belt North": (12.9680, 77.5910),
        "Ward 4 - Anganwadi Layout": (12.9732, 77.5895),
        "Ward 5 - Bus Stand Road": (12.9765, 77.5920),
        "Ward 6 - Harijana Colony": (12.9695, 77.5960),
    }
# 3. Demo Data Seeder
def load_demo_data():
    sample_issues = [
        ("Ward 2 - Main Tank Area", "ಬೋರ್‌ವೆಲ್ ಮೋಟಾರ್ ಕೆಟ್ಟು ಹೋಗಿದೆ, ಕುಡಿಯುವ ನೀರಿಲ್ಲ (Borewell motor failed)", 
         "Water", "Critical", "Dispatch Panchayat plumber and arrange temporary water tanker.", "Jal Jeevan Mission", "Open", 12.9750, 77.5980),
        ("Ward 3 - Farm Belt North", "ರಾಗಿ ಬೆಳೆಗೆ ರೋಗ ಬಂದಿದೆ (Ragi crop fungal infection reported)", 
         "Agriculture", "High", "Alert Krishi Samparka Kendra officer for field inspection.", "PM-KISAN / Karnataka Raitha Suraksha", "In Progress", 12.9680, 77.5910),
        ("Ward 1 - Temple Street", "ಮೂರು ದಿನಗಳಿಂದ ಬೀದಿ ದೀಪ ಉರಿಯುತ್ತಿಲ್ಲ (Streetlights off for 3 days)", 
         "Electricity", "Medium", "Assign village lineman to replace LED driver.", "Gram Swaraj Abhiyan", "Open", 12.9716, 77.5946),
        ("Ward 4 - Anganwadi Layout", "ಚರಂಡಿ ನೀರು ರಸ್ತೆಗೆ ಹರಿಯುತ್ತಿದೆ (Drainage blocked near school)", 
         "Sanitation", "High", "Deploy Swachh Bharat sanitation crew for desilting.", "Swachh Bharat Mission (Grameen)", "Open", 12.9732, 77.5895),
        ("Ward 1 - Temple Street", "ಮುಖ್ಯ ರಸ್ತೆಯಲ್ಲಿ ದೊಡ್ಡ ಗುಂಡಿ ಬಿದ್ದಿದೆ (Deep pothole on main bus route)", 
         "Roads", "Medium", "Schedule gravel filling under rural road maintenance.", "MGNREGA", "Resolved", 12.9719, 77.5952),
    ]
    c.executemany("""INSERT INTO issues (ward, description, category, urgency, action, scheme, status, lat, lon)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""", sample_issues)
    conn.commit()

c.execute("SELECT COUNT(*) FROM issues")
if c.fetchone()[0] == 0:
    load_demo_data()

# 4. Multimodal AI Triage Function
def analyze_issue(image, user_text, audio_bytes):
    prompt = f"""
    You are an AI Civic Intelligence Engine for a Karnataka Gram Panchayat.
    Analyze the villager's report from the provided audio (Kannada/English), text, and/or photo.
    Text input: "{user_text}"
    
    Return ONLY a JSON object with these exact keys:
    - "transcribed_or_translated_summary": (1-sentence clear English summary)
    - "category": (Water, Roads, Electricity, Agriculture, Sanitation, or Health)
    - "urgency": (Critical, High, Medium, or Low)
    - "recommended_action": (Immediate practical step for the Panchayat Development Officer)
    - "eligible_scheme": (Relevant Karnataka/Indian govt scheme e.g. Jal Jeevan Mission, PM-KISAN, MGNREGA, or None)
    """
    contents = [prompt]
    if image:
        contents.append(image)
    if audio_bytes:
        contents.append(types.Part.from_bytes(data=audio_bytes, mime_type="audio/wav"))
        
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=contents,
        config=types.GenerateContentConfig(response_mime_type="application/json")
    )
    return json.loads(response.text)

# 5. Streamlit UI
st.set_page_config(page_title="NammaGram 360", layout="wide")
st.title("🌾 NammaGram 360 – AI Village Intelligence Platform")

tab1, tab2 = st.tabs(["📢 Villager Portal (Voice / Photo Report)", "📊 Panchayat Command Dashboard"])

with tab1:
    st.subheader("Report a Village Problem (ಕನ್ನಡ ಅಥವಾ ಇಂಗ್ಲಿಷ್‌ನಲ್ಲಿ ತಿಳಿಸಿ)")
    ward = st.selectbox("Select Your Ward", list(WARDS.keys()))
    audio_val = st.audio_input("🎤 Speak your problem in Kannada or English (Optional)")
    desc = st.text_area("Or type details here (e.g., 'ನಮ್ಮ ಬೀದಿಯಲ್ಲಿ ನೀರಿನ ಪೈಪ್ ಒಡೆದಿದೆ')")
    uploaded_img = st.file_uploader("📸 Upload Photo Evidence (Optional)", type=["jpg", "png", "jpeg"])
    
    if st.button("Submit to Panchayat", type="primary"):
        if desc or uploaded_img or audio_val:
            with st.spinner("AI is listening, analyzing photo, and matching government schemes..."):
                img = Image.open(uploaded_img) if uploaded_img else None
                audio_bytes = audio_val.getvalue() if audio_val else None
                ai_data = analyze_issue(img, desc, audio_bytes)
                lat, lon = WARDS[ward]
                final_desc = desc if desc else ai_data["transcribed_or_translated_summary"]
                
                c.execute("""INSERT INTO issues (ward, description, category, urgency, action, scheme, status, lat, lon)
                             VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                          (ward, final_desc, ai_data["category"], ai_data["urgency"], 
                           ai_data["recommended_action"], ai_data["eligible_scheme"], "Open", lat, lon))
                conn.commit()
                
            st.success("✅ Issue Logged & Triaged by NammaGram AI!")
            st.json(ai_data)
        else:
            st.warning("Please record a voice note, enter text, or upload a photo.")

with tab2:
    st.subheader("Gram Panchayat Intelligence Overview")
    df = pd.read_sql_query("SELECT * FROM issues ORDER BY id DESC", conn)
    
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Issues", len(df))
    col2.metric("Critical / High Priority", len(df[df["urgency"].isin(["Critical", "High"])]))
    col3.metric("Open Tickets", len(df[df["status"] == "Open"]))
    col4.metric("Resolved Tickets", len(df[df["status"] == "Resolved"]))
    
    map_col, chart_col = st.columns([2, 1])
    with map_col:
        st.markdown("**📍 Village Ward Issue Heatmap**")
        st.map(df[["lat", "lon"]])
    with chart_col:
        st.markdown("**📈 Issues by Sector**")
        st.bar_chart(df["category"].value_counts())
    
    st.markdown("**📋 Prioritized Panchayat Action Queue**")
    st.dataframe(df[["id", "ward", "category", "urgency", "description", "scheme", "action", "status"]], use_container_width=True)
    
    st.markdown("---")
    upd_col1, upd_col2, upd_col3 = st.columns([1, 1, 2])
    with upd_col1:
        ticket_id = st.number_input("Select Ticket ID to Update", min_value=1, max_value=int(df["id"].max()), step=1)
    with upd_col2:
        new_status = st.selectbox("New Status", ["Open", "In Progress", "Resolved"])
    with upd_col3:
        st.write("")
        st.write("")
        if st.button("Update Ticket Status"):
            c.execute("UPDATE issues SET status = ? WHERE id = ?", (new_status, ticket_id))
            conn.commit()
            st.rerun()
