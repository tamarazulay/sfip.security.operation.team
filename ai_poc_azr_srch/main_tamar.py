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
from langchain.document_loaders import TextLoader,PyPDFLoader
from langchain.prompts.chat import ChatPromptTemplate
from langchain.text_splitter import HTMLHeaderTextSplitter, CharacterTextSplitter
from langchain_core.documents import Document
from langchain_openai import AzureChatOpenAI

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
    else:
        print("create_index() local")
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

def delete_index(index_name):
    """ creates index and if upload == True updates the si search cloud resource """
    index_client = None
    index_client = SearchIndexClient(endpoint=AZURE_SEARCH_ENDPOINT,
                                        credential=AzureKeyCredential(AZURE_SEARCH_KEY))
    existing_indexes = list(index_client.list_index_names())
    print(f"delete_index() start: {existing_indexes}")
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
    result = index_client.delete_index(index)
    assert result is not None
    existing_indexes = list(index_client.list_index_names())
    print(f"delete_index() end: {existing_indexes}")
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


def load_src(src_path):
    """ loads all .c and .h files from a directory """
    documents = []
    for filename in os.listdir(src_path):
        if filename.endswith(".c") or filename.endswith(".h"):
            print(f"loading {filename}")
            loader = TextLoader(src_path + "//" + filename)
            documents += loader.load()
    return documents



def split_src_c(doc, threshold=20):
    """ naive C source code splitter """
    # not robust but works well on most of the code, examples of potential problems:
    # function return value, signature, opening '{' in different lines may split the function
    # multi-line macros not handled
    # multi-line comments may be split from the block they refer to
    docs = []
    lines = doc.page_content.split("\n")
    line_num = 0
    while line_num < len(lines):
        count = 0
        depth = 0  # nesting depth in order to not split mid-function, etc.
        chunk = ""
        new_meta = doc.metadata.copy()
        filename = doc.metadata['source'].split("//")[-1]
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
    documents = load_src(src_path)
    splits = []
    for document in documents:
        splits += split_src_c(document)
    print(f">> number of splits: {len(splits)}")
    for split in splits:
        print(split.metadata)
    return splits

def split_pdf(src_path):
    """ source code load and return splits """
    print(f">> indexing source files from directory: {src_path}")
    loader = PyPDFLoader(src_path)
    pages = loader.load()
    text_splitter = CharacterTextSplitter(
    separator="\n",
    chunk_size=1000,
    chunk_overlap=150
    )
    return text_splitter.split_documents(pages)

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
    sys_template = "You are an expert FW engineer. You produce readable, easy to maintain and robust code." \
                   "When asked design questions you provide step by step explanations of the solution." \
                   "You provide answers based ONLY on the provided information."
        # sys_template = "You are an expert FW engineer. You produce readable, easy to maintain and robust code." \
        #            "When asked design questions you provide step by step explanations of the solution." \
        #            "You provide answers based ONLY on the provided information."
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
            index_name = "tamar-index-02"
            src_path = f'../../../ese_ult_new/core/fw/src/modules/ipc_drv'
            splits1 = split_src(src_path)
            #splits2 = split_pdf(f'/mnt/c/Users/tamarazu/Desktop/Widevine21_internal_20210625.pdf')
            # splits3 = split_pdf(f'/mnt/c/Users/tamarazu/Desktop/Recognizing and preventing TOCTOU vulnerabilities.pdf')   
            print("Ffffffffffffffffffffffff")
            splits = splits1 
            retval = index_action(index_name, splits)
        case 'delete-index':
            index_name = "tamar-index-03"
            delete_index(index_name= index_name)
        case 'index-spec':
            index_name = "tamar-index-02"
            splits = split_html("s3m_debug.html")   
            retval = index_action(index_name, splits)
        case 'query':
            index_name = "tamar-index-02"
            #question = "what arguments does btg_config_get_next_valid_oem_kh() expect?"
            #question = "what is the expected widevine api version?"
            #question ="what should be the first command to trigger widevine flow?"
            #question ="what are the pre e2e apis I need to call before I call load_license function, use the api name for example for open session use wv20_open_session?"
            #question = "According to Recognizing and preventing TOCTOU vulnerabilities, please write me the steps to Recognize toctou attack."
            #question = "according to the widevine20 code and Widevine21_internal_20210625.pdf you MUST provide 20 resources by name for example g_widevine_ctx.generation_num_file, which being checked for validity before being used\n for each resource you find the answer should be resource #1: g_widevine_ctx.generation_num_file"
            # question ='''according to the steps to find toctou attack: *** 1. Identify the code where a resource is being checked for validity before being used. This could be a file path, a network request, or any other resource that is validated before being used.

            # 2. Look for any points in the code where the resource is being checked and then used in a way that could be vulnerable to race conditions. This could include scenarios where the resource is being checked and then used without any further validation or protection against changes by an attacker.

            # 3. Consider the timing and concurrency aspects of the code to determine if there are any race conditions that could allow an attacker to modify the resource between the check and the use."***
            # according to steps I just provided here is the code the that pontinaly there is a toctou attack, can you please tell me what is the resource? 
            
            # #include <stdio.h>  
            # include <unistd.h>  
            
            # int main(int argc, char **argv) {  
            #     FILE *f;  
            #     pid_t pid;  
            
            #     if ((pid = fork()) == 0) {  
            #         /* Child process */  
            #         f = fopen("test.txt", "w");  
            #         fprintf(f, "Hello world from child process!\n");  
            #         fclose(f);  
            #     } else {  
            #         /* Parent process */  
            #         sleep(1);  
            #         f = fopen("test.txt", "r");  
            #         if (f != NULL) {  
            #             char buf[1024];  
            #             fread(buf, 1, sizeof(buf), f);  
            #             printf("%s", buf);  
            #             fclose(f);  
            #         } else {  
            #             printf("Parent process failed to open the file.\n");  
            #         #         }  
            #         #     }  
                    
            #             return 0;  
            #         }  
            #             '''

