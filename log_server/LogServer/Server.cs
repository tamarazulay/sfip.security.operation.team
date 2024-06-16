using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using System.Net.Sockets;
using System.Net;
using System.IO;
using CsvHelper;
using System.Globalization;
using CsvHelper.Configuration;
using Newtonsoft.Json;

namespace LogServer
{
    class Server
    {
        private string _ip;
        private int _port;
        private static object logLock = new object();
        private static string LogPath = Path.Combine(Directory.GetCurrentDirectory(), "log.txt");
        CsvHandle csvHandle = null;

        public Server(string ip, int port = 8080)
        {
            _ip = ip;
            _port = port;
            csvHandle = new CsvHandle();
            _ = StartServerAsync();
        }
        public async Task StartServerAsync()
        {
            IPAddress ipAddress = IPAddress.Parse(_ip);
            //using (Socket serverSocket = new Socket(AddressFamily.InterNetwork, SocketType.Stream, ProtocolType.Tcp))
            {
                TcpListener listener = new TcpListener(IPAddress.Any, _port);

                // Start listening for incoming connections
                listener.Start();

                LogLine("[StartServer] Server listening on " + ipAddress + ":" + _port);
                int instance = 1;
                while (true)
                {
                    // Accept incoming connections asynchronously
                    TcpClient client = await listener.AcceptTcpClientAsync();

                    // Handle each client asynchronously
                    _ = HandleClientAsync(client, instance);
                    instance++;
                }
            }
        }

        protected async Task HandleClientAsync(TcpClient clientSocket, int instance)
        {
            //byte[] buffer = new byte[BufferSize];
            try
            {
                NetworkStream stream = clientSocket.GetStream();

                byte[] buffer = new byte[10000];

                byte[] buffer_result2 = null;
                int total_message_size = -1;
                while (true)
                {
                    LogLine("[ReceiveCallback] [instance #" + instance + "]", file: true, console: true);
                    System.Array.Clear(buffer, 0, buffer.Length);
                    int bytesRead = await stream.ReadAsync(buffer, 0, buffer.Length);

                    if (bytesRead == 0)
                    {
                        // The client disconnected
                        LogLine("[ReceiveCallback] breaking [instance #" + instance + "]", file: true, console: true);
                        break;
                    }
                    if (buffer_result2 == null)
                    {
                        total_message_size = getMessageSize(buffer);
                        buffer_result2 = new byte[bytesRead];
                        Buffer.BlockCopy(buffer, 0, buffer_result2, 0, bytesRead);
                    }
                    else //add packet to buffer result
                    {
                        buffer_result2 = buffer_result2.Concat(buffer.Take(bytesRead)).ToArray();
                    }

                    LogLine("[ReceiveCallback] [instance #" + instance + "] buffer_result.Length, total_size: " + buffer_result2?.Length + ", " + total_message_size, file: true, console: true);

                    if (buffer_result2?.Length == total_message_size)
                    {
                        int command_number = getCommandIdFromBuffer(buffer_result2);
                        LogLine("[ReceiveCallback] Command ID: " + command_number, file: false, console: true);
                        byte[] data = handleCommand(buffer_result2, (Command)command_number, buffer_result2.Length, to_aggregate: false, instance: instance);
                        LogLine("[ReceiveCallback] return data - length: " + data?.Length + "\n\n", file: true, console: true);

                        await stream.WriteAsync(data, 0, data.Length);
                        buffer_result2 = null; //init buffer_result to prepare for next message
                    }
                }
            }
            catch (Exception ex)
            {
                Console.WriteLine("[ReceiveCallback] An error occurred: " + ex.Message);
            }
            finally
            {
                LogLine("[ReceiveCallback] the client #" + instance + " is closed", file: true, console: true);

                clientSocket.Close();
            }
        }
     
        public byte[] handleCommand(byte[] buff_msg, Command command, int size, bool to_aggregate = false, int instance = 0)
        {
            try
            {
                LogLine("[handleCommand] handling command: " + command, file: true, console: true);

                switch (command)
                {
                    case Command.GET_LOG:
                        return HandleGetLog(buff_msg, size, instance);
                    default: return null;
                }
            }
            catch (Exception e)
            {
                LogLine("[handleCommand] Exception: " + e, console: true);
            }
            return null;
        }

        protected byte[] HandleGetLog(byte[] bin_data, int size, int instance = 0)
        {
            try
            {
                Record rec = ConvertByteArrayToData(bin_data, size);
                if (rec == null)
                    return GenerateResponseToClient(command: Command.GET_LOG, status: Status.Error, data: null).ToByteArray();

                csvHandle.WriteRecordToCSV(rec);

                return GenerateResponseToClient(command: Command.GET_LOG, status: Status.Success, null).ToByteArray();
              
            }
            catch (Exception e)
            {
                LogLine("[handleCommand] Exception: " + e, console: true);
                return GenerateResponseToClient(command: Command.GET_LOG, status: Status.Error, data: null).ToByteArray();
            }
            
        }

        private Record ConvertByteArrayToData(byte[] bin_data, int size)
        {
            Record res = null;
            var count_value = 1;
            
            //skiping 8 byte beacause its Header
            var data = bin_data.Skip(8).ToArray();

            //get boolean for is_count
            bool is_count = BitConverter.ToBoolean(data.Take(1).ToArray(), 0);
            //skiping 1 byte for bool
            data = data.Skip(1).ToArray();

            if (is_count)
            {
                count_value = BitConverter.ToInt32(data.Take(4).ToArray(), 0);
                data = data.Skip(4).ToArray();
            }

            string jsonStr = Encoding.UTF8.GetString(data);
            res = JsonConvert.DeserializeObject<Record>(jsonStr);
            res.TestCount = count_value;
            return res;
        }

        protected CommandStruct GenerateResponseToClient(Command command, Status status, byte[] data)
        {
            if (data == null)
                data = new byte[0];
            CommandDataHeader header = new CommandDataHeader(commandId: (int)command, status: (int)status, dataSize: data.Length);
            CommandDataStruct cmdDataStruct = new CommandDataStruct(data: data);
            CommandStruct cmdStruct = new CommandStruct(header, data: cmdDataStruct);
            return cmdStruct;
        }
        public static void LogLine(string message, bool file = true, bool console = true)
        {
            if (string.IsNullOrWhiteSpace(message)) return;
            if (file)
            {
                try
                {
                    lock (logLock)
                    {
                        using (StreamWriter outputFile = new StreamWriter(LogPath, true))
                        {
                            outputFile.WriteLine("{0}", message);
                        }
                    }
                }
                catch { }
            }

            if (console)
            {
                try
                {
                    Console.WriteLine("{0}", message);
                }
                catch { }
            }
        }

        private int getMessageSize(byte[] buff)
        {
            var size = buff.Skip(4).Take(4);
            var temp_buff = size.ToArray();
            int result = BitConverter.ToInt32(temp_buff, 0);
            return result;
        }

        private int getCommandIdFromBuffer(byte[] data)
        {
            var command = data.Take(4);
            var temp_buff = command.ToArray();
            int result = BitConverter.ToInt32(temp_buff, 0);
            return result;
        }

    }
    
}
