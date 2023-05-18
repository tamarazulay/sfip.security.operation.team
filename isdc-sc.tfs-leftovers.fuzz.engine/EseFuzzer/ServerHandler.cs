using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using System.Net.Sockets;
using System.Net;
using Peach.Core.Dom;
using DataModelTestController;
using System.Runtime.InteropServices;
using System.IO;
using System.Threading;

namespace EseFuzzer
{
    internal class ServerHandler
    {
        private Socket serverSocket;
        private Socket clientSocket; // We will only accept one socket.
        private byte[] buffer;
        private byte[] buffer_result = null;
        private string data_model_name;
        private string xml_data;
        private string xml_file;
        private string crack_bin_file;
        private bool RECEIVED_XML_FLAG = false;
        private bool RECEIVED_BIN_FLAG = false;
        private DataModel testCase;
        private DMTestController DM1_TestCaseControler = null;
        private Int64 number_of_generated_test_cases = 0;
        private byte[] sendOkMessage;
        private byte[] failureMessage = BitConverter.GetBytes((uint)SmartFuzzerStatus.Failure);
        private int last_command_number;
        StateObject so2;
        int current_msg_size = -1;
        DMTestController.TestStrategy fuzzStrategy = DMTestController.TestStrategy.Shuffle;
        private int seed;
        private int iter_num;
        public static string LogPath = Path.Combine(Directory.GetCurrentDirectory(), "log.txt");
        private static object logLock = new object();

        public class StateObject
        {
            public Socket workSocket = null;
            public const int BUFFER_SIZE = 1024;
            public byte[] buffer = new byte[BUFFER_SIZE];
            public StringBuilder sb = new StringBuilder();
        }
        public ServerHandler(string data_model_name, string ip, int seed = 0, int iteration_number = 0)
        {
            this.data_model_name = data_model_name;
            this.seed = seed;
            this.iter_num = iteration_number;

            LogLine("seed: " + this.seed);
            sendOkMessage = BitConverter.GetBytes((uint)SmartFuzzerStatus.Success);
            StartServer(ip, 8080);
        }

        private void StartServer(string ip, int port = 8080)
        {
            try
            {
                LogLine("[StartServer] IP: " + ip + ", Port: " + port);

                IPAddress ipAddress = IPAddress.Parse(ip);
                serverSocket = new Socket(AddressFamily.InterNetwork, SocketType.Stream, ProtocolType.Tcp);
                serverSocket.Bind(new IPEndPoint(ipAddress, port));
                serverSocket.Listen(10);
                serverSocket.BeginAccept(AcceptCallback, null);

                LogLine("[StartServer] Server started");
            }
            catch (SocketException ex)
            {
                LogLine("[StartServer] SocketException: " + ex, console: true); 
            }
            catch (ObjectDisposedException ex)
            {
                LogLine("[StartServer] ObjectDisposedException: " + ex, console: true);
            }
            catch (Exception ex)
            {
                LogLine("[StartServer] Exception: " + ex, console: true);
            }
        }
        private void AcceptCallback(IAsyncResult AR)
        {
            try
            {
                LogLine("[AcceptCallback] Started");

                clientSocket = serverSocket.EndAccept(AR);
                buffer = new byte[0x1000];
                System.Array.Clear(buffer, 0, buffer.Length);
                so2 = new StateObject();
                so2.workSocket = clientSocket;
                clientSocket.BeginReceive(buffer, 0, buffer.Length, SocketFlags.None, ReceiveCallback, null);
                serverSocket.BeginAccept(AcceptCallback, null);

                LogLine("[AcceptCallback] Completed");
            }
            catch (SocketException ex)
            {
                LogLine("[AcceptCallback] SocketException: " + ex, console: true);
            }
            catch (ObjectDisposedException ex)
            {
                LogLine("[AcceptCallback] ObjectDisposedException: " + ex, console: true);
            }
        }


        private void SendCallback(IAsyncResult AR)
        {
            try
            {
                clientSocket.EndSend(AR);
            }
            catch (SocketException ex)
            {
                LogLine("[SendCallback] SocketException" + ex, console: true);
            }
            catch (ObjectDisposedException ex)
            {
                LogLine("[SendCallback] ObjectDisposedException" + ex, console: true);
            }
        }

