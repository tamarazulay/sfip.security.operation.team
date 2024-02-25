import cli
import simics
import socket

from simics_tcp_structures import RequestTCPMessage, ResponseTCPMessage

class SimicsSlimTCPServer():

   MAX_DATA_SIZE         = 3 * 0x1000
   BRIDGE_STATUS_SUCCESS = 0
   BRIDGE_STATUS_FAILURE = 1

   _RUN_COMMAND            = 0x1
   _WRITE_CHUNK_TO_MEMORY  = 0x2
   _READ_CHUNK_FROM_MEMORY = 0x3

   def __init__(self, port=9997):
      print("[Bridge] Creating socket")
      server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
      print("[Bridge] Binding socket")
      server.bind(('', port))
      self.port = server.getsockname()[1]
      print("[Bridge] Listening on socket - port {}".format(self.port))
      server.listen(5)
      simics.SIM_notify_on_socket(server.fileno(), simics.Sim_NM_Read, False, self.__new_connection, server)

   def __new_connection(self, srv):
      (client, address) = srv.accept()
      print("[Bridge] New connection from ", address)
      simics.SIM_notify_on_socket(client.fileno(), simics.Sim_NM_Read, False, self.__data_from_client, client)

   def __run_command(self, payload):
      try:
         cmd = payload.decode("ascii")
         print("[Bridge] Run command: {}".format(cmd))
         (_, output) = cli.quiet_run_command(cmd)
         output = output.encode("ascii")
         print("[Bridge] Command output: {}".format(output))
         return (self.BRIDGE_STATUS_SUCCESS, output)
      except cli.CliError:
         return (self.BRIDGE_STATUS_FAILURE, None)

   def __read_data(self, client):
      try:
         return client.recv(self.MAX_DATA_SIZE)
      except Exception as e:
         print("[Bridge] error in recv!!")
         print(e)
         return

   def __handle_request(self, data):
      status = self.BRIDGE_STATUS_FAILURE
      request = RequestTCPMessage(data)
      if request.type == self._RUN_COMMAND:
         status, resp_data = self.__run_command(request.get_payload())
      elif request.type == self._READ_CHUNK_FROM_MEMORY:
         raise('Not implemented')
      elif request.type == self._READ_CHUNK_FROM_MEMORY:
         raise('Not implemented')
      else:
         raise('Invalid command')

      return ResponseTCPMessage(request.type, status, resp_data)

   def __data_from_client(self, client):
      data = self.__read_data(client)
      if data:
         print("[Bridge] Got {} bytes".format(len(data)))
         resp = self.__handle_request(data)
         client.send(resp.get_bytes())
      else:
         print("[Bridge] Client disconnecting")
         simics.SIM_notify_on_socket(client.fileno(), simics.Sim_NM_Read, False, None, None)
         client.close()

