import json
import re
import sys
import openai
import os
import os
from typing import List
from langchain_openai import AzureChatOpenAI
from langchain.schema import HumanMessage
from langchain.schema import SystemMessage
from langchain.prompts.chat import ChatPromptTemplate
from langchain.schema import BaseOutputParser
from langchain_community.embeddings import AzureOpenAIEmbeddings

API_BASE = os.getenv("AZ_OPENAI_API_BASE")
API_KEY = os.getenv("AZ_OPENAI_API_KEY")
API_VERSION = os.getenv("AZ_OPENAI_API_VERSION")
LLM = os.getenv("AZ_OPENAI_LLM")
API_BASE = os.getenv("AZ_OPENAI_API_BASE")
print(f"API_BASE: {API_BASE}")
print(f"api_version: {API_VERSION}")
print(f"API_KEY: {API_KEY}")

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
def create_chat_model(api_key: str, temperature: float = 0.0):
    """Create a chat model with the specified type and API key."""
    model = None
    model = AzureChatOpenAI(
        openai_api_version=API_VERSION,
        azure_deployment=LLM,
        azure_endpoint=API_BASE,
        api_key=api_key
    )
    model.temperature = temperature

    return model

def prepare_chat_message(chat_model, sys_msg, user_query):
    """ basic prompt """
    response = chat_model.invoke([sys_msg, user_query])
    return response

class AIComponent:
    def __init__(self, name):
        self.name = name

    def call_api(self, prompt):
        model = create_chat_model(API_KEY)
        sys_msg = self.system_message
        print(f"** {self.name} **\n\n")
        print(f"**prompt =  {prompt} **\n\n")
        print(f"** {sys_msg} **]\n\n")
        response = prepare_chat_message(model, f"{sys_msg}.", prompt)
        #todo: create triple chat message and return the response after merging the results
        return response.content

    def execute_code(self, code):
        """Execute the provided Python code in a safe environment."""
        try:
            file_path = "temp_script.py"
            with open(file_path, "w") as file:
                file.write(code)

            print(f"{self.name} executing the code...")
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
        
    # def assign_teams_to_tasks(self):
    #      """
    #     Distributes tasks evenly among the teams in the group.
        
    #     :param tasks: A list of task dictionaries to assign to the teams.
    #     """
    #     for idx, task in enumerate(self.task_handler_list):
    #         team = self.teams[idx % len(self.teams)]
    #         team.task_queue.append(task)
        

    def assign_teams_to_tasks(self):
            """
            Distributes tasks evenly among the teams in the group.

            This method will take the task_handler_list from the Group and assign each task
            to a team in a round-robin manner.
            """
            for idx, task in enumerate(self.task_handler_list):
                team = self.teams[idx % len(self.teams)]  # Distribute tasks in round-robin fashion
                print(f'type(task) = {type(task)}')
                team.task_queue.append(task)

    def process_tasks(self):
        """
        Processes the tasks assigned to each team in the group.
        """
        for team in self.teams:
            print(f"\nProcessing tasks for team: {team.name}")
            while team.task_queue:
                task = team.task_queue.pop(0)
                self.execute_task(team, task)

    def execute_task(self, team, task):
        print(f"Executing task: {task}")
        """
        Executes a task by delegating to the appropriate member of the team.
        
        :param team: The team handling the task.
    #     :param task: The task dictionary with details for execution.
    #     """
        #todo: execute task 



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
        # Validate required keys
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

        print(f"File '{file_name}' has been created with the provided code.")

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
        subtasks = self.architect.call_api(prompt)
        print(f"Planned subtasks:\n{subtasks}")
        # return [task.strip() for task in subtasks.split("\n") if task.strip()]
        print(f' ==== \n{subtasks}\n====')
        return subtasks
    
    def handle_task(self, task):
        for i in range(1):# while True:  # Loop until the task is successfully completed
            print(f"\nTeam is working on: {task} and the i is {i}")

            # Step 1: Architect designs the solution
            architecture = self.architect.design_task(task)
            print(f"Architecture for the task:\n{architecture}")
            

            #todo add the developer and validator
            # Step 2: Developer implements the solution
            implementation = self.developer.develop_task(task)
            print(f"Implementation:\n{implementation}")
            try:
                implementation_json = self.extract_json_from_input(implementation)
                self.create_file_from_json(implementation_json)
            except Exception as e:
                print(f"Failed to create file: {str(e)}")
                raise TypeError(f'{str(e)}')
            
            print(f"developer is done")


            # # Step 3: Validator verifies and runs the solution
            validation = self.validator.validate_task(implementation, task=task)
            #todo: now take the validation to an agent that will be as executer - develop the tests validation wrote
            #todo: the agent will be the one that will run the tests and will give the final result
            #todo: and to run command to install the dependencies
            print(f"Validation result:\n{validation}")
            print(f"\nTeam is done")

            # if "valid" in validation.lower():  # Task completed successfully
            #     print(f"Subtask '{task}' completed successfully!")
            #     break
            # else:
            #     print(f"Subtask '{task}' failed validation. Restarting...")

