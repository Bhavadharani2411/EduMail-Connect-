import streamlit as st
import google.generativeai as genai
import smtplib
import ssl
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# --- 1. INITIAL CONFIGURATION ---
st.set_page_config(page_title="EduMail Connect", page_icon="🎓", layout="wide")

DB_FILE = "student_requests.txt"
# IMPORTANT: Update this to your actual deployed URL
BASE_URL = "https://nm6sqwm46yas9rb7dgdhza.streamlit.app" 

# --- 2. HIGH VISIBILITY UI THEME ---
def apply_design():
    st.markdown("""
    <style>
    .stApp { background: linear-gradient(135deg, #f0f4f8 0%, #d9e2ec 100%); }
    [data-testid="stSidebar"] { background-color: #102a43 !important; }
    [data-testid="stSidebar"] * { color: #ffffff !important; }
    
    .stTextInput > div > div > input, 
    .stTextArea > div > div > textarea {
        background-color: #ffffff !important;
        color: #000000 !important;
        border: 2px solid #102a43 !important;
        border-radius: 8px !important;
    }

    .main-card {
        background-color: #ffffff;
        padding: 30px;
        border-radius: 15px;
        box-shadow: 0 4px 20px rgba(0,0,0,0.1);
        border-top: 5px solid #102a43;
        margin-bottom: 20px;
    }
    
    .thanks-card {
        background-color: #ffffff;
        padding: 50px;
        border-radius: 20px;
        text-align: center;
        box-shadow: 0 10px 40px rgba(0,0,0,0.15);
        border: 3px solid #28a745;
    }

    h1, h2, h3 { color: #102a43 !important; font-family: 'Inter', sans-serif; }

    .stButton>button {
        background-color: #102a43 !important;
        color: white !important;
        border-radius: 8px;
        padding: 12px 24px;
        font-weight: bold;
    }
    </style>
    """, unsafe_allow_html=True)

# --- 3. DATABASE LOGIC ---
def update_record(roll_no, status, name="", reason="", mail_content=""):
    lines = []
    if os.path.exists(DB_FILE):
        with open(DB_FILE, "r") as f:
            lines = f.readlines()

    found = False
    new_lines = []
    for line in lines:
        if line.startswith(f"{roll_no}|"):
            parts = line.strip().split("|")
            current_status = parts[1]
            
            if status == "APPROVED" or current_status == "APPROVED":
                new_s = "APPROVED"
            elif status == "OPENED" or current_status == "OPENED":
                new_s = "OPENED"
            else:
                new_s = "SENT"
                
            n = name if name else parts[2]
            r = reason if reason else parts[3]
            m = mail_content.replace("\n", " [BR] ") if mail_content else parts[4]
            new_lines.append(f"{roll_no}|{new_s}|{n}|{r}|{m}\n")
            found = True
        else:
            new_lines.append(line)

    if not found:
        m_cl = mail_content.replace("\n", " [BR] ")
        new_lines.append(f"{roll_no}|{status}|{name}|{reason}|{m_cl}\n")
        
    with open(DB_FILE, "w") as f:
        f.writelines(new_lines)

def get_record(roll_no):
    if not os.path.exists(DB_FILE): return None
    with open(DB_FILE, "r") as f:
        for line in f:
            if line.startswith(f"{roll_no}|"):
                p = line.strip().split("|")
                return {"status": p[1], "name": p[2], "reason": p[3], "mail": p[4].replace(" [BR] ", "\n")}
    return None

# --- 4. URL PARAMETER HANDLING ---
apply_design()
params = st.query_params

if "open_id" in params:
    update_record(params["open_id"], "OPENED")
    st.write(".")
    st.stop()