#             question = ''' here are the steps to find toctou attack:
# *** 1. Identify the code where a resource is being checked for validity before being used. This could be a file path, a network request, or any other resource that is validated before being used.
# 2. Look for any points in the code where the resource is being checked and then used in a way that could be vulnerable to race conditions. This could include scenarios where the resource is being checked and then used without any further validation or protection against changes by an attacker.
# 3. Consider the timing and concurrency aspects of the code to determine if there are any race conditions that could allow an attacker to modify the resource between the check and the use."***
# At first, please look at which files are being in widevine. Please list them
# '''
#             question= '''I want to identify the code where a resource is being checked for validity before being used. This could be a file path, a network request, or any other resource that is validated before being use. At first, please look at which files are being in FPF. Please list them'''
            # question = '''You are security resercher who want to verify there is no TOCTOU vulnerabilities in ESE code,
            # At first, please look at which files are being stored by ESE in FPFs. Please list them.
            #  This could be a file path, a network request, or any other resource that is validated before being used.
            # output in the table format with column headers: file path and variable name'''
            # question = question + "\n" + completion +"\n" + "in your response include the pre requisite apis, for example generate nonce"
            # completion, docs = query_action(index_name, question)
            #question = '''please list 10 of the implemented functions in ipc_drv.c file
            #the output should be table with 2 headers: file name, function name'''
            #question ='''how much implemented functions exist in ipc_drv c file?'''
            #question = ''' please explain about ipc_drv_receive_message function'''
            
            # good_for_ipc_question = '''You are security resercher who wants to verify there is no TOCTOU vulnerabilities in ipc_drv_handle_csr function code,
            # At first, please look at which varlibales are being updated by ipc_mmio_read function . Please list them.
            # output in the table format with column headers: file path, variable name and line'''
            
            good_for_ipc_question = '''You are security resercher who wants to verify there is no TOCTOU vulnerabilities in ipc_drv_handle_csr function code,
            At first, you MUST look at which varlibales are being updated by ipc_mmio_read function . Please list them.
            The output in the table format with column headers: file path, variable name '''
            # question = '''You are security resercher who wants to verify there is no TOCTOU vulnerabilities in IPC code,
            # At first, please look at which varlibales are being updated by another functions . Please list them.
            # output in the table format with column headers: file path, variable name and line'''
            completion, docs = query_action(index_name, good_for_ipc_question)
            print_citations(docs)
            print(f'\n{completion}')
