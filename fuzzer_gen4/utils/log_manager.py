import select
import socket
import struct
import csv
import os
import json
import smtplib
#from .data_generator import *
from enum import Enum
from struct import *
from .log_wrapper import *

class MsgStatus(Enum):
    START_MSG = 0
    END_MSG = 1

class LogManagerCommand(Enum):
    SEND_LOG = 0

class Status(Enum):
    SUCCESS = 0
    FAILED = 1

class CommandDataStruct:
    def __init__(self, data):
        self.data = data

    @classmethod
    def from_byte_array(cls, byte_array):
        return cls(byte_array)

class CommandDataHeader:
    def __init__(self, command_id, status, data_size):
        self.command_id = command_id
        self.status = status
        self.data_size = data_size

    @classmethod
    def from_byte_array(cls, byte_array):
        command_id, status, data_size = unpack('<iii', byte_array)
        return cls(command_id, status, data_size)
    
class CommandStruct:
    def __init__(self, header, data):
        self.header = header
        self.data = data

    @classmethod
    def from_byte_array(cls, byte_array):
        header_size = calcsize('<iii')
        header_bytes = byte_array[:header_size]
        data_bytes = byte_array[header_size:]

        header = CommandDataHeader.from_byte_array(header_bytes)
        data = CommandDataStruct(data_bytes)

        return cls(header, data)
    
class Record:
    def __init__(self, name, fuzzingType, instrument, project):
        self.FeatureName = name
        self.fuzzingType = fuzzingType
        self.Instrumentation = instrument
        self.project = project
    
    def to_json(self):
        try:
            """Convert object to JSON string."""
            rec_dict = {"FeatureName": self.FeatureName,
                        "fuzzingType": self.fuzzingType,
                        "Instrumentation": self.Instrumentation,
                        "project":self.project }
            return json.dumps(rec_dict)
        except Exception as e:
            add_exception_message(e)