        private void ReceiveCallback(IAsyncResult AR)
         {
            try
            {
                Socket current = (Socket)AR.AsyncState;
                int received_number_of_bytes = clientSocket.EndReceive(AR);

                if (received_number_of_bytes > 0) //we recevied a packet
                {
                    LogLine("[ReceiveCallback] received_number_of_bytes " + received_number_of_bytes, file: false, console: true);
                    //todo: check if the size is like the received_number_of_bytes
                    if (buffer_result == null) //if its the first packet take the message size and enable buffer_result
                    {
                        buffer_result = new byte[received_number_of_bytes];
                        Buffer.BlockCopy(buffer, 0, buffer_result, 0, received_number_of_bytes);
                        current_msg_size = getMessageSize(buffer);
                    }
                    else //add packet to buffer result
                    {                        
                        buffer_result = buffer_result.Concat(buffer.Take(received_number_of_bytes)).ToArray();
                        System.Array.Clear(buffer, 0, buffer.Length);
                    }
                }
                LogLine("[ReceiveCallback] buffer_result.Length, current_msg_size: " + buffer_result?.Length + ", " + current_msg_size, file: false, console: true);
                if (buffer_result?.Length == current_msg_size)
                {
                    int command_number = getCommandIdFromBuffer();
                    LogLine("[ReceiveCallback] Command ID: " + command_number, file: false, console: true);

                    handleCommand(buffer_result, (SmartFuzzerCommand)command_number, buffer_result.Length, to_aggregate: false);
                    buffer_result = null; //init buffer_result to prepare for next message
                }
                clientSocket.BeginReceive(buffer, 0, buffer.Length, SocketFlags.None, ReceiveCallback, null);
            }
            catch (SocketException ex)
            {
                LogLine("[ReceiveCallback] SocketException: " + ex, console: true);
            }
            catch (ObjectDisposedException ex)
            {
                LogLine("[ReceiveCallback] ObjectDisposedException: " + ex, console: true);
            }
            catch (Exception ex)
            {
                LogLine("[ReceiveCallback] Exception: " + ex, console: true);
            }
        }

        private void handleCommand(byte[] buff_msg, SmartFuzzerCommand command, int size, bool to_aggregate = false)
        {
            try
            {
                LogLine("[handleCommand] handling command: " + command, file: true, console: true); 

                switch (command)
                {
                    case SmartFuzzerCommand.GET_TEST_CASE:
                        {
                            if (!RECEIVED_BIN_FLAG || !RECEIVED_XML_FLAG)
                            {
                                // todo: send an error
                                LogLine("[handleCommand] error: RECEIVED_BIN_FLAG=" + RECEIVED_BIN_FLAG + " RECEIVED_XML_FLAG=" + RECEIVED_XML_FLAG, file: true, console: true);
                                break;
                            }
                            if (DM1_TestCaseControler == null) //init DM1_TestCaseControler
                            {
                                Thread.Sleep(1000);
                                DM1_TestCaseControler = new DMTestController(xml_file, this.data_model_name, FilePathDataToCrack: crack_bin_file, Seed: this.seed, Strategy: fuzzStrategy); 
                                number_of_generated_test_cases = (long)DM1_TestCaseControler.TotalTestCount;
                                LogLine("[handleCommand] Generating data model\n the random seed is:" + DM1_TestCaseControler.RandomSeed + "\n total test cases:" + DM1_TestCaseControler.TotalTestCount);
                                LogLine("[handleCommand] iter_number is " + this.iter_num + ", strategy is " + fuzzStrategy);
                                while (this.iter_num-- > 0) { DM1_TestCaseControler.popTestCase(); }    // jump to right iteration / pop through all previous iterations
                            }
                            if (DM1_TestCaseControler != null)    //pop test case 
                            {
                                testCase = DM1_TestCaseControler.popTestCase();

                                if (testCase == null)
                                    return; //no more test cases left. exit the "do-while" and continue the application.

                                //you can hold the byte[] value of the serialized data
                                byte[] serialized_DM_Value1 = DM1_TestCaseControler.GetSerializedData(testCase);

                                clientSocket.BeginSend(BitConverter.GetBytes(serialized_DM_Value1.Length), 0, 4, SocketFlags.None, SendCallback, null);
                                clientSocket.BeginSend(serialized_DM_Value1, 0, serialized_DM_Value1.Length, SocketFlags.None, SendCallback, null);
                            }
                            break;
                        }
                    case SmartFuzzerCommand.SEND_XML:
                        try
                        {
                            var data = Encoding.UTF8.GetString(buff_msg, 8, size - 8);
                            xml_data = data.ToString().Trim();
                            xml_file = "xml_file.xml";
                            File.WriteAllText(this.xml_file, this.xml_data);
                            RECEIVED_XML_FLAG = true;
                            clientSocket.BeginSend(sendOkMessage, 0, sendOkMessage.Length, SocketFlags.None, SendCallback, null);
                        }
                        catch (Exception e)
                        {
                            LogLine("[handleCommand] Exception: " + e, console: true);
                            RECEIVED_XML_FLAG = false;
                        }
                        break;
                    case SmartFuzzerCommand.SEND_BIN:
                        try
                        {
                            crack_bin_file = "crack_bin_file.bin";

                            var bin_data = buff_msg.Skip(8).Take(size - 8).ToArray();

                            File.WriteAllBytes(crack_bin_file, bin_data);

                            RECEIVED_BIN_FLAG = true;
                            clientSocket.BeginSend(sendOkMessage, 0, sendOkMessage.Length, SocketFlags.None, SendCallback, null);

                        }
                        catch (Exception e)
                        {
                            LogLine("[handleCommand] Exception: " + e, console: true);
                            RECEIVED_BIN_FLAG = false;
                        }
                        break;
                    case SmartFuzzerCommand.SET_STRATEGY:
                        try
                        {
                            var status = SmartFuzzerStatus.Failure; 
                            var strategy = BuffToUInt32(buff_msg.Skip(8).ToArray());
                            if (Enum.IsDefined(typeof(DMTestController.TestStrategy), (DMTestController.TestStrategy)strategy))
                            {
                                fuzzStrategy = (DMTestController.TestStrategy)strategy;
                                status = SmartFuzzerStatus.Success;
                                LogLine("[handleCommand] new STRATEGY is " + fuzzStrategy);
                            }
                            ackStatus(status);
                        }
                        catch (Exception ex) 
                        { 
                            LogLine("[handleCommand] Exception: " + ex, console: true); 
                        }
                        break;
                    default: break;
                }
            }
            catch (Exception e)
            {
                LogLine("[handleCommand] Exception: " + e, console: true);
            }
        }

