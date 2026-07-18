import json
import uuid

import chromadb
import pandas as pd
from dotenv import load_dotenv
from langchain_community.document_loaders import WebBaseLoader
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_groq import ChatGroq

load_dotenv()

# ---------------------------------------------------
# LLM
# ---------------------------------------------------

llm = ChatGroq(
    model="llama-3.3-70b-versatile",
    temperature=0,
    max_tokens=None,
)

# ---------------------------------------------------
# PROMPTS
# ---------------------------------------------------
extract_prompt = PromptTemplate.from_template(
    """
### SCRAPED CAREERS PAGE

{page_data}

### TASK

You are an expert HR and recruitment analyst.

Analyze the careers page and extract ONLY the information related to the job posting.

### REQUIRED FIELDS

- role
- experience
- skills
- description

### REQUIREMENTS

- role: Exact job title.
- experience: Required experience. If not mentioned, return "Not specified".
- skills: Return ONLY technical and professional skills as a JSON list of strings.
- description: Summarize the job responsibilities and expectations in 3-5 concise sentences.
- Ignore navigation bars, headers, footers, advertisements, privacy policies, and unrelated website content.
- Do not invent any information.
- If multiple jobs exist, extract only the primary or first complete job posting.

### RESPONSE RULES

- Return ONLY a valid JSON object.
- Do NOT use markdown.
- Do NOT include explanations or additional text.

### OUTPUT

{{
    "role": "...",
    "experience": "...",
    "skills": [
        "...",
        "..."
    ],
    "description": "..."
}}
"""
)

email_prompt = PromptTemplate.from_template(
    """
### COMPANY INFORMATION

Company Name:
{company_name}

Business Development Executive:
{bde_name}

### JOB DETAILS

{job_description}

### RELEVANT PORTFOLIO

{link_list}

### TASK

You are {bde_name}, a Business Development Executive at {company_name}.

Write a professional and personalized cold email to the hiring manager regarding the above job opportunity.

### EMAIL REQUIREMENTS

- Begin with a professional greeting.
- Introduce yourself and {company_name}.
- Demonstrate an understanding of the client's hiring requirements.
- Explain briefly how your company can help meet those requirements.
- Mention ONLY the portfolio links provided above as examples of relevant work.
- Keep the tone professional, confident, and conversational.
- Keep the email between 150 and 250 words.
- End with a clear call-to-action requesting a short discussion or meeting.
- Close professionally using {bde_name} and {company_name}.

### IMPORTANT

- Do NOT invent projects, technologies, or services.
- Do NOT mention portfolio links that are not provided.
- Do NOT use marketing buzzwords or exaggerated claims.
- Do NOT include any preamble or explanations.

### EMAIL
"""
)

# ---------------------------------------------------
# FUNCTIONS
# ---------------------------------------------------


def extract_job(url: str) -> dict:
    """
    Scrape a job page and extract job details.
    """

    loader = WebBaseLoader(url)

    page_data = loader.load().pop().page_content

    chain = extract_prompt | llm

    response = chain.invoke(
        {
            "page_data": page_data
        }
    )

    parser = JsonOutputParser()

    return parser.parse(response.content)


def load_portfolio(uploaded_file):
    """
    Load the uploaded CSV into ChromaDB.

    Required columns:
    - Techstack
    - Links
    """

    df = pd.read_csv(uploaded_file)

    required_columns = {"Techstack", "Links"}

    if not required_columns.issubset(df.columns):
        raise ValueError(
            "CSV must contain 'Techstack' and 'Links' columns."
        )

    client = chromadb.Client()

    collection = client.create_collection(
        name=str(uuid.uuid4())
    )

    for _, row in df.iterrows():

        collection.add(
            documents=[str(row["Techstack"])],
            metadatas=[
                {
                    "link": str(row["Links"])
                }
            ],
            ids=[str(uuid.uuid4())],
        )

    return collection


def retrieve_links(collection, job: dict, n_results: int = 2):
    """
    Retrieve the most relevant portfolio links based on job skills.
    """

    skills = job.get("skills", [])

    if isinstance(skills, list):
        query = ", ".join(skills)
    else:
        query = str(skills)

    results = collection.query(
        query_texts=[query],
        n_results=n_results,
    )

    links = [
        item["link"]
        for item in results["metadatas"][0]
    ]

    return links


def generate_email(
    job: dict,
    links: list,
    company_name: str,
    bde_name: str,
):
    """
    Generate a personalized cold email.
    """

    chain = email_prompt | llm

    response = chain.invoke(
        {
            "job_description": json.dumps(job, indent=2),
            "link_list": "\n".join(links),
            "company_name": company_name,
            "bde_name": bde_name,
        }
    )

    return response.content