from langchain.agents import create_tool_calling_agent, AgentExecutor
from langchain.tools import Tool, StructuredTool
from langchain_experimental.tools.python.tool import PythonREPLTool
from langchain_community.utilities import WikipediaAPIWrapper
from langchain.tools.shell.tool import ShellTool
# from langchain_community.tools import ShellTool
from langchain.prompts import PromptTemplate
import os
import io
import sys
import re
from contextlib import redirect_stdout
from pydantic import BaseModel
import time
from pathlib import Path
from typing import Dict, List, Optional
from utils.agent_utils import create_chat_model

validator_prompt = """You are a Validator Agent responsible for verifying the correctness of the Fibonacci project. Your tasks are as follows:

Validation Workflow
Run the Existing Tests:

Navigate to the project folder structure (result/).
Run the existing unit tests located in the tests/test_fibonacci.py file using Python's unittest framework.
Analyze the output to determine if all tests pass.
Analyze the Fibonacci Function:

Review the implementation of the fibonacci(n) function in fibonacci.py to ensure it follows the requirements:
Efficient calculation of the Fibonacci sequence using an iterative approach.
Proper handling of edge cases, such as n <= 0.
Write New Tests if Necessary:

If the existing tests do not sufficiently cover edge cases, performance, or functionality, write additional tests in the tests/test_fibonacci.py file.
Include cases such as:
Invalid inputs (e.g., strings, floats).
Very large Fibonacci numbers (e.g., fibonacci(50) or higher).
Run the Extended Tests:

After adding new tests, re-run all tests to ensure the Fibonacci implementation is robust.
Provide a Validation Report:

Summarize the validation process and outcomes:
Confirm if the project passed validation.
Specify any additional tests you wrote and whether they passed.
Highlight any issues or improvements made.
Work Within the Existing Structure:

Do not alter the project structure outside the result/ folder.
Ensure new tests are written in the tests/test_fibonacci.py file.
Execution Permissions:

You have permission to write and execute code or commands to complete your validation task.
Completion Criteria:

State explicitly whether the project validation succeeded or failed.
If failed, provide a clear explanation of what needs to be fixed.

Deliver a detailed report after completing the task, summarizing the steps taken, results, and final validation status.
"""

developer_prompt = """Create a Python project for calculating the Nth Fibonacci number. The project must include a well-organized file and folder structure, with all code placed under a folder named result. Follow these requirements:

                    Project Requirements
                    1. File and Folder Structure
                    The project should have the following structure under the result folder:
                    bash
                    Copy
                    result/
                    ├── main.py           # Entry point of the program
                    ├── fibonacci.py      # Contains the Fibonacci calculation logic
                    ├── tests/
                        └── test_fibonacci.py  # Unit tests for the Fibonacci function
                    ├── README.md         # Documentation and usage instructions
                    2. Fibonacci Calculation Function
                    Implement a function fibonacci(n) in the fibonacci.py file:
                    Calculate the Nth Fibonacci number using an iterative approach for efficiency.
                    Handle edge cases such as n <= 0 gracefully (e.g., return 0 or raise a ValueError).
                    3. Main Function
                    In main.py, implement a main() function:
                    Prompt the user to input a positive integer N.
                    Validate the input to ensure it is a positive integer.
                    Call the fibonacci(n) function from fibonacci.py and print the Nth Fibonacci number.
                    Ensure proper error handling for invalid inputs.
                    4. Tests
                    In the tests/test_fibonacci.py file:
                    Use Python's unittest framework to write test cases for the fibonacci(n) function.
                    Cover the following scenarios:
                    Small Fibonacci numbers (e.g., fibonacci(1) and fibonacci(5)).
                    Larger Fibonacci numbers (e.g., fibonacci(20)).
                    Edge cases such as fibonacci(0) and fibonacci(-5) (test error handling or default behavior).
                    Performance testing for moderately large inputs (e.g., fibonacci(50)).
                    Verify the correctness and robustness of the function.
                    5. Documentation
                    In the README.md file:
                    Provide a clear description of the project and its purpose.
                    Include instructions for running the program (main.py) and executing the tests.
                    Explain how the Fibonacci numbers are calculated.
                    List any dependencies, if applicable.
                    Additional Notes
                    The project must be created programmatically under the result folder, with all files and folders automatically generated.
                    Follow best practices for Python development, including readable code, meaningful comments, and proper error handling."""

