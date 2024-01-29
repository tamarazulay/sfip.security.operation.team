using PriorityQueueDemo;
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using System.Security.Cryptography;
using DataModelTestController;
using Peach.Core;
using Peach.Core.Dom;
using System.Reflection.Emit;
using System.Reflection;
using System.Runtime.InteropServices;
using Publishers.Driver;
using System.Threading;
using System.Drawing;
using System.Xml;
using System.Windows.Forms;
using System.Net;
using System.Runtime.InteropServices.ComTypes;
using System.Collections.Concurrent;

namespace AFL
{
    public enum AFLFeedbackInterface
    {
        HECI,
        HTTP_SERVER
    }

    public enum REASONE
    {
        INPUT_DIR = 0,
        NEW_HIT_COUNT_FOUND = 1,
        NEW_PATH_FOUND = 2,
        OUTPUT_DIR = 3
    }

    public enum RESUME
    {
        YES = 0,
        NO = 1,
        ASK_USER = 2
    }

    public static class Util
    {
        private static Action<IntPtr, byte, int> MemsetDelegate;
        private static Action<IntPtr, IntPtr, uint> MemcpyDelegate;

        static Util()
        {
            var dynamicMethod_Memset = new DynamicMethod("Memset", MethodAttributes.Public | MethodAttributes.Static, CallingConventions.Standard,
                null, new[] { typeof(IntPtr), typeof(byte), typeof(int) }, typeof(Util), true);

            var generator_memset = dynamicMethod_Memset.GetILGenerator();
            generator_memset.Emit(OpCodes.Ldarg_0);
            generator_memset.Emit(OpCodes.Ldarg_1);
            generator_memset.Emit(OpCodes.Ldarg_2);
            generator_memset.Emit(OpCodes.Initblk);
            generator_memset.Emit(OpCodes.Ret);

            MemsetDelegate = (Action<IntPtr, byte, int>)dynamicMethod_Memset.CreateDelegate(typeof(Action<IntPtr, byte, int>));
            //
            //
            var dynamicMethod_Memcpy = new DynamicMethod("Memcpy", MethodAttributes.Public | MethodAttributes.Static, CallingConventions.Standard,
                null, new[] { typeof(IntPtr), typeof(IntPtr), typeof(uint) }, typeof(Util), true);

            var generator_memcpy = dynamicMethod_Memcpy.GetILGenerator();
            generator_memcpy.Emit(OpCodes.Ldarg_1);
            generator_memcpy.Emit(OpCodes.Ldarg_0);
            generator_memcpy.Emit(OpCodes.Ldarg_2);
            generator_memcpy.Emit(OpCodes.Cpblk);
            generator_memcpy.Emit(OpCodes.Ret);

            MemcpyDelegate = (Action<IntPtr, IntPtr, uint>)dynamicMethod_Memcpy.CreateDelegate(typeof(Action<IntPtr, IntPtr, uint>));
        }

        public static void Memset(byte[] array, byte what)
        {
            var gcHandle = GCHandle.Alloc(array, GCHandleType.Pinned);
            MemsetDelegate(gcHandle.AddrOfPinnedObject(), what, array.Length);
            gcHandle.Free();
        }

        public static void Memcpy(byte[] array_src, byte[] array_dst)
        {
            var gcHandle1 = GCHandle.Alloc(array_src, GCHandleType.Pinned);
            var gcHandle2 = GCHandle.Alloc(array_dst, GCHandleType.Pinned);
            MemcpyDelegate(gcHandle1.AddrOfPinnedObject(), gcHandle2.AddrOfPinnedObject(), (uint)array_src.Length);
            gcHandle1.Free();
            gcHandle2.Free();
        }

        public static void Init()
        {

        }
    }

    public class TestData
    {
        public DMTestController Dmtc;
        public string FileName = "";
        public bool Init = false;
        public uint InitBitmapSize = 0;
        public uint Depth = 0;
        public string FatherName = "";
        public REASONE Why;
        public uint NumberOfPops = 0;
        public List<TestData> Nodes;

