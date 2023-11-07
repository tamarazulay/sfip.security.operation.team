using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Net.Sockets;
using System.Net;
using System.Text;
using System.Threading.Tasks;
using AFL;
using DataModelTestController;
using System.Reflection;
using System.Threading;

namespace EseFuzzer
{
    public abstract class BaseHandler
    {
        protected int seed;
        protected int current_msg_size = -1;
        protected int iter_num;
        protected const int BufferSize = 1024;
        protected string data_model_name;
        public static string LogPath = Path.Combine(Directory.GetCurrentDirectory(), "log.txt");
        protected static object logLock = new object();
        protected byte[] buffer_result = null;
        protected string xml_data;
        protected string xml_file;
        protected string crack_bin_file;
        protected bool RECEIVED_XML_FLAG = false;
        protected bool RECEIVED_BIN_FLAG = false;
        protected string crack_bin_base_name = "crack_bin_file_{0}.bin";
        protected int RECEIVED_BIN_COUNT = 0;
        DMTestController.TestStrategy fuzzStrategy = DMTestController.TestStrategy.Shuffle;

        public enum FuzzerCommand : uint
        {
            SEND_XML = 0,
            SEND_BIN = 1,
            GET_TEST_CASE = 2,
            SET_STRATEGY = 3,
            SET_BITMAP = 4,
            GENERATE_MODEL = 5
        }

        public enum FuzzerStatus : uint
        {
            Success = 200,
            Error = 400,
            Failure = 0xFFFFFFFF,
        }

        public async Task StartServerAsync(string ip, int port)
        {
            IPAddress ipAddress = IPAddress.Parse(ip);
            using (Socket serverSocket = new Socket(AddressFamily.InterNetwork, SocketType.Stream, ProtocolType.Tcp))
            {
                serverSocket.Bind(new IPEndPoint(ipAddress, port));
                serverSocket.Listen(10);

                LogLine("Server listening on {0}:{1}" + ipAddress + "" + port);

                while (true)
                {
                    Socket clientSocket = await serverSocket.AcceptAsync();
                    Task.Run(() => HandleClientAsync(clientSocket));
                }
            }
        }

        protected async Task HandleClientAsync(Socket clientSocket)
        {
            byte[] buffer = new byte[BufferSize];
            try
            {
                while (true)
                {
                    int received = await clientSocket.ReceiveAsync(new ArraySegment<byte>(buffer), SocketFlags.None);

                    if (received == 0)
                        break;  // Client disconnected


                    if (received > 0) //we recevied a packet
                    {
                        LogLine("[ReceiveCallback] received_number_of_bytes " + received, file: false, console: true);
                        //todo: check if the size is like the received_number_of_bytes
                        if (buffer_result == null) //if its the first packet take the message size and enable buffer_result
                        {
                            buffer_result = new byte[received];
                            Buffer.BlockCopy(buffer, 0, buffer_result, 0, received);
                            current_msg_size = getMessageSize(buffer);
                        }
                        else //add packet to buffer result
                        {
                            buffer_result = buffer_result.Concat(buffer.Take(received)).ToArray();
                            System.Array.Clear(buffer, 0, buffer.Length);
                        }
                    }
                    LogLine("[ReceiveCallback] buffer_result.Length, current_msg_size: " + buffer_result?.Length + ", " + current_msg_size, file: false, console: true);
                    if (buffer_result?.Length == current_msg_size)
                    {
                        int command_number = getCommandIdFromBuffer();
                        LogLine("[ReceiveCallback] Command ID: " + command_number, file: false, console: true);
                        byte[] data = handleCommand(buffer_result, (FuzzerCommand)command_number, buffer_result.Length, to_aggregate: false);
                        string message = System.Text.Encoding.UTF8.GetString(buffer, 0, received);
                        Console.WriteLine("Received message: {0}", message);
                        Console.WriteLine("Received message length:", message.Length);

                        // Echo the message back to the client
                        await clientSocket.SendAsync(new ArraySegment<byte>((BitConverter.GetBytes(data.Length)), 0, 4), SocketFlags.None);
                        if (data.Length > 4)
                            await clientSocket.SendAsync(new ArraySegment<byte>(data, 0, data.Length), SocketFlags.None);
                        buffer_result = null; //init buffer_result to prepare for next message
                    }
                }
            }
            catch (Exception ex)
            {
                Console.WriteLine("An error occurred: " + ex.Message);
            }
            finally
            {
                clientSocket.Close();
            }
        }
        public byte[] handleCommand(byte[] buff_msg, FuzzerCommand command, int size, bool to_aggregate = false)
        {
            try
            {
                LogLine("[handleCommand] handling command: " + command, file: true, console: true);

                switch (command)
                {
                    case FuzzerCommand.GET_TEST_CASE:
                        return HandleGetTestCase(buff_msg, size);
                    case FuzzerCommand.SEND_XML:
                        return HandleSendXml(buff_msg, size);
                    case FuzzerCommand.SEND_BIN:
                        return HandleSendBin(buff_msg, size);
                    case FuzzerCommand.SET_STRATEGY:
                        return HandleSetStrategy(buff_msg);
                    case FuzzerCommand.SET_BITMAP:
                        return HandleSetBitMap(buff_msg);
                    case FuzzerCommand.GENERATE_MODEL:
                        return HandleGenerateModel();
                    default: return null;

                }
            }
            catch (Exception e)
            {
                LogLine("[handleCommand] Exception: " + e, console: true);
            }
            return null;
        }

