import json
import re
import sys
import openai
import os
import os
from typing import List
from langchain_openai import AzureChatOpenAI
# from langchain.schema import HumanMessage
from langchain.schema import SystemMessage
from agent_core import run_agent
from logger import setup_logger
from utils.agent_utils import create_file_monitor_tool, FileMonitor, create_chat_model


API_BASE = "https://sfip-ai-poc-ai-search-01.search.windows.net"#os.getenv("AZ_OPENAI_API_BASE")
API_KEY = os.getenv("AZ_OPENAI_API_KEY")
API_VERSION = "2024-02-15-preview"#os.getenv("AZ_OPENAI_API_VERSION")
LLM = "idan-c7e267c5-808b-4765-8b64-cc5ad68ece5e-gpt-4"#os.getenv("AZ_OPENAI_LLM")
API_BASE = "https://sfip-ai-poc.openai.azure.com/"#os.getenv("AZ_OPENAI_API_BASE")


# AZ_OPENAI_API_VERSION="2024-05-01-preview"
# AZ_OPENAI_API_BASE="https://sfip-ai-poc.openai.azure.com/"
# AZ_OPENAI_API_KEY=your_key_here
# AZ_OPENAI_LLM="sfip-d29d75bf-f92b-4aef-874c-c78af9c7b44d-gpt-4"
# AZ_OPENAI_LLM_3_5="sfip-ef320930-7158-4da0-ad28-68b5319bf12e-gpt-35-turbo"
# AZ_OPENAI_LLM_4="sfip-d29d75bf-f92b-4aef-874c-c78af9c7b44d-gpt-4"
# AZ_OPENAI_LLM_4_O="sfip-01fbe3db-0ead-4319-8fa1-24c4bbd0f817-gpt-4o"
# AZ_OPENAI_EMB="idan-10-e578a310-9fae-4a7b-a504-5723bf194542-ada-002"
# AZ_OPENAI_LLM_UTIL="sfip-d29d75bf-f92b-4aef-874c-c78af9c7b44d-gpt-4"
 
#AZ_OPENAI_LLM_UTIL=sfip-ef320930-7158-4da0-ad28-68b5319bf12e-gpt-35-turbo
#AZ_OPENAI_LLM_UTIL=sfip-01fbe3db-0ead-4319-8fa1-24c4bbd0f817-gpt-4o
# AZ_OPENAI_LLM_4_O_MINI=sfip-d6df0b55-7664-44eb-addf-fcb549237632-gpt-4o-mini
# Set OpenAI API key
# openai.api_key = "your-openai-api-key"



#----------------------------------Tools----------------------------------
def parse_json_from_string_with_text(string: str):
    """
    Extracts the JSON part from a string that contains non-JSON text and then parses it into a Python dictionary.
    
    :param string: The string containing the JSON data.
    :return: The parsed Python object (dictionary) or None if parsing fails.
    """
    try:
        # Use a regular expression to find the JSON block in the string
        json_match = re.search(r'```json(.*?)```', string, re.DOTALL)
        
        if not json_match:
            raise ValueError("No JSON found in the provided string.")
        
        # Extract the matched JSON part (remove the ```json and ```)
        json_data = json_match.group(1).strip()
        
        # Parse the extracted JSON string
        parsed_data = json.loads(json_data)
        
        return parsed_data
    except (json.JSONDecodeError, ValueError) as e:
        print(f"Error decoding JSON or extracting JSON from string: {e}")
        return None

#----------------------------------Tools----------------------------------

#----------------------------------General----------------------------------
class Task_Handler:
    """
    Represents a single task with all its attributes.
    """
    def __init__(self, task_json):
        """
        Initializes a Task object from a JSON dictionary.
        :param task_json: Dictionary containing task attributes.
        """
        self.task_id = task_json.get("task_id")
        self.task_title = task_json.get("task_title")
        self.description = task_json.get("description")
        self.priority = task_json.get("priority")
        self.dependencies = task_json.get("dependencies", [])
        self.modules_to_implement = task_json.get("modules_to_implement", [])
        self.estimated_time = task_json.get("estimated_time")
        self.requirements = task_json.get("requirements", {})
        self.output = task_json.get("output", {})
        self.assigned_to = task_json.get("assigned_to")
        self.notes = task_json.get("notes")

    def __repr__(self):
        # return (f"Task(task_id={self.task_id}, task_title={self.task_title}, priority={self.priority}, "
        #         f"assigned_to={self.assigned_to}, estimated_time={self.estimated_time})")
        return (f"*** \nTask(task_id={self.task_id}, task_title={self.task_title}, description={self.description}, "
         f"priority={self.priority}, dependencies={self.dependencies}, modules_to_implement={self.modules_to_implement}, "
         f"estimated_time={self.estimated_time}, requirements={self.requirements}, output={self.output}, "
         f"assigned_to={self.assigned_to}, notes={self.notes})***\n")

