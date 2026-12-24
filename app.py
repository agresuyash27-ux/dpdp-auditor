import streamlit as st
import google.generativeai as genai
from pypdf import PdfReader
from fpdf import FPDF
import re
import os

# -----------------------------
# Page Config
# -----------------------------
st.set_page_config(
    page_title="DPDPA Rule 3 Notice & Privacy Policy Auditor",
    page_icon="⚖️",
    layout="wide"
)

# -----------------------------
# Gemini API Setup
# -----------------------------
if "GEMINI_API_KEY" in st.secrets:
    genai.configure(api_key=st.secrets["GEMINI_API_KEY"])
else:
    st.error("Missing GEMINI_API_KEY in Streamlit Secrets.")
    st.stop()

MODEL_NAME = "gemini-3.5-flash-lite"

# -----------------------------
# Helper: Extract Text from PDF
# -----------------------------
def extract_text_from_pdf(uploaded_file):
    reader = PdfReader(uploaded_file)
    text = ""
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text += page_text + "\n"
    return text.strip()

# -----------------------------
# Helper: Clean Text for FPDF
# -----------------------------
def clean_text_for_pdf(text):
    if not text:
        return ""
    replacements = {
        "\u2018": "'", "\u2019": "'",
        "\u201c": '"', "\u201d": '"',
        "\u2013": "-", "\u2014": "-",
        "\u2022": "-", "\u2026": "...",
        "\u00a0": " ", "\u20b9": "Rs. "
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    return text.encode("latin-1", "replace").decode("latin-1")

# -----------------------------
# Helper: Generate PDF Report
# -----------------------------
def create_pdf(report_text):
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    usable_width = pdf.w - pdf.l_margin - pdf.r_margin

    # Title Banner
    pdf.set_font("Helvetica", "B", 16)
    pdf.set_text_color(25, 42, 86)
    pdf.cell(usable_width, 10, "DPDPA Rule 3 Compliance Audit Report", ln=True, align="C")
    pdf.set_font("Helvetica", "I", 10)
    pdf.set_text_color(90, 90, 90)
    pdf.cell(usable_width, 6, "Automated gap-check against Section 5, Section 6(4) & Rule 3 (DPDP Act, 2023 & Rules, 2025)", ln=True, align="C")
    pdf.ln(5)

    lines = report_text.splitlines()
    table_buffer = []

    def flush_table():
        nonlocal table_buffer
        if not table_buffer:
            return

        rows = []
        for row_line in table_buffer:
            stripped = row_line.strip().strip("|")
            cells = [c.strip() for c in stripped.split("|")]
            if all(re.match(r"^:?-{2,}:?$", c) for c in cells if c):
                continue
            rows.append(cells)

        if rows:
            num_cols = max(len(r) for r in rows)
            if num_cols == 3:
                col_widths = [usable_width * 0.30, usable_width * 0.18, usable_width * 0.52]
            else:
                col_widths = [usable_width / num_cols] * num_cols

            for idx, r in enumerate(rows):
                while len(r) < num_cols:
                    r.append("")

                is_header = (idx == 0)
                if is_header:
                    pdf.set_font("Helvetica", "B", 9)
                    pdf.set_fill_color(230, 236, 245)
                    pdf.set_text_color(20, 20, 20)
                else:
                    pdf.set_font("Helvetica", "", 8.5)
                    pdf.set_fill_color(255, 255, 255)
                    pdf.set_text_color(30, 30, 30)

                line_height = 5
                max_lines = 1
                for c_idx, cell_text in enumerate(r):
                    cleaned = clean_text_for_pdf(re.sub(r"\*\*(.*?)\*\*", r"\1", cell_text))
                    w = col_widths[c_idx] - 2
                    chars_per_line = max(10, int(w / 1.9))
                    wrapped_lines = 0
                    for part in cleaned.split("\n"):
                        wrapped_lines += max(1, (len(part) // chars_per_line) + 1)
                    max_lines = max(max_lines, wrapped_lines)
                row_height = max_lines * line_height + 2

                if pdf.get_y() + row_height > pdf.h - pdf.b_margin:
                    pdf.add_page()

                x_start = pdf.get_x()
                y_start = pdf.get_y()

                for c_idx, cell_text in enumerate(r):
                    cleaned = clean_text_for_pdf(re.sub(r"\*\*(.*?)\*\*", r"\1", cell_text))
                    w = col_widths[c_idx]
                    pdf.set_xy(x_start + sum(col_widths[:c_idx]), y_start)
                    pdf.rect(x_start + sum(col_widths[:c_idx]), y_start, w, row_height, style="DF" if is_header else "D")
                    pdf.multi_cell(w, line_height, cleaned, border=0, align="L")

                pdf.set_xy(x_start, y_start + row_height)

            pdf.ln(4)
        table_buffer = []

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("|") and stripped.endswith("|"):
            table_buffer.append(stripped)
            continue
        else:
            flush_table()

        if not stripped:
            pdf.ln(3)
            continue

        cleaned_line = clean_text_for_pdf(re.sub(r"\*\*(.*?)\*\*", r"\1", stripped))

        if stripped.startswith("### "):
            pdf.set_font("Helvetica", "B", 11)
            pdf.set_text_color(25, 42, 86)
            pdf.multi_cell(usable_width, 6, cleaned_line.replace("### ", ""))
            pdf.ln(1)
        elif stripped.startswith("## "):
            pdf.set_font("Helvetica", "B", 12)
            pdf.set_text_color(25, 42, 86)
            pdf.multi_cell(usable_width, 7, cleaned_line.replace("## ", ""))
            pdf.ln(1)
        elif stripped.startswith("# "):
            pdf.set_font("Helvetica", "B", 14)
            pdf.set_text_color(25, 42, 86)
            pdf.multi_cell(usable_width, 8, cleaned_line.replace("# ", ""))
            pdf.ln(2)
        else:
            pdf.set_font("Helvetica", "", 9.5)
            pdf.set_text_color(30, 30, 30)
            pdf.multi_cell(usable_width, 5.5, cleaned_line)

    flush_table()

    # Author Footer inside PDF
    pdf.ln(6)
    pdf.set_font("Helvetica", "I", 8.5)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(usable_width, 6, "Built by Suyash Sunil Agre | Automated DPDPA Rule 3 Screening Tool", align="C")

    return bytes(pdf.output())

# -----------------------------
# Helper: Run DPDPA Audit
# -----------------------------
def run_audit(policy_text):
    prompt = f"""
You are a senior Indian data privacy lawyer specializing in the Digital Personal Data Protection Act, 2023 (DPDP Act) and the DPDP Rules, 2025.
Audit the following Privacy Policy / Notice strictly against Section 5, Section 6(4), and Rule 3.

Structure your response cleanly in Markdown with these exact sections:
1. Overall Compliance Score: X/100
2. Compliance Scorecard Table (3 columns: Requirement | Status | Finding — use Compliant, Partial, or Non-Compliant for Status) covering:
   - Section 5(1) - Itemized Notice in English and Specified Regional Languages (Eighth Schedule)
   - Section 5(1)(a) - Description of Personal Data and Purpose of Processing
   - Section 5(1)(b) - Manner of Exercising Rights (Correction, Erasure, Grievance Redressal)
   - Section 5(1)(c) - Manner of Making a Complaint to the Data Protection Board of India
   - Section 6(4) - Free, Specific, Informed, Unconditional & Easy Consent Withdrawal Mechanism
   - Rule 3 - Standalone Clear & Plain Language Notice Requirements
3. Top 3 Critical Red Flags (with exact Section/Rule citations)
4. Suggested Rewrite (rewriting the weakest clause to make it DPDP Rule 3 compliant)

Privacy Policy to audit:
{policy_text}
"""
    model = genai.GenerativeModel(MODEL_NAME)
    response = model.generate_content(prompt)
    return response.text

# -----------------------------
# App UI
# -----------------------------
st.title("⚖️ DPDPA Rule 3 Notice & Privacy Policy Auditor")
st.caption("Automated gap-check against Section 5 & Rule 3 of India's DPDP Act & DPDP Rules, 2025.")

col1, col2 = st.columns([1, 1.15], gap="large")

with col1:
    st.subheader("1. Provide the Notice or Policy")
    input_method = st.radio("Choose input method:", ["Paste Text", "Upload PDF"], horizontal=True)

    policy_text = ""
    if input_method == "Paste Text":
        policy_text = st.text_area("Paste the Privacy Policy text below:", height=300, placeholder="Paste your privacy policy here...")
    else:
        uploaded_file = st.file_uploader("Upload a PDF privacy policy", type=["pdf"])
        if uploaded_file is not None:
            policy_text = extract_text_from_pdf(uploaded_file)
            st.success(f"Extracted {len(policy_text)} characters from PDF.")

    if st.button("Run DPDP Rule 3 Audit", type="primary", use_container_width=True):
        if not policy_text.strip():
            st.warning("Please paste a privacy policy or upload a PDF first.")
        else:
            with st.spinner("Auditing against Section 5, Section 6(4) & Rule 3..."):
                try:
                    report = run_audit(policy_text)
                    st.session_state["audit_report"] = report
                    st.session_state["audit_pdf"] = create_pdf(report)
                except Exception as e:
                    st.error(f"Audit failed: {e}")

with col2:
    st.subheader("2. Audit Report")
    if "audit_report" in st.session_state:
        full_report = st.session_state["audit_report"]
        # Free "trailer": first ~450 characters (Score + top of table)
        preview_text = full_report[:450] + "\n\n---\n*...full scorecard, Top 3 Red Flags, Suggested Rewrite & PDF Report are locked.*"

        unlock_input = st.text_input("Have an unlock code?", type="password", placeholder="Enter code received after payment")
        is_unlocked = (unlock_input == st.secrets.get("UNLOCK_CODE", "") and unlock_input != "")

        if is_unlocked:
            st.success("Full Audit Unlocked!")
            st.markdown(full_report)
            if "audit_pdf" in st.session_state:
                st.download_button(
                    label="Download Full Audit Report (PDF)",
                    data=st.session_state["audit_pdf"],
                    file_name="dpdpa_rule3_audit.pdf",
                    mime="application/pdf",
                    use_container_width=True
                )
        else:
            st.markdown(preview_text)
            st.info("Unlock the full report, Section/Rule citations, Suggested Rewrite, and downloadable PDF.")

            with st.popover("Pay ₹199 to Unlock Full Report", use_container_width=True):
                st.markdown("### Scan to Pay ₹199")
                if os.path.exists("qr.png.jpeg"):
                    st.image("qr.png.jpeg", caption="Scan with GPay, PhonePe, Paytm, or any UPI app", width=260)
                else:
                    st.warning("Upload `qr.png.jpeg` to your GitHub repo to display your QR code here.")
                st.markdown(
                    "**How to unlock:**\n"
                    "1. Scan and pay **₹199** using any UPI app.\n"
                    "2. Share the payment screenshot on **[LinkedIn DM](https://www.linkedin.com/in/suyash-agre-846b6334a/)** or email **agresuyash27@gmail.com**.\n"
                    "3. Enter the unlock code you receive in the box above to view & download your full PDF."
                )
    elif "audit_report" not in st.session_state:
        st.info("Paste a policy or upload a PDF on the left, then click Run DPDP Rule 3 Audit.")

# -----------------------------
# Footer Attribution
# -----------------------------
st.divider()
st.caption("Built by **Suyash Sunil Agre** · Data Privacy & DPDPA Compliance · [Connect on LinkedIn](https://www.linkedin.com/in/suyash-agre-846b6334a/)")
