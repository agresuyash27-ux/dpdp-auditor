import re
import streamlit as st
from google import genai
from pypdf import PdfReader
from fpdf import FPDF

st.set_page_config(page_title="DPDPA Rule 3 Auditor", page_icon="⚖️", layout="wide")

st.title("⚖️ DPDPA Rule 3 Notice & Privacy Policy Auditor")
st.caption("Automated gap-check against Section 5 & Rule 3 of India's DPDP Act & DPDP Rules, 2025.")

# Read the hidden key from Streamlit Secrets automatically
try:
    api_key = st.secrets["GEMINI_API_KEY"]
except Exception:
    api_key = None

if not api_key:
    st.error("App is missing GEMINI_API_KEY in Streamlit Secrets. Please configure it in Settings → Secrets.")
    st.stop()

col1, col2 = st.columns(2)

with col1:
    st.subheader("1. Provide the Notice or Policy")
    input_method = st.radio("Choose input method:", ["Paste Text", "Upload PDF"], horizontal=True)
    policy_text = ""

    if input_method == "Paste Text":
        policy_text = st.text_area("Paste the Privacy Policy text below:", height=300)
    else:
        uploaded_file = st.file_uploader("Upload PDF", type=["pdf"])
        if uploaded_file is not None:
            reader = PdfReader(uploaded_file)
            policy_text = "\n".join(page.extract_text() or "" for page in reader.pages)
            st.success(f"Extracted {len(policy_text)} characters.")

    run_audit = st.button("Run DPDP Rule 3 Audit", type="primary", use_container_width=True)

SYSTEM_PROMPT = """
You are a senior Indian data privacy lawyer specializing in the DPDP Act, 2023 and DPDP Rules, 2025.
Audit the provided privacy policy strictly against Section 5, Section 6(4), and Rule 3.
Provide:
1. Overall Compliance Score (0-100)
2. Compliance Scorecard Table (Requirement | Status | Finding)
3. Top 3 Critical Red Flags (quoting weak phrases and citing the exact Section/Rule)
4. Suggested Rewrite fixing the worst gap.
End with a one-line reminder that this is an automated screening tool, not formal legal advice.
Do not use HTML tags like <br> or LaTeX math symbols like $ anywhere in the output. Refer to the notified DPDP Rules, 2025 (not "draft").
"""

def clean_line(text):
    text = text.replace("$", "").replace("**", "").replace("*", "")
    text = (
        text.replace("—", "-")
        .replace("–", "-")
        .replace("“", '"')
        .replace("”", '"')
        .replace("’", "'")
        .replace("‘", "'")
        .replace("✅", "")
        .replace("❌", "")
        .replace("⚠️", "")
    )
    return text.encode("latin-1", "replace").decode("latin-1").strip()

def create_pdf(report_text):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)
    usable_width = pdf.w - pdf.l_margin - pdf.r_margin

    # Title Banner
    pdf.set_font("Helvetica", "B", 15)
    pdf.cell(usable_width, 10, "DPDPA Rule 3 Notice & Privacy Policy Audit Report", new_x="LMARGIN", new_y="NEXT")
    pdf.set_draw_color(180, 180, 180)
    pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
    pdf.ln(5)

    lines = report_text.splitlines()
    table_rows = []

    def flush_table():
        if not table_rows:
            return
        pdf.set_x(pdf.l_margin)
        if len(table_rows[0]) == 3 and all(len(r) == 3 for r in table_rows):
            with pdf.table(
                col_widths=(55, 35, 100),
                text_align=("LEFT", "CENTER", "LEFT"),
                line_height=5.5,
                padding=2,
            ) as table:
                for r_idx, row_data in enumerate(table_rows):
                    row = table.row()
                    if r_idx == 0:
                        pdf.set_font("Helvetica", "B", 9.5)
                        pdf.set_fill_color(230, 235, 245)
                    else:
                        pdf.set_font("Helvetica", "", 9)
                        pdf.set_fill_color(255, 255, 255)
                    for cell_text in row_data:
                        row.cell(cell_text)
        else:
            pdf.set_font("Helvetica", "", 9)
            for row_data in table_rows:
                pdf.set_x(pdf.l_margin)
                pdf.multi_cell(usable_width, 5.5, " | ".join(row_data))
        pdf.ln(4)
        pdf.set_x(pdf.l_margin)
        table_rows.clear()

    for raw_line in lines:
        stripped = raw_line.strip()

        if stripped.startswith("|") and stripped.endswith("|"):
            if re.match(r"^\|[\s:\-\|]+\|$", stripped):
                continue
            cells = [clean_line(c) for c in stripped.strip("|").split("|")]
            if cells:
                table_rows.append(cells)
            continue
        else:
            flush_table()

        if not stripped:
            pdf.ln(2)
            continue

        pdf.set_x(pdf.l_margin)
        if stripped.startswith("#"):
            heading_text = clean_line(stripped.lstrip("#").strip())
            pdf.ln(2)
            pdf.set_x(pdf.l_margin)
            pdf.set_font("Helvetica", "B", 11.5)
            pdf.multi_cell(usable_width, 7, heading_text)
            pdf.ln(1)
        elif stripped.startswith("* ") or stripped.startswith("- "):
            bullet_text = clean_line(stripped[2:])
            pdf.set_font("Helvetica", "", 9.5)
            pdf.multi_cell(usable_width, 5.5, f"  - {bullet_text}")
        else:
            pdf.set_font("Helvetica", "", 9.5)
            pdf.multi_cell(usable_width, 5.5, clean_line(stripped))

    flush_table()
    pdf.ln(6)
    pdf.set_font("Helvetica", "I", 8.5)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(usable_width, 6, "Built by Suyash Sunil Agre | Automated DPDPA Rule 3 Screening Tool", align="C")
    return bytes(pdf.output())

with col2:
    st.subheader("2. Audit Report")
    if run_audit:
        if len(policy_text.strip()) < 30:
            st.warning("Please paste a privacy policy or upload a PDF first.")
        else:
            with st.spinner("Auditing against DPDP Act & Rule 3..."):
                try:
                    client = genai.Client(api_key=api_key)
                    response = client.models.generate_content(
                        model="gemini-3.5-flash-lite",
                        contents=f"{SYSTEM_PROMPT}\n\n--- POLICY TEXT ---\n{policy_text[:30000]}"
                    )
                    clean_output = response.text.replace("<br>", " - ").replace("<br/>", " - ").replace("$", "")
                    st.session_state["audit_report"] = clean_output
                    st.session_state["audit_pdf"] = create_pdf(clean_output)
                except Exception as e:
                    st.error(f"Error: {e}")

    if "audit_report" in st.session_state:
        st.markdown(st.session_state["audit_report"])
    if "audit_pdf" in st.session_state:
        st.download_button(
            label="Download Audit Report (PDF)",
            data=st.session_state["audit_pdf"],
            file_name="dpdpa_rule3_audit.pdf",
            mime="application/pdf",
            use_container_width=True
        )
    elif "audit_report" not in st.session_state:
        st.info("Paste a policy or upload a PDF on the left, then click Run DPDP Rule 3 Audit.")

st.divider()
st.caption("Built by **Suyash Sunil Agre** · Data Privacy & DPDPA Compliance · [Connect on LinkedIn](https://www.linkedin.com/in/suyash-agre-846b6334a/)")