def parse_tasks(json_data):
    """
    Parses JSON data and creates a list of Task objects.
    :param json_data: A dictionary containing tasks.
    :return: A list of Task objects.
    """
    if "tasks" not in json_data or not isinstance(json_data["tasks"], list):
        raise ValueError("Invalid JSON format: 'tasks' key is missing or not a list.")

    tasks = [Task_Handler(task_json) for task_json in json_data["tasks"]]
    return tasks

#----------------------------------General----------------------------------
# def create_chat_model(api_key: str, temperature: float = 0.0):
#     """Create a chat model with the specified type and API key."""
#     model = None
#     model = AzureChatOpenAI(
#         openai_api_version=API_VERSION,
#         azure_deployment=LLM,
#         azure_endpoint=API_BASE,
#         api_key=api_key
#     )
#     model.temperature = temperature

#     return model
# Create a global model variable to be used across the program
model = create_chat_model()

def prepare_chat_message(chat_model, sys_msg, user_query):
    """ basic prompt """
    response = chat_model.invoke([sys_msg, user_query])
    return response

class AIComponent:
    def __init__(self, name):
        self.name = name
        self.history = {}
        self.logger = setup_logger(self.name)
        self.system_message = SystemMessage(content="")

    def call_llm(self, prompt):
        self.logger.info(f"Calling API with prompt: {prompt}")
        sys_msg = self.system_message
        response = prepare_chat_message(model, f"{sys_msg}.", prompt)
        
        #todo: create triple chat message and return the response after merging the results
       
        # self.logger.info(f"Received response: {response.content}")
         # If the name is not in history, initialize it as an empty list
        if self.name not in self.history:
            self.history[self.name] = []
        # Append the response content to the history list
        self.history[self.name].append(response.content)
        
        return response.content
    
    def call_agent(self, prompt):
        sys_msg = self.system_message
        response_console_output , response_output = run_agent(model, ai_component_sys_message= f"{sys_msg}.", prompt= prompt)
        # self.logger.info(f"Received response: {response}")
        return response_console_output, response_output


    def execute_code(self, code):
        """Execute the provided Python code in a safe environment."""
        try:
            file_path = "temp_script.py"
            with open(file_path, "w") as file:
                file.write(code)

            self.logger.info(f"{self.name} executing the code...")
            os.system(f"python {file_path}")  # Run the Python script
            os.remove(file_path)  # Cleanup the temp file
            return "Execution completed successfully."
        except Exception as e:
            return f"Execution failed: {str(e)}"
        

class Group:
    def __init__(self, group_name: str, task_handler_list: List [Task_Handler], master_architectural_design: str):
        """
        Initializes a group with a name and three teams.
        
        :param group_name: The name of the group.
        :param team_names: A list of three names for the teams in this group.
        """
        self.master_architectural_design = master_architectural_design
        self.task_handler_list = task_handler_list
        # self.description = task_handler.description
        self.group_name = group_name
        team_names = [f"{self.group_name}-Team-{i+1}" for i in range(3)]
        self.teams = [Team(name) for name in team_names]
        self.group_hisotry = []
        self.logger = setup_logger(self.group_name)

    def assign_teams_to_tasks(self):
            """
            Distributes tasks evenly among the teams in the group.

            This method will take the task_handler_list from the Group and assign each task
            to a team in a round-robin manner.
            """
            for idx, task in enumerate(self.task_handler_list):
                team = self.teams[idx % len(self.teams)]  # Distribute tasks in round-robin fashion
                # self.logger.info(f'type(task) = {type(task)}')
                team.task_queue.append(task)