class LogManager:
    def __init__(self, ip, port) -> None:
        self.SIZE_OF_HEADER = 8
        self.SIZE_OF_INT = 4
        self.SIZE_OF_BOOL = 1
        self.exception_count = 0
        self.is_mail_sent = False
        self.ip = ip
        self.port = port
        self.csv_filename = "local_log_manager.csv"

    def handle_received_header(self, header):
        parsed_header = CommandDataHeader.from_byte_array(header)
        return parsed_header.status == Status.SUCCESS.value

    def send_message(self, message):
        """Send a TCP message to a server and optionally receive a response.
        Args:
            message (str): The message to send.
        Returns:
            str: The response from the server (if any).
        """
        status = False

        # Create a TCP/IP socket
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(5)
            # Connect the socket to the server's address
            sock.connect((self.ip, self.port))
            # print(f"[Log Manager] Connected to {self.ip}:{self.port}")

            # Send the message
            sock.sendall(message)
            status = self.receive_class_from_tcp(sock)
        return status

    def send_class_over_tcp(self,obj):
        """Send a serialized object over TCP."""
        try:
            serialized_obj = obj.to_json()
            self.send_local_logs_to_server()
            message = self.prepare_message(serialized_obj, with_count=False)
            status = self.send_message(message)

        except Exception as e:
            status = False

        if not status:
            self.handle_send_message_error(serialized_obj)
        
    def prepare_message(self, serialized_data, count=None, with_count=False):
        """
        Prepare a message to be sent to the server.
        
        Args:
            serialized_data (str): The serialized data to be sent.
            count (int, optional): The count value to be included if with_count is True.
            with_count (bool, optional): Whether to include the count value in the message.
        
        Returns:
            bytes: The prepared message.
        """
        data_length = len(serialized_data.encode())
        total_size = data_length + self.SIZE_OF_HEADER + self.SIZE_OF_BOOL
        
        if with_count:
            total_size += self.SIZE_OF_INT  # Add size of count field if with_count is True
        
        # Construct the header
        header = struct.pack("<ii?", int(LogManagerCommand.SEND_LOG.value), total_size, with_count)
        
        # Construct the message
        if with_count:
            message = header + count.to_bytes(self.SIZE_OF_INT, 'little') + serialized_data.encode()
        else:
            message = header + serialized_data.encode()
        
        return message

    def handle_send_message_error(self, serialized_obj):
        self.exception_count = self.exception_count + 1
        if self.exception_count > 3 and self.is_mail_sent == False:
            add_info_message("[Log Manager] Sending mail")
            #self.log_manager_send_mail_in_exception()

        add_info_message(f"[Log Manager] Server not responding - Saving Locally")
        self.save_log_locally(serialized_obj)
        return False

    def send_local_logs_to_server(self):
        try:
            if not os.path.isfile(self.csv_filename):
                return
            
            list_of_dict = self.get_json_objects_from_csv_file()  
            for dictionary in list_of_dict:
                rec = Record(dictionary.get('FeatureName'),
                             dictionary.get('fuzzingType'),
                             dictionary.get('Instrumentation'),
                             dictionary.get('project'))
                rec_json = rec.to_json()
                count = dictionary.get('count')
                serialized_data = rec_json
                message = self.prepare_message(serialized_data, count, with_count=True)
                status = self.send_message(message)
            if status:
                add_info_message("[Log Manager] Done sending local log to server")
                os.remove(self.csv_filename)

        except Exception as e:
            add_info_message(f'[Log Manager] exception in send_local_logs_to_server')

    def receive_class_from_tcp(self, sock):
        """Receive a serialized object over TCP and deserialize it."""
        try:
            message_from_server = sock.recv(1024)
            header_size = 12

            recv_header = message_from_server[:header_size]

            status = self.handle_received_header(recv_header)
            return status

        except Exception as e:
            add_info_message(f"[LogManager] Error while receiving data: receive_class_from_tcp {e}")

    def send_and_receive_data(self, record):
        try:
            self.send_class_over_tcp(record)

        except Exception as e:
            add_exception_message(f'[Log Manager]  - Exception in send_and_receive_data {e}')

    def log_manager_send_mail_in_exception(self):
        try:
            smtpServer='smtp.intel.com'
            fromAddr='secop@intel.com'
            toAddr=['tamar.azulay@intel.com', 'idan.levy@intel.com', 'idan.mashriki@intel.com']
            subject = 'Log Manager is not responding'
            msg = f'Subject:{subject}\n\nHello! \nLog Manager is not responding \n Host name: {socket.gethostname()}'
            server = smtplib.SMTP(smtpServer,25)
            for to in toAddr:
                server.sendmail(fromAddr, to, msg)
            server.quit()
            self.is_mail_sent = True
        except Exception as e:
            add_info_message(f'[Log Manager] - Couldnt send mail')

    def get_json_objects_from_csv_file(self):
        try:
            json_counts = {}
            with open(self.csv_filename, 'r') as file:
                reader = csv.DictReader(file)  # Use DictReader to read the CSV into dictionaries
                for row in reader:
                    # Convert the row dictionary to a frozenset to use as a unique key
                    row_key = frozenset(row.items())
                    if row_key in json_counts:
                        json_counts[row_key]['count'] += 1
                    else:
                        json_counts[row_key] = {'count': 1}
            
            # Convert the frozensets back to dictionaries for final output
            result = [{**dict(key), **value} for key, value in json_counts.items()]
            return result
        except Exception as e:
            add_exception_message(f'[Log Manager] - Exception in get_json_objects_from_csv_file')

    def save_log_locally(self,json_object):
        try:
            # Convert JSON object to list of dictionaries if necessary
            if isinstance(json_object, str):
                json_object = json.loads(json_object)
            
            # Ensure json_object is a list of dictionaries
            if isinstance(json_object, dict):
                json_object = [json_object]

            # Extract field names (keys from the first dictionary)
            if len(json_object) > 0:
                fieldnames = json_object[0].keys()
            else:
                raise ValueError("JSON object is empty")
            
            # Check if the CSV file already exists
            file_exists = os.path.isfile(self.csv_filename)
            
            # Open the CSV file in append mode
            with open(self.csv_filename, mode='a', newline='') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                
                # Write the header only if the file is new or empty
                if not file_exists or os.stat(self.csv_filename).st_size == 0:
                    writer.writeheader()
                
                # Write each dictionary (row) to the CSV file
                for row in json_object:
                    writer.writerow(row)
        except Exception as e:
            add_exception_message(f'[Log Manager] - Exception in save_log_locally')
