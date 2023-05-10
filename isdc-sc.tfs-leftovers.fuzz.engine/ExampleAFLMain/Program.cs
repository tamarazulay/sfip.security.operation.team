using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading;
using Publishers.Driver;
using System.Configuration;
using AFL;

namespace ExampleAFLMain
{
    class Program
    {
        
        //print when Ctrl+C hit - not need basically
        static AFLTestController _queue;
        static Publishers.Driver.HeciDriver heciPublisher = null;

        static void Main(string[] args)
        {
            bool flag = false;

            BasicQueueExample();

            if (flag)
            {
                BasicQueueSmartFuzzingExample();
                MultiQueueExample();
            }
        }

        static int PublishHttpData(byte[] testcase)
        {
            Publishers.Tcp tcp = new Publishers.Tcp("127.0.0.1", 16992, 1000);
            tcp.open();
            tcp.output(testcase);
            byte[] tmp = tcp.input();
            return 0;
        }

        static int PublishHeciData(byte[] testcase)
        {
            if (heciPublisher == null)
            {
                heciPublisher = new HeciDriver(Publishers.Driver.HeciDriver.PAVP_GUID, false);
            }
            heciPublisher.SendMessage(testcase, 3000);
            byte[] data = new byte[heciPublisher.Client.MaxMsgLen];
            heciPublisher.ReadMessage(ref data, 3000);

            return 0;
        }

        static void covTest(byte[] test)
        {
            Map.GetBmFromFW();
            for (int i = 0; i < 50; i++)
            {
                Thread.Sleep(10 * 1000);
                PublishHttpData(test);
                File.WriteAllBytes(string.Format(@"C:\Users\intel- lab\Desktop\AFL Test\AFLMap{0}.txt", i), Map.GetBmFromFW());
            }
        }

        static void BasicQueueExample()
        {
            string indir = @"C:\Users\intel- lab\Desktop\AFL Test\Input";
            string outdir = @"C:\Users\intel- lab\Desktop\AFL Test\Output";
            string CalibretionfilePath = null;
            string LogFileName = Path.Combine(ConfigurationManager.AppSettings["LogFileDir"], DateTime.Now.ToString("yyyy-MM-dd HH-mm-ss") + ".log");

            AFLTestController afltc = new AFLTestController(indir,             // input samples directory
                outdir,                                                        // output samples directory
                LogFileName,                                                   // log File Path
                4000,
                CalibretionfilePath,                                           // Calibration File Path can be null for no calibration 
                DataModelTestController.DMTestController.TestStrategy.Random,  // DMTC object Strategy mode
                RESUME.YES);                                                   // resume from config file if file exist 

            //print when Ctrl+C hit - not need in basic run
            ConfigurePrintPreety(afltc);

            byte[] testcase = afltc.popTestCase();
            while (testcase != null)
            {
                try
                {
                    PublishHttpData(testcase);
                }
                catch (Exception e)
                {
                    Console.WriteLine("exception: " + e.Message);
                    // in case you want to get test case but don't move on in the queue
                    testcase = afltc.popTestCase(false);
                    continue;
                }
                byte[] map = Map.GetBmFromFW();


                afltc.setFeedback(testcase, map);

                Console.WriteLine("Hit Count: " + afltc.NewHitCount);
                Console.WriteLine("Unique Path Count: " + afltc.NewPathCount);
                Console.WriteLine(afltc.TreePrintPretty());

                testcase = afltc.popTestCase();
            }
            //queue.WriteMap(@"C:\Users\intel- lab\Desktop\AFL Test\AFLMap");
            Console.WriteLine("Finish Execution");
            Console.ReadLine();
        }

        static void BasicQueueSmartFuzzingExample()
        {
            string xmlPath = @"..\..\..\ExampleXML\HelloWorld.xml";
            string DM_Name = "TheDataModel";
            string indir = @"C:\Users\lab\Desktop\AFL\Input";
            string outdir = @"C:\Users\lab\Desktop\AFL\Output";
            string CalibretionfilePath = null;
            string LogFileName = Path.Combine(ConfigurationManager.AppSettings["LogFileDir"], DateTime.Now.ToString("yyyy-MM-dd HH-mm-ss") + ".log");

            /*this ctor will build from all the samples 
             * in the input directory a smart dmtc fuzzing object*/
            AFLTestController afltc = new AFLTestController(indir,             // input samples directory
                outdir,                                                        // output samples directory
                xmlPath,                                                       // Data Model File
                DM_Name,                                                       // Data Model name
                LogFileName,                                                   // log File Path
                4000,                                                          // feedback size
                CalibretionfilePath,                                           // Calibration File Path can be null for no calibration 
                DataModelTestController.DMTestController.TestStrategy.Random,  // DMTC object Strategy mode
                RESUME.YES);                                                   // resume from config file if file exist 

            //print when Ctrl+C hit - not need in basic run
            ConfigurePrintPreety(afltc);

            byte[] testcase = afltc.popTestCase();
            while (testcase != null)
            {
                try
                {
                    PublishHttpData(testcase);
                }
                catch (Exception e)
                {
                    Console.WriteLine("exception: " + e.Message);
                    // in case you want to get test case but don't move on in the queue
                    testcase = afltc.popTestCase(false);
                    continue;
                }
                byte[] map = Map.GetBmFromFW();


                afltc.setFeedback(testcase, map);

                Console.WriteLine("Hit Count: " + afltc.NewHitCount);
                Console.WriteLine("Unique Path Count: " + afltc.NewPathCount);
                Console.WriteLine(afltc.TreePrintPretty());

                testcase = afltc.popTestCase();
            }
            //queue.WriteMap(@"C:\Users\intel- lab\Desktop\AFL Test\AFLMap");
            Console.WriteLine("Finish Execution");
            Console.ReadLine();
        }

