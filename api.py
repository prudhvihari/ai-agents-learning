from fastapi import FastAPI,HTTPException
from pydantic import BaseModel

from first_gemini_call import run_agent

app = FastAPI()

class AskRequest(BaseModel):
    question : str

@app.post("/ask")
def ask_agent(request : AskRequest):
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