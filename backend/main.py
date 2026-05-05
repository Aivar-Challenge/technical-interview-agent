import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from dotenv import load_dotenv

load_dotenv()

from core.question_generator import generate_questions
from core.interviewer_agent import get_next_response
from core.evaluator import generate_evaluation


app = FastAPI(title="Technical Interview Agent API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------- Models ----------------

class GenerateQuestionsRequest(BaseModel):
    job_description: str
    candidate_resume: str

class QuestionInfo(BaseModel):
    id: str
    question: str
    expected_signals: List[str]
    topic: str

class GenerateQuestionsResponse(BaseModel):
    questions: List[QuestionInfo]

class ChatMessage(BaseModel):
    role: str # "interviewer" or "candidate"
    content: str

class ChatRequest(BaseModel):
    question_set: List[QuestionInfo]
    transcript: List[ChatMessage]
    latest_candidate_response: str
    current_question_id: Optional[str] = None

class ChatResponse(BaseModel):
    next_message: str
    action: str # "ask_followup", "next_question", "clarify", "conclude"
    new_question_id: Optional[str] = None

class EvaluateRequest(BaseModel):
    job_description: str
    question_set: List[QuestionInfo]
    transcript: List[ChatMessage]

class EvaluateResponse(BaseModel):
    markdown_report: str
    scores: Dict[str, int] # e.g., {"technical_depth": 4, "communication": 5}

# ---------------- Endpoints ----------------

@app.post("/api/generate-questions", response_model=GenerateQuestionsResponse)
async def api_generate_questions(req: GenerateQuestionsRequest):
    try:
        questions = await generate_questions(req.job_description, req.candidate_resume)
        return GenerateQuestionsResponse(questions=questions)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/chat", response_model=ChatResponse)
async def api_chat(req: ChatRequest):
    try:
        response = await get_next_response(
            req.question_set,
            req.transcript,
            req.latest_candidate_response,
            req.current_question_id
        )
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/evaluate", response_model=EvaluateResponse)
async def api_evaluate(req: EvaluateRequest):
    try:
        report = await generate_evaluation(
            req.job_description,
            req.question_set,
            req.transcript
        )
        return report
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
