"""
This module provides a SimicsHandler class that handles simics operations.
"""

import pty
import time
import threading
import fcntl
import os
import subprocess
import hashlib
import csv
try:
    import cli
except Exception:
    pass
from .log_wrapper import add_info_message
from utils.utility import ProjectConfig
from runner import running_in_simics, root_dir_path
import shutil

class SimicsHandler:
    """
    This is a class that handles the simics operations.
    """
    def __init__(self):
        if not self.__initialized:
            self.stop_printing = False
            self.pid = 0
            self.proc = None
            self.pty = None
            self.tty = None
            self.print_thread = None

            self.root_dir_name =            root_dir_path.name
            self.simics_logs_path =         root_dir_path   / "simics_logs"
            self.build_path =               root_dir_path   / "core" / "build"
            self.build_path_no_instru =     root_dir_path   / "core" / "build_no_instru"
            self.spi_image_path =           self.build_path / "SPI_image.bin"
            self.spi_image_corrupted_path = self.build_path / "SPI_image_corrupted.bin"
            self.working_dir =              root_dir_path   / "cicd" / "simics"

            self.project = None
            self.__initialized = True


    def __new__(cls):
        """Singleton pattern"""
        if not hasattr(cls, 'instance'):
            cls.instance = super(SimicsHandler, cls).__new__(cls)
            cls.instance.__initialized = False
        return cls.instance

    def open_simics(self, spi_image_corrupted=False, port=1235, extra_args=None, is_asan=False, coverage=False):
        """
        Open simics with the given script
        """
        if running_in_simics:
            add_info_message("[SimicsHandler] Running inside-simics, simics is already up")
            return

        add_info_message("[SimicsHandler] Going to open simics...")
        if spi_image_corrupted:
            spi_image = self.spi_image_corrupted_path
        else:
            spi_image = self.spi_image_path

        # verify the same simics contianer is not running
        docker_alive = self.verify_docker_alive()
        if docker_alive:
            self.docker_kill()
            time.sleep(10)

        script = ProjectConfig.project_to_simics_script[self.project]

        add_info_message(f"[SimicsHandler] Simics script: {script}")
        cmd = ['python3', 'start_simics_docker.py', "--container_name", f'{self.root_dir_name}',
               "--script", f'{script}', "--ifwi_path", f'{spi_image}', "--port", str(port)]

        if extra_args:
            cmd.extend(extra_args)

        if is_asan:
            cmd.extend(["--asan"])

        if coverage:
            cmd.extend(["--code_coverage"])

        self.pty, self.tty = pty.openpty()
        self.proc = subprocess.Popen(cmd, cwd=self.working_dir, stdout=self.tty,
                                     stdin=self.tty, stderr=self.tty)

        if self.proc:
            self.stop_printing = False
            self.print_thread = threading.Thread(target=self.print_thread_f,
                                                 name="printer", args=(self.pty,))
            self.print_thread.start()
            self.pid = self.proc.pid

        add_info_message(f"[SimicsHandler] Simics is up with pid: {self.pid}")
        time.sleep(3)

    def verify_docker_alive(self):
        """
        Check if the simics docker container is running
        """

        if running_in_simics:
            return True

        add_info_message("[verify_docker_alive] Checking whether simics docker is up or not...")

        cmd = ["docker", "ps"]

        with subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True) as docker_ps:
            out, _ = docker_ps.communicate()

        # Check if the root_dir_name is in the output
        for line in out.splitlines():
            if self.root_dir_name in line.split():
                add_info_message('[verify_docker_alive] Simics is running')
                return True

        add_info_message('[verify_docker_alive] Simics not responding / not running...')
        return False

    def docker_kill(self):
        """
        Kill the simics docker container
        """

        add_info_message(f"[SimicsHandler] Old simics is still running, \
                            going to use 'docker kill {self.root_dir_name}'...")

        with subprocess.Popen(["docker", "kill", self.root_dir_name],
                                stdout=subprocess.PIPE) as proc:
            proc.communicate()

    def stop_simics(self):
        """Stop simics"""

        add_info_message('[SimicsHandler] Stopping simics')
        
        if running_in_simics:
            self.infra_stop()
            return

        os.write(self.pty, b"\x03") #control-c

    def write_message_to_simics(self, msg, delay=1, encoded=False):
        """Write message to simics console"""

        if running_in_simics:
            self.infra_write(msg)
            # time.sleep(delay)
            return 0

        docker_alive = self.verify_docker_alive()
        if not docker_alive:
            return -1

        if self.pty:
            add_info_message('[SimicsHandler] Writing the below message to simics console:')

            if not encoded:
                msg = f'{msg}\n'
                msg = bytes(msg.encode())

            add_info_message(f'[SimicsHandler] {msg}')
            os.write(self.pty, msg)
            time.sleep(delay)

        return 0

    def quit_simics(self):
        """Quit simics"""

        add_info_message('[SimicsHandler] Going to quit simics')
        
        if running_in_simics:
            self.infra_quit()
            return

        if self.proc:
            self.write_message_to_simics('q')

            self.stop_printing = True
            if self.print_thread:
                self.print_thread.join()
                self.print_thread = None

            if self.proc and self.proc.poll() is None:  # Check if the process is still running
                try:
                    self.proc.terminate()  # Send SIGTERM signal
                    self.proc.wait(timeout=10)  # Wait for the process to terminate
                except subprocess.TimeoutExpired:
                    self.proc.kill()  # Send SIGKILL signal as a last resort

            # kill simics subprocess
            os.close(self.pty)
            os.close(self.tty)

            self.proc = None
            self.pty = None
            self.tty = None

            time.sleep(3)

            if self.verify_docker_alive():
                self.docker_kill()
                time.sleep(10)

            add_info_message('[SimicsHandler] Quit simics is done')

    def continue_simics(self, delay=1, wait_for_idle=False):
        """Continue simics"""

        add_info_message('[SimicsHandler] Going to boot simics')
        
        if running_in_simics:
            self.infra_boot(wait_for_idle=wait_for_idle)
        else:
            self.write_message_to_simics('c', delay=delay)

        add_info_message('[SimicsHandler] Simics booted')

    def print_thread_f(self, tty):
        """Print simics logs to a file"""

        # change tty operations to non-blocking
        curr_flags = fcntl.fcntl(tty, fcntl.F_GETFL)
        new_flags = curr_flags | os.O_NONBLOCK
        fcntl.fcntl(tty, fcntl.F_SETFL, new_flags)

        while not self.stop_printing:
            try:
                buf = os.read(tty, 1024).decode()
                path = self.simics_logs_path / 'simics.log'
                with open(path, 'a') as file:
                    file.write(buf)

            except:
                time.sleep(0.1)

    def simics_dump_memory(self, start, length, filename):
        """Dump memory from simics"""

        filepath = self.simics_logs_path / filename

        if filepath.exists():
            filepath.unlink()

        if not filepath.exists():
            dump_memory = f"esesbx.ese.processor0.mem[0][0].save-file -overwrite start = {hex(start)} length = {hex(length)} filename = {filename}"
            self.write_message_to_simics(dump_memory, delay=1)

        if filepath.exists():
            return filepath

        time.sleep(5)

        if filepath.exists():
            return filepath

        raise ConnectionError('[SimicsHandler] Cant create dump memory using simics')

    def simics_load_memory(self,filename,offset):
        """Load memory to simics"""

        load_physical_memory = f"esesbx.ese.processor0.mem[0][0].load-file offset = {offset} filename = {filename}"
        self.write_message_to_simics(load_physical_memory, delay=0.1)

    def infra_boot(self, wait_for_idle=False):
        cli.run_command('continue')
        if wait_for_idle:
            self.infra_wait_for_idle()

    def infra_wait_for_idle(self):
        cli.run_command('bp.console_string.wait-for $system.eseqconsole.con \"idle\" timeout=60')

    def infra_stop(self):
        cli.run_command('stop')

    def infra_quit(self):
        cli.run_command('quit')

    def infra_write(self, msg):
        add_info_message('[SimicsHandler] Writing the below message to simics console:')
        add_info_message(f'[SimicsHandler] {msg}')
        cli.run_command(msg)

    def infra_write_read(self, msg):
        add_info_message('[SimicsHandler] Writing the below message to simics console:')
        add_info_message(f'[SimicsHandler] {msg}')
        return cli.quiet_run_command(msg)[0]

    def output_coverage(self, iter_number):
        """Get the output coverage from simics"""

        def hash_folder(path):
            sha = hashlib.sha256()
            for root, dirs, files in sorted(os.walk(path)):
                for name in sorted(files):
                    filepath = os.path.join(root, name)
                    try:
                        with open(filepath, 'rb') as f:
                            while True:
                                chunk = f.read(8192)
                                if not chunk:
                                    break
                                sha.update(chunk)
                        rel_path = os.path.relpath(filepath, path)
                        sha.update(rel_path.encode())
                    except Exception as e:
                        print(f"\n❌ Error reading {filepath}: {e}")
            return sha.hexdigest()

        def find_duplicate_folders(base_dir):
            hashes = {}
            results = []
            duplicates_to_delete = []

            all_folders = sorted([
                name for name in os.listdir(base_dir)
                if os.path.isdir(os.path.join(base_dir, name)) and "coverage_test_" in name
            ])
            total_folders = len(all_folders)

            for i, name in enumerate(all_folders, start=1):
                full_path = os.path.join(base_dir, name)
                print(f"\r🔄 Processing: {name} ({i}/{total_folders})", end="", flush=True)

                folder_hash = hash_folder(full_path)
                if folder_hash in hashes:
                    original = hashes[folder_hash]
                    results.append((name, "Duplicate", original))
                    duplicates_to_delete.append(full_path)
                else:
                    hashes[folder_hash] = name
                    results.append((name, "Unique", ""))

            print("\r✅ Processing complete.                              ")

            abs_path = os.path.abspath(base_dir)
            unique_count = len(hashes)
            duplicate_count = len(duplicates_to_delete)

            add_info_message("\n📊 Summary:")
            add_info_message(f"📂 Checked folder: {abs_path}")
            add_info_message(f"➡️  Total folders processed: {total_folders}")
            add_info_message(f"✅ Unique folders: {unique_count}")
            add_info_message(f"❌ Duplicate folders: {duplicate_count}")

            # Automatically delete duplicates
            if duplicates_to_delete:
                for i, folder in enumerate(duplicates_to_delete, start=1):
                    try:
                        print(f"\r🧹 Deleting: {os.path.basename(folder)} ({i}/{duplicate_count})", end="", flush=True)
                        shutil.rmtree(folder)
                    except Exception as e:
                        add_info_message(f"\n❌ Failed to delete {folder}: {e}")
                print("\r✅ All duplicate folders deleted.                     ")

            print()

        self.write_message_to_simics(f'$coverage_folder_name = "coverage_test_{iter_number}"')
        self.write_message_to_simics('$coverage = "coverage_"')
        self.write_message_to_simics('if (sim->version >= 6252){$coverage = coverage}')
        self.write_message_to_simics('$coverage + $esemod + "processorcore_0".stop')
        self.write_message_to_simics('$coverage + $esemod + "processorcore_0".html-report "code_coverage"')

        time.sleep(2)

        # change code_coverage folder name to include the iteration number
        src = self.simics_logs_path / "code_coverage"
        dst = self.simics_logs_path / f"coverage_test_{iter_number}"
        if src.exists():
            if dst.exists():
                # Remove the destination if it already exists
                if dst.is_dir():
                    shutil.rmtree(dst)
                else:
                    dst.unlink()
            src.rename(dst)

        find_duplicate_folders(self.simics_logs_path)