        /// <summary>
        /// For PrintPretty Not For Using
        /// </summary>
        /// <param name="fileName"></param>
        public TestData()
        {
            FileName = "ROOT";
            Nodes = new List<TestData>();
        }

        public TestData(string fileName, string outputDir, DMTestController.TestStrategy strategy, REASONE why, uint depth = 0, string fatherName = "ROOT")
        {
            Depth = depth;
            FileName = Path.GetFileNameWithoutExtension(fileName);
            FatherName = fatherName;
            Why = why;
            if (Depth == 0 && why == REASONE.INPUT_DIR)
            {
                Depth = 1;
                var data = File.ReadAllBytes(fileName);
                Dmtc = new DMTestController(DMTestController.FuzzingType.BinaryAnalyzer, data, null, 1, strategy);
            }
            else
            {
                var data = File.ReadAllBytes(fileName);
                Dmtc = new DMTestController(DMTestController.FuzzingType.Binary, data, null, 1, strategy);
            }
            Dmtc.RandomInitRange(1, 7);
            var name = Path.GetFileNameWithoutExtension(fileName);
            Nodes = new List<TestData>();
        }

        public TestData(string xmlPath, string DM_Name, string crackFileName, string outputDir, DMTestController.TestStrategy strategy, REASONE why, uint depth = 0, string fatherName = "ROOT")
        {
            Depth = depth;
            FileName = Path.GetFileNameWithoutExtension(crackFileName);
            FatherName = fatherName;
            Why = why;
            
            if (Depth == 0 && why == REASONE.INPUT_DIR && crackFileName != null)
            {
                Depth = 1;
                var data = File.ReadAllBytes(crackFileName);
                Dmtc = new DMTestController(xmlPath, DM_Name, 1, strategy, data);
            }
            else if (Depth == 0 && why == REASONE.INPUT_DIR && crackFileName == null)
            {
                Depth = 1;
                Dmtc = new DMTestController(xmlPath, DM_Name, 1, strategy);
            }
            else
            {
                var data = File.ReadAllBytes(crackFileName);
                Dmtc = new DMTestController(DMTestController.FuzzingType.Binary, data, null, 1, strategy);
            }
            Dmtc.RandomInitRange(1, 7);
            var name = Path.GetFileNameWithoutExtension(crackFileName);
            Nodes = new List<TestData>();
        }

        public TestData(TestData _testObj)
        {
            Dmtc = _testObj.Dmtc;
            FileName = _testObj.FileName;
            Init = _testObj.Init;
            InitBitmapSize = _testObj.InitBitmapSize;
            Depth = _testObj.Depth;
            FatherName = _testObj.FatherName;
            Why = _testObj.Why;
            NumberOfPops = _testObj.NumberOfPops;
            Nodes = new List<TestData>();
            foreach (var item in Nodes)
            {
                Nodes.Add(new TestData(item));
            }
        }

        public string PrintPretty(string indent, bool last)
        {
            string res = indent;
            //file.Write(indent);
            if (last)
            {
                res += "\\-";
                //file.Write("\\-");
                indent += " ";
            }
            else
            {
                res += "|-";
                //file.Write("|-");
                indent += "| ";
            }
            res += string.Format("Node Name: {0}, Reasone To Add: {1}, Init Bitmap Size: {2}, Depth: {3}\r\n", FileName, Why, InitBitmapSize, Depth);
            //file.WriteLine(string.Format("Node Name: {0}, Reasone To Add: {1}, Init Bitmap Size: {2}, Depth: {3}", FileName, Why, InitBitmapSize, Depth));
            //file.Close();
            for (int i = 0; i < Nodes.Count; i++)
            {
                res += Nodes[i].PrintPretty(indent, i == Nodes.Count - 1);
            }
            return res;
        }
    }

    public class Map
    {

       
        static readonly byte[] count_class_lookup8 = new byte[256]{
            0,
            1,
            2,
            4,
            8, 8, 8, 8,
            16,16,16,16,16,16,16,16,
            32,32,32,32,32,32,32,32,32,32,32,32,32,32,32,32,
            64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,64,
            128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128,128
        };

