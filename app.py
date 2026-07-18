import streamlit as st

from email_generator import (
    extract_job,
    load_portfolio,
    retrieve_links,
    generate_email,
)

# ---------------------------------------------------
# PAGE CONFIG
# ---------------------------------------------------

st.set_page_config(
    page_title="AI Cold Email Generator",
    page_icon="📧",
    layout="centered",
)

# ---------------------------------------------------
# HEADER
# ---------------------------------------------------

st.title("📧 AI Cold Email Generator")
st.markdown(
    """
Generate personalized cold emails from a job posting.

### Required:
- Company Name
- Business Development Executive (BDE) Name
- Job Posting URL
- Portfolio CSV
"""
)

# ---------------------------------------------------
# USER INPUTS
# ---------------------------------------------------

company_name = st.text_input(
    "🏢 Company Name",
    placeholder="Example: OpenAI Solutions Pvt Ltd",
)

bde_name = st.text_input(
    "👤 Business Development Executive",
    placeholder="Example: John Smith",
)

job_url = st.text_input(
    "🔗 Job Posting URL",
    placeholder="https://company.com/careers/job-id",
)

portfolio_file = st.file_uploader(
    "📂 Upload Portfolio CSV",
    type=["csv"],
    help="CSV must contain 'Techstack' and 'Links' columns.",
)

# ---------------------------------------------------
# GENERATE BUTTON
# ---------------------------------------------------

if st.button("🚀 Generate Cold Email", use_container_width=True):

    # Input validation
    if not company_name.strip():
        st.error("Please enter your Company Name.")

    elif not bde_name.strip():
        st.error("Please enter the Business Development Executive's name.")

    elif not job_url.strip():
        st.error("Please enter the Job Posting URL.")

    elif portfolio_file is None:
        st.error("Please upload your portfolio CSV.")

    else:

        try:

            with st.spinner("Analyzing job posting..."):

                # Extract Job Details
                job = extract_job(job_url)

                # Load Portfolio
                collection = load_portfolio(portfolio_file)

                # Retrieve Relevant Links
                links = retrieve_links(collection, job)

                # Generate Email
                email = generate_email(
                    job=job,
                    links=links,
                    company_name=company_name,
                    bde_name=bde_name,
                )

            st.success("✅ Cold Email Generated Successfully!")

            st.subheader("Generated Email")

            st.text_area(
                label="",
                value=email,
                height=350,
            )

            st.download_button(
                label="📥 Download Email",
                data=email,
                file_name="cold_email.txt",
                mime="text/plain",
                use_container_width=True,
            )

        except Exception as e:

            st.error(f"Error: {e}")