"""
azure ai search as BYOD source sample
"""
import os
import argparse
import sys
from openai import AzureOpenAI
from azure.search.documents.indexes import SearchIndexClient
from azure.core.credentials import AzureKeyCredential
from azure.search.documents.indexes.models import (
    SearchableField,
    SearchField,
    SearchFieldDataType,
    SearchIndex,
    SemanticConfiguration,
    SemanticField,
    SimpleField,
    VectorSearch,
    HnswVectorSearchAlgorithmConfiguration,
    PrioritizedFields,
    SemanticSettings,
    HnswParameters
)
from langchain.vectorstores.azuresearch import AzureSearch
from langchain_community.document_loaders import TextLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
#from langchain.document_loaders import TextLoader
from langchain.prompts.chat import ChatPromptTemplate
from langchain.text_splitter import HTMLHeaderTextSplitter
from langchain_core.documents import Document
from langchain_openai import AzureChatOpenAI
from langchain.text_splitter import RecursiveCharacterTextSplitter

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
chat.temperature = 0.7


def generate_embeddings(text):
    """ generate embedding for the given text """
    vector = client.embeddings.create(input=text, model=EMB_DEPLOYMENT).data[0].embedding
    return vector


def get_fields():
    """ helper to create_index """
    fields = [
        SimpleField(name="id", type=SearchFieldDataType.String, key=True,
                    sortable=True, filterable=True, facetable=True),
        SimpleField(name="metadata", type=SearchFieldDataType.String, key=False,
                    sortable=False, filterable=False, facetable=False),
        SearchField(name="source", type=SearchFieldDataType.String, filterable=True,
                    searchable=False),
        SearchableField(name="title", type=SearchFieldDataType.String, filterable=True,
                        searchable=True),
        SimpleField(name="freshness_hash", type=SearchFieldDataType.String, filterable=True,
                    searchable=False),
        SearchableField(name="content", type=SearchFieldDataType.String, searchable=True),
        SearchField(name="title_vector",
                    type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
                    searchable=True, vector_search_dimensions=1536,
                    vector_search_configuration="my-vector-config"),
        SearchField(name="content_vector",
                    type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
                    searchable=True, vector_search_dimensions=1536,
                    vector_search_configuration="my-vector-config"),
    ]
    return fields


def create_index(index_name, upload):
    """ creates index and if upload == True updates the si search cloud resource """
    index_client = None
    if upload:
        index_client = SearchIndexClient(endpoint=AZURE_SEARCH_ENDPOINT,
                                         credential=AzureKeyCredential(AZURE_SEARCH_KEY))
        existing_indexes = list(index_client.list_index_names())
        print(f"create_index() start: {existing_indexes}")
    #else:
        #print("create_index() local")
    fields = get_fields()
    vector_search = VectorSearch(
        algorithm_configurations=[
            HnswVectorSearchAlgorithmConfiguration(
                name="my-vector-config",
                kind="hnsw",
                parameters=HnswParameters(metric="cosine")
            )
        ]
    )
    semantic_config = SemanticConfiguration(
        name="my-semantic-config",
        prioritized_fields=PrioritizedFields(
            title_field=SemanticField(field_name="title"),
            prioritized_content_fields=[SemanticField(field_name="content"),
                                        SemanticField(field_name="title")],
        ),
    )
    semantic_settings = SemanticSettings(configurations=[semantic_config])
    index = SearchIndex(name=index_name, fields=fields, vector_search=vector_search,
                        semantic_settings=semantic_settings)
    if upload:
        result = index_client.create_or_update_index(index)
        assert result is not None
        existing_indexes = list(index_client.list_index_names())
        print(f"create_index() end: {existing_indexes}")
    return fields, index


def create_vector_store(index_name, fields, index):
    """ using azure ai search as remote vector DB """
    vector_store = AzureSearch(
        azure_search_endpoint=AZURE_SEARCH_ENDPOINT,
        azure_search_key=AZURE_SEARCH_KEY,
        index_name=index_name,
        fields=fields,
        vector_search=index.vector_search,
        semantic_settings=index.semantic_settings,
        embedding_function=generate_embeddings,
    )
    return vector_store


def is_relevant_dir(dirpath):
    # if "_ult" in dirpath:
    #     return False
    # if "products" in dirpath:
    #     return False
    # if "boards" in dirpath:
    #     return False
    return True


def load_src_from_file(file_path):
    """ loads all .c and .h files listed in a text file """
    documents = []
    with open(file_path, 'r') as file:
        file_names = file.read().splitlines()
    for file_name in file_names:
        if file_name.endswith(".c"):
            print(f"loading {file_name}")
            loader = TextLoader(file_name)
            documents += loader.load()
    return documents


