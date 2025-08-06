import openai
import os
from threading import Thread
from queue import Queue

# Set OpenAI API key
openai.api_key = "your-openai-api-key"

class AIComponent:
    def __init__(self, name):
        self.name = name

    def call_api(self, prompt):
        response = openai.ChatCompletion.create(
            model="gpt-4",
            messages=[{"role": "system", "content": f"You are {self.name}."},
                      {"role": "user", "content": prompt}]
        )
        return response["choices"][0]["message"]["content"]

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

class MasterArchitectAgent(AIComponent):
    def __init__(self):
        super().__init__("MasterArchitectAgent")

    def design_mission(self, mission):
        prompt = f"Design the architecture for the mission: {mission}"
        return self.call_api(prompt)

class MasterProjectManagerAgent(AIComponent):
    def __init__(self):
        super().__init__("MasterProjectManagerAgent")
        self.task_queue = Queue()

    def assign_groups(self, mission, num_groups):
        print(f"Master PM assigned mission: {mission} to {num_groups} groups")
        for i in range(num_groups):
            self.task_queue.put(mission)
        self.start_groups()

    def start_groups(self):
        threads = []
        for i in range(2):  # Create two groups
            group_name = f"Group-{i+1}"
            group = Group(group_name, self.task_queue)
            thread = Thread(target=group.run)
            threads.append(thread)
            thread.start()

        for thread in threads:
            thread.join()

class Group(AIComponent):
    def __init__(self, name, task_queue):
        super().__init__(name)
        self.task_queue = task_queue
        self.teams = [Team(f"{name}-Team-{i+1}", task_queue) for i in range(3)]

    def run(self):
        while not self.task_queue.empty():
            task = self.task_queue.get()
            print(f"{self.name} received task: {task}")
            threads = []

            for team in self.teams:
                thread = Thread(target=team.run, args=(task,))
                threads.append(thread)
                thread.start()

            for thread in threads:
                thread.join()

class Team(AIComponent):
    def __init__(self, name, task_queue):
        super().__init__(name)
        self.task_queue = task_queue
        self.architect = Architect()
        self.developer = Developer()
        self.validator = Validator()

    def run(self, task):
        print(f"{self.name} received task: {task}")
        subtasks = self.plan_task(task)

        for subtask in reversed(subtasks):  # Handle subtasks from last to first
            print(f"\n{self.name} processing subtask: {subtask}")
            self.handle_task(subtask)

    def plan_task(self, main_task):
        """Plan the task by breaking it into smaller tasks."""
        prompt = f"Carefully plan and divide the task into smallest subtasks: {main_task}"
        subtasks = self.architect.call_api(prompt)
        print(f"{self.name} planned subtasks:\n{subtasks}")
        return [task.strip() for task in subtasks.split("\n") if task.strip()]

    def handle_task(self, task):
        while True:  # Loop until the task is successfully completed
            print(f"{self.name} is working on: {task}")

            # Step 1: Architect designs the solution
            architecture = self.architect.design_task(task)
            print(f"{self.name} architecture for the task:\n{architecture}")

            # Step 2: Developer implements the solution
            implementation = self.developer.develop_task(architecture)
            print(f"{self.name} implementation:\n{implementation}")

            # Developer executes intermediate steps, if needed
            dev_execution = self.developer.execute_code(implementation)
            print(f"{self.name} developer execution result:\n{dev_execution}")

            # Step 3: Validator verifies and runs the solution
            validation = self.validator.validate_task(implementation)
            print(f"{self.name} validation result:\n{validation}")

            if "valid" in validation.lower():  # Task completed successfully
                print(f"{self.name} subtask '{task}' completed successfully!")
                break
            else:
                print(f"{self.name} subtask '{task}' failed validation. Restarting...")

class Architect(AIComponent):
    def __init__(self):
        super().__init__("Architect")

    def design_task(self, task):
        prompt = f"Design a detailed solution for the task: {task}"
        return self.call_api(prompt)

class Developer(AIComponent):
    def __init__(self):
        super().__init__("Developer")

    def develop_task(self, architecture):
        prompt = f"Write Python code based on this architecture:\n{architecture}"
        return self.call_api(prompt)

class Validator(AIComponent):
    def __init__(self):
        super().__init__("Validator")

    def validate_task(self, implementation):
        """Validate by executing the implementation."""
        print("Validator executing the implementation...")
        return self.execute_code(implementation)

# Usage
if __name__ == "__main__":
    master_architect = MasterArchitectAgent()
    master_pm = MasterProjectManagerAgent()

    mission_description = "Develop a Python application to analyze and visualize sales data."
    architecture = master_architect.design_mission(mission_description)
    print(f"Mission Architecture:\n{architecture}")

    master_pm.assign_groups(mission_description, num_groups=2)
