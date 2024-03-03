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
using System.Security.Cryptography;
using static EseFuzzer.CommandDataStruct;
using System.ComponentModel;
using System.Runtime.InteropServices;

namespace EseFuzzer
{
    public abstract class BaseHandler
    {
        protected int seed;
        protected int current_msg_size = -1;
        protected int currentIndex = 0;   // Index to iterate the List of the DM Test Controller list or AFL Test Controller list 
        protected int iter_num;
        protected const int BufferSize = 1024;
        protected string data_model_name;
        protected string dateFormat = "dddd, dd MMMM yyyy, HH:mm:ss";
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
        protected DMTestController.TestStrategy fuzzStrategy = DMTestController.TestStrategy.Shuffle;
        protected List<uint> IDList = new List<uint>();
        private const int MAX_SAVED_FILES = 2000;
        protected int original_bin_size = 0;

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
            Success = 0,
            Error = 1
        }

        public async Task StartServerAsync(string ip, int port)
        {
            IPAddress ipAddress = IPAddress.Parse(ip);
            //using (Socket serverSocket = new Socket(AddressFamily.InterNetwork, SocketType.Stream, ProtocolType.Tcp))
            {
                TcpListener listener = new TcpListener(IPAddress.Any, port);

                // Start listening for incoming connections
                listener.Start();

                LogLine("[StartServer] Server listening on " + ipAddress + ":" + port);
                int instance = 1;
                while (true)
                {
                    // Accept incoming connections asynchronously
                    TcpClient client = await listener.AcceptTcpClientAsync();

                    // Handle each client asynchronously
                    _ = HandleClientAsync(client, instance );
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
                    LogLine("[ReceiveCallback] [instance #" + instance + "]" , file: true, console: true);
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
                        byte[] data = handleCommand(buffer_result2, (FuzzerCommand)command_number, buffer_result2.Length, to_aggregate: false, instance: instance);
                        LogLine("[ReceiveCallback] return data - length: " + data?.Length + "\n\n", file: true, console: true);

                        // Echo the message back to the client
                        //await clientSocket.SendAsync(new ArraySegment<byte>((BitConverter.GetBytes(data.Length)), 0, 4), SocketFlags.None);

                        await stream.WriteAsync(data, 0, data.Length); //(new ArraySegment<byte>(data, 0, data.Length), SocketFlags.None);
                        buffer_result2 = null; //init buffer_result to prepare for next message
                    }
                }
            }
            catch (Exception ex)
            {
                Console.WriteLine("An error occurred: " + ex.Message);
            }
            finally
            {
                LogLine("the client #"+ instance + " is closed :(  " , file: true, console: true);

                clientSocket.Close();
            }
        }
        public byte[] handleCommand(byte[] buff_msg, FuzzerCommand command, int size, bool to_aggregate = false, int instance = 0)
        {
            try
            {
                LogLine("[handleCommand] handling command: " + command, file: true, console: true);

                switch (command)
                {
                    case FuzzerCommand.GET_TEST_CASE:
                        return HandleGetTestCase(buff_msg, size, instance);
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
                return GenerateResponseToClient(command: FuzzerCommand.SEND_XML, status: FuzzerStatus.Success, data: null).ToByteArray();//ReturnStatusToClient(FuzzerStatus.Success);
            }
            catch (Exception e)
            {
                LogLine("[handleCommand] Exception: " + e, console: true);
                return GenerateResponseToClient(command: FuzzerCommand.SEND_XML, status: FuzzerStatus.Error, data: null).ToByteArray();//ReturnStatusToClient(FuzzerStatus.Success);
            }
        }
        protected virtual byte[] HandleSendBin(byte[] buff_msg, int size)
        {
            try
            {
                var bin_data = buff_msg.Skip(8).Take(size - 8).ToArray();
                if (bin_data.Length > original_bin_size)
                    original_bin_size = bin_data.Length;
                using (SHA256 sha256 = SHA256.Create())
                {
                    // Compute hash from the byte array
                    byte[] hash = sha256.ComputeHash(bin_data);

                    byte[] uniqueId = new byte[4];
                    Array.Copy(hash, uniqueId, 4);

                    // Convert the bytes to an integer for display
                    uint idValue = (uint)BitConverter.ToInt32(uniqueId, 0);

                    //TODO: need to check if the folder/file is created before in case of restart 
                    crack_bin_file = string.Format(crack_bin_base_name, idValue);
                    LogLine($"[HandleSendBin] The crack bin file is {crack_bin_file}");
                    if (!IDList.Contains(idValue))
                    {
                        //do for on all the possible indirs and do hash and check its different from the calculated hash now
                        // Store the hash in the list
                        IDList.Add(idValue);
                        //write bin to file if not exist from before
                        WriteBinDataToFile(bin_data, crack_bin_file, idValue);
                        RECEIVED_BIN_FLAG = true;
                        RECEIVED_BIN_COUNT++;
                    }
                }
                //return the id 
                return GenerateResponseToClient(command: FuzzerCommand.SEND_BIN, status: FuzzerStatus.Success, data: null).ToByteArray();//ReturnStatusToClient(FuzzerStatus.Success);
            }
            catch (Exception e)
            {
                LogLine("[handleCommand] Exception: " + e, console: true);
                RECEIVED_XML_FLAG = false;
                return GenerateResponseToClient(command: FuzzerCommand.SEND_XML, status: FuzzerStatus.Error, data: null).ToByteArray();//ReturnStatusToClient(FuzzerStatus.Success);
            }
        }
        /// <summary>
        /// each class must override this function
        /// </summary>
        /// <param name="bin_data"></param>
        protected abstract void WriteBinDataToFile(byte[] bin_data, string file_name = "", uint idValue = 0);
        
        protected abstract byte[] HandleGetTestCase(byte[] bin_data, int size, int instance = 0);
        protected virtual byte[] HandleSetStrategy(byte[] buff_msg)
        {
            try
            {
                var strategy = BuffToUInt32(buff_msg.Skip(8).ToArray());
                if (Enum.IsDefined(typeof(DMTestController.TestStrategy), (DMTestController.TestStrategy)strategy))
                {
                    fuzzStrategy = (DMTestController.TestStrategy)strategy;
                    LogLine("[handleCommand] new STRATEGY is " + fuzzStrategy);
                }
                return GenerateResponseToClient(command: FuzzerCommand.SET_STRATEGY, status: FuzzerStatus.Success, data: null).ToByteArray();
            }
            catch (Exception ex)
            {
                LogLine("[handleCommand] Exception: " + ex, console: true);
                return GenerateResponseToClient(command: FuzzerCommand.SET_STRATEGY, status: FuzzerStatus.Error, data: null).ToByteArray();
            }
        }
        /// <summary>
        /// return a test controller that now needs to pop test case
        /// and increment the currentIndex 
        /// </summary>
        /// <param name="handlers"></param>
        /// <param name="currentIndex"></param>
        /// <returns></returns>
        /// <exception cref="Exception"></exception>
        protected virtual T GetNextTestController<T>(List<T> inputList, ref int currentIndex)
        {
            if (inputList == null)
            {
                LogLine("[handleCommand] Exception:TestController_list is null", console: true);
                throw new Exception("TestController_list is null");
            }
            LogLine($"[handleCommand] handlers list currentIndex = {currentIndex}", console: true);
            var currController = inputList[currentIndex];
            currentIndex = (currentIndex + 1) % RECEIVED_BIN_COUNT;

            return currController;
        }

        protected abstract byte[] HandleSetBitMap(byte[] buff_msg);

        protected abstract byte[] HandleGenerateModel();

        protected CommandStruct GenerateResponseToClient(FuzzerCommand command, FuzzerStatus status, byte[] data)
        {
            if (data == null)
                data = new byte[0];
            CommandDataHeader header = new CommandDataHeader(commandId: (int)command, status: (int)status, dataSize: data.Length);
            CommandDataStruct cmdDataStruct = new CommandDataStruct(data: data);
            CommandStruct cmdStruct = new CommandStruct(header, data: cmdDataStruct);
            return cmdStruct;
        }

        public UInt32 BuffToUInt32(byte[] x)
        {
            if (x == null || x.Length < 4)
                throw new ArgumentException(@"BuffToUInt32 needs a 4 byte input", @"x");

            return (UInt32)x[0] + (UInt32)(x[1] << 8) + (UInt32)(x[2] << 16) + (UInt32)(x[3] << 24);
        }

        public int getCommandIdFromBuffer(byte[] data )
        {
            var command = data.Take(4);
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
        protected void SaveTestCase(int instance, int currentIndexBeforeIncrement, ulong TestIndex, byte[] serialized_DM_Value1, byte[] id)
        {
            var current_dir = Directory.GetCurrentDirectory();
            var dir_finished_tests = current_dir + @"\Finished_Tests\";
            Console.WriteLine($"dir_finished_tests = {dir_finished_tests}");
            if (!Directory.Exists(dir_finished_tests))
            {
                Directory.CreateDirectory(dir_finished_tests);
            }
            CleanFinishedTestsFolder(dir_finished_tests);
            var crack_bin_file2 = instance.ToString() + "_" + currentIndexBeforeIncrement + "_" + TestIndex + ".bin";

            File.WriteAllBytes(Path.Combine(dir_finished_tests, crack_bin_file2), serialized_DM_Value1);
            LogLine("[GetTestCase] Sending data to " + Encoding.UTF8.GetString(id) + "\ttest index: " + TestIndex + "\tBin file: " + string.Format(crack_bin_base_name, currentIndexBeforeIncrement));
        }

        private static void CleanFinishedTestsFolder(string dir_finished_tests)
        {
            DirectoryInfo directoryInfo = new DirectoryInfo(dir_finished_tests);
            FileInfo[] files = directoryInfo.GetFiles();
            if (directoryInfo.GetFiles().Length >= MAX_SAVED_FILES)
            {
                DeleteOlderFiles(files);
            }
        }

        private static void DeleteOlderFiles(FileInfo[] files)
        {
            var oldestFiles = files.OrderBy(f => f.CreationTime).Take(MAX_SAVED_FILES / 2);

            // Delete the oldest files
            foreach (var file in oldestFiles)
            {
                try
                {
                    file.Delete();
                    LogLine($"Deleted file: {file.FullName}");
                }
                catch (Exception ex)
                {
                    LogLine($"Error deleting file {file.FullName}: {ex.Message}");
                }
            }
        }
    }
}