def load_src(src_path):
    """ loads all .c and .h files from a directory """
    documents = []
    print("Fffffffff")
    for dirpath, dirnames, filenames in os.walk(src_path):
        if (is_relevant_dir(dirpath)) :
            for filename in filenames:
    #    for filename in os.listdir(src_path):
                if filename.endswith(".c") or filename.endswith(".h"):
                    print(f"loading {dirpath}\\{filename}")
    #                loader = TextLoader(src_path + "\\" + filename)
                    loader = TextLoader(dirpath + "//" + filename)
                    documents += loader.load()
    return documents
# def load_src(src_path):
#     """ loads all .c and .h files from a directory """
#     documents = []
#     for filename in os.listdir(src_path):
#         if filename.endswith(".c") or filename.endswith(".h"):
#             if filename.startswith("__"):
#                 continue
#             print(f"loading {filename}")
#             loader = TextLoader(src_path + "\\" + filename)
#             documents += loader.load()
#     return documents


def split_src_c(doc, threshold=20):

    """ naive C source code splitter """
    # not robust but works well on most of the code, examples of potential problems:
    # function return value, signature, opening '{' in different lines may split the function
    # multi-line macros not handled
    # multi-line comments may be split from the block they refer to

    # c_splitter = RecursiveCharacterTextSplitter.from_language(language=Language.CPP, chunk_size=60, chunk_overlap=0)
    # splits = c_splitter.create_documents(documents)
    docs = []
    lines = doc.page_content.split("\n")
    line_num = 0
    while line_num < len(lines):
        count = 0
        depth = 0  # nesting depth in order to not split mid-function, etc.
        chunk = ""
        new_meta = doc.metadata.copy()
        filename = doc.metadata['source'].split("\\")[-1]
        new_meta['title'] = filename.replace(".", "_") + '-' + str(line_num + 1)
        new_meta['line'] = line_num + 1
        while count < threshold or depth > 0:
            chunk += lines[line_num] + "\n"
            depth += lines[line_num].count("{")
            depth -= lines[line_num].count("}")
            line_num += 1
            count += 1
            if line_num == len(lines):
                break
        new_meta['id'] = new_meta['title']
        new_doc = Document(page_content=chunk, metadata=new_meta)
        docs.append(new_doc)
    return docs


def split_src(src_path):
    """ source code load and return splits """
    print(f">> indexing source files from directory: {src_path}")
    #documents = load_src_from_file("X:\\firmware_osse\\osse_hackthon\\osse_hat.filelist_index.txt")
    documents = load_src(src_path)
    splits = []

    for document in documents:
        splits += split_src_c(document)
    print(f">> number of splits: {len(splits)}")
    for split in splits:
        print(split.metadata)
    return splits


def split_html(filename):
    """ split html spec """
    headers_to_split_on = [
        ("h1", "Header 1"),
        ("h2", "Header 2"),
        ("h3", "Header 3"),
        ("h4", "Header 4")
    ]
    html_splitter = HTMLHeaderTextSplitter(headers_to_split_on=headers_to_split_on)
    splits = html_splitter.split_text_from_file(filename)
    count = 0
    for split in splits:
        count += 1
        print(f"split {count}: {split.metadata}: size={len(split.page_content)}")
    return splits[4:231]

def split_html_from_web():


    url = "https://docs.intel.com/documents/security_ip_fw_arch/FAS/XSE/LNL_OSSE_FAS/LNL_OSSE_FAS.html"

    headers_to_split_on = [
        ("h1", "Header 1"),
        ("h2", "Header 2"),
        ("h3", "Header 3"),
        ("h4", "Header 4"),
    ]

    html_splitter = HTMLHeaderTextSplitter(headers_to_split_on=headers_to_split_on)

    #for local file use
    html_header_splits = html_splitter.split_text_from_file("OSSE_FAS.html")
    #html_header_splits = html_splitter.split_text_from_url(url)

    chunk_size = 500
    chunk_overlap = 30
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size, chunk_overlap=chunk_overlap
    )

    # Split
    splits = text_splitter.split_documents(html_header_splits)
    count = 0
    for split in splits:
        count += 1
        print(f"web split {count}: {split.metadata}: size={len(split.page_content)}")
    quit()
    return splits[80:85]


def index_action(index_name, splits):
    """ create index and use it to create remote vector store on azure ai search """
    fields, index = create_index(index_name, True)
    vector_store = create_vector_store(index_name, fields, index)
    print(vector_store)

    ids = vector_store.add_documents(splits)

    if ids is None:
        return -1
    print(ids)
    return 0


def format_docs(docs):
    """ list of docs to a single str """
    return "\n\n".join(doc.page_content for doc in docs)


