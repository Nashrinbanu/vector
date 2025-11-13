# import streamlit as st
# import questions  # your main.py containing process_query
# import datetime

# # --- Page Config ---
# st.set_page_config(
#     page_title="🏢 Property Admin Assistant",
#     page_icon="🏠",
#     layout="wide",
#     initial_sidebar_state="expanded"
# )

# # --- Custom CSS for styling ---
# st.markdown("""
#     <style>
#         .main-title {
#             font-size: 2.2rem;
#             color: #2E86C1;
#             text-align: center;
#             font-weight: 700;
#             margin-bottom: 0.5rem;
#         }
#         .sub-title {
#             text-align: center;
#             font-size: 1rem;
#             color: #5D6D7E;
#             margin-bottom: 2rem;
#         }
#         .stTextArea textarea {
#             border-radius: 10px;
#             border: 1.5px solid #D6DBDF;
#             padding: 10px;
#             font-size: 1rem;
#         }
#         .response-card {
#             background-color: #F9F9FB;
#             padding: 20px;
#             border-radius: 12px;
#             box-shadow: 0 2px 8px rgba(0,0,0,0.08);
#             margin-top: 1rem;
#         }
#         .info-badge {
#             background-color: #EAF2F8;
#             color: #1F618D;
#             padding: 6px 12px;
#             border-radius: 8px;
#             display: inline-block;
#             margin-top: 5px;
#         }
#         .sidebar .sidebar-content {
#             background-color: #F4F6F7;
#         }
#         .footer {
#             text-align: center;
#             color: #85929E;
#             margin-top: 2rem;
#             font-size: 0.9rem;
#         }
#     </style>
# """, unsafe_allow_html=True)

# # --- Header Section ---
# st.markdown("<h1 class='main-title'>🏢 Property Admin Assistant</h1>", unsafe_allow_html=True)
# st.markdown("<p class='sub-title'>Query and analyze property, flat, and land details using Chroma + Embeddings + g4f</p>", unsafe_allow_html=True)

# # --- Sidebar Settings ---
# with st.sidebar:
#     st.markdown("### Side Bar")
#     show_context = st.checkbox("📚 Show retrieved context", value=False)
#     show_raw_response = st.checkbox("🧩 Show raw assistant response", value=False)
#     max_results = st.number_input("🔢 Chroma results to fetch", value=3, min_value=1, max_value=10)

#     st.markdown("---")

# # --- Input Section ---
# query = st.text_area(
#     "💬 Enter your admin query",
#     height=140,
#     placeholder="Example: 'Give details for Flat 02' or 'Show similar flats in Block A'"
# )

# col1, col2 = st.columns([1, 1])
# with col1:
#     submit = st.button("🚀 Run Query", use_container_width=True, type="primary")
# with col2:
#     clear = st.button("🧹 Clear", use_container_width=True)

# if clear:
#     st.experimental_rerun()

# # --- Result Section ---
# if submit:
#     if not query.strip():
#         st.warning("⚠️ Please enter a query before running.")
#     else:
#         with st.spinner("🔎 Processing your query..."):
#             try:
#                 result = questions.process_query(query)

#                 st.markdown("### ✅ Assistant Response")
#                 st.markdown("<div class='response-card'>", unsafe_allow_html=True)
#                 st.write(result.get("response", "No response."))
#                 st.markdown("</div>", unsafe_allow_html=True)

#                 if result.get("flat_number"):
#                     st.markdown(f"<div class='info-badge'>🏠 Extracted Flat Number: <b>{result['flat_number']}</b></div>", unsafe_allow_html=True)

#                 if show_context:
#                     st.markdown("### 📘 Retrieved Context")
#                     st.code(result.get("context", "No context found."), language="text")

#                 if show_raw_response:
#                     st.markdown("### 🧾 Raw Assistant Output")
#                     st.text(result.get("response", ""))

#                 # --- Download Button ---
#                 # filename = f"assistant_response_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
#                 # st.download_button(
#                 #     label="💾 Download Response",
#                 #     data=result.get("response", ""),
#                 #     file_name=filename,
#                 #     mime="text/plain",
#                 #     use_container_width=True
#                 # )

#             except Exception as e:
#                 st.error("❌ Error while calling main.process_query:")
#                 st.exception(e)

# # --- Footer ---
# # st.markdown("<div class='footer'>© 2025 Property Admin Assistant | Powered by Streamlit + ChromaDB</div>", unsafe_allow_html=True)