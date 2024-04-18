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
using Peach.Core.Mutators;
using Peach.Core;

public class SemiSmartHandler : BaseHandler
{
    private DataModel testCase;
    private int bin_id = 0;
    private List<DMTestController> semiSmart_TestController_list = new List<DMTestController>();
    private string indir = @"SEMI_SMART\Input_{0}";


    public SemiSmartHandler(string ip, int seed = 0, int iteration_number = 0)
    {
        LogLine("[StartServer] IP: " + ip + ", Port: ");
        LogLine(DateTime.Now.ToString(dateFormat));
        this.seed = seed;
        this.iter_num = iteration_number;
        _ = StartServerAsync(ip, 8080);
    }

    protected override byte[] HandleGenerateModel(byte[] buff_msg)
    {
        //generating Semi Smart Data Model
        try
        {
            if (semiSmart_TestController_list.Count != RECEIVED_BIN_COUNT) //init DM1_TestCaseControler
            {
                DMTestController temp;
                semiSmart_TestController_list.Clear(); // TODO not sure if necessary

                foreach (var id in IDList)
                {

                    string crack_bin_file = Path.Combine(string.Format(indir, id), "crack_bin_file_" + id + ".bin");

                    temp = new DMTestController(DMTestController.FuzzingType.Binary ,FilePathDataToCrack: crack_bin_file, Seed: this.seed, Strategy: fuzzStrategy);

                    LogLine("[handleCommand] Generating data model");
                    LogLine("[handleCommand] Total test cases: " + temp.TotalTestCount + "\n");

                    int temp_iter_num = this.iter_num;
                    while (temp_iter_num-- > 0) { temp.popTestCase(); }    // jump to right iteration / pop through all previous iterations

                    semiSmart_TestController_list.Add(temp);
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
            if (RECEIVED_BIN_COUNT == 0)
            {
                // todo: send an error
                LogLine("[handleCommand] error: RECEIVED_BIN_FLAG=" + RECEIVED_BIN_COUNT + " RECEIVED_XML_FLAG=" + RECEIVED_XML_FLAG, file: true, console: true);
                return GenerateResponseToClient(command: FuzzerCommand.GET_TEST_CASE, status: FuzzerStatus.Error, data: null).ToByteArray();
            }
            if (semiSmart_TestController_list.Count == RECEIVED_BIN_COUNT)    //pop test case TODO: if DM is not init
            {
                int currentIndexBeforeIncrement = currentIndex;
                DMTestController current_DM_TestController = GetNextTestController(semiSmart_TestController_list, ref currentIndex);//new DMTestController(xml_file, this.data_model_name, FilePathDataToCrack: crack_bin_file, Seed: this.seed, Strategy: fuzzStrategy);
               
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
                SaveTestCase(instance, currentIndexBeforeIncrement, current_DM_TestController.TestIndex, serialized_DM_Value1, id);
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


    protected override void WriteBinDataToFile(byte[] bin_data, string path = "", uint idValue = 0)
    {
        string folderPath = string.Format(indir, idValue);
        LogLine($"[WriteBinDataToFile] the input folder is {folderPath}");
        if (!Directory.Exists(folderPath))
        {
            Directory.CreateDirectory(folderPath);
            LogLine($"Folder created successfully {folderPath}.");
        }

        string filePath = Path.Combine(folderPath, crack_bin_file);
        LogLine($"[WriteBinDataToFile] the file path is {filePath}");

        if (File.Exists(filePath))
        {
            File.Delete(filePath);
            LogLine("Existing file deleted successfully.");
        }

        File.WriteAllBytes(filePath, bin_data);
        LogLine("File created successfully.");
    }
    protected override byte[] HandleSetBitMap(byte[] buff_msg)
    {
        return GenerateResponseToClient(command: FuzzerCommand.SET_BITMAP, status: FuzzerStatus.Error, data: null).ToByteArray();
    }
}