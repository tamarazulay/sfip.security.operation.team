import os
from typing import Dict, List, Optional
from langchain_openai import AzureChatOpenAI
from langchain.tools import Tool, StructuredTool
import sys
from logger import setup_logger
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

API_BASE = "https://sfip-ai-poc-ai-search-01.search.windows.net"#os.getenv("AZ_OPENAI_API_BASE")
API_KEY = os.getenv("AZ_OPENAI_API_KEY")
API_VERSION = "2024-02-15-preview"#os.getenv("AZ_OPENAI_API_VERSION")
LLM = "idan-c7e267c5-808b-4765-8b64-cc5ad68ece5e-gpt-4"#os.getenv("AZ_OPENAI_LLM")
API_BASE = "https://sfip-ai-poc.openai.azure.com/"#os.getenv("AZ_OPENAI_API_BASE")


class FileMonitor:
    def __init__(self, work_dir: str):
        self.work_dir = work_dir
        self.logger = setup_logger("FileMonitor")
        self.last_check = {}
        self._update_file_timestamps()

    def _update_file_timestamps(self):
        """Update the timestamp dictionary for all files"""
        for root, _, files in os.walk(self.work_dir):
            for file in files:
                full_path = os.path.join(root, file)
                self.last_check[full_path] = os.path.getmtime(full_path)

    def _get_directory_tree(self) -> str:
        """Generate a text representation of the directory tree"""
        tree_str = []
        for root, dirs, files in os.walk(self.work_dir):
            level = root.replace(self.work_dir, '').count(os.sep)
            indent = '│   ' * (level - 1) + '├── ' if level > 0 else ''
            tree_str.append(f'{indent}{os.path.basename(root)}/')
            
            for file in files:
                indent = '│   ' * level + '├── '
                tree_str.append(f'{indent}{file}')
        self.logger.info('\n'.join(tree_str))
        return '\n'.join(tree_str)

    def _find_log_files(self) -> List[str]:
        """Find all log files in the directory"""
        log_files = []
        for root, _, files in os.walk(self.work_dir):
            for file in files:
                if file.endswith('.log'):
                    rel_path = os.path.relpath(os.path.join(root, file), self.work_dir)
                    log_files.append(rel_path)
        return log_files

    def check_changes(self) -> Dict:
        """Check for file changes and get directory information"""
        current_files = {}
        changed_files = []
        new_files = []
        deleted_files = []

        # Get current state
        for root, _, files in os.walk(self.work_dir):
            for file in files:
                full_path = os.path.join(root, file)
                current_files[full_path] = os.path.getmtime(full_path)

        # Check for changes
        for file_path, current_time in current_files.items():
            if file_path in self.last_check:
                if current_time > self.last_check[file_path]:
                    rel_path = os.path.relpath(file_path, self.work_dir)
                    changed_files.append(rel_path)
            else:
                rel_path = os.path.relpath(file_path, self.work_dir)
                new_files.append(rel_path)

        # Check for deleted files
        for file_path in self.last_check:
            if file_path not in current_files:
                rel_path = os.path.relpath(file_path, self.work_dir)
                deleted_files.append(rel_path)

        # Update last check
        self.last_check = current_files

        return {
            "directory_tree": self._get_directory_tree(),
            "log_files": self._find_log_files(),
            "changes": {
                "new_files": new_files,
                "changed_files": changed_files,
                "deleted_files": deleted_files
            }
        }
    

def create_file_monitor_tool(monitor: FileMonitor) -> Tool:
    """Create a file monitor tool for the specified working directory"""    
    
    """Check for file changes and return a formatted report"""
    result = monitor.check_changes()
    
    report = ["=== File System Report ===\n"]
    
    report.append("Directory Tree:")
    report.append(result["directory_tree"])
    report.append("\nLog Files Found:")
    if result["log_files"]:
        report.extend([f"- {log}" for log in result["log_files"]])
    else:
        report.append("No log files found")
        
    report.append("\nChanges Detected:")
    changes = result["changes"]
    if any(changes.values()):
        if changes["new_files"]:
            report.append("\nNew Files:")
            report.extend([f"+ {file}" for file in changes["new_files"]])
        if changes["changed_files"]:
            report.append("\nModified Files:")
            report.extend([f"~ {file}" for file in changes["changed_files"]])
        if changes["deleted_files"]:
            report.append("\nDeleted Files:")
            report.extend([f"- {file}" for file in changes["deleted_files"]])
    else:
        report.append("No changes detected")
    print(report)
    return "\n".join(report)


def create_chat_model(api_key: str = "", temperature: float = 0.0):
    """Create a chat model with the specified type and API key."""
    model = None
    model = AzureChatOpenAI(
        openai_api_version=API_VERSION,
        azure_deployment=LLM,
        azure_endpoint=API_BASE,
        api_key=API_KEY
    )
    model.temperature = temperature

    return model