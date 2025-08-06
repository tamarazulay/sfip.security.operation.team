
import os
from langchain.prompts import ChatPromptTemplate, PromptTemplate
from langchain.schema import BaseOutputParser
from langchain_community.embeddings import AzureOpenAIEmbeddings
from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain.tools import Tool, StructuredTool
from langchain_community.utilities import WikipediaAPIWrapper

from langchain_community.tools import WriteFileTool
from langchain_experimental.tools.python.tool import PythonREPLTool

from typing import Dict
from pydantic import BaseModel

class WriteFileSchema(BaseModel):
    file_path: str
    content: str

def run_agent(llm, ai_component_sys_message, prompt):
    
    wikipedia_tool = WikipediaAPIWrapper()
    wiki_tool = Tool(
        name="Wikipedia",
        func=wikipedia_tool.run,
        description="Fetch information from Wikipedia. Input should be a search query string."
    )

        # Add Folder Creation Tool
    def create_folder(folder_path: str) -> str:
        """Create a folder at the specified path."""
        try:
            os.makedirs(folder_path, exist_ok=True)
            return f"Folder created at: {folder_path}"
        except Exception as e:
            return f"Error creating folder: {e}"

    folder_tool = Tool(
        name="CreateFolder",
        func=create_folder,
        description="Create a folder at the specified path. Input should be a string representing the folder path."
    )
    
    def write_to_file(file_path: str, content: str) -> str:
        """Create a file and write content to it."""
        try:
            # Ensure the folder exists before writing the file
            folder_path = os.path.dirname(file_path)
            if folder_path:
                os.makedirs(folder_path, exist_ok=True)
            
            # Write the content to the file
            with open(file_path, 'w') as f:
                f.write(content)
            return f"Content written to {file_path}"
        except Exception as e:
            return f"Error writing to file: {e}"
    
    file_tool = StructuredTool.from_function(
        func=write_to_file,
        name="WriteToFile",
        description="Write content to a file. Requires file_path and content arguments.",
        args_schema=WriteFileSchema
    )
    
    python_tool = PythonREPLTool()
    tools = [wiki_tool, folder_tool, file_tool, python_tool]

    agent_system_prompt = PromptTemplate(
        input_variables=["input", "agent_scratchpad"],
        template="""You are an assistant that uses tools to complete tasks. Available tools:
        1. Wikipedia: Search Wikipedia articles
        2. WriteToFile: Save content to files (args: file_path, content)
        3. Python: Execute Python code
        
        Task: {input}
        Previous steps: {agent_scratchpad}
        What is the next action to take?"""
    )

    agent = create_tool_calling_agent(llm=llm, tools=tools, prompt=agent_system_prompt)
    agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True, max_iterations=20)
    

    prompt = {
        "system_message": ai_component_sys_message,
        "human_message": prompt
    }
    # query = """
    #         learn from wikipedia how to implement ficonacci sequence in python and then write a python code that will implement the fibonacci sequence
    #         and then execute it and print the first 10 numbers of the fibonacci sequence and make sure to print the results
    #         location: result/fibonacci.py

    # """

    # query = "create a pyton file with main name: 'fibo_agent.py the develop a fibonaci calculator \
    # and calculate the 10 number', and then execute a Python command to run the file and print the content."
    response = agent_executor.invoke({"input": prompt})
    return response