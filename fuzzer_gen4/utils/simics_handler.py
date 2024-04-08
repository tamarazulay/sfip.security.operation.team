import pty
import time
import threading
import fcntl 
import signal
import os
import inspect
import subprocess
from .log_wrapper import *
from utils.utility import ProjectConfig

curr_dir = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))
simics_logs_path = os.path.join(curr_dir, "..","..","..", "simics_logs")


class SimicsHandler:
    def __init__(self):
        if not self.__initialized:
            self.stop_printing = False
            self.pid = 0
            self.proc = None
            self.pty = None
            self.print_thread = None
            self.simics_buf = ""
            self.build_path = os.path.join(curr_dir, "..","..","build")
            self.build_path_no_instru = os.path.join(curr_dir, "..","..","build_no_instru")
            self.spi_image_path = os.path.join(curr_dir, "..","..","build", "SPI_image.bin")
            self.spi_image_corrupted_path = os.path.join(curr_dir, "..","..","build", "SPI_image_corrupted.bin")
            self.working_dir = os.path.join(curr_dir, "..", "..",".." ,"cicd", "simics")
            self.root_dir = str(os.path.basename(os.path.dirname(
                                            os.path.dirname(
                                                os.path.dirname(
                                                    os.path.abspath(curr_dir))))))
            
            self.project = None
            self.__initialized = True

    def __new__(cls):
        if not hasattr(cls, 'instance'):
            cls.instance = super(SimicsHandler, cls).__new__(cls)
            cls.instance.__initialized = False
        return cls.instance

    def open_simics(self, script="run_ideal_standalone.simics", spi_image=None , port = 1235):
        add_info_message("[SimicsHandler] Going to open simics...")
        if spi_image is None:
            spi_image = self.spi_image_path
        else:
            spi_image = self.spi_image_corrupted_path
        
        # verify the same simics contianer is not running 
        add_info_message("[SimicsHandler] Verifing old simics is not running...")
        container_id = self.verify_docker_alive_return_container_id()
        if container_id != "":
            add_info_message(f"[SimicsHandler] Old simics is running, going to kill the docker #{container_id}...")
            proc = subprocess.Popen([f"docker kill {container_id}"], stdout=subprocess.PIPE, shell=True)
            (out, err) = proc.communicate()
            proc.stdout.close()
            time.sleep(10)
        
        script = ProjectConfig.project_to_simics_script[self.project]
        add_info_message(f"[SimicsHandler] Simics script: {script}")
        working_dir = os.path.join(curr_dir, "..", "..",".." ,"cicd", "simics")
        cmd = ['python3', 'start_simics_docker.py', "--container_name",f'{self.root_dir}',"--script", f'{script}',"--ifwi_path", f'{spi_image}', "--port", str(port)]
        self.pty, self.tty = pty.openpty()
        self.proc = subprocess.Popen(cmd, cwd = working_dir, stdout=self.tty, stdin=self.tty, stderr=self.tty)

        if self.proc:
            self.stop_printing = False
            self.print_thread = threading.Thread(target=self.print_thread_f,
                                                    name="printer", args=(self.pty, ))
            self.print_thread.start()
            self.pid = self.proc.pid
        
        add_info_message(f"[SimicsHandler] Simics is up with pid: {self.pid}")
        time.sleep(3)

    def verify_docker_alive_return_container_id(self):
        # return container id if exist else none
        cmd = f"docker ps | grep {self.root_dir}"
        proc = subprocess.Popen([cmd], stdout=subprocess.PIPE, shell=True)
        (out, err) = proc.communicate()
        res = ""
        for s in out.splitlines():
            line = s.decode("utf-8")
            add_info_message(f'[verify_docker_alive_return_container_id] docker ps output:\n{line}')
            if f"{self.root_dir}" in line.split():
                words = line.split(" ")
                res = words[0]
                break

        proc.stdout.close()
        proc.kill()
        return res


    def stop_simics(self):
        add_info_message('[SimicsHandler] Stopping simics')
        os.write(self.pty, b"\x03") #control-c  

    def write_message_to_simics(self, msg, delay=1, encoded=False):
        if self.verify_docker_alive_return_container_id() == "":
            return -1
        
        if self.pty:
            add_info_message('[SimicsHandler] Writing the below message to simics console:')
            
            if not encoded:
                msg = f'{msg}\n'
                msg = bytes(msg.encode())

            add_info_message(f'[SimicsHandler] {msg}')
            os.write(self.pty, msg)
            time.sleep(delay)

    def quit_simics(self):
        add_info_message('[SimicsHandler] Going to quit simics')
        if self.proc:
            self.write_message_to_simics('q')

            if self.print_thread and self.print_thread.is_alive:
                # stop printing
                try:
                    self.stop_printing = True
                    self.print_thread.join()
                    self.print_thread = None
                except: pass
            try:
                if self.pid:
                    os.killpg(self.pid, signal.SIGTERM)
            except: pass
                # kill simics subprocess

            self.proc.kill()
            self.proc = None
            os.close(self.pty)
            os.close(self.tty)

            time.sleep(3)
            
            add_info_message('[SimicsHandler] Quit simics is done')

    def continue_simics(self, delay=1):
        add_info_message('[SimicsHandler] Going to continue simics')
        self.write_message_to_simics('c', delay=delay)
        add_info_message('[SimicsHandler] Continue simics is done')

    def print_thread_f(self, tty): 
        # change tty operations to non-blocking
        curr_flags = fcntl.fcntl(tty, fcntl.F_GETFL)
        new_flags = curr_flags | os.O_NONBLOCK
        fcntl.fcntl(tty, fcntl.F_SETFL, new_flags)

        while True:
            if self.stop_printing: 
                break
            try:
                buf = os.read(tty, 1024).decode()
                path = os.path.join(simics_logs_path, 'simics.log')
                with open(path, 'a') as file:
                    file.write(buf)

                self.simics_buf += buf
            except: 
                time.sleep(0.1)

    def simics_dump_memory(self, start, length, filename):
        filepath = f"../../simics_logs/{filename}"
        self.__remove_file(filepath)

        if not os.path.exists(filepath):
            dump_memory = f"esesbx.ese.processor0.mem[0][0].save-file -overwrite start = {hex(start)} length = {hex(length)} filename = {filename}"
            self.write_message_to_simics(dump_memory, delay=1)

        if os.path.exists(filepath):
            return filepath

        time.sleep(5)
        
        if os.path.exists(filepath):
            return filepath
        
        raise ConnectionError('[SimicsHandler] Cant create dump memory using simics')

    def simics_load_memory(self,filename,offset):
        load_physical_memory = f"esesbx.ese.processor0.mem[0][0].load-file offset = {offset} filename = {filename}"
        self.write_message_to_simics(load_physical_memory, delay=0.1)

    def __remove_file(self, filename):
        if os.path.exists(filename):
            os.remove(filename)

    # def is_master_alive(self):
    #     try:
    #         # Use fcntl to get the file flags for the master descriptor
    #         #fcntl.fcntl(self.pty, fcntl.F_GETFD)
    #         add_info_message("the simics is still alive")
    #         return True
    #     except OSError:
    #         return False
