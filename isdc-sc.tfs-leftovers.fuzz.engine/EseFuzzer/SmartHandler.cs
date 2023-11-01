using System.Net.Sockets;
using System.Net;
using System.Threading.Tasks;
using System;


using System.IO;
using DataModelTestController;
using static EseFuzzer.ServerHandler;
using Peach.Core.Dom;
using System.Threading;
using System.Linq;
using System.Text;
using AFL;
using System.Collections.Generic;
using System.Xml.Linq;

public class SmartHandler
{
    private int seed;
    private int iter_num;
    private const int BufferSize = 1024;
    private string data_model_name;

    public static string LogPath = Path.Combine(Directory.GetCurrentDirectory(), "log.txt");
    private static object logLock = new object();

    private byte[] buffer_result = null;
    private string xml_data;
    private string xml_file;
    private string crack_bin_base_name = "crack_bin_file_{0}.bin";
    private bool RECEIVED_XML_FLAG = false;
    private int RECEIVED_BIN_COUNT = 0;
    private DataModel testCase;
    // private DMTestController DM1_TestCaseControler = null;
    int current_msg_size = -1;
    DMTestController.TestStrategy fuzzStrategy = DMTestController.TestStrategy.Shuffle;
    private int id = 0;
    private List<DMTestController> DM_TestController_list = new List<DMTestController>();
    private int currentIndex = 0;   // Index to iterate the DMTestController list

    public SmartHandler(string data_model_name, string ip, int seed = 0, int iteration_number = 0)
    {
        LogLine("[StartServer] IP: " + ip + ", Port: " );
        LogLine(DateTime.Now.ToString("dddd, dd MMMM yyyy HH: mm:ss"));
        this.data_model_name = data_model_name;
        this.seed = seed;
        this.iter_num = iteration_number;
        StartServerAsync(ip, 8080);
    }

    public async Task StartServerAsync(string ip, int port)
    {
        IPAddress ipAddress = IPAddress.Parse(ip);
        using (Socket serverSocket = new Socket(AddressFamily.InterNetwork, SocketType.Stream, ProtocolType.Tcp))
        {
            serverSocket.Bind(new IPEndPoint(ipAddress, port));
            serverSocket.Listen(10);

            LogLine("Server listening on {0}:{1}"+ipAddress+""+ port);

            while (true)
            {
                Socket clientSocket = await serverSocket.AcceptAsync();
                Task.Run(() => HandleClientAsync(clientSocket));
            }
        }
    }

    private async Task HandleClientAsync(Socket clientSocket)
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
                    byte[] data = handleCommand(buffer_result, (SmartFuzzerCommand)command_number, buffer_result.Length, to_aggregate: false);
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

