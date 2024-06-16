"""
viewer app for LLM chat with citation data
$ pip install streamlit
$ streamlit run app.py
"""
import os
import streamlit as st
from langchain_openai import AzureChatOpenAI
from openai import AzureOpenAI
from main import query_action, search_action

API_KEY = os.getenv("AZ_OPENAI_API_KEY")
API_BASE = os.getenv("AZ_OPENAI_API_BASE")
API_VERSION = "2023-08-01-preview"
AZURE_SEARCH_KEY = os.getenv("AZ_OPENAI_SEARCH_KEY")
AZURE_SEARCH_ENDPOINT = os.getenv("AZ_OPENAI_SEARCH_BASE")
EMB_DEPLOYMENT = os.getenv("AZ_OPENAI_EMB")
LLM_DEPLOYMENT = os.getenv("AZ_OPENAI_LLM")

os.environ["AZURE_OPENAI_API_KEY"] = os.getenv("AZ_OPENAI_API_KEY")
os.environ["AZURE_OPENAI_ENDPOINT"] = os.getenv("AZ_OPENAI_API_BASE")


client = AzureOpenAI(
    api_key=API_KEY,
    api_version=API_VERSION,
    azure_endpoint=API_BASE
)

chat = AzureChatOpenAI(
    openai_api_version=API_VERSION,
    azure_deployment=LLM_DEPLOYMENT,
    azure_endpoint=API_BASE,
    api_key=API_KEY,
)
chat.temperature = 0.0

if 'chat' not in st.session_state:
    st.session_state.chat = ""
if 'citation' not in st.session_state:
    st.session_state.citation = ""
if 'counter' not in st.session_state:
    st.session_state.counter = 0


def send():
    """ get response from AI assistant """
    indexes = {"btg_src": "test-index-01", "s3m_dbg": "s3m-dbg-index-01", "osse_src": "test-index-osse"}
    st.session_state.counter += 1
    if mode == "query":
        completion, docs = query_action(indexes[context], question)
        st.session_state.chat += f"\n>>> question #{st.session_state.counter}:\n{question}\n"
        st.session_state.chat += f">>> response:\n{completion}\n"
    else:
        docs = search_action(indexes[context], question)
    st.session_state.citation += "\n" + "=" * 80 + "\n"
    st.session_state.citation += f"citations for question #{st.session_state.counter}:\n"
    count = 0
    for citation in docs:
        count += 1
        st.session_state.citation += f"citation [{count}]: {citation.metadata}\n"
        st.session_state.citation += citation.page_content + "\n\n"
    if count == 0:
        st.session_state.citation += "[none]"


def clear():
    """ erase everything """
    st.session_state.chat = ""
    st.session_state.citation = ""
    st.session_state.txt_question = ""
    st.session_state.counter = 0


st.set_page_config(page_title="chat with data", page_icon="database.png", layout="wide")
col1, col2, col3 = st.columns([6, 1, 12])
mode = st.sidebar.radio("mode", ("query", "search"), index=0)
context = st.sidebar.radio("context", ("btg_src", "s3m_dbg", "osse_src"), index=0)
col1.text_area("chat", value=st.session_state.chat, key="txt_chat", height=400,
               disabled=mode == "search")
col2.markdown("")
col3.text_area("citations", value=st.session_state.citation, key="txt_citations", height=400)
question = st.text_area("user question", key="txt_question")

send = st.button("send", on_click=send)
clear = st.button("clear", on_click=clear)
