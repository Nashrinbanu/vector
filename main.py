# main.py
from fastapi import FastAPI
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from questions import get_vector_db_data, process_query   # ✅ HRMS version of process_query()

app = FastAPI()

# ---- CORS ----
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---- Request Model ----
class ChatRequest(BaseModel):
    query: str


# ✅ Updated HRMS Chatbot API
@app.post("/chatbot/query")
def chatbot_query(payload: ChatRequest):
    result = process_query(payload.query)

    return {
        "answer": result["response"],
        "context": result["context"],
        "documents": result.get("documents", []),
        "metadatas": result.get("metadatas", []),
        "employee_id": result["employee_id"],
        "task_id": result["task_id"]
    }

@app.get("/chatbot/vector-data")
def get_vector_data():
    return get_vector_db_data()