def query_action(index_name, question):
    """ ask a question on context data stored in a vector db """
    docs = search_action(index_name, question)
    context = format_docs(docs)
    sys_template = "You are an expert security researcher, focusing on secure design and code reviews, of OSSE firmware. "\
                   "OSSE firmware serves as a root of trust for the system." \
                   "You provide answers based ONLY on the provided information."
    human_template = """Use the context information between the <Context> and </Context> tags
        to answer the question at the end.
        If you don't know the answer, just say that you don't know, don't try to make up an answer.
        <Context>\n{context}\n</Context>
        Question: {question}
        Helpful Answer:"""
    chat_prompt = ChatPromptTemplate.from_messages([
        ("system", sys_template),
        ("human", human_template),
    ])
    msg_list = chat_prompt.format_messages(context=context, question=question)
    response = chat.invoke(msg_list)
    completion = response.content
    return completion, docs


def search_action(index_name, question):
    """ performs hybrid search """
    fields, index = create_index(index_name, False)
    vector_store = create_vector_store(index_name, fields, index)
    docs = vector_store.hybrid_search(query=question, k=20, fetch_k=100)
    return docs


def print_citations(citations):
    """ nicely print citations """
    count = 0
    for citation in citations:
        count += 1
        print(f"citation [{count}]: {citation.metadata}")
        print(citation.page_content)
    if count == 0:
        print("[none]")


def run_action(config):
    """ activate selected option """
    match config['action']:
        case 'index-src':
            #index_name = "test-index-osse"
            index_name = "tamar-index-01"
            #src_path = "X:\\firmware_osse\\osse_hackthon"
            src_path = f'../../../cse/apps/pavp/widevine20'
            #src_path = "c:\\Users\\kamit\\work\\phlp\\firmware.security.devops.program-high-level-plan\\" \
            #          "ai_poc_azr_srch\\src_upload"
            print("LLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLL")
            splits = split_src(src_path)
            print("LLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLLL")
            retval = index_action(index_name, splits)
        case 'index-spec':
            index_name = "tamar-index-01"
            #splits = split_html("OSSE_FAS.html")
            splits=split_html_from_web()
            retval = index_action(index_name, splits)
        case 'query':
            index_name = "tamar-index-01"

            # question = "In function ipl_parser_parse_and_patch, the second argument (patch) is received from a binary file, and checked" \
            # " to see if it contains a correct patch. Can you explain what are the checks that are being done in the flow on the patch? Please" \
            # "include not only checks done in this function, but checks done throughout the flow starting from this function, until the patch is found as valid."

            question = "In function ipl_parser_parse_and_patch, the second argument (patch) is received from a binary file, and checked" \
            " to see if it contains a correct patch. " \
             "Here is an example of a valid patch.  " \
            "the patch: ***FC 00 25 00 00 00 FE 03 1E 00 00 00 0B 00 07 80 0F 00 02 46 EE 06 00 00 00 08 50 01 00 00 00 FF EF BE AD DE FD*** " \
            " please explain its structure"


            #question = "what arguments does start_domain() expect?"
            #question = "How is a manifest checked? Please list for each step of the manifest checking in which cases it may not be performed.  \
            #note that if a check fails, it still means the check was performed."
            #question = "Is it possible to load a debug firmware, when the firmware is not in DAM and not in OEM unlock?"
            #question = "What happen if HMAC verification fails?"
            #question = "How the HMAC key is created?"
            #question = "Where is the HMAC result saved?"
            #question = "are there cases where manifest check includes only HMAC and not RSA?"
            #question = "Can you explain what storage_code_init_load_layout_pointers function does? Is there a toctou security bug in the code?"
            #question = "how are OSSE domains managed? What is the flow to switch from one domain to another?"
            #question = "what is the memory layout before and after loading runtime firmware?"
            #question = "please explain what dram_cache_derive_key function does and for which purpose?"
            completion, docs = query_action(index_name, question)
            print(f">>> question: \n{question}")
            print(f">>> response: \n{completion}")
            print_citations(docs)
            return 0
        case 'search':
            index_name = "test-index-osse"
            question = "How is a manifest checked?"
            docs = search_action(index_name, question)
            print(f">>> question: \n{question}")
            print_citations(docs)
            return 0
        case _:
            retval = -1
    return retval


def create_parser():
    """ script commands and options """
    parser = argparse.ArgumentParser(description="azure ai search as BYOD sample",
                                     formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument("action", choices=["index-src", "index-spec", "query", "search"],
                        help="index to add data, query to ask questions")
    return parser


def main():
    """ entry point """
    parser = create_parser()
    args = parser.parse_args()
    config = vars(args)
    retval = run_action(config)
    sys.exit(retval)


if __name__ == '__main__':
    main()
