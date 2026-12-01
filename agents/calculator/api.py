import os
import secrets
from fastapi import FastAPI,HTTPException,Header
from pydantic import BaseModel

from agents.calculator.first_gemini_call import run_agent

app = FastAPI()

class AskRequest(BaseModel):
    question : str

@app.post("/ask")
def ask_agent(
    request : AskRequest,
    x_api_key : str = Header(...),
            ):

    
    expected_key = os.getenv("APP_ACCESS_KEY")

    if not expected_key:
        raise HTTPException(
            status_code=503,
            detail="API access key is not configured.",
        )  
    
    if not secrets.compare_digest(x_api_key, expected_key):
        raise HTTPException(
            status_code=401,
            detail="Invalid API key.",
        )

    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code = 422,
            detail = "question must contain text.",
        )
    
    try:
        answer = run_agent(question)
    except ZeroDivisionError:
        raise HTTPException(
            status_code = 422,
            detail = "cannot divide by zero.",
    )

    return {"answer": answer}

@app.get("/health")
def health_check():
    return {"status": "Ok"}