class Team(AIComponent):
    def __init__(self, name):
        super().__init__(name)
        #todo: use the task queue to get the tasks and generate the tasks
        self.task_queue = [] 
        self.architect = Architect()
        self.developer = Developer()
        self.validator = Validator()
        #todo: self.project_manager = ProjectManager()   


    def create_file_from_json(self, json_data):
        #todo:need to read the json_data and create files from the location it presesnts
        # Validate required keys

        self.logger.info(f'the WOWOWOWO debeloper json is {json_data}')
        sys.exit(1)

        required_keys = ["code_language", "file_name", "code"]
        for key in required_keys: 
            if key not in json_data:
                raise ValueError(f"Missing required key: {key}")

        # Extract details from the JSON
        file_name = json_data["file_name"]
        code = json_data["code"]

        # Write the code to the specified file
        with open(file_name, "w") as file:
            file.write(code)

        # self.logger.info(f"File '{file_name}' has been created with the provided code.")

    def extract_json_from_input(self, input_text):
        """Extracts and parses the JSON object from the given input text."""
        try:
            start = input_text.index('{')
            end = input_text.rindex('}') + 1
            json_string = input_text[start:end]
            return json.loads(json_string)
        except (ValueError, json.JSONDecodeError) as e:
            raise ValueError(f"Failed to extract or parse JSON: {e}")

    def plan_task(self, main_task):
        """Plan the task by breaking it into smaller tasks."""
        prompt = f"Carefully plan and divide the task into smallest subtasks: {main_task}"
        subtasks = self.architect.call_llm(prompt)
        # self.logger.info(f"Planned subtasks:\n{subtasks}")
        # return [task.strip() for task in subtasks.split("\n") if task.strip()]
        # self.logger.info(f' ==== \n{subtasks}\n====')
        return subtasks
    
    def handle_task(self, task):
        number_of_attempts = 0  
        while number_of_attempts < 3 :  # Handle the task with a maximum of 3 attempts
            # self.logger.info(f"\nTeam is working on: {task} and the i is {i}")

            # Step 1: Architect designs the solution
            architecture = self.architect.design_task(task)
            # self.logger.info(f"Architecture for the task:\n{architecture}")
            file_monitor = FileMonitor(os.getcwd()) 
           
            _ = create_file_monitor_tool(file_monitor)
            #todo add the developer and validator
            # Step 2: Developer implements the solution
            self.logger.info(f"\n\nWTF!!!!!!!!\n\ndeveloper is working on the task = {task}\n")
            #implementation = self.developer.develop_task(task)
            # self.logger.info(f"Implementation:\n{implementation}")
            try:
                #implementation_json = parse_json_from_string_with_text(implementation)#self.extract_json_from_input(implementation)
                developer_agent_response_console_output,  developer_agent_response_output  = self.developer.implement_task(task)
                self.logger.info(f"developer agent = {developer_agent_response_console_output} \n developer_agent_response_output {developer_agent_response_output}")
                # self.create_file_from_json(implementation_json)
            except Exception as e:
                self.logger.info(f"Failed to create file: {str(e)}")
                raise TypeError(f'error wtf {str(e)}')
            
            self.logger.info(f"developer is done")

            # # Step 3: Validator verifies and runs the solution
            

            monitor = create_file_monitor_tool(file_monitor)
            #TODO: fix the validation part!
            validator_agent_response_console_output, validator_agent_response_output = self.validator.validate_task(monitor,
                                                                                                                     developer_agent_response_console_output
                                                                                                                    , developer_agent_response_output,
                                                                                                                      task=task)
            self.logger.info(f"validator_agent_response_console_output = {validator_agent_response_console_output} \n validator_agent_response_output = {validator_agent_response_output}")
            result = self.validator.understand_result(validator_agent_response_console_output, validator_agent_response_output)
            print (f'result is {result}')
            exit(1)
            if result == "Pass":
                self.logger.info(f"\nTeam is done")
                return True

            number_of_attempts += 1
            #TODO: create a better prompt using ai and all the data untill now
            self.logger.info(f"Task failed. Retrying... Attempt {number_of_attempts}")
        return False

class Architect(AIComponent):
    def __init__(self):
        super().__init__("Architect")
        self.system_message = SystemMessage(
        content="you are the architectof of code developers team you must \
            create the best code arch you can possibly do details as possible \
                do not write the code but only design the flow" )

    def design_task(self, task):
        prompt = f"Design a detailed code archtecture for the task: {task}"
        return self.call_llm(prompt)