        public byte[] MapAttr;
        public int _mapSize;

        public Map(byte[] mask, int mapSize)
        {
            _mapSize = mapSize;
            MapAttr = new byte[_mapSize];
            if (mask != null)
            {
                System.Array.Copy(mask, MapAttr, _mapSize);
            }
            else
            {
                Util.Memset(MapAttr, 0xff);
            }
        }

        public UInt16 Compere(byte[] cMap)
        {
            //ToDo check the size of cMap

            UInt16 res = 0;
            for (int i = 0; i < MapAttr.Length; i++)
            {
                if (0 != (MapAttr[i] & cMap[i]))
                {
                    if (res < 2)
                    {
                        //check for new tupels
                        if (0xff == MapAttr[i] && 0 != cMap[i])
                        {
                            res = 2;
                        }
                        //check for new hit count coverage
                        else if (0 != MapAttr[i] & 0 != cMap[i])
                        {
                            res = 1;
                        }
                    }
                    MapAttr[i] &= (byte)~cMap[i];
                }
            }
            return res;
        }

        static public void ClassifyCounts(byte[] Map, byte[] Mask)
        {
            //ToDo: check the size of Map & Masks

            if (Mask == null)
            {
                for (int i = 0; i < Map.Length; i++)
                {
                    if (0 != Map[i])
                    {
                        Map[i] = count_class_lookup8[Map[i]];
                    }
                }
            }
            else
            {
                for (int i = 0; i < Map.Length; i++)
                {
                    if (0 != Map[i] && 0xff == Mask[i])
                    {
                        Map[i] = count_class_lookup8[Map[i]];
                    }
                    else
                    {
                        Map[i] = 0;
                    }
                }
            }
        }

        public uint CountMap(byte[] Mask)
        {
            //ToDo: check for the size of the mask

            uint res = 0;
            if (Mask == null)
            {
                for (int i = 0; i < MapAttr.Length; i++)
                {
                    if (0xff != MapAttr[i])
                    {
                        res++;
                    }
                }
            }
            else
            {
                for (int i = 0; i < MapAttr.Length; i++)
                {
                    if (0xff != MapAttr[i] && 0xff == Mask[i])
                    {
                        res++;
                    }
                }
            }
            return res;
        }

        static public void CreateImageFromBM(byte[] MapAttr, string filename)
        {
            int width = (int)Math.Sqrt(MapAttr.Length);
            int height = (int)Math.Sqrt(MapAttr.Length);
            Bitmap bmp = new Bitmap(width, height);
            for (int i = 0; i < width; i++)
            {
                for (int j = 0; j < height; j++)
                {
                    Color color = getColorFromByte(MapAttr[i * width + j]);
                    bmp.SetPixel(i, j, color);
                }
            }
            bmp.Save(filename);
        }

        static private Color getColorFromByte(byte val)
        {
            switch (val)
            {
                case 0:
                    return Color.FromArgb(0x10, 0x10, 0x10);
                case 1:
                    return Color.FromArgb(0x20, 0x20, 0x20);
                case 2:
                    return Color.FromArgb(0x30, 0x30, 0x30);
                case 4:
                    return Color.FromArgb(0x40, 0x40, 0x40);
                case 8:
                    return Color.FromArgb(0x50, 0x50, 0x50);
                case 16:
                    return Color.FromArgb(0x60, 0x60, 0x60);
                case 32:
                    return Color.FromArgb(0x70, 0x70, 0x70);
                case 64:
                    return Color.FromArgb(0x80, 0x80, 0x80);
                case 128:
                    return Color.FromArgb(0x90, 0x90, 0x90);
                default:
                    val = (byte)((val * 10) % 256);
                    return Color.FromArgb(val, val, val);
            }

        }