        private byte[] HandleSendXml(byte[] buff_msg, int size)
        {
            try
            {
                var data = System.Text.Encoding.UTF8.GetString(buff_msg, 8, size - 8);
                xml_data = data.ToString().Trim();
                xml_file = "xml_file.xml";
                File.WriteAllText(this.xml_file, this.xml_data);
                RECEIVED_XML_FLAG = true;
                //return new byte[] { 0x80, 0x0, 0x0, 0x0 };
                return ReturnStatusToClient(FuzzerStatus.Success);
            }
            catch (Exception e)
            {
                LogLine("[handleCommand] Exception: " + e, console: true);
                return ReturnStatusToClient(FuzzerStatus.Error);
            }
        }

        protected byte[] ReturnStatusToClient(FuzzerStatus fuzzerStatus)
        {
            byte[] byteArray = BitConverter.GetBytes((int)fuzzerStatus);

            // Ensure little-endian byte order (if necessary)
            if (BitConverter.IsLittleEndian)
            {
                Array.Reverse(byteArray);
            }
            LogLine($"[SendReturnStatusToClient] fuzzerStatus =  {fuzzerStatus}", console: true);
            return byteArray;
        }
        protected virtual byte[] HandleSendBin(byte[] buff_msg, int size)
        {
            try
            {
                
                crack_bin_file = string.Format(crack_bin_base_name, RECEIVED_BIN_COUNT);
                var bin_data = buff_msg.Skip(8).Take(size - 8).ToArray();
                WriteBinDataToFile(bin_data, crack_bin_file);
                RECEIVED_BIN_FLAG = true;
                RECEIVED_BIN_COUNT++;
                return ReturnStatusToClient(FuzzerStatus.Success);
            }
            catch (Exception e)
            {
                LogLine("[handleCommand] Exception: " + e, console: true);
                RECEIVED_XML_FLAG = false;
                return ReturnStatusToClient(FuzzerStatus.Error);
            }
        }
        /// <summary>
        /// each class must override this function
        /// </summary>
        /// <param name="bin_data"></param>
        protected virtual void WriteBinDataToFile(byte[] bin_data, string file_name = "")
        {
            //File.WriteAllBytes(file_name, bin_data);
        }
        protected abstract byte[] HandleGetTestCase(byte[] bin_data, int size);
        protected virtual byte[] HandleSetStrategy(byte[] buff_msg)
        {
            try
            {
                var status = FuzzerStatus.Failure;
                var strategy = BuffToUInt32(buff_msg.Skip(8).ToArray());
                if (Enum.IsDefined(typeof(DMTestController.TestStrategy), (DMTestController.TestStrategy)strategy))
                {
                    fuzzStrategy = (DMTestController.TestStrategy)strategy;
                    status = FuzzerStatus.Success;
                    LogLine("[handleCommand] new STRATEGY is " + fuzzStrategy);
                }
                return new byte[] { 0x80, 0x0, 0x0, 0x0 };
            }
            catch (Exception ex)
            {
                LogLine("[handleCommand] Exception: " + ex, console: true);
                return null;
            }
        }

        protected abstract byte[] HandleSetBitMap(byte[] buff_msg);

        protected abstract byte[] HandleGenerateModel();

        //public abstract byte[] handleCommand(byte[] buff_msg, FuzzerCommand command, int size, bool to_aggregate = false);

        public UInt32 BuffToUInt32(byte[] x)
        {
            if (x == null || x.Length < 4)
                throw new ArgumentException(@"BuffToUInt32 needs a 4 byte input", @"x");

            return (UInt32)x[0] + (UInt32)(x[1] << 8) + (UInt32)(x[2] << 16) + (UInt32)(x[3] << 24);
        }

        public int getCommandIdFromBuffer()
        {
            var command = buffer_result.Take(4);
            var temp_buff = command.ToArray();
            int result = BitConverter.ToInt32(temp_buff, 0);
            return result;
        }

        public int getMessageSize(byte[] buff)
        {
            var size = buff.Skip(4).Take(4);
            var temp_buff = size.ToArray();
            int result = BitConverter.ToInt32(temp_buff, 0);
            return result;
        }

        public static void LogLine(string message, bool file = true, bool console = false)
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
    }
}
