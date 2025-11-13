# import os
# import mysql.connector

# # MySQL connection
# conn = mysql.connector.connect(
#     host="localhost",
#     user="root",
#     password="Admin",
#     database="vector"
# )
# cursor = conn.cursor()

# # Create table if not exists
# cursor.execute("""
# CREATE TABLE IF NOT EXISTS vegetable_info (
#     id INT AUTO_INCREMENT PRIMARY KEY,
#     file_path VARCHAR(500)
# )
# """)

# DATA_PATH = r"data"  # Folder containing PDFs

# for filename in os.listdir(DATA_PATH):
#     if filename.endswith(".pdf"):
#         pdf_path = os.path.join(DATA_PATH, filename)

#         # Insert PDF path into MySQL
#         cursor.execute(
#             "INSERT INTO vegetable_info (file_path) VALUES (%s)",
#             (pdf_path,)
#         )
#         print(f"Inserted path for {filename} into MySQL")

# conn.commit()
# cursor.close()
# conn.close()
# print("All PDF paths inserted into MySQL")
