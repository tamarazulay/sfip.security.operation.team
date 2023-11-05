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
using System.Diagnostics.SymbolStore;
using EseFuzzer;


public class SmartHandler : BaseHandler
{
    private DataModel testCase;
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

    public override async Task HandleClientAsync(Socket clientSocket)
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

    public override byte[] handleCommand(byte[] buff_msg, SmartFuzzerCommand command, int size, bool to_aggregate = false)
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
                            DMTestController current_DM_TestController = new DMTestController(xml_file, this.data_model_name, FilePathDataToCrack: crack_bin_file, Seed: this.seed, Strategy: fuzzStrategy);//GetNextDMTestController();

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
}