# questions.py
from sentence_transformers import SentenceTransformer
import chromadb
import g4f
from g4f.models import gpt_35_turbo
import re
from typing import List, Dict, Any

# ---- Embedding Model ----
embedder = SentenceTransformer("all-MiniLM-L6-v2")

# ---- Chroma Setup ----
CHROMA_PATH = "chroma_db"
chroma_client = chromadb.PersistentClient(path=CHROMA_PATH)
collection = chroma_client.get_or_create_collection(name="hrms_data")

# ---- HRMS System Prompt ----
SYSTEM_PROMPT = """
You are an HRMS assistant. You provide accurate information about:
- Employees
- Tasks
- Attendance
- Leave status
- Departments
- Roles & permissions
- Work reports
- General HR operations

Rules:
- Use ONLY the context provided.
- If information is missing, clearly say it is not found.
- Provide structured, easy-to-read responses.
- Do NOT invent any data not present in the context.
"""

# ---- g4f Settings ----
g4f.logging = False
g4f.check_version = False


def _flatten_chroma_documents(raw_docs):
    """
    Flatten Chroma documents result into a single list of strings.
    Chroma may return nested lists depending on query shape.
    """
    flat = []
    for d in raw_docs:
        if isinstance(d, list):
            for item in d:
                if isinstance(item, str):
                    flat.append(item)
        elif isinstance(d, str):
            flat.append(d)
    return flat


def get_vector_db_data() -> Dict[str, Any]:
    """
    Return everything stored in the Chroma collection (useful for debugging).
    Flatten nested lists to make inspection easier.
    """
    results = collection.get()
    raw_docs = results.get("documents", [])
    flat_docs = _flatten_chroma_documents(raw_docs)
    raw_meta = results.get("metadatas", [])
    # flatten metadatas similarly (some elements may be lists)
    flat_meta = []
    for m in raw_meta:
        if isinstance(m, list):
            flat_meta.extend(m)
        elif m is None:
            continue
        else:
            flat_meta.append(m)

    return {
        "ids": results.get("ids", []),
        "documents": flat_docs,
        "metadatas": flat_meta
    }


def _substring_scan_all_docs(needles: List[str]) -> Dict[str, Any]:
    """
    Fallback: scan all documents in the collection and return those that contain any needle.
    """
    found_docs = []
    found_metas = []
    all_data = collection.get()
    raw_docs = all_data.get("documents", [])
    raw_metas = all_data.get("metadatas", [])

    flat_docs = _flatten_chroma_documents(raw_docs)

    # flatten metadatas to align positions (best-effort)
    flat_metas = []
    for m in raw_metas:
        if isinstance(m, list):
            flat_metas.extend(m)
        elif m is None:
            continue
        else:
            flat_metas.append(m)

    for i, doc in enumerate(flat_docs):
        if not isinstance(doc, str):
            continue
        low = doc.lower()
        for needle in needles:
            if not needle:
                continue
            if needle.lower() in low:
                found_docs.append(doc)
                meta = flat_metas[i] if i < len(flat_metas) else {"table": None, "row": None}
                found_metas.append(meta)
                break

    return {"documents": found_docs, "metadatas": found_metas}