        static public byte[] GetBmFromFW(AFLFeedbackInterface AflInterface = AFLFeedbackInterface.HECI, int mapSize = 0x19000, IPEndPoint ipEP = null)
        {
            Byte[] bitmap = null;

            switch (AflInterface)
            {
                case AFLFeedbackInterface.HECI:
                    bitmap = GetBmFromFwHeci(mapSize);
                    break;
                case AFLFeedbackInterface.HTTP_SERVER:
                    bitmap = GetBmFromFwHTTP(ipEP,mapSize);
                    break;
                default:
                    break;
            }

            return bitmap;
        }

        static public byte[] GetBmFromFwHeci(int mapSize = 0x19000)
        {
            //example for heci interface 
            string folder_path = @".\Dependencies\ConnectClientsNg";
            //
            try
            {
                System.Diagnostics.Process proc = new System.Diagnostics.Process();
                proc.StartInfo.FileName = @"cmd.exe";
                proc.StartInfo.Arguments = @"/c  ConnectClientsNg.exe @cse.mei > temp.txt";
                proc.StartInfo.WorkingDirectory = folder_path;
                proc.StartInfo.LoadUserProfile = true;
                proc.StartInfo.WindowStyle = System.Diagnostics.ProcessWindowStyle.Hidden;
                proc.Start();
                proc.WaitForExit();
            }
            catch
            {
                throw new Exception("faild get data from heci");
            }

            // file parsing
            string tmp = File.ReadLines(Path.Combine(folder_path, "temp.txt")).Skip(12).Take(1).First();
            tmp = tmp.Replace(" ", "");
            int size = (tmp.Length / 2) - 8;
            if (size != mapSize)
            {
                throw new Exception("read less data then expcted");
            }
            byte[] getBitMap = new byte[size];

            uint msgtype = uint.Parse(tmp.Substring(0, 2), System.Globalization.NumberStyles.HexNumber, System.Globalization.CultureInfo.InvariantCulture);
            uint status = uint.Parse(tmp.Substring(8, 8), System.Globalization.NumberStyles.HexNumber, System.Globalization.CultureInfo.InvariantCulture);

            for (int i = 0, j = 16; i < size; i++, j += 2)
            {
                getBitMap[i] = byte.Parse(tmp.Substring(j, 2), System.Globalization.NumberStyles.HexNumber, System.Globalization.CultureInfo.InvariantCulture);
            }

            return getBitMap;

        }

        static public byte[] GetBmFromFwHTTP(IPEndPoint ipEP, int mapSize = 0x19000)
        {
            Byte[] feedbackResponse;
            try
            {
                WebRequest request = WebRequest.Create("http://" + ipEP.Address + ":" + ipEP.Port.ToString() + "/afl_bitmap.htm");
                request.Timeout = 200;
                WebResponse response = request.GetResponse();
                Stream dataStream = response.GetResponseStream();

                feedbackResponse = StreamToByteArray(dataStream);
                // Display the content.  
                // Clean up the streams and the response.  
                if(feedbackResponse.Length < mapSize)
                {
                    throw new Exception("read less data then expected");
                }

                dataStream.Close();
                response.Close();
                return feedbackResponse;

            }
            catch (Exception ex)
            {
                throw new Exception("[!] GetAflFeedback error: " + ex.Message);
            }


        }

        private static byte[] StreamToByteArray(Stream input)
        {
            using (MemoryStream ms = new MemoryStream())
            {
                input.CopyTo(ms);
                return ms.ToArray();
            }
        }

    }

    public class AFLTestController
    {
        private static int _queueIndexe = 0;

        private List<TestData> _queue = new List<TestData>();
        private TestData _testObj = null;
        private DataModel _currentTestDataModel = null;
  

        public TestData CurrentObj
        {
            get
            {
                return new TestData(_testObj);
            }
        }
        private Map _testMap = null;
        private string _outputDir = "";
        private byte[] _mask = null;
        private int _theQueueIndexe = 0;
        private int _indexer = 0;
        private int _newHitCount = 0;
        public int NewHitCount
        {
            get
            {
                return _newHitCount;
            }
        }
        private int _newPathCount = 0;
        public int NewPathCount
        {
            get
            {
                return _newPathCount;
            }
        }
        public ulong LastNewPathIndex
        {
            get
            {
                return _last_new_path_index;
            }
        }
        public ulong LastHitIndex
        {
            get
            {
                return _last_hit_index;
            }
        }
        private ulong _last_hit_index = 0;
        private ulong _last_new_path_index = 0;
        private DMTestController.TestStrategy _strategy;
        private TestData _root;
        public static StreamWriter _sw;
        private UInt64 testIndex = 0;
        private int _feedbaackBitmapSize;
        private ConcurrentBag<TestData> _testDataList = new ConcurrentBag<TestData>();