#            chat.temperature = 0.0
            text = '''
                the below toctou example: 
                ---
                include <stdio.h>  
                include <unistd.h>  
                
                int main(int argc, char **argv) {
                FILE *f;  
                pid_t pid;  
            
                if ((pid = fork()) == 0) {  
                    /* Child process */  
                    f = fopen("test.txt", "w");  
                    fprintf(f, "Hello world from child process!\n");  
                    fclose(f);  
                } else {  
                    /* Parent process */  
                    sleep(1);  
                    f = fopen("test.txt", "r");  
                    if (f != NULL) {  
                        char buf[1024];  
                        fread(buf, 1, sizeof(buf), f);  
                        printf("%s", buf);  
                        fclose(f);  
                    } else {  
                        printf("Parent process failed to open the file.\n");  
                    #         }  
                    #     }  
                    
                        return 0;  
                    }         



            second example:
            #include <stdio.h>  
#include <unistd.h>  
  
int main() {  
  FILE *file;  
  char buffer[1024];  
  int i;  
  // Open file  
  file = fopen("example.txt", "w");  
  if (file == NULL) {  
    printf("Error opening file!\n");  
    return 1;  
  }  
  // Write to file  
  fprintf(file, "Hello, world!\n");  
  // Close file  
  fclose(file);  
  
  // Reopen file with different permissions  
  file = fopen("example.txt", "r");  
  if (file == NULL) {  
    printf("Error opening file!\n");  
    return 1;  
  }  
  // Read from file  
  while (fgets(buffer, sizeof(buffer), file)) {  
    printf("%s", buffer);  
  }  
  // Close file  
  fclose(file);  
  
  return 0;  
}  

#3 example:
#include <stdio.h>  
#include <stdlib.h>  
#include <unistd.h>  
#include <sys/socket.h>  
#include <netinet/in.h>  
#include <string.h>  
  
int main() {  
  int sockfd, newsockfd, portno, clilen;  
  char buffer[256];  
  struct sockaddr_in serv_addr, cli_addr;  
  int n;  
  
  // Create socket  
  sockfd = socket(AF_INET, SOCK_STREAM, 0);  
  if (sockfd < 0) {  
    perror("ERROR opening socket");  
    exit(1);  
  }  
  // Set server address  
  bzero((char *) &serv_addr, sizeof(serv_addr));  
  portno = 5001;  
  serv_addr.sin_family = AF_INET;  
  serv_addr.sin_addr.s_addr = INADDR_ANY;  
  serv_addr.sin_port = htons(portno);  
  // Bind socket to address  
  if (bind(sockfd, (struct sockaddr *) &serv_addr, sizeof(serv_addr)) < 0) {  
    perror("ERROR on binding");  
    exit(1);  
  }  
  // Listen for connections  
  listen(sockfd,5);  
  clilen = sizeof(cli_addr);  
  // Accept connection  
  newsockfd = accept(sockfd, (struct sockaddr *) &cli_addr, &clilen);  
  if (newsockfd < 0) {  
    perror("ERROR on accept");  
    exit(1);  
  }  
  // Read from socket  
  bzero(buffer,256);  
  n = read(newsockfd,buffer,255);  
  if (n < 0) {  
    perror("ERROR reading from socket");  
    exit(1);  
  }  
  printf("Here is the message: %s\n",buffer);  
  // Write to socket  
  n = write(newsockfd,"I got your message",18);  
  if (n < 0) {  
    perror("ERROR writing to socket");  
    exit(1);  
  }  
  // Close sockets  
  close(newsockfd);  
  close(sockfd);  
  
  return 0;  
}  

            '''
            question = f'''according to {completion} 
            please analyze each row in table: File Path, Variable Name, Line
              and for each and one of them detect  TOCTOU vulnerabilities, in case you found 
              a vulnerability list it in a TABLE, print the code with the issue and explain what acctually is the issue
                      , use the example belows: {text}, '''
            completion, docs = query_action(index_name, question)

            print(f">>> question: \n{question}")
            print(f">>> response: \n{completion}")
            print(f"\n\n")
            print_citations(docs)
            return 0
        case 'search':
            index_name = "tamar-index-01"
            question = "How can I check if Force Anchor Cove Boot is enabled?"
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