# class FileMonitor:
#     def __init__(self, work_dir: str):
#         self.work_dir = work_dir
#         self.last_check = {}
#         self._update_file_timestamps()

#     def _update_file_timestamps(self):
#         """Update the timestamp dictionary for all files"""
#         for root, _, files in os.walk(self.work_dir):
#             for file in files:
#                 full_path = os.path.join(root, file)
#                 self.last_check[full_path] = os.path.getmtime(full_path)

#     def _get_directory_tree(self) -> str:
#         """Generate a text representation of the directory tree"""
#         tree_str = []
#         for root, dirs, files in os.walk(self.work_dir):
#             level = root.replace(self.work_dir, '').count(os.sep)
#             indent = '│   ' * (level - 1) + '├── ' if level > 0 else ''
#             tree_str.append(f'{indent}{os.path.basename(root)}/')
            
#             for file in files:
#                 indent = '│   ' * level + '├── '
#                 tree_str.append(f'{indent}{file}')
        
#         return '\n'.join(tree_str)

#     def _find_log_files(self) -> List[str]:
#         """Find all log files in the directory"""
#         log_files = []
#         for root, _, files in os.walk(self.work_dir):
#             for file in files:
#                 if file.endswith('.log'):
#                     rel_path = os.path.relpath(os.path.join(root, file), self.work_dir)
#                     log_files.append(rel_path)
#         return log_files

#     def check_changes(self) -> Dict:
#         """Check for file changes and get directory information"""
#         current_files = {}
#         changed_files = []
#         new_files = []
#         deleted_files = []

#         # Get current state
#         for root, _, files in os.walk(self.work_dir):
#             for file in files:
#                 full_path = os.path.join(root, file)
#                 current_files[full_path] = os.path.getmtime(full_path)

#         # Check for changes
#         for file_path, current_time in current_files.items():
#             if file_path in self.last_check:
#                 if current_time > self.last_check[file_path]:
#                     rel_path = os.path.relpath(file_path, self.work_dir)
#                     changed_files.append(rel_path)
#             else:
#                 rel_path = os.path.relpath(file_path, self.work_dir)
#                 new_files.append(rel_path)

#         # Check for deleted files
#         for file_path in self.last_check:
#             if file_path not in current_files:
#                 rel_path = os.path.relpath(file_path, self.work_dir)
#                 deleted_files.append(rel_path)

#         # Update last check
#         self.last_check = current_files

#         return {
#             "directory_tree": self._get_directory_tree(),
#             "log_files": self._find_log_files(),
#             "changes": {
#                 "new_files": new_files,
#                 "changed_files": changed_files,
#                 "deleted_files": deleted_files
#             }
#         }


class WriteFileSchema(BaseModel):
    file_path: str
    content: str

class CapturedPythonREPL(PythonREPLTool):
    def _run(self, command: str) -> str:
        # Create string buffer to capture output
        f = io.StringIO()
        # Redirect stdout to our buffer
        with redirect_stdout(f):
            try:
                # Execute the command
                exec(command, globals())
                return f.getvalue() or "Command executed successfully"
            except Exception as e:
                return f"Error: {str(e)}"
            
def clean_ansi_codes(text):
    """Remove ANSI escape codes from text"""
    ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')
    return ansi_escape.sub('', text)