if "id" in params:
    sid = params["id"]
    update_record(sid, "OPENED")
    data = get_record(sid)
    
    if data:
        if data["status"] == "APPROVED":
            st.markdown(f"""
                <div class="thanks-card">
                    <h1 style="color: #28a745 !important;">✅ Approved Successfully!</h1>
                    <p style="font-size: 20px; color: #333;">The request from <b>{data['name']}</b> has been approved.</p>
                </div>
            """, unsafe_allow_html=True)
            st.balloons()
        else:
            st.markdown(f"<div class='main-card'>", unsafe_allow_html=True)
            st.title("👨‍🏫 Professor Portal")
            st.markdown(f"### Student Request: {data['name']} ({sid})")
            st.write(f"**Reason:** {data['reason']}")
            st.info(data['mail'])
            if st.button("CONFIRM APPROVAL", type="primary", use_container_width=True):
                update_record(sid, "APPROVED")
                st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)
    else:
        st.error("Request Not Found.")
    st.stop()

# --- 5. MAIN STUDENT APP ---
st.title("🎓 EduMail Connect")
st.markdown("Professional Academic Request Generator")

with st.sidebar:
    st.header("🔑 Configuration")
    api_key = st.text_input("Enter Gemini API Key", type="password")
    st.divider()
    st.header("📧 Email Settings")
    u_mail = st.text_input("Your Gmail Address")
    u_pass = st.text_input("App Password", type="password", help="Use Gmail 16-digit App Password")
    st.info("💡 Make sure to use Gmail App Password.")

# Content Area
st.markdown("<div class='main-card'>", unsafe_allow_html=True)
st.subheader("📝 Create Request")
c1, c2 = st.columns(2)
with c1:
    s_name = st.text_input("Full Name")
with c2:
    s_roll = st.text_input("Roll Number")

s_reason = st.text_area("Reason for Request (e.g., On-Duty, Leave)")

if st.button("✨ Generate AI Draft", use_container_width=True):
    if not api_key:
        st.error("Please enter your Gemini API Key in the sidebar!")
    elif s_name and s_roll and s_reason:
        try:
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel('gemini-2.5-flash')
            with st.spinner("AI is writing..."):
                prompt = f"Write a professional college email from student {s_name} (Roll: {s_roll}) to a Professor. Context: {s_reason}."
                response = model.generate_content(prompt)
                st.session_state['draft'] = response.text
        except Exception as e:
            st.error(f"API Error: {e}")
    else:
        st.error("Please fill all details.")

if 'draft' in st.session_state:
    st.divider()
    body = st.text_area("Final Review:", value=st.session_state['draft'], height=250)
    p_email = st.text_input("Professor's Email Address")
    
    if st.button("🚀 Send Email to Professor", type="primary", use_container_width=True):
        if u_mail and u_pass and p_email:
            px_url = f"{BASE_URL}/?open_id={s_roll}"
            ap_url = f"{BASE_URL}/?id={s_roll}"
            
            msg = MIMEMultipart()
            msg['From'], msg['To'], msg['Subject'] = u_mail, p_email, f"Academic Request: {s_name} ({s_roll})"
            
            html = f"""
            <html>
            <body style="font-family: Arial, sans-serif; color: #333;">
                <div style="border: 1px solid #ddd; padding: 25px; border-radius: 12px; background-color: #ffffff;">
                    <p>{body.replace(chr(10), '<br>')}</p>
                    <br>
                    <a href="{ap_url}" style="background-color: #102a43; color: #ffffff; padding: 12px 25px; text-decoration: none; border-radius: 8px; font-weight: bold; display: inline-block;">View & Approve Request</a>
                    <img src="{px_url}" width="1" height="1" style="display:none;">
                </div>
            </body>
            </html>
            """
            msg.attach(MIMEText(html, 'html'))
            try:
                context = ssl.create_default_context()
                with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context) as s:
                    s.login(u_mail, u_pass)
                    s.send_message(msg)
                update_record(s_roll, "SENT", s_name, s_reason, body)
                st.success("✅ Email Sent Successfully!")
            except Exception as e:
                st.error(f"❌ Failed to send: {e}")
        else:
            st.error("Missing Gmail credentials or Professor's email.")
st.markdown("</div>", unsafe_allow_html=True)