    private byte[] handleCommand(byte[] buff_msg, SmartFuzzerCommand command, int size, bool to_aggregate = false)
    {
        try
        {
            LogLine("[handleCommand] handling command: " + command, file: true, console: true);

            switch (command)
            {
                case SmartFuzzerCommand.GET_TEST_CASE:
                    {
                        if (RECEIVED_BIN_COUNT == 0 || !RECEIVED_XML_FLAG)
                        {
                            // todo: send an error
                            LogLine("[handleCommand] error: RECEIVED_BIN_FLAG=" + RECEIVED_BIN_COUNT + " RECEIVED_XML_FLAG=" + RECEIVED_XML_FLAG, file: true, console: true);
                            break;
                        }
                        if (DM_TestController_list.Count != RECEIVED_BIN_COUNT) //init DM1_TestCaseControler
                        {
                            DMTestController temp;
                            DM_TestController_list.Clear(); // TODO not sure if necessary

                            for (int i = 0; i < RECEIVED_BIN_COUNT; i++)
                            {
                                string crack_bin_file = string.Format(crack_bin_base_name, i);
                                temp = new DMTestController(xml_file, this.data_model_name, FilePathDataToCrack: crack_bin_file, Seed: this.seed, Strategy: fuzzStrategy);

                                LogLine("[handleCommand] Generating data model");
                                LogLine("[handleCommand] Total test cases: " + temp.TotalTestCount + "\n");

                                int temp_iter_num = this.iter_num;
                                while (temp_iter_num-- > 0) { temp.popTestCase(); }    // jump to right iteration / pop through all previous iterations
                                
                                DM_TestController_list.Add(temp);
                            }
                            
                            LogLine("[handleCommand] The random seed is: " + this.seed);
                            LogLine("[handleCommand] Iter_number is " + this.iter_num);
                            LogLine("[handleCommand] Strategy is " + fuzzStrategy + "\n");

                        }
                        if (DM_TestController_list.Count == RECEIVED_BIN_COUNT)    //pop test case 
                        {
                            int currentIndexBeforeIncrement = currentIndex;
                            DMTestController current_DM_TestController = GetNextDMTestController();

                            if (current_DM_TestController == null)
                                return null;    // no bin files received yet

                            testCase = current_DM_TestController.popTestCase();

                            if (testCase == null)
                                return null; //no more test cases left. exit the "do-while" and continue the application.

                            // you can hold the byte[] value of the serialized data,
                            // the data is ese_id || test cases
                            byte[] serialized_DM_Value1 = current_DM_TestController.GetSerializedData(testCase);
                            

                            byte[] id = new byte[4];
                            System.Array.Copy(buff_msg,8 ,id, 0, 4);

                            byte[] serialized_DM_Value_and_id = new byte[id.Length + serialized_DM_Value1.Length];
                            System.Array.Copy(id, serialized_DM_Value_and_id, id.Length);
                            System.Array.Copy(serialized_DM_Value1,0, serialized_DM_Value_and_id, id.Length, serialized_DM_Value1.Length);
                            LogLine("[GetTestCase] " + DateTime.Now.ToString("dddd, dd MMMM yyyy HH: mm:ss"));
                            var crack_bin_file2 = System.Text.Encoding.Default.GetString(id) + "_" + current_DM_TestController.TestIndex+".bin";

                            File.WriteAllBytes(crack_bin_file2, serialized_DM_Value_and_id);

                            LogLine("[GetTestCase] Sending data to " + Encoding.UTF8.GetString(id) +"\ttest index: " + current_DM_TestController.TestIndex + "\tBin file: " + string.Format(crack_bin_base_name, currentIndexBeforeIncrement));
                            
                            return serialized_DM_Value_and_id;

                        }
                        break;
                    }
                case SmartFuzzerCommand.SEND_XML:
                    try
                    {
                        var data = System.Text.Encoding.UTF8.GetString(buff_msg, 8, size - 8);
                        xml_data = data.ToString().Trim();
                        xml_file = "xml_file.xml";
                        File.WriteAllText(this.xml_file, this.xml_data);
                        RECEIVED_XML_FLAG = true;
                        return new byte[] { 0x80, 0x0, 0x0, 0x0 };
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
                        string crack_bin_file = string.Format(crack_bin_base_name, RECEIVED_BIN_COUNT);

                        var bin_data = buff_msg.Skip(8).Take(size - 8).ToArray();

                        File.WriteAllBytes(crack_bin_file, bin_data);

                        RECEIVED_BIN_COUNT++;
                        return new byte[] { 0x80, 0x0, 0x0, 0x0 };

                    }
                    catch (Exception e)
                    {
                        LogLine("[handleCommand] Exception: " + e, console: true);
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
                        return new byte[] { 0x80, 0x0, 0x0, 0x0 };
                    }
                    catch (Exception ex)
                    {
                        LogLine("[handleCommand] Exception: " + ex, console: true);
                        return null;
                    }
                    break;
                default:return null; break;
                    
            }
        }
        catch (Exception e)
        {
            LogLine("[handleCommand] Exception: " + e, console: true);
        }
        return null;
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

    public DMTestController GetNextDMTestController()
    {
        if (DM_TestController_list.Count == 0)
        {
            // Handle the case when the list is empty
            return null;
        }

        DMTestController next = DM_TestController_list[currentIndex];
        currentIndex = (currentIndex + 1) % DM_TestController_list.Count;

        return next;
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