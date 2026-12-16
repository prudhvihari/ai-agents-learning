import os
import secrets
from fastapi import FastAPI,HTTPException,Header
from pydantic import BaseModel

from agents.calculator.first_gemini_call import run_agent
from agents.calculator.memory_store import (
    get_history,
    save_history,
    delete_session,
)

app = FastAPI()
# conversation_histories: dict[str, list] = {}

class AskRequest(BaseModel):
    question: str
    session_id: str | None = None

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
        session_id = request.session_id or secrets.token_urlsafe(16)
        history = get_history(session_id)
        answer = run_agent(question, history)
        save_history(session_id, history)
    except ZeroDivisionError:
        raise HTTPException(
            status_code = 422,
            detail = "cannot divide by zero.",
    )

    return {"session_id": session_id, "answer": answer}

@app.delete("/sessions/{session_id}")
def clear_session(session_id: str, x_api_key: str = Header(...)):
    expected_key = os.getenv("APP_ACCESS_KEY")

    if not expected_key or not secrets.compare_digest(x_api_key, expected_key):
        raise HTTPException(status_code=401, detail="Invalid API key.")

    # if session_id not in conversation_histories:
    #     raise HTTPException(status_code=404, detail="Session not found.")

    # del conversation_histories[session_id]
    # return {"message": "Session history cleared.", "session_id": session_id}

    if not delete_session(session_id):
        raise HTTPException(status_code=404, detail="Session not found.")
    return {
    "message": "Session history cleared.",
    "session_id": session_id,
}

@app.get("/health")
def health_check():
    return {"status": "Ok"}