def process_query(user_query: str) -> Dict[str, Any]:
    """
    Accepts any user query string, runs:
      1) metadata-filtered query (exact employee_id/task_id)
      2) embedding query (few variants)
      3) substring-scan fallback across all docs
    Returns a dict with context, documents, metadatas, response, employee_id, task_id
    """

    user_query = user_query.strip()
    # 1) Extract alphanumeric employee_id & task_id early (supports STS001, TSK022, etc.)
    emp_match = re.search(r"(?:employee_id|employee)\s*[:\s]?\s*([A-Za-z0-9\-_]+)", user_query, re.IGNORECASE)
    employee_id = emp_match.group(1) if emp_match else None

    task_match = re.search(r"(?:task_id|task)\s*[:\s]?\s*([A-Za-z0-9\-_]+)", user_query, re.IGNORECASE)
    task_id = task_match.group(1) if task_match else None

    matched_docs = []
    matched_metas = []

    # 2) If we have employee_id or task_id, try metadata filter first (exact, reliable)
    try:
        if employee_id:
            res = collection.query(where={"employee_id": employee_id}, n_results=20)
            docs = _flatten_chroma_documents(res.get("documents", []))
            metas = []
            for m in res.get("metadatas", []):
                if isinstance(m, list):
                    metas.extend(m)
                elif m is None:
                    continue
                else:
                    metas.append(m)
            if docs:
                matched_docs = docs
                matched_metas = metas

        if not matched_docs and task_id:
            res = collection.query(where={"task_id": task_id}, n_results=20)
            docs = _flatten_chroma_documents(res.get("documents", []))
            metas = []
            for m in res.get("metadatas", []):
                if isinstance(m, list):
                    metas.extend(m)
                elif m is None:
                    continue
                else:
                    metas.append(m)
            if docs:
                matched_docs = docs
                matched_metas = metas
    except Exception:
        # Some Chroma installs might not support where filters exactly as shown;
        # silently continue to embedding search + substring fallback
        pass

    # 3) If metadata didn't return anything, try embedding search with variants
    if not matched_docs:
        candidates = [user_query]
        if employee_id:
            candidates.insert(0, f"employee_id: {employee_id}")
        if task_id:
            candidates.insert(0, f"task_id: {task_id}")

        for q in candidates:
            try:
                emb = embedder.encode(q).tolist()
                res = collection.query(query_embeddings=[emb], n_results=6)
                docs = _flatten_chroma_documents(res.get("documents", []))
                if docs:
                    # collect metadatas aligned with returned docs if present
                    metas = []
                    raw_metas = res.get("metadatas", [])
                    for m in raw_metas:
                        if isinstance(m, list):
                            metas.extend(m)
                        elif m is None:
                            continue
                        else:
                            metas.append(m)
                    matched_docs = docs
                    matched_metas = metas
                    break
            except Exception:
                continue

    # 4) Substring-scan fallback across all docs (strong-signal: IDs, keywords)
    if not matched_docs:
        needles = []
        if employee_id:
            needles.append(employee_id)
        if task_id:
            needles.append(task_id)
        needles.append(user_query)
        tokens = [t for t in re.split(r"\W+", user_query) if len(t) > 3]
        needles.extend(tokens[:6])

        scan = _substring_scan_all_docs(needles)
        matched_docs = scan.get("documents", [])
        matched_metas = scan.get("metadatas", [])

    # 5) Prepare context (top few docs) and call LLM
    if matched_docs:
        # dedupe while keeping order
        seen = set()
        unique = []
        for d in matched_docs:
            if d not in seen:
                seen.add(d)
                unique.append(d)
        TOP_N = 6
        context_docs = unique[:TOP_N]
        context = "\n\n".join(context_docs)
    else:
        context_docs = []
        context = "No relevant HRMS context found."

    final_prompt = f"""
You are an HRMS assistant. Use the context below to answer the user's question.

Context:
{context}

User Question:
{user_query}

Instructions:
- If the context contains exact employee or task information, present it clearly.
- If no matching context is found, say "No matching HR data found."
- Do NOT invent information that is not present in the context.
"""

    try:
        response = g4f.ChatCompletion.create(
            model=gpt_35_turbo,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": final_prompt}
            ],
            stream=False
        )
        assistant_text = response if isinstance(response, str) else str(response)
        assistant_text = assistant_text.strip()
    except Exception as e:
        assistant_text = f"❌ Error while getting response from model: {e}"

    return {
        "context": context,
        # "documents": context_docs,
        # "metadatas": matched_metas,
        "response": assistant_text,
        "employee_id": employee_id,
        "task_id": task_id
    }


# CLI helper for quick debugging
if __name__ == "__main__":
    q = input("Enter your HRMS query:\n")
    out = process_query(q)
    print("\n--- Response ---\n")
    print(out["response"])
    print("\n--- Context documents (count) ---", len(out["documents"]))
    for i, d in enumerate(out["documents"]):
        print(f"\n--- doc {i} ---\n{d[:1000]}")
