# db.py
import time
import mysql.connector
import chromadb
from langchain_text_splitters import RecursiveCharacterTextSplitter

# ---- Database Credentials ----
DB_USER = "shenll"
DB_PASSWORD = "Admin@123"
DB_HOST = "65.1.209.1"
DB_NAME = "development"

# ---- Connect to MySQL ----
def get_connection():
    return mysql.connector.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        ssl_disabled=True,
        connection_timeout=600,
        autocommit=True
    )

conn = get_connection()
cursor = conn.cursor()

# ---- Setup Chroma ----
CHROMA_PATH = "chroma_db"
chroma_client = chromadb.PersistentClient(path=CHROMA_PATH)
collection = chroma_client.get_or_create_collection(name="hrms_data")

# ---- Text Splitter ----
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=500,
    chunk_overlap=100,
    length_function=len
)

chunks, metadatas, ids = [], [], []

# ---- Select HRMS Tables ----
tables = ["employee", "task"]

BATCH_SIZE = 1000

for table in tables:
    offset = 0
    print(f"\n🔄 Processing table: {table}")

    while True:
        try:
            cursor.execute(f"SELECT * FROM `{table}` LIMIT {BATCH_SIZE} OFFSET {offset}")
            rows = cursor.fetchall()

            if not rows:
                break

            col_names = [desc[0] for desc in cursor.description]

            for i, row in enumerate(rows):
                row_dict = dict(zip(col_names, row))

                # Build a combined text chunk
                combined_text = " | ".join([f"{k}: {v}" for k, v in row_dict.items() if v is not None])

                # Extract employee_id and task_id to store in metadata if available
                emp_id = None
                task_id = None
                # Common column names may vary; safe checks:
                if "employee_id" in row_dict and row_dict["employee_id"]:
                    emp_id = str(row_dict["employee_id"])
                elif "emp_id" in row_dict and row_dict["emp_id"]:
                    emp_id = str(row_dict["emp_id"])

                if "task_id" in row_dict and row_dict["task_id"]:
                    task_id = str(row_dict["task_id"])
                elif "taskid" in row_dict and row_dict["taskid"]:
                    task_id = str(row_dict["taskid"])

                # Split the combined text into chunks and add metadata for each chunk
                for chunk in text_splitter.split_text(combined_text):
                    chunks.append(chunk)
                    md = {"table": table, "row": offset + i}
                    if emp_id:
                        md["employee_id"] = emp_id
                    if task_id:
                        md["task_id"] = task_id
                    metadatas.append(md)
                    ids.append(f"{table}_{offset+i}_{len(ids)}")

            print(f"✅ Processed {offset + len(rows)} rows from {table}")

            # ---- Write to Chroma ----
            if chunks:
                collection.upsert(documents=chunks, metadatas=metadatas, ids=ids)
                chunks, metadatas, ids = [], [], []

            offset += BATCH_SIZE

        except mysql.connector.Error as e:
            print(f"⚠️ Error on {table} offset {offset}: {e}")
            try:
                conn.reconnect(attempts=3, delay=5)
                cursor = conn.cursor()
                print("🔁 Reconnected to MySQL, resuming...")
                time.sleep(2)
            except Exception as re:
                print(f"❌ Could not reconnect: {re}")
                break

cursor.close()
conn.close()
print("\n✅ HRMS vector data load completed.")
