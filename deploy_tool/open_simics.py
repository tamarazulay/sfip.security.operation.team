"""
This module is used to run Simics in Docker with the specified mode and ASAN mode.
"""

import os
import sys
import pty
import subprocess
import time
import argparse

class SimicsDockerRunner:
    """Class to run Simics in Docker with the specified mode and ASAN mode."""
    def __init__(self, kwargs):
        self.mode = kwargs.mode       # lnl / ptl / standalone
        self.asan_mode = kwargs.asan_mode
        self.pty = None
        self.tty = None
        self.proc = None
        self.container_name = 'deployment_tool'

        mode_to_script = {
            'standalone':   'run_ideal_standalone.simics',
            'lnl':          'run_lnl_m.simics',
            'ptl':          'run_ptl_p.simics',
        }

        self.script = mode_to_script[self.mode]

    def run_simics_docker(self):
        """Run Simics in Docker with the specified mode and ASAN mode."""
        home_dir = os.path.expanduser('~')
        os.chdir(home_dir)
        home_dir = os.getcwd()
        working_dir = os.path.join(home_dir, 'ese1', 'cicd', 'simics')

        cmd = [
            'python3', 'start_simics_docker.py',
            "--container_name", f'{self.container_name}',
            "--script", f'{self.script}',
            "--port", "1235",
        ]

        if self.asan_mode and args.mode == 'standalone':
            cmd += ["--asan"]

        print(f'Simics cmd: {" ".join(cmd)}')

        self.pty, self.tty = pty.openpty()
        self.proc = subprocess.Popen(cmd, cwd=working_dir,
                                     stdout=self.tty, stdin=self.tty, stderr=self.tty)

        # Wait for the container to start
        while not self.is_docker_container_running():
            print('Simics is not up yet, waiting 10 seconds...')
            time.sleep(10)

        src = os.path.join(home_dir, 'firmware.security.atr.poc', 'simics', 'lighthouse', 'cpp_device', 'version2', 'cpp_dev')
        dst = os.path.join(home_dir, 'ese1', 'simics_logs', 'modules')
        
        cmd = ["sudo", "cp","-R", src, dst]
        return_code = subprocess.call(cmd)
        if return_code == 0:
            print("Copy lighthouse files successfully.")
        else:
            print("Copy lighthouse files failed with return code", return_code)

        cmd = ["docker", "exec", "-it", "deployment_tool", "./build_cpp_device.sh"]
        return_code = subprocess.call(cmd)
        if return_code == 0:
            print("Build_cpp_device executed successfully.")
        else:
            print("Build_cpp_device failed with return code", return_code)
        
        print(f'Going to continue simics...')

        os.write(self.pty, b'run-command-file file = /workspace/idle_and_exit.simics\n')
        os.write(self.pty, b'c\n')

        print('Waiting for boot (idle)...')

        # Wait for the process to finish
        while self.is_docker_container_running():
            time.sleep(1)

        print('Boot finished, exiting...')

        # Clean up
        os.close(self.pty)
        os.close(self.tty)
        self.proc.wait()

    def is_docker_container_running(self):
        """Check if the Docker container is running."""
        docker_cmd = ['docker', 'ps', '-q', '-f', f'name={self.container_name}']
        result = subprocess.run(docker_cmd, stdout=subprocess.PIPE)
        return result.stdout.strip() != b''

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Run Simics in Docker with specified mode and ASAN mode.')
    parser.add_argument('--mode', type=str, choices=['standalone', 'lnl'],
                        required=True, help='Mode to run Simics in: "standalone" or "lnl".')
    parser.add_argument('--asan_mode', action='store_true',
                        help='Enable ASAN mode if this flag is set.')
    args = parser.parse_args()

    try:
        runner = SimicsDockerRunner(args)
        runner.run_simics_docker()
        sys.exit(0)
    except Exception as e:
        print(f'Error: {e}')
        sys.exit(1)
