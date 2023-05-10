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
        private bool RECEVEIED_XML_FLAG = false;
        private bool RECEVEIED_BIN_FLAG = false;
        private DataModel testCase;
        private DMTestController DM1_TestCaseControler = null;
        private Int64 number_of_generated_test_cases = 0;
        private byte[] sendOkMessage;
        private int last_command_number;
        StateObject so2;
        int current_msg_size = -1;

        public class StateObject
        {
            public Socket workSocket = null;
            public const int BUFFER_SIZE = 1024;
            public byte[] buffer = new byte[BUFFER_SIZE];
            public StringBuilder sb = new StringBuilder();
        }
        public ServerHandler(string data_model_name, string ip)
        {

            sendOkMessage = BitConverter.GetBytes(200);
            this.data_model_name = data_model_name;

            StartServer(ip, 8080);
        }

        private void StartServer(string ip, int port = 8080)
        {
            try
            {
                Console.WriteLine(ip);

                IPAddress ipAddress = IPAddress.Parse(ip);
                serverSocket = new Socket(AddressFamily.InterNetwork, SocketType.Stream, ProtocolType.Tcp);
                serverSocket.Bind(new IPEndPoint(ipAddress, port));
                serverSocket.Listen(10);
                serverSocket.BeginAccept(AcceptCallback, null);
                using (StreamWriter outputFile = new StreamWriter(Path.Combine(Directory.GetCurrentDirectory(), "log.txt"), true))
                {

                    outputFile.WriteLine("complete start server on:  " + ipAddress.ToString());
                }
            }
            catch (SocketException ex)
            {
                using (StreamWriter outputFile = new StreamWriter(Path.Combine(Directory.GetCurrentDirectory(),  "log.txt"), true))
                {

                    outputFile.WriteLine("SocketException:\n" + ex);
                }
            }
            catch (ObjectDisposedException ex)
            {
                using (StreamWriter outputFile = new StreamWriter(Path.Combine(Directory.GetCurrentDirectory(), "log.txt"), true))
                {

                    outputFile.WriteLine("ObjectDisposedException:\n" + ex);
                }
            }
            catch (Exception ex)
            {
                using (StreamWriter outputFile = new StreamWriter(Path.Combine(Directory.GetCurrentDirectory(), "log.txt"), true))
                {

                    outputFile.WriteLine("Exception:\n" + ex);
                }
            }
        }
        private void AcceptCallback(IAsyncResult AR)
        {
            try
            {
                clientSocket = serverSocket.EndAccept(AR);
                //buffer = new byte[clientSocket.ReceiveBufferSize];
                buffer = new byte[0x1000];//[0x40000];
                System.Array.Clear(buffer, 0, buffer.Length);
                so2 = new StateObject();
                so2.workSocket = clientSocket;
                //var sendData = Encoding.ASCII.GetBytes("Hello");
    //clientSocket.BeginSend(sendOkMessage, 0, sendOkMessage.Length, SocketFlags.None, SendCallback, null);
                clientSocket.BeginReceive(buffer, 0, buffer.Length, SocketFlags.None, ReceiveCallback, null);
                //clientSocket.BeginReceive(so2.buffer, 0, so2.buffer.Length, SocketFlags.None, new AsyncCallback(ReceiveCallback), null);
                serverSocket.BeginAccept(AcceptCallback, null);
                using (StreamWriter outputFile = new StreamWriter(Path.Combine(Directory.GetCurrentDirectory(), "log.txt"), true))
                {

                    outputFile.WriteLine("AcceptCallback");
                }

            }
            catch (SocketException ex)
            {
                Console.WriteLine(ex.Message);
            }
            catch (ObjectDisposedException ex)
            {
                Console.WriteLine(ex.Message);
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
                Console.WriteLine(ex.Message);
            }
            catch (ObjectDisposedException ex)
            {
                Console.WriteLine(ex.Message);
            }
        }

        private void ReceiveCallback(IAsyncResult AR)
         {
            try
            {
                Socket current = (Socket)AR.AsyncState;
                //byte[] tmp_buff = null;
                //Socket s = so.workSocket;

                int received_number_of_bytes = clientSocket.EndReceive(AR);

                if (received_number_of_bytes > 0) //we recevied a packet
                {
                    Console.WriteLine(@"received_number_of_bytes " + received_number_of_bytes);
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
                Console.WriteLine(@"buffer_result.Length == current_msg_size:" + buffer_result.Length +","+ current_msg_size);

                if (buffer_result.Length == current_msg_size)
                {
                    int command_number = getCommandIdFromBuffer();
                    Console.WriteLine("int: {0}", command_number);

                    // getDataFromBuffer((SmartFuzzerCommand)command_number, received_number_of_bytes, to_aggregate: false);
                    getDataFromBuffer(buffer_result, (SmartFuzzerCommand)command_number, buffer_result.Length, to_aggregate: false);
                    buffer_result = null; //init buffer_result to prepare for next message
                }
               
                clientSocket.BeginReceive(buffer, 0, buffer.Length, SocketFlags.None, ReceiveCallback, null);

            }
            catch (SocketException ex)
            {
                Console.WriteLine(ex.Message);
            }
            catch (ObjectDisposedException ex)
            {
                Console.WriteLine(ex.Message);
            }
        }

        private void getDataFromBuffer(byte[] buff_msg, SmartFuzzerCommand command, int size, bool to_aggregate = false)
        {
            try
            {
                using (StreamWriter outputFile = new StreamWriter(Path.Combine(Directory.GetCurrentDirectory(), "log.txt"), true))
                {

                    outputFile.WriteLine("get test case," + command );
                }
                if (command == SmartFuzzerCommand.GET_TEST_CASE)
                {
                    Console.WriteLine("get test case");
                   
                    if (RECEVEIED_BIN_FLAG && RECEVEIED_XML_FLAG)
                    {
                        if (DM1_TestCaseControler == null) //init DM1_TestCaseControler
                        {
                            Thread.Sleep(1000);
                            DM1_TestCaseControler = new DMTestController(xml_file, this.data_model_name, FilePathDataToCrack: crack_bin_file, Strategy: DMTestController.TestStrategy.Shuffle); // DMTestController(xml_file, data_model_name, DMTestController.TestStrategy.Random);
                            number_of_generated_test_cases = (long)DM1_TestCaseControler.TotalTestCount;
                            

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

                    }
                }
                if (command == SmartFuzzerCommand.SEND_XML)
                {
                    try
                    {
                        using (StreamWriter outputFile = new StreamWriter(Path.Combine(Directory.GetCurrentDirectory(), "log.txt"), true))
                        {

                            outputFile.WriteLine("in SEND_XML");
                        }
                        var data = Encoding.UTF8.GetString(buff_msg, 8, size - 8);
                        xml_data = data.ToString().Trim();
                        xml_file = "xml_file.xml";
                        File.WriteAllText(this.xml_file, this.xml_data);
                        RECEVEIED_XML_FLAG = true;
                        clientSocket.BeginSend(sendOkMessage, 0, sendOkMessage.Length, SocketFlags.None, SendCallback, null);
                    }
                    catch (Exception e)
                    {
                        Console.WriteLine(e.Message);
                        RECEVEIED_XML_FLAG = false;
                    }
                }
                if (command == SmartFuzzerCommand.SEND_BIN)
                {
                    try
                    {
                        using (StreamWriter outputFile = new StreamWriter(Path.Combine(Directory.GetCurrentDirectory(), "log.txt"), true))
                        {

                            outputFile.WriteLine("in SEND_BIN");
                        }
                        crack_bin_file = "crack_bin_file.bin";

                        var bin_data = buff_msg.Skip(8).Take(size - 8).ToArray();

                        File.WriteAllBytes(crack_bin_file, bin_data);

                        RECEVEIED_BIN_FLAG = true;
                        clientSocket.BeginSend(sendOkMessage, 0, sendOkMessage.Length, SocketFlags.None, SendCallback, null);

                    }
                    catch (Exception e)
                    {
                        Console.WriteLine(e.Message);
                        using (StreamWriter outputFile = new StreamWriter(Path.Combine(Directory.GetCurrentDirectory(), "log.txt"),true))
                        {

                            outputFile.WriteLine(e.Message);
                        }
                        RECEVEIED_BIN_FLAG = false;
                    }
                }
            }
            catch (Exception e)
            {
                using (StreamWriter outputFile = new StreamWriter(Path.Combine(Directory.GetCurrentDirectory(), "log.txt"), true))
                {

                    outputFile.WriteLine(e.Message);
                }
            }
        }

        enum SmartFuzzerCommand
        {
            SEND_XML = 0,
            SEND_BIN = 1,
            GET_TEST_CASE = 2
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

    }
}
