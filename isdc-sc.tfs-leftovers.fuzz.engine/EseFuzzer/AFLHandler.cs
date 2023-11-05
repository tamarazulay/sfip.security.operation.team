using System.Net.Sockets;
using System.Net;
using System.Threading.Tasks;
using System;
using System.IO;
using DataModelTestController;
using Peach.Core.Dom;
using System.Threading;
using System.Linq;
using System.Text;
using AFL;
using System.Configuration;
using System.Collections.Generic;
using EseFuzzer;

public class AFLHandler : BaseHandler
{
    private byte[] testCase;
    const int FEEDBACK_SIZE = 65536;
    IDictionary<string, byte[]> tests = new Dictionary< string, byte[]>();
    string indir = @"C:\Users\lab\Desktop\AFL\Input";
    string outdir = @"C:\Users\lab\Desktop\AFL\Output";

    Socket serverSocket;
    private AFLTestController afltc = null;
    int current_msg_size = -1;
    DMTestController.TestStrategy fuzzStrategy = DMTestController.TestStrategy.Shuffle;
    
    public AFLHandler(string data_model_name, string ip, int seed = 0, int iteration_number = 0)
    {
        LogLine("[StartServer] IP: " + ip + ", Port: " );
        LogLine(DateTime.Now.ToString("dddd, dd MMMM yyyy HH: mm:ss"));
        this.data_model_name = data_model_name;
        this.seed = seed;
        System.IO.Directory.CreateDirectory(indir);
        System.IO.Directory.CreateDirectory(outdir);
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
                    LogLine("[ReceiveCallback] received_number_of_bytes " + received, file: false, console: false);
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
                LogLine("[ReceiveCallback] buffer_result.Length, current_msg_size: " + buffer_result?.Length + ", " + current_msg_size, file: false, console: false);
                if (buffer_result?.Length == current_msg_size)
                {
                    int command_number = getCommandIdFromBuffer();
                    LogLine("[ReceiveCallback] Command ID: " + command_number, file: false, console: true);
                    LogLine("[ReceiveCallback] buffer_result: " + buffer_result, file: true, console: true);
                    byte[] data = null;
                    while (data == null)
                    {
                        data = handleCommand(buffer_result, (SmartFuzzerCommand)command_number, buffer_result.Length, to_aggregate: false);
                    }
                    string message = System.Text.Encoding.UTF8.GetString(buffer, 0, received);
                    LogLine("Received message, length:"+ message.Length, file:true, console:true);
                    LogLine("Sending data message, length:"+ data.Length, file:true, console:true);

                    // Echo the message back to the client
                    await clientSocket.SendAsync(new ArraySegment<byte>((BitConverter.GetBytes(data.Length)), 0, 4), SocketFlags.None);
                    if (data.Length > 4)
                    {
                        // sending test case
                        await clientSocket.SendAsync(new ArraySegment<byte>(data, 0, data.Length), SocketFlags.None); 
                    }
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
                        if (!RECEIVED_BIN_FLAG || !RECEIVED_XML_FLAG)
                        {
                            // todo: send an error
                            LogLine("[handleCommand] error: RECEIVED_BIN_FLAG=" + RECEIVED_BIN_FLAG + " RECEIVED_XML_FLAG=" + RECEIVED_XML_FLAG, file: true, console: true);
                            break;
                        }
                        if (afltc == null) //init DM1_TestCaseControler
                        {
                            Thread.Sleep(1000);
                            string xmlPath = xml_file;
                            string DM_Name = this.data_model_name;
                            
                            string CalibretionfilePath = null;
                            string LogFileName = Path.Combine(@"C:\Users\lab\Desktop\AFL", DateTime.Now.ToString("yyyy-MM-dd HH-mm-ss") + ".log");

                            /*this ctor will build from all the samples 
                             * in the input directory a smart dmtc fuzzing object*/
                            afltc = new AFLTestController(indir,             // input samples directory
                                outdir,                                                        // output samples directory
                                xmlPath,                                                       // Data Model File
                                DM_Name,                                                       // Data Model name
                                LogFileName,                                                   // log File Path
                                FEEDBACK_SIZE,                                                          // feedback size
                                CalibretionfilePath,                                           // Calibration File Path can be null for no calibration 
                                DataModelTestController.DMTestController.TestStrategy.Shuffle,  // DMTC object Strategy mode
                                RESUME.YES);                                                   // resume from config file if file exist 
                            LogLine("[handleCommand] Generating data model\n ");
                        }
                        if (afltc != null)    //pop test case 
                        {
                            testCase = afltc.popTestCase();

                            if (testCase == null)
                                return null; //no more test cases left. exit the "do-while" and continue the application.

                            //you can hold the byte[] value of the serialized data,
                            // the data is ese_id || test case                            

                            byte[] id = new byte[4];
                            System.Array.Copy(buff_msg,8 ,id, 0, 4);

                            byte[] serialized_DM_Value_and_id = new byte[id.Length + testCase.Length];
                            System.Array.Copy(id, serialized_DM_Value_and_id, id.Length);
                            System.Array.Copy(testCase,0, serialized_DM_Value_and_id, id.Length, testCase.Length);
                            LogLine(DateTime.Now.ToString("dddd, dd MMMM yyyy HH: mm:ss"));

                            LogLine("sending data to "+ Encoding.UTF8.GetString(id) +" test index:" + afltc.TestIndex);
                            tests.Add(Encoding.UTF8.GetString(id), testCase.ToArray());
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
                        crack_bin_file = "crack_bin_file.bin";

                        var bin_data = buff_msg.Skip(8).Take(size - 8).ToArray();

                        File.WriteAllBytes(Path.Combine(indir, crack_bin_file), bin_data);
                        File.WriteAllBytes(Path.Combine(outdir, crack_bin_file), bin_data);

                        RECEIVED_BIN_FLAG = true;
                        return new byte[] { 0x80, 0x0, 0x0, 0x0 };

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
                        return new byte[] { 0x80, 0x0, 0x0, 0x0 };
                    }
                    catch (Exception ex)
                    {
                        LogLine("[handleCommand] Exception: " + ex, console: true);
                        return null;
                    }
                case SmartFuzzerCommand.SET_BITMAP:
                    try
                    {
                        // sending get feedback message
                        byte[] id = new byte[4];
                        System.Array.Copy(buff_msg, 8, id, 0, 4);
                        LogLine("set feedback for id: " + Encoding.UTF8.GetString(id), file: true, console: true);
                        byte[] test_data = tests[Encoding.UTF8.GetString(id)];
                        afltc.setFeedback(test_data, buff_msg.Skip(12).ToArray());
                        tests.Remove(Encoding.UTF8.GetString(id));
                        LogLine("Hit Count: " + afltc.NewHitCount, file:true,console:true);
                        LogLine("Unique Path Count: " + afltc.NewPathCount, file: true, console: true);
                        LogLine("Last hit index: " + afltc.LastHitIndex + ", last new path index: "+ afltc.LastNewPathIndex, file: true, console: true);

                        LogLine(afltc.TreePrintPretty(), file: true, console: true);
                        return new byte[] { 0x80, 0x0, 0x0, 0x0 };
                    }
                    catch (Exception ex)
                    {
                        LogLine("[handleCommand] Exception: " + ex, console: true);
                        return null;
                    }
                default:return null; 
                    
            }
        }
        catch (Exception e)
        {
            LogLine("[handleCommand] Exception: " + e, console: true);
        }
        return null;
    }
}