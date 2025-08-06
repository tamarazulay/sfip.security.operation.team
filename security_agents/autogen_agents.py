import autogen
from autogen.agentchat.contrib.retrieve_assistant_agent import RetrieveAssistantAgent
import os

API_BASE = os.getenv("AZ_OPENAI_API_BASE")
API_KEY = os.getenv("AZ_OPENAI_API_KEY")
API_VERSION = os.getenv("AZ_OPENAI_API_VERSION")
LLM = os.getenv("AZ_OPENAI_LLM")
API_BASE = os.getenv("AZ_OPENAI_API_BASE")

#idan-c7e267c5-808b-4765-8b64-cc5ad68ece5e-gpt-4 (version:1106-Preview)



# openai_api_version=API_VERSION,
# azure_deployment=LLM,
# azure_endpoint=API_BASE,
# api_key=api_key
# Azure OpenAI Configuration
config_list = [{
    'model': 'idan-c7e267c5-808b-4765-8b64-cc5ad68ece5e-gpt-4',  # or your Azure deployment name
    'api_type': 'azure',
    'base_url': API_BASE,
    'api_version': API_VERSION,
    'api_key': API_KEY,
}]

# planner = autogen.AssistantAgent(
#     name="planner",
#     llm_config={"config_list": config_list},
#     system_message="You are a software architect. Plan and design code structure, suggesting best practices and patterns."
# )

# coder = autogen.AssistantAgent(
#     name="coder",
#     llm_config={"config_list": config_list},
#     system_message="You are a Python expert. Implement code based on the provided design specifications."
# )

# validator = autogen.AssistantAgent(
#     name="validator",
#     llm_config={"config_list": config_list},
#     system_message="You are a code reviewer and code exector. Validate the code quality and run the scrips and provide feedback ."
# )

# user_proxy = autogen.UserProxyAgent(
#     name="user_proxy",
#     human_input_mode="NEVER",
#     max_consecutive_auto_reply=10,
#     code_execution_config={"work_dir": "results", 'use_docker': False},
#     llm_config={"config_list": config_list}
# )

# groupchat = autogen.GroupChat(
#     agents=[user_proxy, planner, coder], 
#     messages=[],
#     max_round=5
# )

# manager = autogen.GroupChatManager(
#     groupchat=groupchat,
#     llm_config={"config_list": config_list}
# )

# # Initialize chat
# def main():
#     user_proxy.initiate_chat(
#         manager,
#         message="""Task: Create a Fibonacci calculator script with:
#         1. Function to generate sequence
#         2. Error handling
#         3. Performance optimization
#         4. Usage examples
        
#         the script must be written to folder: results
#         the folder must be generted in case are not
#         """

        
#     )


user_proxy = autogen.UserProxyAgent(
    name="User_proxy",
    system_message="A human admin.",
    code_execution_config={
        "last_n_messages": 2,
        "work_dir": "groupchat",
        "use_docker": False,
    },  # Please set use_docker=True if docker is available to run the generated code. Using docker is safer than running the generated code directly.
    human_input_mode="TERMINATE",
)
coder = autogen.AssistantAgent(
    name="Coder",
    llm_config={"config_list": config_list},
)
pm = autogen.AssistantAgent(
    name="Product_manager",
    system_message="Creative in software product ideas.",
    llm_config={"config_list": config_list},
)
groupchat = autogen.GroupChat(agents=[user_proxy, coder, pm], messages=[], max_round=12)
manager = autogen.GroupChatManager(groupchat=groupchat, llm_config={"config_list": config_list})

def main():
    user_proxy.initiate_chat(
    manager, message="Find a latest paper about gpt-4 on arxiv and find its potential applications in software."
)


if __name__ == "__main__":
    main()