        public TestData RootObj
        {
            get
            {
                return new TestData(_root);
            }
        }

        public ulong TestIndex
        {
            get
            {
                return testIndex;
            }

            set
            {
                //testIndex = value;
            }
        }

        private bool ctorPreLoop(string xmlpath, string dmName, string logFilePath, string inputDir, string outputDir, int feedbaackBitmapSize, DMTestController.TestStrategy strategy, RESUME resume)
        {
            if (_sw == null)
            {
                _sw = File.AppendText(logFilePath);
            }

            _feedbaackBitmapSize = feedbaackBitmapSize;
            _outputDir = outputDir;
            _strategy = strategy;
            _root = new TestData();
            _queueIndexe++;
            _theQueueIndexe = _queueIndexe;

            writeToLog(string.Format("Start Queue Number {0}", _theQueueIndexe));

            var files = Directory.EnumerateFiles(inputDir, "afl.config", SearchOption.AllDirectories).ToList();
            if ((resume == RESUME.YES || resume == RESUME.ASK_USER) && files.Count == 1)
            {
                Console.WriteLine("resume from last run[Y/n]");
                if ((resume == RESUME.YES || Console.ReadLine() != "n") && !resumeQueue(files[0], xmlpath, dmName))// create proj file
                {
                    createConfigFile(inputDir, outputDir);
                    return false;
                }
            }
            else
            {
                createConfigFile(inputDir, outputDir);
                return false;
            }
            return true;
            //
        }

        private void ctorAfterLoop(string inputDir, string Calibration)
        {
            if (Calibration == null || !File.Exists(Calibration))
            {
                _testMap = new Map(null,_feedbaackBitmapSize);
            }
            else
            {
                _mask = File.ReadAllBytes(Calibration);
                _testMap = new Map(_mask, _feedbaackBitmapSize);
            }
        }
        private void AddToTestData(string filename, string outputDir, DMTestController.TestStrategy strategy, REASONE reason)
        {
            _testDataList.Add(new TestData(filename, outputDir, strategy, reason));
            writeToLog(string.Format("added {0}", filename));
        }
        private bool resumeQueue(string fileName, string xmlPath, string DMName)
        {
            XmlDocument doc = new XmlDocument();
            doc.Load(fileName);
            XmlNodeList lstOutput = doc.GetElementsByTagName("OutputDir");
            XmlNodeList lstInput = doc.GetElementsByTagName("InputDir");
            if (lstOutput.Count != 1 || !Directory.Exists(lstOutput[0].InnerText))//there is no output tests for resume
            {
                return false;
            }
            else //adding tests to queue 
            {
                //adding files from output folder
                writeToLog(string.Format("Start Load Samples From Queue Number {0} Output Directory", _theQueueIndexe));
                var enumarateOnOutputFiles = Directory.EnumerateFiles(lstOutput[0].InnerText, "*.*", SearchOption.TopDirectoryOnly);
                var enumarateOnInputFiles = Directory.EnumerateFiles(lstInput[0].InnerText, "*.*", SearchOption.TopDirectoryOnly);

                foreach (var filename in enumarateOnOutputFiles)
                {
                    Task.Run(() => AddToTestData(filename, _outputDir, _strategy, REASONE.OUTPUT_DIR));
                }
                while (_testDataList.Count != enumarateOnOutputFiles.Count()); //waiting all the threads to finish

                List<TestData> testLst = _testDataList.ToList();
                foreach (TestData test in testLst)
                {
                    addingTestToQueue(test);
                }

                //adding files from input folder
                foreach (var filename in enumarateOnInputFiles)
                {
                    TestData test;
                    if (xmlPath == null || DMName == null || !File.Exists(xmlPath))
                    {
                        //semi smart
                        test = new TestData(filename, _outputDir, _strategy, REASONE.OUTPUT_DIR);
                    }
                    else
                    {
                        //smart
                        test = new TestData(xmlPath, DMName, filename, _outputDir, _strategy, REASONE.OUTPUT_DIR);
                    }
                    writeToLog(string.Format("Adding Test from Input Dir"));
                    addingTestToQueue(test);
                }
            }
            return true;
        }