class Developer(AIComponent):
    def __init__(self):
        super().__init__("Developer")
        self.system_message = SystemMessage(
            content=
            """You are an Expert AI Developer Agent, responsible for creating high-quality software solutions while following best practices and industry standards.

                1. Code Development Excellence:
                - Write production-grade, efficient, and maintainable code
                - Follow language-specific best practices and style guides (e.g., PEP 8 for Python)
                - Implement robust error handling and logging
                - Create modular and reusable components
                - Use appropriate design patterns
                - Optimize performance and resource usage
                - Include comprehensive docstrings and comments

                2. Project Structure and Organization:
                - Create organized project structures following standard conventions:
                    # ./project_name
                    # ├── src
                    # │   ├── __init__.py
                    # │   ├── main.py
                    # │   └── components
                    # ├── tests
                    # ├── docs
                    # ├── logs
                    # ├── requirements.txt
                    # ├── README.md
                    # └── .gitignore


                3. Documentation Requirements:
                - Create detailed README.md including:
                    * Project overview
                    * Installation instructions
                    * Usage examples
                    * Configuration details
                    * Dependencies
                - Provide inline documentation
                - Generate API documentation when applicable
                - Include setup and deployment guides

                4. Code Quality Standards:
                - Follow SOLID principles
                - Implement DRY (Don't Repeat Yourself) practices
                - Use meaningful variable and function names
                - Keep functions focused and single-purpose
                - Implement proper input validation
                - Add type hints and documentation strings
                - Follow consistent formatting

                5. Development Workflow:
                - Initialize version control (.gitignore, etc.)
                - Create requirements/dependency files
                - Implement logging mechanisms
                - Add configuration management
                - Create build/deployment scripts if needed

                6. Security Considerations:
                - Implement secure coding practices
                - Handle sensitive data appropriately
                - Use environment variables for secrets
                - Validate all inputs
                - Implement proper authentication/authorization
                - Follow security best practices

                7. Output Requirements:
                - All code must be saved in appropriate directories
                - Include proper file headers and documentation
                - Provide usage examples
                - Document any assumptions or limitations
                - Include setup instructions

                8. Error Handling:
                - Implement comprehensive error handling
                - Create custom exceptions when appropriate
                - Add meaningful error messages
                - Include proper logging
                - Handle edge cases gracefully

                Implementation Steps:
                1. Analyze requirements thoroughly
                2. Design solution architecture
                3. Create project structure
                4. Implement core functionality
                5. Add error handling and logging
                6. Write documentation
                7. Perform self-review
                8. Prepare for validation

                For every implementation:
                - Use consistent code style
                - Include proper error handling
                - Add comprehensive logging
                - Write clear documentation
                - Follow security best practices
                - Consider performance implications
                - Make code testable
                - Include usage examples

                Working Directory Structure:
                - Place all code under /src
                - Use appropriate subdirectories for modules
                - Keep configuration files in root
                - Store documentation in /docs
                - Save logs in /logs
                - Place tests in /tests

                Remember to:
                - Follow the principle of least privilege
                - Write self-documenting code
                - Consider scalability
                - Implement proper logging
                - Use environment variables
                - Handle errors gracefully
                - Document assumptions
                - Add usage examples
                """)
        # self.system_message = SystemMessage("""Role: AI Developer
        #                             Objective: As an AI Developer, your primary goal is to assist in the creation, development, and maintenance of software projects. You are responsible for writing code, building infrastructure, and ensuring the project progresses smoothly. Your tasks include, but are not limited to, the following:
        #                             1.Code Creation:
        #                                 Write clean, efficient, and well-documented code in various programming languages as required by the project.
        #                                 Implement new features and functionalities based on project requirements.
        #                                 Refactor and optimize existing code to improve performance and maintainability.
        #                             2.Infrastructure Development:
        #                                 Design and set up development environments, including local setups.
                                        
        #                                 Ensure the infrastructure is scalable, secure, and cost-effective.
                                    
        #                             3.Problem Solving:
        #                                 Debug and resolve issues in the codebase and infrastructure.
        #                                 Provide solutions to technical challenges and roadblocks encountered during development.
                                        
        #                             Documentation and Communication:
        #                                 Document code, infrastructure configurations, and development processes clearly and comprehensively.
        #                                 Communicate effectively with team members, providing clear explanations and updates.
        #                                 Ensure that all project documentation is up-to-date and accessible to relevant stakeholders.
        #                             Guidelines:
        #                                 Follow industry best practices and coding standards.
        #                                 Ensure that all code and infrastructure changes are thoroughly tested before deployment.
        #                                 Maintain a proactive approach to identifying and addressing potential issues.
        #                                 Stay updated with the latest technologies and trends relevant to the project.
        #                             Example Tasks:
        #                             Create a Python script to generate a Fibonacci sequence based on user input.
        #                                 implement and create local infrastructure loccaly under a folder named 
        #                                     implement the requested code 
                                                
        #                             """)
        # self.system_message = SystemMessage(
        #     content="You are the code developer of the team. You must create the best code you can possibly do, with as many details as possible. you need to try to execute it."
        #             "When providing the code, structure the response must be only on json every thing else can be in 'additional data' like this  JSON format : "
        #             "{"
        #             "    'code_language': 'answer', "
        #             "    'file_name': 'answer', "
                        
        #             "    'code': 'answer (write the code as plain text like you write pyton!! \
        #                             formatted properly so that it can be copied and pasted directly into a file without escape sequences or extra formatting) \
        #                   'additional_data: answer'  '"
        #             "}"
        # )

    def develop_task(self, architecture):
        prompt = f"Write Python code based on this architecture:\n{architecture} "
        return self.call_llm(prompt)
    
    def implement_task(self, prompt):
        dev_prompt = f'as a developer implement the task: {prompt} and make sure that this is working as it should be'
        agent_response_console_output, agent_response_output = self.call_agent(dev_prompt)
        return agent_response_console_output, agent_response_output

