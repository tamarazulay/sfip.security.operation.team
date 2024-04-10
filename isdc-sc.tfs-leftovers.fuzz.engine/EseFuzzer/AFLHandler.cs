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
using Peach.Core.Mutators;
using static EseFuzzer.CommandDataStruct;
using Peach.Core.IO;

public class AFLHandler : BaseHandler
{
    private const int FEEDBACK_SIZE = 65536;
    private byte[] testCase;
    private string baseLogFile = @"AFL\log.txt";
    string indir = @"AFL\Input_{0}";
    string outdir = @"AFL\Output_{0}";
    IDictionary<string, byte[]> tests = new Dictionary<string, byte[]>();
    private Dictionary<uint, AFLTestController> AFLTestControllerDict = new Dictionary<uint, AFLTestController>();


    public AFLHandler(string data_model_name, string ip, int seed = 0, int iteration_number = 0)
    {
        LogLine(DateTime.Now.ToString(dateFormat));
        this.data_model_name = data_model_name;
        this.seed = seed;
        StartServerAsync(ip, 8080);
    }

    /// <summary>
    /// check if file isnt exist before is not it will create a file 
    /// in a directory according to the id of the bin
    /// </summary>
    /// <param name="bin_data"></param>
    /// <param name="path"></param>
    /// <param name="idValue"></param>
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
    protected override byte[] HandleGenerateModel()
    {
        //in the generate we will get id in the  buffer and check if need to create a new one or not
        try
        {
            //string crack_bin_file = string.Format(crack_bin_base_name, i);
            if (AFLTestControllerDict.Count < IDList.Count)
            {
                AFLTestControllerDict.Clear();
                AFLTestController temp;

                foreach (var id in IDList)
                {
                    string xmlPath = xml_file;

                    string DM_Name = this.data_model_name;
                    string CalibretionfilePath = null;
                    string tempBaseLog = string.Format(baseLogFile, id);
                    string LogFileName = Path.Combine(tempBaseLog, DateTime.Now.ToString(dateFormat) + ".log");
                    LogLine("[handleCommand] Generating data model, should take some time, loading the output samples ");
                    /*this ctor will build from all the samples 
                     * in the input directory a smart dmtc fuzzing object*/

                    string outdir_with_id = string.Format(outdir, id);
                    string indir_with_id = string.Format(indir, id);

                    if (!Directory.Exists(outdir_with_id))
                        Directory.CreateDirectory (string.Format(outdir, id));

                    if (!Directory.Exists(indir_with_id))
                        Directory.CreateDirectory(string.Format(indir, id));
                

                    temp = new AFLTestController(indir_with_id,                                                        // input samples directory
                                                outdir_with_id,                                                        // output samples directory
                                                xmlPath,                                                       // Data Model File
                                                DM_Name,                                                       // Data Model name
                                                baseLogFile,                                                   // log File Path
                                                FEEDBACK_SIZE,                                                          // feedback size
                                                CalibretionfilePath,                                           // Calibration File Path can be null for no calibration 
                                                DataModelTestController.DMTestController.TestStrategy.Shuffle,  // DMTC object Strategy mode
                                                RESUME.YES);                                                   // resume from config file if file exist 

                    
                    AFLTestControllerDict.Add(id, temp);
                }
                LogLine("[handleCommand] Generate data model completed ");
            }
            LogLine($"[handleCommand] IDs list is {string.Join(", ", IDList)} ");
            return GenerateResponseToClient(FuzzerCommand.GENERATE_MODEL, FuzzerStatus.Success, IDList.SelectMany(BitConverter.GetBytes).ToArray()).ToByteArray();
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
            if (AFLTestControllerDict.Count == IDList.Count)    //pop test case 
            {

                int currentIndexBeforeIncrement = currentIndex;
                List<AFLTestController> AFLTestControllersList = AFLTestControllerDict.Values.ToList();
                AFLTestController current_AFL_TestController = GetNextTestController(AFLTestControllersList, ref currentIndex);
                
                if (current_AFL_TestController == null)
                    return GenerateResponseToClient(command: FuzzerCommand.GET_TEST_CASE, status: FuzzerStatus.Error, data: null).ToByteArray();


                testCase = current_AFL_TestController.popTestCase();

                if (testCase == null)
                    return GenerateResponseToClient(command: FuzzerCommand.GET_TEST_CASE, status: FuzzerStatus.Success, data: null).ToByteArray(); //no more test cases left. exit the "do-while" and continue the application.

                if ((data_model_name == "ESE_MANIFEST_DM" && testCase.Length > original_bin_size) ||
                    data_model_name == "IPCOM_HDR_DM" && testCase.Length > 1000)
                {
                    LogLine("[HandleGetTestCase] resizing data! from: " + testCase.Length + " to:" +original_bin_size, file: true, console: true);
                    if (data_model_name == "IPCOM_HDR_DM") original_bin_size = 1000;
                    System.Array.Resize(ref testCase, original_bin_size);
                }
                if(data_model_name == "HECI" && testCase.Length > (1 * 1024))
                {
                    LogLine("[HandleGetTestCase] resizing data! from: " + testCase.Length + " to:" + 1*1024, file: true, console: true);

                    System.Array.Resize(ref testCase, 1 * 1024);
                }

                uint test_case_id = AFLTestControllerDict.FirstOrDefault(x => x.Value == current_AFL_TestController).Key;

                //you can hold the byte[] value of the serialized data,
                // the data is ese_id || test case                            

                byte[] id = BitConverter.GetBytes(test_case_id);//new byte[4];
                //System.Array.Copy(bin_data, 8, id, 0, 4); //TODO: Tamar do we need this??? you said we dont

                byte[] serialized_DM_Value_and_id = new byte[id.Length + testCase.Length];
                System.Array.Copy(id, serialized_DM_Value_and_id, id.Length);
                System.Array.Copy(testCase, 0, serialized_DM_Value_and_id, id.Length, testCase.Length);
                LogLine(DateTime.Now.ToString(dateFormat));

                LogLine("[handleCommand] Sending test case to " + test_case_id + " test index: " + current_AFL_TestController.TestIndex);
                if (!tests.ContainsKey(Encoding.UTF8.GetString(id)))
                    tests.Add (Encoding.UTF8.GetString(id), testCase.ToArray());
                SaveTestCase(instance, currentIndexBeforeIncrement, current_AFL_TestController.TestIndex, testCase, id);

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
        // [ instance_id ,test_len, test, bitmap ]
        // [ eseX , bitmap ]
        try
        {
            uint Id = (uint)BitConverter.ToInt32(buff_msg.Skip(8).Take(4).ToArray(), 0);
            // Copy the TestLength field from the byte array
            var TestLength = BitConverter.ToInt32(buff_msg.Skip(12).Take(4).ToArray(),0);

            // Copy the Test field from the byte array
            var Test = new byte[TestLength];
            Buffer.BlockCopy(buff_msg, 16, Test, 0, TestLength);

            // Copy the Bitmap field from the byte array
            var Bitmap = new byte[buff_msg.Length - 16 - TestLength];
            Buffer.BlockCopy(buff_msg, 16 + TestLength, Bitmap, 0, Bitmap.Length);

            AFLTestControllerDict[Id].setFeedback(Test, Bitmap);

            LogLine("Hit Count: " + AFLTestControllerDict[Id].NewHitCount, file: true, console: true);
            LogLine("Unique Path Count: " + AFLTestControllerDict[Id].NewPathCount, file: true, console: true);
            LogLine("Last hit index: " + AFLTestControllerDict[Id].LastHitIndex + ", last new path index: " + AFLTestControllerDict[Id].LastNewPathIndex, file: true, console: true);

            LogLine(AFLTestControllerDict[Id].TreePrintPretty(), file: true, console: true);

            //TODO: add data to AFL List

            return GenerateResponseToClient(command: FuzzerCommand.SET_BITMAP, status: FuzzerStatus.Success, data: null).ToByteArray();

            
        }
        catch (Exception ex)
        {
            LogLine("[handleCommand] Exception: " + ex, console: true);
            return GenerateResponseToClient(command: FuzzerCommand.SET_BITMAP, status: FuzzerStatus.Error, data: null).ToByteArray();
        }
    }
}