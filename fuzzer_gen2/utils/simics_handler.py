from .log_wrapper import *
import pty
import time
from asyncio import subprocess
import threading
import fcntl 
import signal
import os
import inspect
import subprocess

curr_dir = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))
simics_logs_path = os.path.join(curr_dir, "..","..","..", "simics_logs")


class SimicsHandler(object):
    def __init__(self):
        self.stop_printing = False
        self.pid = 0
        self.proc = None
        self.pty = None
        self.print_thread = None
        self.simics_buf = ""
        self.build_path = os.path.join(curr_dir, "..","..","build")
        self.spi_image_path = os.path.join(curr_dir, "..","..","build", "SPI_image.bin")
        self.working_dir = os.path.join(curr_dir, "..", "..",".." ,"cicd", "simics")
    def __new__(cls):
        if not hasattr(cls, 'instance'):
            cls.instance = super(SimicsHandler, cls).__new__(cls)
        return cls.instance

    def open_simics(self,script = "run_ideal_standalone.simics"):
        try:
            add_info_message("Going to open simics")
            working_dir = os.path.join(curr_dir, "..", "..",".." ,"cicd", "simics")
            cmd = ['python3', 'start_simics_docker.py',"--script", f'{script}', "--port", "1235"]
            self.pty, tty = pty.openpty()
            self.proc = subprocess.Popen(cmd, cwd = working_dir, stdout=tty, stdin=tty, stderr=tty)
            if self.proc:
                self.stop_printing = False
                self.print_thread = threading.Thread(target=self.print_thread_f, name="printer", args=(self.pty, ))
                self.print_thread.start()
                self.pid = self.proc.pid

            add_info_message(f"Simics is up \nSimics pid is :{self.pid}")
           
        except Exception as e:
            try:
                if self.proc:
                    self.proc.kill()
                    self.proc = None
                if self.print_thread and self.print_thread.is_alive:
                    self.stop_printing = True
                    self.print_thread.join()
                    self.print_thread = None
            except Exception as e: 
                add_error_message(f'Exception in open_simics: \n{e}')
            add_error_message(f'Exception in open_simics: \n{e}')
            raise Exception(e)

            

    def quit_simics(self):
            add_info_message('Going to quit simics')
            if self.proc:
                if self.pty: 
                    try: 
                        os.write(self.pty, "q\n".encode())
                    except: pass

                # stop printing
                if self.print_thread and self.print_thread.is_alive:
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
                try:
                    self.proc.kill()
                    self.proc = None
                except: pass
                add_info_message('Simics is closed')

    def continue_simics(self):
        add_info_message('Going to continue simics')
    
        if self.pty: 
            os.write(self.pty, "c\n".encode())
            add_info_message('Continue simics is done')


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
                file = open(path,'a')
                file.write(f'{buf}')
                file.close()
                self.simics_buf += buf
            except: 
                time.sleep(0.1)

    def write_message_to_simics(self, message):
        try:
            if self.pty:
                add_info_message(f'Writing the below message to simics console:\n {message}')
                os.write(self.pty, f"{message}\n".encode())
        except Exception as err:
            raise Exception(err)
        
    