import os
import pty
import subprocess
import time

class SimicsDockerRunner:
    def __init__(self, script):
        self.script = script
        self.pty = None
        self.tty = None
        self.proc = None
        self.container_name = 'deployment_tool'

    def run_simics_docker(self):
        home_dir = os.path.expanduser('~')
        os.chdir(home_dir)
        home_dir = os.getcwd()
        working_dir = os.path.join(home_dir, 'ese1', 'cicd', 'simics')
        
        cmd = [
            'python3', 'start_simics_docker.py',
            "--container_name", f'{self.container_name}',
            "--script", f'{self.script}',
            "--port", "1235"
        ]
        self.pty, self.tty = pty.openpty()
        self.proc = subprocess.Popen(cmd, cwd=working_dir, stdout=self.tty, stdin=self.tty, stderr=self.tty)

        # Write 'c' to the process
        os.write(self.pty, b'c\n')

        # Monitor the log file for a specific string
        with open(os.path.join(home_dir, 'ese1', 'simics_logs', 'lnl.ese.qemu.log'), 'r') as log_file:
            while True:
                line = log_file.readline()
                if 'go idle' in line:
                    break
                time.sleep(0.1)  # Avoid busy-waiting

        # Write 'q' to the process
        os.write(self.pty, b'q\n')

        # Wait for the process to finish
        while self.is_docker_container_running():
            time.sleep(1)

        # Clean up
        os.close(self.pty)
        os.close(self.tty)
        self.proc.wait()

    def is_docker_container_running(self):
        # Replace 'container_name' with the actual name or ID of your Docker container
        result = subprocess.run(['docker', 'ps', '-q', '-f', f'name={self.container_name}'], stdout=subprocess.PIPE)
        return result.stdout.strip() != b''

if __name__ == '__main__':
    runner = SimicsDockerRunner('run_lnl_m.simics')
    runner.run_simics_docker()