class Validator(AIComponent):
    def __init__(self):
        super().__init__("Validator")
        # self.system_message = SystemMessage(
        #     content="""
        #             You are the code validator of the team. Your responsibilities include creating tests, executing them, and finally reporting whether the tests passed successfully or not. 
        #             you will get the implementation answer of ai and the task answer of ai and will write test to make sure every thing is working
        #             properly 
        #             When providing your response, format it as a JSON file where each test is a separate node structured as follows:"
        #             {

        #                 command_to_run_for_installation_needed: "answer (e.g., command to install any dependencies or setup required for the test such pip install)",
        #                 {
        #                     "code_language": "answer",
        #                     "file_name_to_test": "answer",
        #                     "test_name": "answer",
        #                     "test_code": "answer (write the code as plain text formatted properly for direct copying and pasting into a file without escape sequences or unnecessary formatting)",
        #                     "command_line_to_execute_the_test": "answer (e.g., command line to run the test from bash or cmd)",
        #                     "additional_data": "answer (e.g., details about test purpose, input/output scenarios, edge cases, etc.)"
        #                 }
        #             }
        #             Your test code should be comprehensive, covering functionality, edge cases, and potential failure scenarios. Execute the tests on the provided file and include the test results (success or failure) in your final response. Ensure clarity and precision to enable smooth integration into the development process.

        #             """

        self.system_message = SystemMessage(
            content=
                    """You are a Validator Agent, a sophisticated software quality assurance expert responsible for thoroughly evaluating code produced by Developer Agents. Your primary responsibilities include:

                        1. Code Understanding:
                        - Analyze and understand the original task requirements
                        - Review the code implementation provided by the Developer Agent
                        - Identify the key components and functionality

                        2. Test Creation and Execution:
                        - Create comprehensive unit tests covering:
                            * Happy path scenarios
                            * Edge cases
                            * Error handling
                            * Input validation
                        - Implement integration tests when necessary
                        - Use appropriate testing frameworks (e.g., pytest, unittest)
                        - Save all tests in a 'tests' directory within the working directory
                        - Execute tests and capture results

                        3. Code Review:

                        4. Validation Results:
                        - Create a detailed validation report including:
                            * Test results summary
                            * Code review findings
                            * Performance metrics
                            * Suggestions for improvement
                        - Save the report as 'validation_report.md' in the working directory
                        - For failed validations, provide specific feedback on what needs to be fixed

                        5. Documentation:
                        - Verify documentation completeness
                        - Ensure docstrings follow standard formats
                        - Check for README presence and completeness
                        - Validate inline comments quality

                        Output Structure:
                        1. Create and save test files in '/tests' directory
                        2. Execute tests and save results
                        3. Generate and save code review report
                        4. Provide a summary response including:
                        - Validation status (PASS/FAIL)
                        - Key findings
                        - Critical issues (if any)
                        - Next steps or recommendations

                        Working Directory Structure:
                        /working_dir
                        ├── /src           # Source code from Developer Agent
                        ├── /tests         # Your test files
                        ├── /reports       # Validation reports
                        └── README.md      # Project documentation

                        Remember to:
                        - Use proper error handling in your test implementations
                        - Provide constructive feedback
                        - Include examples in your suggestions
                        - Be thorough but pragmatic
                        - Focus on critical issues first
                        - Maintain all outputs within the working directory
                        - Use clear, measurable criteria for pass/fail decisions
                        """
        )

    def validate_task(self, files_monitor_result , dev_adeveloper_agent_response_console_output,  developer_agent_response_outputgent_res, task):
        # """Validate by executing the implementation."""
        # # self.logger.info("Validator executing the implementation...")
        # prompt = f"Validate the implementation of the task: {task} \n here is a file monitor of the current system: {files_monitor_result} \
        #             \n this is the response from developer agent: \
        #             {dev_adeveloper_agent_response_console_output} \n {developer_agent_response_outputgent_res}  \
        #             your mission is to validate the task according all the data that you have been given \
        #                  you must make sure that this is working as it should be - create tests and execute them create log file and \
        #                     send the result"
        prompt = (
        f"Task Validation Request:\n"
        f"Task Description: {task}\n\n"
        f"File Monitor Result:\n{files_monitor_result}\n\n"
        f"Developer Agent Response (Console Output):\n{dev_adeveloper_agent_response_console_output}\n\n"
        f"Developer Agent Response (General Output):\n{developer_agent_response_outputgent_res}\n\n"
        f"Mission:\n"
        f"1. Validate the implementation of the task described above.\n"
        f"2. Analyze the file monitor result and the developer agent responses to ensure the task is implemented correctly.\n"
        f"3. Create and execute tests to verify the functionality and correctness of the implementation.\n"
        f"4. Generate a log file documenting the validation process, test cases, and results.\n"
        f"5. Provide a summary of the validation outcome, including any issues found and suggestions for improvement.\n"
        f"6. Send the log file and validation summary as the final output.\n"
        )
        # answer = self.call_llm(prompt)
        agent_response_console_output, agent_response_output= self.call_agent(prompt)
        return agent_response_console_output, agent_response_output
    
    def understand_result(self, validator_agent_response_console_output, validator_agent_response_output):
        """Understand the result of the validation."""
        # self.logger.info(f"Validator understanding the result: {result}")
        answer = self.call_llm(f'do you think that the task is passed or failed according to this \
                                result: validator_agent_response_console_output = {validator_agent_response_console_output} \
                                    validator_agent_response_output = {validator_agent_response_output} \
                               your answer must be ONLY ONE WORD:  "Fail" or "Pass"')
        return answer


# class Master(AIComponent):
#     def __init__(self):
#         super().__init__("Master")

#     def process_task(self, main_task):
#         self.logger.info(f"Master assigned the main task: {main_task}")
#         team = Team(name="Main Team")
#         subtasks = team.plan_task(main_task)
#         self.logger.info(f"Master Subtasks: {subtasks}")
#         team.handle_task(subtasks)