        static void MultiQueueExample()
        {
            string testdir = @"C:\Users\ntuser\Desktop\inputAFL";
            string projectdir = @"C:\Users\ntuser\Desktop\AFLPAVPDir";
            List<string> input = new List<string>();
            List<string> output = new List<string>();
            foreach (var item in Directory.GetFiles(testdir, "*.*").OrderBy(x => int.Parse(Path.GetFileNameWithoutExtension(x))))
            {
                string tmpinputdir = Path.Combine(Path.Combine(projectdir, "input"), Path.GetFileNameWithoutExtension(item));
                string tmpoutputdir = Path.Combine(Path.Combine(projectdir, "output"), Path.GetFileNameWithoutExtension(item));
                Directory.CreateDirectory(tmpinputdir);
                Directory.CreateDirectory(tmpoutputdir);

                input.Add(tmpinputdir);
                output.Add(tmpoutputdir);
                File.Copy(item, Path.Combine(tmpinputdir, Path.GetFileName(item)), true);
            }
            //
            QueueManager queue_tc = new QueueManager();
            string logFileName = Path.Combine(ConfigurationManager.AppSettings["LogFileDir"], DateTime.Now.ToString("yyyy-MM-dd HH-mm-ss") + ".log");
            for (int i = 0; i < input.Count; i++)
            {
                queue_tc.Add(new AFLTestController(input[i], output[i], logFileName,4000), true);
            }
            queue_tc.SetNumOfMsgTofuzz(1); // optional

            byte[] testcase = queue_tc.popTestCase(); // get test case
            while (testcase != null)
            {
                try
                {
                    PublishHeciData(testcase);
                }
                catch (Exception e)
                {
                    Console.WriteLine("exception: " + e.Message);
                    testcase = queue_tc.popTestCase(false); // in case you want to get test case but don't move on in the queue
                    continue;
                }
                byte[] map = Map.GetBmFromFW();
                queue_tc.setFeedback(testcase, map);
                testcase = queue_tc.popTestCase();
            }


        }

        private static void ConfigurePrintPreety(AFLTestController queue)
        {
            _queue = queue;
            Console.CancelKeyPress += Console_CancelKeyPress;
        }

        private static void Console_CancelKeyPress(object sender, ConsoleCancelEventArgs e)
        {
            e.Cancel = true;
            File.WriteAllText(string.Format("{0}\\{1}", @"C: \Users\intel - lab\Desktop\AFL Test", "TreePrintPreety.txt"), _queue.TreePrintPretty());
        }