class Architect(AIComponent):
    def __init__(self):
        super().__init__("Architect")
        self.system_message = SystemMessage(
        content="you are the architectof of code developers team you must \
            create the best code arch you can possibly do details as possible \
                do not write the code but only design the flow" )

    def design_task(self, task):
        prompt = f"Design a detailed code archtecture for the task: {task}"
        return self.call_api(prompt)

class Developer(AIComponent):
    def __init__(self):
        super().__init__("Developer")
        self.system_message = SystemMessage(
            content="You are the code developer of the team. You must create the best code you can possibly do, with as many details as possible. "
                    "When providing the code, structure the response must be only on json every thing else can be in 'additional data' like this  JSON format : "
                    "{"
                    "    'code_language': 'answer', "
                    "    'file_name': 'answer', "
                    "    'code': 'answer (write the code as plain text like you write pyton!!! no \n and shit like that, \
                                    formatted properly so that it can be copied and pasted directly into a file without escape sequences or extra formatting) \
                          'additional_data: answer'  '"
                    "}"
        )

    def develop_task(self, architecture):
        prompt = f"Write Python code based on this architecture:\n{architecture} "
        return self.call_api(prompt)

class Validator(AIComponent):
    def __init__(self):
        super().__init__("Validator")
        self.system_message = SystemMessage(
            content="""
                    You are the code validator of the team. Your responsibilities include creating tests, executing them, and finally reporting whether the tests passed successfully or not. 
                    you will get the implementation answer of ai and the task answer of ai and will write test to make sure every thing is working
                    properly 
                    When providing your response, format it as a JSON file where each test is a separate node structured as follows:"
                    {

                        command_to_run_for_installation_needed: "answer (e.g., command to install any dependencies or setup required for the test such pip install)",
                        {
                            "code_language": "answer",
                            "file_name_to_test": "answer",
                            "test_name": "answer",
                            "test_code": "answer (write the code as plain text formatted properly for direct copying and pasting into a file without escape sequences or unnecessary formatting)",
                            "command_line_to_execute_the_test": "answer (e.g., command line to run the test from bash or cmd)",
                            "additional_data": "answer (e.g., details about test purpose, input/output scenarios, edge cases, etc.)"
                        }
                    }
                    Your test code should be comprehensive, covering functionality, edge cases, and potential failure scenarios. Execute the tests on the provided file and include the test results (success or failure) in your final response. Ensure clarity and precision to enable smooth integration into the development process.

                    """
        )

    def validate_task(self, implementation, task):
        """Validate by executing the implementation."""
        print("Validator executing the implementation...")
        return self.call_api(f'here is the implementation from developer:{ implementation} and here is the task from architect: {task}')


class Master(AIComponent):
    def __init__(self):
        super().__init__("Master")

    def process_task(self, main_task):
        print(f"Master assigned the main task: {main_task}")
        team = Team(name="Main Team")
        subtasks = team.plan_task(main_task)
        print(f"Master Subtasks: {subtasks}")
        team.handle_task(subtasks)