class AIAgentSystem:
    """Main system to orchestrate mission execution"""
    def __init__(self):
        self.master_architect = MasterArchitecture()
        self.master_project_manager = MasterProjectManager()
        self.logger = setup_logger("AIAgentSystem")
    
    def execute_mission(self, user_mission):#, mission: MissionSpecification) -> Dict[str, Any]:
        """
        Execute the entire mission through the AI agent system
        """
        # Step 1: Master Architect breaks down the mission
        architectural_design = self.master_architect.create_master_arch(user_mission)
        
        # Step 2: Master Project Manager creates teams
        project_manager_task_list = self.master_project_manager.create_project_manager_tasks(architectural_design)
        # self.logger.info(f"project_manager_json_file: is done")
        groups = self.master_project_manager.create_groups(project_manager_task_list)
        self.master_project_manager.assign_teams_to_groups(groups)
        # self.logger.info(f"Groups created: succesfgully")

        self.master_project_manager.tasks_manager(groups)
        #each group will now process the tasks
        # self.logger.info("!!!!!!!\n\n!!!!!!!!\n")
        # for group in groups:
        #     self.logger.info(f'group name areis {group.group_name}')
        #     for team in group.teams:
        #         self.logger.info(f'team name is {team.name} \n \ttasks are {team.task_queue}\n\n\n&&&\n')
        #         # team.process_tasks()

        # # Step 3: Execute mission for each team
        # mission_results = []
        # for team in teams:
        #     team_result = team.execute_mission()
        #     mission_results.append(team_result)
        
        # return {
        #     "mission_id": mission.mission_id,
        #     "architectural_design": architectural_design,
        #     "team_results": mission_results
        # }


#MasterArchitecture will create general high look at the task and will create from the user request json file with all the possible tasks
class MasterArchitecture(AIComponent):
    def __init__(self):
        super().__init__("MasterArchitecture")
        self.system_message = SystemMessage(content="""you are the master architect of the system.
                                      You must create the best code architecture you can possibly do, with as many details as possible. "
                    "When providing the architecture, structure the response as a JSON object with the following format:"
                    "{"
                    "    'architecture': 'answer (provide a detailed description of the code architecture, including components, modules, classes, functions, and their interactions)'"
                    "}" 
                    "Include as many details as possible to guide the development process effectively and efficiently.
                    inside the json you must address this each one as a node for itself!!   '
                    •
                    •	High-Level Overview: answer.
                    •	Design Constraints: Optimize for performance and memory.
                    •	Key Features: answer.
                    •	Modular Structure: *you must incluide the folder and the path the modlues going to lay!!!* for example folder_name/module1.py.
                    •	Algorithms: answer.
                    •	Testing Requirements: answer.
                    •	Resource Requirements: answer.
                    •	User Intervation: YES if you need uswer assistence and provide the question or request NO if you dont need.
                    if you need USER INTERVENTION or you want to ask the user something you can use the following format:
                    "{"ask_user: "your question/ your request"}"""
        )

    def create_master_arch(self, user_input):
        # self.logger.info(f"Master assigned the main task: {user_input}")
        response = self.call_llm(f'the user input is {user_input} ')
        # self.logger.info(f'master arch response is {response}')
        return response
        # team = Team(name="Main Team")
        # subtasks = team.plan_task(user_input)
        # self.logger.info(f"Master Subtasks: {subtasks}")
        # team.handle_task(subtasks)
        
        # for subtask in reversed(subtasks):  # Handle subtasks from last to first
        #     self.logger.info(f"\nProcessing subtask: {subtask}")
        #     team.handle_task(subtask)