        //
        private static void GetBMFiles()
        {
            List<string> lst = new List<string>()
            {
                "Test_Intel_PolicySecretBasic",
                //"Test_Intel_PCRExtendBasic",
                //"Test_Intel_RngBAT",
                //"Test_Intel_NV_WriteLockBasic",
                //"Test_Intel_LoadExternalBAT",
                //"Test_Intel_PolicyPCRNegativeBasic",
                //"Test_Intel_ClockSetBasic",
                //"Test_Intel_DictionaryAttackLockResetBAT",
                //"Test_Intel_StartAuthSessionPolicyRestartBAT",
                //"Test_Intel_MinPersistenceBAT",
                //"Test_Intel_ExtendedGen2BAT",
                //"Test_Intel_CertifyBAT",
                //"Test_Intel_HmacStartBasic",
                //"Test_Intel_NV_IncrementBasic",
                //"Test_Intel_NvIncrementBAT",
                //"Test_Intel_NV_ReadLockBasic",
                //"Test_Intel_PcrBAT",
                //"Test_Intel_SignAndVerifyBAT",
                //"Test_Intel_PolicyTicketBasic",
                //"Test_Intel_NV_ReadPublicBasic",
                //"Test_Intel_CertifyCreationBAT",
                //"Test_Intel_IncrementalSelfTestBAT",
                //"Test_Intel_CreatePrimaryBAT",
                //"Test_Intel_PolicyCommandCodeBasic",
                //"Test_Intel_ClockBAT",
                //"Test_Intel_PolicyDuplicationSelectBasic",
                //"Test_Intel_SelfTestBAT",
                //"Test_Intel_NV_ExtendBasic",
                //"Test_Intel_AesBAT",
                //"Test_Intel_RsaEncDecBAT",
                //"Test_Intel_PolicyPCRBasic",
                //"Test_Intel_VerifySignatureBasic",
                //"Test_Intel_ContextBAT",
                //"Test_Intel_HierarchyChangeAuthBAT",
                //"Test_Intel_NV_SetBitsBasic",
                //"Test_Intel_HashSequenceBAT",
                //"Test_Intel_BAT",
                //"Test_Intel_GetTimeBAT",
                //"Test_Intel_DerivationBAT",
                //"Test_Intel_QuoteBasic",
                //"Test_Intel_HashBAT",
                //"Test_Intel_ObjectBAT"
            };
            Map.GetBmFromFW();
            foreach (var test in lst)
            {
                try
                {
                    System.Diagnostics.Process proc = new System.Diagnostics.Process();
                    proc.StartInfo.FileName = @"PttTest.exe";
                    proc.StartInfo.Arguments = string.Format(@"-t {0} -d Xosa -nopower -nohtml", test);
                    proc.StartInfo.WorkingDirectory = @"C:\Users\lab\Desktop\PttTools\Debug\PttTester-2.0";
                    proc.StartInfo.LoadUserProfile = true;
                    proc.StartInfo.WindowStyle = System.Diagnostics.ProcessWindowStyle.Hidden;
                    proc.Start();
                    proc.WaitForExit();
                }
                catch
                {
                    throw new Exception("faild get data from heci");
                }
            }
        }

        private static void printMinSet()
        {

        }

        /// <summary>
        /// boot -> os calibration
        /// </summary>
        /// <param name="maskFileName">file path where to save the mask file</param>
        /// <param name="testcase">test sample bytearray for second calibration</param>
        private void Calibrate(string maskFileName, byte[] testcase)
        {
            byte[] mask = null;
            byte[] tmp = Map.GetBmFromFW();
            if (null == tmp)
            {
                throw new Exception("check your HECI interface");
            }

            Map.ClassifyCounts(tmp, null);
            mask = tmp;
            for (int i = 0; i < mask.Length; i++)
            {
                if (mask[i] == 0)
                {
                    mask[i] = 0xff; // 0xff not ignor from changes in BM in that location
                }
                else
                {
                    mask[i] = 0x00; // 0x00 ignor from changes in BM in that location
                }
            }

            firstCalibration(mask);
            secondCalibration(mask, testcase);
            File.WriteAllBytes(maskFileName, mask);
        }

        /// <summary>
        /// take 2 BM sample in Idle time and add difference to the mask
        /// </summary>
        /// <param name="mask">mask bytearray</param>
        private void firstCalibration(byte[] mask)
        {
            Console.WriteLine("Start Calibration");
            Thread.Sleep(30 * 1000);
            Console.WriteLine("Take First Sample");
            byte[] map1 = Map.GetBmFromFW();
            Thread.Sleep(30 * 1000);
            Console.WriteLine("Take Second Sample");
            byte[] map2 = Map.GetBmFromFW();
            Console.WriteLine("Create Mask");
            for (int i = 0; i < map1.Length; i++)
            {
                if (map1[i] != map2[i])
                    mask[i] = 0x00; // 0x00 ignor from changes in BM in that location
            }
            Console.WriteLine("Calibration Done");
        }

        /// <summary>
        /// wait to 1000 feedback from FW without changes
        /// </summary>
        /// <param name="mask">mask bytearray</param>
        /// <param name="testcase">test that will be sent to FW</param>
        private void secondCalibration(byte[] mask, byte[] testcase)
        {
            PublishHttpData(testcase);
            byte[] testmask = Map.GetBmFromFW();
            bool stop = false;
            int counter2 = 0;
            while (!stop)
            {
                int counter = 0;
                PublishHttpData(testcase);
                byte[] map = Map.GetBmFromFW();
                for (int j = 0; j < map.Length; j++)
                {
                    if (map[j] != testmask[j] && mask[j] == 0xff)
                    {
                        counter++;
                        mask[j] = 0x00;
                    }
                }
                Console.WriteLine("New Bytes Add To Mask From Last Time: {0} | Left {1} Of 1000", counter, 1000 - counter2);
                if (counter == 0)
                {
                    counter2++;
                    if (counter2 == 1000)
                    {
                        stop = true;
                    }
                }
                else
                {
                    counter2 = 0;
                }
            }
        }

    }
}





