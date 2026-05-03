# AutoSAR/app/agents.py
from groq import Groq
from app.rag import retrieve_law
import os
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))


# 🔹 Base LLM function
def run_llm(prompt):
    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[{"role": "user", "content": prompt}]
    )
    return response.choices[0].message.content


# 🔹 Graph Agent
def graph_agent(transaction):
    prompt = f"""
    You are a Financial Transaction Analyst.

    Analyze the following transaction:
    {transaction}

    Identify:
    - Fund movement pattern
    - Balance inconsistencies
    - Signs of structuring or layering

    Rules:
    - Use only given data
    - Do NOT assume missing values
    - Be concise and factual
    """

    return run_llm(prompt)


# 🔹 Compliance Agent (WITH RAG)
def compliance_agent(transaction):
    # Retrieve relevant AML laws
    law_context = retrieve_law(str(transaction))

    prompt = f"""
    You are an AML Compliance Officer.

    Transaction:
    {transaction}

    Relevant AML Laws:
    {law_context}

    STRICT RULES:
    - Use ONLY the provided AML laws
    - Do NOT hallucinate
    - Reference specific regulations (KYC, CDD, FATF if present)
    - Explain WHY the transaction is risky

    Output:
    - Legal violations
    - Referenced AML rules
    - Risk explanation
    """

    return run_llm(prompt)


# 🔹 Reporter Agent (FORCED RAG USAGE)
def reporter_agent(graph_analysis, compliance_analysis, fraud_prob):
    prompt = f"""
    You are a senior financial compliance officer generating a Suspicious Activity Report (SAR).

    Fraud Probability: {fraud_prob}

    Graph Analysis:
    {graph_analysis}

    Compliance Analysis (WITH AML LAWS):
    {compliance_analysis}

    Transaction Type Mapping:
      1 = PAYMENT
      2 = TRANSFER
      3 = CASH_OUT
      4 = DEBIT
      5 = CASH_IN

    STRICT INSTRUCTIONS:
    - MUST include AML/KYC/CDD legal references
    - MUST use compliance analysis content
    - DO NOT generate generic statements
    - DO NOT hallucinate missing data
    - If data missing → say "Not Available"
    - Do NOT assume patterns unless multiple transactions exist

    SAR FORMAT:

    1. Subject Information
    2. Transaction Summary (correctly interpret type)
    3. Suspicious Indicators (data-driven only)
    4. Regulatory Basis (MANDATORY – cite AML laws)
    5. Risk Level & Recommendation

    Ensure report is:
    - Accurate
    - Concise
    - Legally grounded
    """

    return run_llm(prompt)