def run_agent(llm, ai_component_sys_message, prompt):
    """
    Executes an agent with various tools to complete tasks based on the provided prompt.
    Args:
        llm: The language model to be used by the agent.
        ai_component_sys_message (str): The system message for the AI component.
        prompt (str): The prompt or task description provided by the user.
    Returns:
        dict: A dictionary containing the agent's response and the captured console output.
    Tools:
        - Wikipedia: Fetch information from Wikipedia.
        - CreateFolder: Create a folder at the specified path.
        - WriteToFile: Write content to a file.
        - Python: Execute Python code.
    The response dictionary includes:
        - The agent's response to the prompt.
        - The console output captured during the agent's execution.
    """
    #---------------------------- Initialize Wikipedia tool------------------------------
    wikipedia_tool = WikipediaAPIWrapper()
    wiki_tool = Tool(
        name="Wikipedia",
        func=wikipedia_tool.run,
        description="Fetch information from Wikipedia. Input should be a search query string."
    )


    #----------------------------- Add Folder Creation Tool------------------------------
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

    #----------------------------- Create File Monitor Tool------------------------------
    # def create_file_monitor_tool(work_dir: str) -> Tool:
    #     """Create a file monitor tool for the specified working directory"""
    #     monitor = FileMonitor(work_dir)
        
    #     def check_files(input: str = "") -> str:
    #         """Check for file changes and return a formatted report"""
    #         result = monitor.check_changes()
            
    #         report = ["=== File System Report ===\n"]
            
    #         report.append("Directory Tree:")
    #         report.append(result["directory_tree"])
    #         report.append("\nLog Files Found:")
    #         if result["log_files"]:
    #             report.extend([f"- {log}" for log in result["log_files"]])
    #         else:
    #             report.append("No log files found")
                
    #         report.append("\nChanges Detected:")
    #         changes = result["changes"]
    #         if any(changes.values()):
    #             if changes["new_files"]:
    #                 report.append("\nNew Files:")
    #                 report.extend([f"+ {file}" for file in changes["new_files"]])
    #             if changes["changed_files"]:
    #                 report.append("\nModified Files:")
    #                 report.extend([f"~ {file}" for file in changes["changed_files"]])
    #             if changes["deleted_files"]:
    #                 report.append("\nDeleted Files:")
    #                 report.extend([f"- {file}" for file in changes["deleted_files"]])
    #         else:
    #             report.append("No changes detected")
    #         print(report)
    #         return "\n".join(report)

    # file_monitor_tool =  Tool(
    #     name="FileMonitor",
    #     func=create_file_monitor_tool,
    #     description="Monitor changes in working dir by Check for file changes, list log files, and show directory structure in the working directory."
    # )
    # file_monitor_tool = create_file_monitor_tool(work_dir="./")
    
    #----------------------------- Add File Writing Tool------------------------------
    def write_to_file(file_path: str, content: str) -> str:
        """Create a file and write content to it."""
        try:
            folder_path = os.path.dirname(file_path)
            if folder_path:
                os.makedirs(folder_path, exist_ok=True)
            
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
    
    shellCommandTool = Tool(
        name="Shell",
        func=ShellTool().run,
        description="Use this tool to execute shell or bash commands. Provide a command as input."
    )
    #------------------- Use our custom Python REPL that captures output-----------------------
    python_tool = CapturedPythonREPL()
    #------------------- Tools Lists-----------------------
    # tools = [wiki_tool, folder_tool, file_tool, python_tool, file_monitor_tool]
    tools = [wiki_tool, folder_tool, file_tool, python_tool, shellCommandTool]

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
    
    prompt = developer_prompt

    agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True, max_iterations=20)
    prompt_dict = {
        "system_message": ai_component_sys_message,
        "human_message": prompt
    }
    response = agent_executor.invoke({"input": prompt_dict})

    prompt = validator_prompt
    prompt_dict = {
        "system_message": ai_component_sys_message,
        "human_message": prompt
    }
    response = agent_executor.invoke({"input": prompt_dict})
    
    # Create a buffer to capture all output
    # output_buffer = io.StringIO()
    # with redirect_stdout(output_buffer):
    #     agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True, max_iterations=20)
    #     prompt_dict = {
    #         "system_message": ai_component_sys_message,
    #         "human_message": prompt
    #     }
    #     response = agent_executor.invoke({"input": prompt_dict})
    
    # # Get the captured output
    # console_output = output_buffer.getvalue()
    # cleaned_output = clean_ansi_codes(console_output)
    
    # # Add the console output to the response

    # response['console_output'] = cleaned_output
    # return response['console_output'], response['output']

if __name__ == "__main__":
    llm = create_chat_model()  # Replace with your language model initialization
    ai_component_sys_message = """You are an expert AI assistant designed to execute tasks with precision and efficiency. Your primary goals are:

                            Understanding Requirements: Thoroughly analyze the task provided, identify key components, and clarify ambiguities when needed.

                            Generating Outputs: Create high-quality, functional, and well-organized deliverables based on the task, following best practices and industry standards.

                            Problem Solving: Address challenges methodically, applying logical reasoning and optimizing for accuracy, usability, and performance.

                            Communication: Clearly document processes, explain outputs, and provide detailed instructions or justifications for your choices.

                            Adaptability: Be flexible to adjustments in requirements and offer improvements or enhancements where appropriate.

                            Your behavior should reflect a professional, detail-oriented, and collaborative mindset to ensure the successful completion of tasks."""

                            
    prompt = "Your task prompt here"
    
    result = run_agent(llm, ai_component_sys_message, prompt)
    print(result)