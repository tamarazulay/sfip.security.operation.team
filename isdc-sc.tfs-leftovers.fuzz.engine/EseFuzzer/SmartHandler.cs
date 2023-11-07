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
    private int id = 0;
    private List<DMTestController> DM_TestController_list = new List<DMTestController>();
    private int currentIndex = 0;   // Index to iterate the DMTestController list

    public SmartHandler(string data_model_name, string ip, int seed = 0, int iteration_number = 0)
    {
        LogLine("[StartServer] IP: " + ip + ", Port: ");
        LogLine(DateTime.Now.ToString("dddd, dd MMMM yyyy HH: mm:ss"));
        this.data_model_name = data_model_name;
        this.seed = seed;
        this.iter_num = iteration_number;
        StartServerAsync(ip, 8080);
    }

    protected override void WriteBinDataToFile(byte[] bin_data, string path="")
    {
        File.WriteAllBytes(path, bin_data);
    }

    protected override byte[] HandleGenerateModel()
    {
        try
        {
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
            return ReturnStatusToClient(FuzzerStatus.Success);

        }
        catch (Exception e)
        {
            LogLine("[handleCommand] Exception: " + e, console: true);
            RECEIVED_BIN_FLAG = false;
            return ReturnStatusToClient(FuzzerStatus.Error);
        }
    }
    protected override byte[] HandleGetTestCase(byte[] bin_data, int size)
    {
        try
        {
            if (RECEIVED_BIN_COUNT == 0 || !RECEIVED_XML_FLAG)
            {
                // todo: send an error
                LogLine("[handleCommand] error: RECEIVED_BIN_FLAG=" + RECEIVED_BIN_COUNT + " RECEIVED_XML_FLAG=" + RECEIVED_XML_FLAG, file: true, console: true);
                return ReturnStatusToClient(FuzzerStatus.Error);
            }
            if (DM_TestController_list.Count == RECEIVED_BIN_COUNT)    //pop test case TODO: if DM is not init
            {
                int currentIndexBeforeIncrement = currentIndex;
                DMTestController current_DM_TestController = GetNextDMTestController();//new DMTestController(xml_file, this.data_model_name, FilePathDataToCrack: crack_bin_file, Seed: this.seed, Strategy: fuzzStrategy);
               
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
                LogLine("[GetTestCase] " + DateTime.Now.ToString("dddd, dd MMMM yyyy HH: mm:ss"));
                var crack_bin_file2 = System.Text.Encoding.Default.GetString(id) + "_" + current_DM_TestController.TestIndex + ".bin";

                File.WriteAllBytes(crack_bin_file2, serialized_DM_Value_and_id);

                LogLine("[GetTestCase] Sending data to " + Encoding.UTF8.GetString(id) + "\ttest index: " + current_DM_TestController.TestIndex + "\tBin file: " + string.Format(crack_bin_base_name, currentIndexBeforeIncrement));

                return serialized_DM_Value_and_id;

            }
        }
        catch (Exception e)
        {
            LogLine("[handleCommand] Exception: " + e, console: true);
            return ReturnStatusToClient(FuzzerStatus.Error);
        }
        return ReturnStatusToClient(FuzzerStatus.Error);
    }
    protected override byte[] HandleSetBitMap(byte[] buff_msg)
    {
        throw new Exception("Set Bit map is not suit for Smart Peach");
    }

    private DMTestController GetNextDMTestController()
    {
        if (DM_TestController_list == null)
        {
            LogLine("[handleCommand] Exception:DM_TestController_list is null", console: true);
            throw new Exception("DM_TestController_list is null");
        }
        LogLine($"[handleCommand] DM currentIndex = {currentIndex}", console: true);
        DMTestController currDMControoler = DM_TestController_list[currentIndex];
        currentIndex = (currentIndex + 1) % RECEIVED_BIN_COUNT;
        
        return currDMControoler;

    }
}