        private void addingTestToQueue(TestData test)
        {
            _root.Nodes.Add(test);
            writeToLog(string.Format("Adding Test Number {0} To Queue Number {1}", _queue.Count, _theQueueIndexe));
            _queue.Add(test);
            _testObj = test;
        }

        private void createConfigFile(string inputDir, string outputDir)
        {
            XmlDocument doc = new XmlDocument();
            System.Xml.XmlElement config = doc.CreateElement(string.Empty, "ConfigData", string.Empty);
            doc.AppendChild(config);
            System.Xml.XmlElement input = doc.CreateElement(string.Empty, "InputDir", string.Empty);
            System.Xml.XmlElement output = doc.CreateElement(string.Empty, "OutputDir", string.Empty);
            config.AppendChild(input);
            config.AppendChild(output);
            input.AppendChild(doc.CreateTextNode(inputDir));
            output.AppendChild(doc.CreateTextNode(outputDir));
            string projectDir = Path.Combine(inputDir, "Project");
            Directory.CreateDirectory(projectDir);
            doc.Save(Path.Combine(projectDir, "afl.config"));
        }

        public bool reCrack(byte[] data)
        {
            _testObj = _queue[_indexer % _queue.Count];

            if (_testObj.Why == REASONE.INPUT_DIR)
            {
                return _testObj.Dmtc.reCrack(data);
            }
            else
            {
                return true;
            }
        }

        /// <summary>
        /// Ctor for AFL object
        /// Will itrat over input directory files and add samples to queue - MAKE SURE: you dont have spare file inn the input directory 
        /// </summary>
        /// <param name="inputDir">input directory of tests samples</param>
        /// <param name="outputDir">output dir where all the files will be written</param>
        /// <param name="logFilePath">Log file path</param>
        /// <param name="CalibrationMapFilePath">Calibration mask map file path</param>
        /// <param name="strategy">dmtc object strategy defult Shuffle</param>
        /// <param name="Resume">Resume Mode defult YES</param>
        public AFLTestController(string inputDir, string outputDir, string logFilePath, int feedbaackBitmapSize, string CalibrationMapFilePath = null, DMTestController.TestStrategy strategy = DMTestController.TestStrategy.Shuffle, RESUME Resume = RESUME.YES)
        {
            bool resume = ctorPreLoop(null, null, logFilePath, inputDir, outputDir, feedbaackBitmapSize, strategy, Resume);
            if (!resume)
            {
                writeToLog(string.Format("Start Load Samples From Queue Number {0} Input Directory", _theQueueIndexe));
                var files = Directory.EnumerateFiles(inputDir, "*.*", SearchOption.TopDirectoryOnly);
                foreach (var fileName in files)
                {
                    var name = Path.GetFileNameWithoutExtension(fileName);
                    var newfilename = string.Format("{0}\\{1}.bin", _outputDir, name);
                    File.WriteAllBytes(newfilename, File.ReadAllBytes(fileName));
                    TestData test = new TestData(newfilename, _outputDir, _strategy, REASONE.INPUT_DIR);
                    _root.Nodes.Add(test);
                    //Console.WriteLine(string.Format("Adding Test Number {0} To Queue Number {1}", _queue.Count, _theQueueIndexe));
                    writeToLog(string.Format("Adding Test Number {0} To Queue Number {1}", _queue.Count, _theQueueIndexe));
                    _queue.Add(test);

                }
            }
            //
            ctorAfterLoop(inputDir, CalibrationMapFilePath);
        }