class AIAgentSystem:
    """Main system to orchestrate mission execution"""
    def __init__(self):
        self.master_architect = MasterArchitecture()
        self.master_project_manager = MasterProjectManager()
    
    def execute_mission(self, user_mission):#, mission: MissionSpecification) -> Dict[str, Any]:
        """
        Execute the entire mission through the AI agent system
        """
        # Step 1: Master Architect breaks down the mission
        architectural_design = self.master_architect.create_master_arch(user_mission)
        
        # Step 2: Master Project Manager creates teams
        project_manager_task_list = self.master_project_manager.create_project_manager_tasks(architectural_design)
        print(f"project_manager_json_file: is done")
        groups = self.master_project_manager.create_groups(project_manager_task_list)
        self.master_project_manager.assign_teams_to_groups(groups)
        print(f"Groups created: succesfgully")

        self.master_project_manager.tasks_manager(groups)
        #each group will now process the tasks
        # print("!!!!!!!\n\n!!!!!!!!\n")
        # for group in groups:
        #     print(f'group name areis {group.group_name}')
        #     for team in group.teams:
        #         print(f'team name is {team.name} \n \ttasks are {team.task_queue}\n\n\n&&&\n')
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
                    •	High-Level Overview: answer.
                    •	Design Constraints: Optimize for performance and memory.
                    •	Key Features: answer.
                    •	Modular Structure: answer.
                    •	Algorithms: answer.
                    •	Testing Requirements: answer.
                    •	Resource Requirements: answer.
                    •	User Intervation: YES if you need uswer assistence and provide the question or request NO if you dont need.
                    if you need USER INTERVENTION or you want to ask the user something you can use the following format:
                    "{"ask_user: "your question/ your request"}"""
        )

    def create_master_arch(self, user_input):
        print(f"Master assigned the main task: {user_input}")
        response = self.call_api(f'the user input is {user_input} ')
        print(f'master arch response is {response}')
        return response
        # team = Team(name="Main Team")
        # subtasks = team.plan_task(user_input)
        # print(f"Master Subtasks: {subtasks}")
        # team.handle_task(subtasks)
        
        # for subtask in reversed(subtasks):  # Handle subtasks from last to first
        #     print(f"\nProcessing subtask: {subtask}")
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
        print(f"Master Project Manager : {architectural_design}")
        json_tasks_from_master_project_manager = self.call_api(f'here is the architectural_design you must build the project tasks for the teams{architectural_design} ')
        print(f'project_manager is {json_tasks_from_master_project_manager}')
        json_from_input = parse_json_from_string_with_text(json_tasks_from_master_project_manager)
        print(f'json_from_input www  = {json_from_input}')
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
            print(f'groep teams is {group.teams} ')
        for team in group.teams:
            for task in team.task_queue:
                print(f'task.title is {task.task_title} - {task.task_id}')
            # group.process_tasks()
    
    def create_groups(self, json_tasks_from_master_project_manager: List[Task_Handler]) -> List[Group]:
        """
            Assigns groups based on the given tasks and sends a prompt for assistance.
            :param json_tasks_from_master_project_manager: A list of Task_Handler objects representing tasks.
        """
        print(f"Master PM assigned mission: {json_tasks_from_master_project_manager}")

        # Create a concise representation of all tasks for inclusion in the prompt
        all_tasks_in_text = "\n".join([
            f"Task ID: {task.task_id}, Title: {task.task_title},Dependencies: {task.dependencies}, Priority: {task.priority}, Assigned To: {task.assigned_to}"
            for task in json_tasks_from_master_project_manager
        ])

        # Build the prompt with proper string formatting
        prompt = f"""
            Please help me assign groups according to these tasks:
                            {all_tasks_in_text}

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
        groups_json_data = self.call_api(f"Given the overall architecture: {self.architectural_design}\n{prompt}")
        print(f"parsing groups: {groups_json_data}")
        # json_data = extract_json_from_input(groups_json_data)
        groups = self.parse_groups_from_json(groups_json_data, 
                                             self.architectural_design, 
                                             json_tasks_from_master_project_manager)
        print(f"Groups created: {groups}")
        
        return groups
    
    def parse_groups_from_json(self, json_data: str, master_architectural_design: str, task_handler_list: List[Task_Handler]) :
        """
        Parses the JSON file to create Group objects with associated tasks and teams.
        
        :param json_file: The JSON file content as a string.
        :param master_architectural_design: A string representing the master architectural design.
        :return: A tuple containing a list of Group objects and a list of task IDs.
        """
        # Load the JSON data
        print(f'json_data: {json_data}\n\n\n\n\n')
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
            print(f'group_tasks ** : {group_tasks}')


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
            print(f"$$ Team {team.name} is executing task {task.task_id}: {task.task_title}")
            team.handle_task(task)
            self.completed_tasks.add(task.task_id)
            team.task_queue.remove(task)

        # Process tasks group by group
        for group in groups:
            print(f"Processing tasks for Group: {group.group_name}")
            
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

        print("All tasks across all groups have been processed.")
        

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
    task_description = "Create a Python program that can be executed and run must include main.py on shell with conosle so i can see it and to calculate and print the Fibonacci sequence up to 100."
    # master.process_task(task_description)
    ai_system.execute_mission(task_description)
   