        enum SmartFuzzerCommand : uint
        {
            SEND_XML = 0,
            SEND_BIN = 1,
            GET_TEST_CASE = 2,
            SET_STRATEGY = 3,
        }

        enum SmartFuzzerStatus : uint
        {
            Success = 200,
            Failure = 0xFFFFFFFF,
        }

        private UInt32 BuffToUInt32(byte[] x)
        {
            if (x == null || x.Length < 4)
                throw new ArgumentException(@"BuffToUInt32 needs a 4 byte input", @"x");

            return (UInt32)x[0] + (UInt32)(x[1] << 8) + (UInt32)(x[2] << 16) + (UInt32)(x[3] << 24);
        }

        private int getCommandIdFromBuffer()
        {
          
            var command = buffer_result.Take(4);
            var temp_buff = command.ToArray();
            int result = BitConverter.ToInt32(temp_buff, 0);
            return result;
        }
        private int getMessageSize(byte[] buff)
        {
            var size = buff.Skip(4).Take(4);
            var temp_buff = size.ToArray();
            int result = BitConverter.ToInt32(temp_buff, 0);
            return result;
        }

        private static string HexDump(byte[] bytes, int bytesPerLine = 16)
        {
            if (bytes == null) return "<null>";
            int bytesLength = bytes.Length;

            char[] HexChars = "0123456789ABCDEF".ToCharArray();

            int firstHexColumn =
                  8                   // 8 characters for the address
                + 3;                  // 3 spaces

            int firstCharColumn = firstHexColumn
                + bytesPerLine * 3       // - 2 digit for the hexadecimal value and 1 space
                + (bytesPerLine - 1) / 8 // - 1 extra space every 8 characters from the 9th
                + 2;                  // 2 spaces 

            int lineLength = firstCharColumn
                + bytesPerLine           // - characters to show the ascii value
                + Environment.NewLine.Length; // Carriage return and line feed (should normally be 2)

            char[] line = (new System.String(' ', lineLength - 2) + Environment.NewLine).ToCharArray();
            int expectedLines = (bytesLength + bytesPerLine - 1) / bytesPerLine;
            StringBuilder result = new StringBuilder(expectedLines * lineLength);

            for (int i = 0; i < bytesLength; i += bytesPerLine)
            {
                line[0] = HexChars[(i >> 28) & 0xF];
                line[1] = HexChars[(i >> 24) & 0xF];
                line[2] = HexChars[(i >> 20) & 0xF];
                line[3] = HexChars[(i >> 16) & 0xF];
                line[4] = HexChars[(i >> 12) & 0xF];
                line[5] = HexChars[(i >> 8) & 0xF];
                line[6] = HexChars[(i >> 4) & 0xF];
                line[7] = HexChars[(i >> 0) & 0xF];

                int hexColumn = firstHexColumn;
                int charColumn = firstCharColumn;

                for (int j = 0; j < bytesPerLine; j++)
                {
                    if (j > 0 && (j & 7) == 0) hexColumn++;
                    if (i + j >= bytesLength)
                    {
                        line[hexColumn] = ' ';
                        line[hexColumn + 1] = ' ';
                        line[charColumn] = ' ';
                    }
                    else
                    {
                        byte b = bytes[i + j];
                        line[hexColumn] = HexChars[(b >> 4) & 0xF];
                        line[hexColumn + 1] = HexChars[b & 0xF];
                        line[charColumn] = (b < 32 ? '·' : (char)b);
                    }
                    hexColumn += 3;
                    charColumn++;
                }
                result.Append(line);
            }
            return result.ToString();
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

        private void ackStatus(SmartFuzzerStatus status)
        {
            var statusInBytes = BitConverter.GetBytes((uint)status);
            try 
            { 
                clientSocket.BeginSend(statusInBytes, 0, statusInBytes.Length, SocketFlags.None, SendCallback, null); 
            }
            catch (Exception ex)
            {
                LogLine("[ackStatus] Exception: " + ex);
            }
        }

    }
}
