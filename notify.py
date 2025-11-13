# filename: task_scheduler_ai.py
from fastapi import FastAPI
from pydantic import BaseModel
from transformers import AutoModelForCausalLM, AutoTokenizer
import torch
import random

app = FastAPI()

# ✅ Load distilled lightweight model (for reasoning)
MODEL_NAME = "distilgpt2"
tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
model = AutoModelForCausalLM.from_pretrained(MODEL_NAME)

# In-memory database
tasks = [
    {"id": 1, "task": "Write project proposal", "status": "completed"},
    {"id": 2, "task": "Design project wireframe", "status": "pending"},
]

class TaskInput(BaseModel):
    task_id: int
    status: str

@app.post("/update-task/")
def update_task(input_data: TaskInput):
    # Find task
    task = next((t for t in tasks if t["id"] == input_data.task_id), None)
    if not task:
        return {"error": "Task not found"}

    # Update status
    task["status"] = input_data.status

    # If completed → generate next task
    if input_data.status == "completed":
        next_task = generate_next_task(task["task"])
        tasks.append({
            "id": len(tasks) + 1,
            "task": next_task,
            "status": "scheduled"
        })
        return {"message": "Task completed and next task scheduled", "next_task": next_task}

    return {"message": "Task updated", "task": task}


def generate_next_task(completed_task):
    """
    Generate the next relevant task using a distilled AI model.
    """
    prompt = f"The user completed the task: '{completed_task}'. What should be the next logical task in this project?"

    inputs = tokenizer.encode(prompt, return_tensors="pt")
    outputs = model.generate(
        inputs,
        max_length=60,
        temperature=0.8,
        top_p=0.9,
        do_sample=True,
        num_return_sequences=1,
    )

    ai_output = tokenizer.decode(outputs[0], skip_special_tokens=True)
    # Simple cleaning
    next_task = ai_output.replace(prompt, "").strip()
    if not next_task:
        next_task = random.choice([
            "Review completed work",
            "Schedule feedback meeting",
            "Prepare project documentation"
        ])
    return next_task


@app.get("/tasks/")
def get_tasks():
    return {"tasks": tasks}