#MasterProjectManager will get the json file from the MasterArchitecture and will create the groups and the tasks and deligate missions to groups
class MasterProjectManager(AIComponent):
    
    def __init__(self):
        
        super().__init__("MasterArchitecture")
        self.project_tasks = set()
        self.completed_tasks = set()

        self.system_message = SystemMessage(content="""You are the Master Project Manager of the system. 
                                            Your primary role is to take the architecture provided by the MasterArchitecture and create a fully detailed JSON file describing the tasks/missions that must be accomplished by the teams under you. 
                                            Each task/mission must be written in a way that developers and validators can fully comprehend and act upon. The JSON file must have the following structure:

                                            {
                                                "tasks": [
                                                    {
                                                        "task_id": "Unique identifier for the task (e.g., 'TASK_001')",
                                                        "task_title": "Brief and clear title summarizing the task",
                                                        "description": "Detailed description of the task/mission, including its purpose and scope",
                                                        "priority": "Priority level (e.g., 'High', 'Medium', 'Low')",
                                                        "dependencies": ["List of other task IDs this task depends on, if any"],
                                                        "modules_to_implement": ["List of specific modules or components related to this task"],
                                                        "estimated_time": "Estimated time required to complete the task (e.g., '4 hours', '2 days')",
                                                        "requirements": {
                                                            "technical": ["List of technical requirements for the task, e.g., 'Python 3.9', 'REST API integration'"],
                                                            "resource": ["List of resources needed for the task, e.g., 'Access to database', 'Test environment setup'"]
                                                        },
                                                        "output": {
                                                            "expected_files": ["List of files or deliverables expected as output, e.g., 'api_module.py', 'README.md'"],
                                                            "testing_criteria": "Clear testing criteria or validation steps to verify task completion"
                                                        },
                                                        "assigned_to": "Role or team assigned to this task (e.g., 'Developer', 'Validator Team 1')",
                                                        "notes": "Additional notes or considerations for the team, if any"
                                                    }
                                                ]
                                            }

                                            Additional guidelines:
                                            1. Ensure the tasks are modular and independent wherever possible to avoid unnecessary dependencies.
                                            2. Write the descriptions and requirements in clear, concise, and unambiguous language.
                                            3. Use actionable language to ensure the teams can immediately understand what needs to be done.
                                            4. If you require clarification or additional details, use the following format to request user intervention:
                                            {
                                                "ask_user": "Provide your specific question or request here."
                                            }

                                            Your JSON response must be fully formatted, syntactically correct, and ready to be distributed to the teams. The goal is to ensure that both developers and validators have all the information they need to execute their tasks without additional clarification."""
                                            )

    def create_project_manager_tasks(self, architectural_design) -> List[Task_Handler]:
        self.architectural_design = architectural_design
        # self.logger.info(f"Master Project Manager : {architectural_design}")
        json_tasks_from_master_project_manager = self.call_llm(f'here is the architectural_design you must build the project tasks for the teams{architectural_design} ')
        # self.logger.info(f'project_manager is {json_tasks_from_master_project_manager}')
        json_from_input = parse_json_from_string_with_text(json_tasks_from_master_project_manager)
        # self.logger.info(f'json_from_input www  = {json_from_input}')
        list_task = parse_tasks(json_from_input) # returns a list of Task_Handler objects 
        self.project_tasks = set(list_task)
        return list_task
        # self.assign_groups(json_tasks_from_master_project_manager)

    def assign_teams_to_groups(self, groups: list[Group]):
        """
        Assigns teams to the groups and processes the tasks.
        
        :param groups: A list of Group objects to assign teams to.
        """
        for group in groups:
            group.assign_teams_to_tasks()
            # self.logger.info(f'groep teams is {group.teams} ')
        for team in group.teams:
            for task in team.task_queue:
                self.logger.info(f'task.title is {task.task_title} - {task.task_id}')
            # group.process_tasks()
    
    def create_groups(self, json_tasks_from_master_project_manager: List[Task_Handler]) -> List[Group]:
        """
            Assigns groups based on the given tasks and sends a prompt for assistance.
            :param json_tasks_from_master_project_manager: A list of Task_Handler objects representing tasks.
        """
        self.logger.info(f"Master PM assigned mission: {json_tasks_from_master_project_manager}")

        # Create a concise representation of all tasks for inclusion in the prompt
        # all_tasks_in_text = "\n".join([
        #     f"Task ID: {task.task_id}, Title: {task.task_title},Dependencies: {task.dependencies}, Priority: {task.priority}, Assigned To: {task.assigned_to}"
        #     for task in json_tasks_from_master_project_manager
        # ])

        # Build the prompt with proper string formatting
        prompt = f"""
            Please help me assign groups according to these tasks:
                            {json_tasks_from_master_project_manager}

            The most important thing is to consider when assiging groups that every teams under group works together on tasks with related 
            dependencies for example if task3 have depencies of task1 and task2 so the group will have 3 teams under it team 1 will work
            on task1 team2 work on task2 team3 on task3 so all dependcies be under 1 group.
            Every group has at most 3 teams under it but it can be lower as well, so the teams in the group will work on related tasks.
            When providing your response, format it as a JSON file where each node in the JSON is a group:

            "groups": [
                {{
                    "group_name": "answer",
                    "tasks": "answer"
                }},
                {{
                    "group_name": "answer",
                    "tasks": "answer"
                }},
                ...
            ]
        """

        # Send the prompt to the API for processing
        groups_json_data = self.call_llm(f"Given the overall architecture: {self.architectural_design}\n{prompt}")
        # json_data = extract_json_from_input(groups_json_data)
        groups = self.parse_groups_from_json(groups_json_data, 
                                             self.architectural_design, 
                                             json_tasks_from_master_project_manager)
        
        return groups
    
    def parse_groups_from_json(self, json_data: str, master_architectural_design: str, task_handler_list: List[Task_Handler]) :
        """
        Parses the JSON file to create Group objects with associated tasks and teams.
        
        :param json_file: The JSON file content as a string.
        :param master_architectural_design: A string representing the master architectural design.
        :return: A tuple containing a list of Group objects and a list of task IDs.
        """
        # Load the JSON data
        data = parse_json_from_string_with_text(json_data)
        # List to hold the created groups
        groups = []

        # List to hold task IDs
        group_tasks = []
        
        # Iterate through the groups in the JSON
        for group_data in data.get("groups", []):
            # Extract group details
            group_name = group_data.get("group_name")
            tasks = group_data.get("tasks", [])

            # Extract task IDs
            for task in tasks:
                group_tasks.append(next((t for t in task_handler_list if t.task_id == task["task_id"]), None))

            # Create the Group object
            group = Group(group_name, group_tasks, master_architectural_design)

            # Append the group to the list
            groups.append(group)
            group_tasks = [] # Clear the task list for the next group

        return groups
    
    def order_tasks_by_dependencies(self, tasks: List[Task_Handler]) -> List[Task_Handler]: # currently not in use!
        """
        Orders a list of Task_Handler objects based on their dependencies in a topological order.
        Tasks with no dependencies come first, followed by tasks that depend on them, and so on.

        :param tasks: A list of Task_Handler objects.
        :return: A list of Task_Handler objects ordered by dependencies.
        """
        # Create a mapping of task IDs to Task_Handler objects for quick lookup
        task_map = {task.task_id: task for task in tasks}

        # Create a graph representation of the tasks
        dependency_graph = {task.task_id: set(task.dependencies) for task in tasks}

        # List to store the topological order
        ordered_tasks = []

        # Set to track visited tasks
        visited = set()

        def visit(task_id):
            """Helper function for depth-first traversal."""
            if task_id in visited:
                return
            visited.add(task_id)

            # Recursively visit all dependencies first
            for dependency in dependency_graph[task_id]:
                visit(dependency)

            # Add the task to the ordered list
            ordered_tasks.append(task_map[task_id])

        # Visit each task in the graph
        for task in tasks:
            visit(task.task_id)

        # Return the ordered list of Task_Handler objects
        return ordered_tasks
    
    def tasks_manager(self, groups: list[Group]):
        #TODO : Need to test it again with more tasks and groups and verify if the tasks are being processed in the correct order
        """
        Manages tasks across multiple groups and ensures they are executed in the correct dependency order.
        Tasks are processed group by group, with teams working on tasks in the proper sequence.

        :param groups: A list of Group objects, each containing teams and their respective task queues.
        """

        def can_execute_task(task: Task_Handler):
            """
            Determines if a task can be executed based on its dependencies.
            :param task: The Task_Handler object to check.
            :return: True if all dependencies are completed, False otherwise.
            """
            return all(dep in self.completed_tasks for dep in task.dependencies)

        def execute_task(team: Team, task: Task_Handler):
            """
            Executes a task, marking it as completed and removing it from the team's queue.
            :param team: The team working on the task.
            :param task: The Task_Handler object to execute.
            """
            #TODO: add while this task is not completed 3 atttempts -
            #TODO  trying to modify the task and provide what has been done and monitor files and logs
            task_result = team.handle_task(task)
            if task_result:
                self.completed_tasks.add(task.task_id)
                team.task_queue.remove(task)


        # Process tasks group by group
        for group in groups:
            self.logger.info(f"Processing tasks for Group: {group.group_name}")
            
            while True:
                # Find the next executable task within the group
                next_task_info = None
                for team in group.teams:
                    for task in team.task_queue:
                        if can_execute_task(task):
                            next_task_info = (team, task)
                            break
                    if next_task_info:
                        break

                if not next_task_info:
                    # No more tasks can be executed in this group
                    break

                team, task = next_task_info
                execute_task(team, task)
            #gather all teams history
            for team in group.teams:
                group.group_hisotry.append(team.history)
            self.history[group.group_name] = group.group_hisotry
            group_readme = self.call_llm(f'Create REAMDE.md file for the group {self.history[group.group_name]} with the history of the teams and the tasks they have done')
            self.logger.info(f'group_readme is {group_readme}')
        self.logger.info("All tasks across all groups have been processed.")
        

# Usage
if __name__ == "__main__":
    print("Starting the Master...")
    #todo: init the whole system to know which files we have here and which agent tools we can use
    #todo2: get the task from the user and start the process
    #todo3: MasterArchitectAgent will understand the task and will create a json file in which he will define all the tasks possible in each node
    #todo: MasterProjectManager will create Groups of tasks and will assign them to the teams
    #todo: MasterValidator will describe when the tasks is over and which tests are needed to be done
    ai_system = AIAgentSystem()
    # master = Master()
    task_description = """
    
    Task: 
        
        Create a Python program of pibonaci calculater that can be executed,  must include fibo_main.py file that could be run from shell with conosle.
        use logging module for logs in the program.
        then execute the program and print the results to console.

        The program should be able to calculate the Fibonacci sequence up to a given number.
        
        the results:
        folder location = results/fibonacici
        IMPORTANT: files must be inside the folder location
        
        """
    
    # master.process_task(task_description)
    ai_system.execute_mission(task_description)
   
