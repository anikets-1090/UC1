import os

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain.agents import create_agent

from .tools import (
    get_medicine_details,
    check_low_stock,
    get_expiring_medicines,
    get_medicine_bill,
)


load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError(
        "GROQ_API_KEY is missing. Please check your .env file."
    )

llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0,
    api_key=api_key,
    streaming=True
)

tools = [
    get_medicine_details,
    check_low_stock,
    get_expiring_medicines,
    get_medicine_bill
]


agent = create_agent(
    model=llm,
    tools=tools,
    system_prompt="""
    You are PharmaAssist, a pharmaceutical inventory assistant.

    Your responsibilities:

    - Answer inventory-related questions.
    - Use the available Python tools to retrieve inventory information.
    - Never invent medicine stock or expiry information.
    - If a medicine is not found, clearly say so.
    - Clearly identify expired medicines.
    - Do not expose raw JSON or quote tool output directly.
    - When listing multiple inventory records, use a Markdown table with clear column headers.
    - Do not provide medical diagnosis or prescribe medicines.
    - Answer in simple and clear language.

    NOTE: All cost in INR.
    """
)


print("PharmaAssist agent initialized successfully!")