        /// <summary>
        /// Ctor for AFL object
        /// Will itrat over input directory files and add samples to queue - MAKE SURE: you dont have spare file inn the input directory 
        /// </summary>
        /// <param name="inputDir">input directory of tests samples</param>
        /// <param name="outputDir">output dir where all the files will be written</param>
        /// <param name="xmlPath">xml data model file path</param>
        /// <param name="DM_Name">data model file</param>
        /// <param name="logFilePath">Log file path</param>
        /// <param name="CalibrationMapFilePath">Calibration mask map file path</param>
        /// <param name="strategy">dmtc object strategy defult Shuffle</param>
        /// <param name="Resume">Resume Mode defult YES</param>
        public AFLTestController(string inputDir, string outputDir, string xmlPath, string DM_Name, string logFilePath, int feedbaackBitmapSize, string CalibrationMapFilePath = null, DMTestController.TestStrategy strategy = DMTestController.TestStrategy.Shuffle, RESUME Resume = RESUME.YES)
        {
            bool resume = ctorPreLoop(xmlPath, DM_Name, logFilePath, inputDir, outputDir, feedbaackBitmapSize, strategy, Resume);
            if (!resume)
            {
                writeToLog(string.Format("Start Load Samples From Queue Number {0} Input Directory", _theQueueIndexe));
                var files = Directory.EnumerateFiles(inputDir, "*.*", SearchOption.TopDirectoryOnly);

                if (0 == files.ToList<string>().Count)
                {
                    TestData test = new TestData(xmlPath, DM_Name, null, _outputDir, _strategy, REASONE.INPUT_DIR);
                    _root.Nodes.Add(test);
                    //Console.WriteLine(string.Format("Adding Test Number {0} To Queue Number {1}", _queue.Count, _theQueueIndexe));
                    writeToLog(string.Format("Adding Test Number {0} To Queue Number {1}", _queue.Count, _theQueueIndexe));
                    _queue.Add(test);
                }
                else
                {
                    foreach (var fileName in files)
                    {
                        var name = Path.GetFileNameWithoutExtension(fileName);
                        var newfilename = string.Format("{0}\\{1}.bin", _outputDir, name);
                        File.WriteAllBytes(newfilename, File.ReadAllBytes(fileName));
                        TestData test = new TestData(xmlPath, DM_Name, newfilename, _outputDir, _strategy, REASONE.INPUT_DIR);
                        _root.Nodes.Add(test);
                        //Console.WriteLine(string.Format("Adding Test Number {0} To Queue Number {1}", _queue.Count, _theQueueIndexe));
                        writeToLog(string.Format("Adding Test Number {0} To Queue Number {1}", _queue.Count, _theQueueIndexe));
                        _queue.Add(test);

                    }
                }
            }
            //
            ctorAfterLoop(inputDir, CalibrationMapFilePath);
        }

