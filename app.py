import streamlit as st
from google import genai
def create_pdf(report_text):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 10, "DPDPA Rule 3 Notice & Privacy Policy Audit Report", ln=True)
    pdf.ln(3)
    pdf.set_font("Helvetica", "", 10)
    # Clean characters that standard PDF fonts don't support (emojis, smart quotes, dashes)
    safe_text = (
        report_text.replace("—", "-")
        .replace("–", "-")
        .replace("“", '"')
        .replace("”", '"')
        .replace("’", "'")
        .replace("‘", "'")
        .encode("latin-1", "replace")
        .decode("latin-1")
    )
    pdf.multi_cell(0, 6, safe_text)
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
                    clean_output = response.text.replace("<br>", " - ").replace("<br/>", " - ")
                    st.markdown(clean_output)

                    pdf_bytes = create_pdf(clean_output)
                    st.download_button(
                        label="Download Audit Report (PDF)",
                        data=pdf_bytes,
                        file_name="dpdpa_rule3_audit.pdf",
                        mime="application/pdf",
                        use_container_width=True
                    )
                except Exception as e:
                    st.error(f"Error: {e}")
    else:
        st.info("Paste a policy or upload a PDF on the left, then click Run DPDP Rule 3 Audit.")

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
Do not use HTML tags like <br> anywhere in the output. Refer to the notified DPDP Rules, 2025 (not "draft").
"""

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
                    clean_output = response.text.replace("<br>", " - ").replace("<br/>", " - ")
                    st.markdown(clean_output)
                    st.download_button(
                        label="Download Audit Report (.txt)",
                        data=clean_output,
                        file_name="dpdpa_rule3_audit.txt",
                        mime="text/plain",
                        use_container_width=True
                    )
                except Exception as e:
                    st.error(f"Error: {e}")
    else:
        st.info("Paste a policy or upload a PDF on the left, then click Run DPDP Rule 3 Audit.")
