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
using System.Collections.Generic;
using System.Xml.Linq;
using System.Diagnostics.SymbolStore;
using EseFuzzer;
using static System.Net.Mime.MediaTypeNames;
using System.Reflection;


public class SmartHandler : BaseHandler
{
    private DataModel testCase;
    
    int current_msg_size = -1;
    DMTestController.TestStrategy fuzzStrategy = DMTestController.TestStrategy.Shuffle;
    private int bin_id = 0;
    string indir = @"Smart";
    private List<DMTestController> DM_TestController_list = new List<DMTestController>();


    public SmartHandler(string data_model_name, string ip, int seed = 0, int iteration_number = 0)
    {
        LogLine("[StartServer] IP: " + ip + ", Port: ");
        LogLine(DateTime.Now.ToString(dateFormat));
        this.data_model_name = data_model_name;
        this.seed = seed;
        this.iter_num = iteration_number;
        _ = StartServerAsync(ip, 8080);
    }

    protected override void WriteBinDataToFile(byte[] bin_data, string path="", uint idValue = 0)
    {
        string filePath = string.Format(crack_bin_base_name, RECEIVED_BIN_COUNT);

        LogLine($"[WriteBinDataToFile] the file path is {filePath}");

        if (File.Exists(filePath))
        {
            File.Delete(filePath);
            LogLine("Existing file deleted successfully.");
        }

        File.WriteAllBytes(filePath, bin_data);
        LogLine("File created successfully.");
    }

    protected override byte[] HandleGenerateModel()
    {
        //in the generate we will get id in the  buffer and check if need to create a new one or not
        try
        {
            if (DM_TestController_list.Count != RECEIVED_BIN_COUNT) //init DM1_TestCaseControler
            {
                DMTestController temp;
                DM_TestController_list.Clear();

                for (int i = 0; i < RECEIVED_BIN_COUNT; i++)
                {
                    string crack_bin_file = string.Format(crack_bin_base_name, i);
                    temp = new DMTestController(xml_file, this.data_model_name, FilePathDataToCrack: crack_bin_file, Seed: this.seed, Strategy: fuzzStrategy);

                    LogLine("[handleCommand] Generating data model");
                    LogLine("[handleCommand] Total test cases: " + temp.TotalTestCount + "\n");

                    int temp_iter_num = this.iter_num;
                    while (temp_iter_num-- > 0) { temp.popTestCase(); }    // jump to right iteration / pop through all previous iterations

                    DM_TestController_list.Add(temp);
                    LogLine("[handleCommand] The random seed is: " + temp.RandomSeed);
                    LogLine("[handleCommand] Iter_number is " + this.iter_num);
                    LogLine("[handleCommand] Strategy is " + fuzzStrategy + "\n");
                }
            }
            return GenerateResponseToClient(command: FuzzerCommand.GENERATE_MODEL, status: FuzzerStatus.Success, data: null).ToByteArray();

        }
        catch (Exception e)
        {
            LogLine("[handleCommand] Exception: " + e, console: true);
            RECEIVED_BIN_FLAG = false;
            return GenerateResponseToClient(command: FuzzerCommand.GENERATE_MODEL, status: FuzzerStatus.Error, data: null).ToByteArray();
        }
    }

    protected override byte[] HandleGetTestCase(byte[] bin_data, int size, int instance = 0)
    {
        try
        {
            if (RECEIVED_BIN_COUNT == 0 || !RECEIVED_XML_FLAG)
            {
                // todo: send an error
                LogLine("[handleCommand] error: RECEIVED_BIN_FLAG=" + RECEIVED_BIN_COUNT + " RECEIVED_XML_FLAG=" + RECEIVED_XML_FLAG, file: true, console: true);
                return GenerateResponseToClient(command: FuzzerCommand.GET_TEST_CASE, status: FuzzerStatus.Error, data: null).ToByteArray();
            }
            if (DM_TestController_list.Count == RECEIVED_BIN_COUNT)    //pop test case TODO: if DM is not init
            {
                int currentIndexBeforeIncrement = currentIndex;
                DMTestController current_DM_TestController = GetNextTestController(DM_TestController_list, ref currentIndex);//new DMTestController(xml_file, this.data_model_name, FilePathDataToCrack: crack_bin_file, Seed: this.seed, Strategy: fuzzStrategy);
               
                if (current_DM_TestController == null)
                    return null;    // no bin files received yet

                testCase = current_DM_TestController.popTestCase();

                if (testCase == null)
                    return null; //no more test cases left. exit the "do-while" and continue the application.

                // you can hold the byte[] value of the serialized data,
                // the data is ese_id || test cases
                byte[] serialized_DM_Value1 = current_DM_TestController.GetSerializedData(testCase);

                byte[] id = new byte[4];
                System.Array.Copy(bin_data, 8, id, 0, 4);
                
                byte[] serialized_DM_Value_and_id = new byte[id.Length + serialized_DM_Value1.Length];
                System.Array.Copy(id, serialized_DM_Value_and_id, id.Length);
                System.Array.Copy(serialized_DM_Value1, 0, serialized_DM_Value_and_id, id.Length, serialized_DM_Value1.Length);
                LogLine("[GetTestCase] " + DateTime.Now.ToString(dateFormat));

                var crack_bin_file2 = instance.ToString() + "_" + currentIndexBeforeIncrement + "_" + current_DM_TestController.TestIndex + ".bin";

                if (!Directory.Exists(indir))
                {
                    Directory.CreateDirectory(indir);
                    LogLine($"Folder created successfully {indir}.");
                }

                File.WriteAllBytes(Path.Combine(indir, crack_bin_file2), serialized_DM_Value1);

                LogLine("[GetTestCase] Sending data to " + Encoding.UTF8.GetString(id) + "\ttest index: " + current_DM_TestController.TestIndex + "\tBin file: " + string.Format(crack_bin_base_name, currentIndexBeforeIncrement));

                return GenerateResponseToClient(command: FuzzerCommand.GET_TEST_CASE, status: FuzzerStatus.Success, data: serialized_DM_Value_and_id).ToByteArray();
            }
        }
        catch (Exception e)
        {
            LogLine("[handleCommand] Exception: " + e, console: true);
            return GenerateResponseToClient(command: FuzzerCommand.GET_TEST_CASE, status: FuzzerStatus.Error, data: null).ToByteArray();
        }
        return GenerateResponseToClient(command: FuzzerCommand.GET_TEST_CASE, status: FuzzerStatus.Error, data: null).ToByteArray();
    }
    protected override byte[] HandleSetBitMap(byte[] buff_msg)
    {
        return GenerateResponseToClient(command: FuzzerCommand.SET_BITMAP, status: FuzzerStatus.Error, data: null).ToByteArray();
    }
}