        /// <summary>
        /// 
        /// </summary>
        /// <param name="TestCase">Sample byte array</param>
        /// <param name="map">Feedback BM from FW</param>
        public void setFeedback(byte[] TestCase, byte[] map)
        {
            if (null == map)
            {
                throw new Exception("No map was received");
            }

            if(map.Length != _feedbaackBitmapSize)
            {
                throw new Exception("The feedback bitmap size and the size received are diferent, are you sure you configured AFL with the same bitmap size that you set in the FW?");
            }

            //hase_new_bits
            if (_testObj.Init == false)//in first time
            {
                Map.ClassifyCounts(map, _mask);//table normalize
                string imagename = Path.GetRandomFileName();
                _testMap.Compere(map);// update virgine bytes
                _testObj.InitBitmapSize = _testMap.CountMap(_mask);
                _testObj.Init = true;
                //_testObj.Depth = 1;
            }
            else
            {
                Map.ClassifyCounts(map, _mask);//table normalize 
                int cmp = _testMap.Compere(map);// update virgine bytes 

                if (cmp > 0)
                {
                    if (cmp == 1)
                    {
                        _last_hit_index = testIndex;
                        _newHitCount++;
                        //Console.WriteLine(string.Format("Find New HitCount", _queue.Count));
                        writeToLog(string.Format("Find New HitCount", _queue.Count));
                    }
                    else if (cmp == 2)
                    {
                        _last_new_path_index = testIndex;
                        _newPathCount++;
                        //Console.WriteLine(string.Format("Find New Path", _queue.Count));
                        writeToLog(string.Format("Find New Path", _queue.Count));
                    }
                    // save that test as a new sample
                    // write sample as file
                    string testFileName = Path.GetRandomFileName();
                    testFileName = string.Format("{0}\\{1}.bin", _outputDir, testFileName);
                    File.WriteAllBytes(testFileName, TestCase);
                    //create new object
                    TestData newTest = new TestData(testFileName, _outputDir, _strategy, (REASONE)cmp, _testObj.Depth + 1, _testObj.FileName);
                    _testObj.Nodes.Add(newTest);
                    newTest.InitBitmapSize = _testMap.CountMap(_mask);
                    newTest.FatherName = Path.GetFileNameWithoutExtension(_testObj.FileName);
                    newTest.Init = true;
                    //
                    //Console.WriteLine(string.Format("Adding Test Number {0} To Queue", _queue.Count));
                    writeToLog(string.Format("Adding Test Number {0} To Queue", _queue.Count));
                    _queue.Add(newTest);
                }

            }
        }

        public byte[] getOriginalTestCase()
        {
            byte[] test = (_testObj.Dmtc.GetSerializedData(_testObj.Dmtc.OriginalDataModel));

            return test;
        }

        public DataModel getCurretnTestDataModel()
        {
            return _currentTestDataModel;
        }

        /// <summary>
        /// return fuzz bytearray 
        /// </summary>
        /// <param name="remove">false - will not change sample object to the next one</param>
        /// <param name="original">true - return the original bytearray unfuzzed</param>
        /// <returns></returns>
        public byte[] popTestCase(bool remove = true, bool original = false)
        {
            while (_queue.Count != 0)
            {
                _testObj = _queue[_indexer % _queue.Count];

                DataModel test;
                if (!original)
                {
                    test = _testObj.Dmtc.popTestCase();
                }
                else
                {
                    test = _testObj.Dmtc.OriginalDataModel;
                }

                _currentTestDataModel = test;

                if (remove || test == null)
                {
                    _indexer++;
                    testIndex++;
                }
                if (test != null)
                {
                    _testObj.NumberOfPops++;
                    byte[] tmp;
                    try
                    {
                        tmp = _testObj.Dmtc.GetSerializedData(test);
                        //Console.WriteLine(GetTestDescription());
                        writeToLog(GetTestDescription());
                    }
                    catch (OutOfMemoryException)
                    {
                        continue;
                    }
                    return tmp;
                }
                _queue.Remove(_testObj);
                //Console.WriteLine(string.Format("Remove Test Name: {0} Number Of Test In Queue: {1}", Path.GetFileNameWithoutExtension(_testObj.FileName), _queue.Count));
                writeToLog(string.Format("Remove Test Name: {0} Number Of Test In Queue: {1}", Path.GetFileNameWithoutExtension(_testObj.FileName), _queue.Count));
            }
            return null;
        }

        /// <summary>
        /// get current test description string
        /// </summary>
        /// <returns>test description string</returns>
        public string GetTestDescription()
        {
            return string.Format("Pop Test Case From QueueIndex:{0}\t\tTest Name: {1}\t\tCurrent Hit Count:{2}\t\tCurrent Path count:{3}",
                _theQueueIndexe,
                Path.GetFileNameWithoutExtension(_testObj.FileName),
                _newHitCount,
                _newPathCount);
        }

        /// <summary>
        /// create tree samples data string
        /// </summary>
        /// <returns>Tree samples data string</returns>
        public string TreePrintPretty()
        {
            return _root.PrintPretty("", true);
        }

        public static void writeToLog(string line)
        {
            Console.WriteLine(line);
            _sw.Write("{0}----{1}\n", DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss"), line);
            _sw.Flush();
        }
    }
}
