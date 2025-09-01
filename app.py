# app.py

import streamlit as st
import imaplib
import email
import os
import zipfile
import shutil
from email.header import decode_header

# 📁 Folder to store downloaded emails & attachments
TEMP_FOLDER = "backup_data"
ZIP_FILE = "email_backup.zip"

# 🧹 Clean folder
def clear_folder(folder):
    if os.path.exists(folder):
        shutil.rmtree(folder)
    os.makedirs(folder)

# 🧾 Clean filename
def clean(text):
    return "".join(c if c.isalnum() else "_" for c in text)

# 💬 App UI
st.set_page_config(page_title="Email Backup Tool", layout="centered")
st.title("📥 Email Backup Tool (EML + Attachments)")
st.markdown("Backup your emails in `.eml` format along with all attachments as a downloadable ZIP file.")

# 📬 Form input
with st.form("login_form"):
    email_user = st.text_input("✉️ Email Address")
    email_pass = st.text_input("🔒 Password / App Password", type="password")
    imap_server = st.text_input("🌐 IMAP Server", value="imap.gmail.com")
    max_emails = st.number_input("📩 Number of Emails to Download", min_value=1, max_value=1000, value=50)
    submitted = st.form_submit_button("🚀 Start Backup")

if submitted:
    try:
        st.info("🔌 Connecting to mail server...")
        mail = imaplib.IMAP4_SSL(imap_server)
        mail.login(email_user, email_pass)
        mail.select("inbox")
        status, messages = mail.search(None, "ALL")
        email_ids = messages[0].split()
        total = len(email_ids)

        if total == 0:
            st.warning("📭 No emails found in inbox.")
        else:
            st.success(f"✅ Connected. Found {total} emails.")
            clear_folder(TEMP_FOLDER)

            for i, eid in enumerate(email_ids[-max_emails:], 1):
                _, msg_data = mail.fetch(eid, "(RFC822)")
                raw_email = msg_data[0][1]
                msg = email.message_from_bytes(raw_email)

                # Subject decode
                subject, encoding = decode_header(msg.get("Subject"))[0]
                if isinstance(subject, bytes):
                    subject = subject.decode(encoding or "utf-8", errors="ignore")
                subject = clean(subject or "no_subject")

                filename_base = f"{i:04d}_{subject}"
                eml_path = os.path.join(TEMP_FOLDER, f"{filename_base}.eml")

                # Save EML
                with open(eml_path, "wb") as f:
                    f.write(raw_email)

                # Save attachments
                for part in msg.walk():
                    content_disposition = str(part.get("Content-Disposition", ""))
                    if part.get_content_maintype() == 'multipart':
                        continue
                    if "attachment" in content_disposition or part.get_filename():
                        filename = part.get_filename()
                        if filename:
                            filename = clean(filename)
                            att_path = os.path.join(TEMP_FOLDER, f"{filename_base}_{filename}")
                            with open(att_path, "wb") as af:
                                af.write(part.get_payload(decode=True))

                st.write(f"✅ Downloaded: {filename_base}")

            mail.logout()

            # Create ZIP
            with zipfile.ZipFile(ZIP_FILE, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for root, _, files in os.walk(TEMP_FOLDER):
                    for file in files:
                        full_path = os.path.join(root, file)
                        zipf.write(full_path, arcname=file)

            # Download button
            with open(ZIP_FILE, "rb") as f:
                st.download_button("⬇️ Download ZIP", f, file_name="email_backup.zip")

            st.success("🎉 Backup complete! You can now download your email archive.")

    except Exception as e:
        st.error(f"❌ Error: {e}")