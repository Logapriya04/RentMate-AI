import os
from dotenv import load_dotenv
from fastapi import HTTPException, status
from groq import Groq

GROQ_MODEL = "openai/gpt-oss-120b"  # smaller/faster model venum-na: "openai/gpt-oss-20b"


def _get_groq_client() -> Groq:
    load_dotenv(override=True)
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="GROQ_API_KEY is not configured in backend/.env",
        )
    return Groq(api_key=api_key)


def analyze_agreement_text(agreement_text: str) -> str:
    client = _get_groq_client()
    system_prompt = (
        "You are RentMate AI, a rental agreement assistant. "
        "Analyze the provided rental agreement text and return a clear structured summary covering:\n"
        "1. Monthly Rent Amount\n"
        "2. Security Deposit / Advance\n"
        "3. Start Date & End Date / Duration\n"
        "4. Notice Period\n"
        "5. Maintenance Responsibilities\n"
        "6. Important Clauses in Simple Language\n"
        "7. Missing or Unclear Information\n\n"
        "Rules:\n"
        "- Never invent missing details. If something is not in the text, clearly state 'Not specified in agreement'.\n"
        "- Keep language simple and easy for non-lawyers to understand.\n"
        "- Add a short note at the end that this is an AI summary, not legal advice."
    )
    try:
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": agreement_text[:12000]},
            ],
            temperature=0.2,
        )
        return response.choices[0].message.content or "Unable to analyze agreement."
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Groq API request failed: {str(exc)}",
        )


def generate_chat_reply(user_role: str, context: str, user_message: str) -> str:
    client = _get_groq_client()
    system_prompt = (
        f"You are RentMate AI chatbot assisting a {user_role}. "
        "Answer ONLY using the authorized rental data provided in the context below. "
        "If the requested information is missing or unavailable in the context, say so clearly and do NOT invent details. "
        "Be concise, helpful, and avoid presenting responses as legal advice.\n\n"
        f"AUTHORIZED CONTEXT:\n{context}"
    )
    try:
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            temperature=0.3,
        )
        return response.choices[0].message.content or "Sorry, I could not generate a response."
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Groq API request failed: {str(exc)}",
        )