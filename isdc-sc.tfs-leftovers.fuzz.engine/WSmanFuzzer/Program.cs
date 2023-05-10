using Peach.Core.Mutators;
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading.Tasks;

namespace WSmanFuzzer
{
    class Program
    {
        private static string convertCommandLineOption = "-convert";
        private static string runCommandLineOption = "-run";
        private static string verboseCommandLineOption = "-verb";
        private static string reproduceCommandLineOption = "-repro";
        private static string ipAddress;
        private static string port;
        private static string DM_Name;
        private static string methodname;
        private static string userName;
        private static string password;

        public static UInt64 reproTestNumber = 0;   // test number to start from. 
        public static bool reproduce = false;


        private static string data_model_folder, flow_file_folder, add_remove_folder;
        private static string testDataModel;
        private static string pathToExpectedResponse;
        private static string test_DM_Name;
        private static string wsmanFolder;
        private static string[] data_model_files;
        private static string[] flow_files;
        private static NLog.Logger log = NLog.LogManager.GetCurrentClassLogger();
        private static bool convertToPeach = false;


        public static IModel model;
        public static IViewModel viewModel, viewModelEnuerate, viewModelPull, viewModelRelease, viewModelAdd, viewModelRemove;
        public static IVeiw view;

        public static IViewModel testViewModel;
        private static Wsman2Peach wsToPeach = new Wsman2Peach();
        private static bool runFuzzer = false;
        private static bool verbose = false;

        static void Main(string[] args)
        {
            try
            {
                getArgsFromCommandLine(args);
                initialize();

                if (convertToPeach)
                {
                    string[] wsmanFiles = Directory.GetFiles(wsmanFolder, "*.xml");
                    foreach (string file in wsmanFiles)
                    {
                        wsToPeach.convert(file);
                    }
                }
                else if (runFuzzer)
                {
                    startFuzzing();
                }
                Console.WriteLine("Program finished running!");
                Console.ReadLine();
            }
            catch (Exception e)
            {
                Console.WriteLine("The process failed: {0}", e.Message);
                log.Error(e, "The process failed");
                Console.ReadLine();
            }
        }

        private static void getArgsFromCommandLine(string[] args)
        {
            convertToPeach = Wsman2Peach(args);
            reproduce = checkReproduce(args);
            int folderIndex = Array.IndexOf(args, runCommandLineOption);
            if (folderIndex != -1)
            {
                runFuzzer = true;
            }
            if (!convertToPeach && !runFuzzer && !reproduce)
            {
                consolePrintHelp();
            }
            int verbIndex = Array.IndexOf(args, verboseCommandLineOption);
            if (verbIndex != -1)
            {
                verbose = true;
            }
        }

        private static void consolePrintHelp()
        {
            Console.WriteLine("Help:");
            Console.WriteLine("Usage: WSmanFuzzer { Options }");
            Console.WriteLine("Options:");
            Console.WriteLine(runCommandLineOption + ": run WSmanFuzzer");
            Console.WriteLine(convertCommandLineOption + " <FolderPath>: convert all xml files in <FolderPath> from wsman commands to data models");
            Console.WriteLine(reproduceCommandLineOption + " <TestNumber>: reproduce a test case. starts fuzzing from test number TestNumber.");
            Console.WriteLine(verboseCommandLineOption + ": print to screen details for every test");
            Console.ReadLine();
        }

        private static void initialize()
        {
            getArgsFromConfig();

            if (!Directory.Exists(data_model_folder))
            {
                Directory.CreateDirectory(data_model_folder);
            }

            if (!Directory.Exists(flow_file_folder))
            {
                Directory.CreateDirectory(flow_file_folder);
            }

            if (!Directory.Exists(add_remove_folder))
            {
                Directory.CreateDirectory(add_remove_folder);
            }
        }

        private static bool Wsman2Peach(string[] args)
        {
            int folderIndex = Array.IndexOf(args, convertCommandLineOption);
            if (folderIndex != -1)
            {
                int tmp = folderIndex + convertCommandLineOption.Length;
                if ((folderIndex + 2) > args.Length)
                    throw new ArgumentException("Missing folder path!\nUsage: " + convertCommandLineOption + " <FolderPath>\n");
                wsmanFolder = args[folderIndex + 1];
            }
            return (folderIndex != -1);
        }

        private static bool checkReproduce(string[] args)
        {
            int reproIndex = Array.IndexOf(args, reproduceCommandLineOption);
            if (reproIndex != -1)
            {
                int tmp = reproIndex + reproduceCommandLineOption.Length;
                if ((reproIndex + 2) > args.Length)
                    throw new ArgumentException("Missing test number for reproduce!\nUsage: " + reproduceCommandLineOption + " <testNumber>\n");
                reproTestNumber = UInt64.Parse(args[reproIndex + 1]);
            }
            return (reproIndex != -1);
        }

        private static void startFuzzing()
        {
            model = new DigestHttpModel(ipAddress, port, methodname, userName, password);

            testViewModel = new DigestHttpVM(model, testDataModel, "Test", test_DM_Name);

            run_DataModels();

            run_AddRemove_DataModels();

            run_FullFlow_DataModels();

            run_enumeratePull_DataModels();

            run_enumerateRelease_DataModels();

            Console.WriteLine("Done.\nPress Enter to exit...");
            Console.ReadLine();
        }

        private static void getArgsFromConfig()
        {
            ArgumentSection config =
           (ArgumentSection)System.Configuration.ConfigurationManager.GetSection(
           "pageAppearanceGroup/pageAppearance");

            ipAddress = config.Address.Ip;
            port = config.Address.Port;
            methodname = config.Address.Method;
            userName = config.Credentials.UserName;
            password = config.Credentials.Password;

            //string tn = config.Repro.TestNumber;
            //reproTestNumber = System.Convert.ToUInt32(tn);

            data_model_folder = Directory.GetCurrentDirectory() + config.DMFolders.RegularDataModel;
            flow_file_folder = Directory.GetCurrentDirectory() + config.DMFolders.EPRFlowDataModel;
            add_remove_folder = Directory.GetCurrentDirectory() + config.DMFolders.AddRemoveDataModel;
            testDataModel = Directory.GetCurrentDirectory() + config.TestDM.Path;
            pathToExpectedResponse = Directory.GetCurrentDirectory() + config.TestDM.ExpectedResponsePath;
            test_DM_Name = getDataModelName(testDataModel);
        }

        private static void run_AddRemove_DataModels()
        {
            flow_files = Directory.GetFiles(add_remove_folder);
            List<string> dataModelList = new List<string>();
            string method, className, filesMethod, filesClass;
            foreach (string add_data_model_file in flow_files)
            {
                getClassAndMetod(add_data_model_file, out className, out method);
                if (method.ToLower().Contains("add"))
                {
                    foreach (string delete_dm_file in flow_files)
                    {
                        getClassAndMetod(delete_dm_file, out filesClass, out filesMethod);
                        if (delete_dm_file != add_data_model_file && filesClass == className && filesMethod.ToLower().Contains("delete"))
                        {
                            log.Info("add remove fuzzing!!\nAdd data model: " + add_data_model_file + "\nRemove data model: " + delete_dm_file);
                            DM_Name = getDataModelName(add_data_model_file);
                            viewModelAdd = new DigestHttpVM(model, add_data_model_file, Path.GetFileNameWithoutExtension(add_data_model_file), DM_Name);
                            DM_Name = getDataModelName(delete_dm_file);
                            viewModelRemove = new DigestHttpVM(model, delete_dm_file, Path.GetFileNameWithoutExtension(delete_dm_file), DM_Name);

                            viewModel = new wsmanAddDeleteVM(viewModelAdd, viewModelRemove, wsmanAddDeleteVM.FuzzItem.ADD, filesMethod.ToLower().Contains("deleteall"));
                            view = new ConsoleVeiw(viewModel, testViewModel, pathToExpectedResponse,verbose, reproTestNumber);
                            view.Run();
                            log.Info("Finished fuzzing Add for these data models!!\nAdd data model: " + add_data_model_file + "\nRemove data model: " + delete_dm_file);
                            viewModel.reset((int)wsmanAddDeleteVM.FuzzItem.DELETE);
                            view = new ConsoleVeiw(viewModel, testViewModel, pathToExpectedResponse, verbose, reproTestNumber);
                            view.Run();
                            log.Info("Finished fuzzing Remove for these data models!!\nRemove data model: " + delete_dm_file + "\nAdd data model: " + add_data_model_file);
                        }
                    }
                }
            }
        }

        private static void getClassAndMetod(string add_data_model_file, out string className, out string method)
        {
            string fileName = Path.GetFileName(add_data_model_file);
            int i = fileName.LastIndexOf("_");
            className = fileName.Remove(i);
            method = fileName.Substring(i+ 1);
        }

        private static void run_enumeratePull_DataModels()
        {
            flow_files = Directory.GetFiles(flow_file_folder);
            foreach (string flow_data_model_file in flow_files)
            {
                if (flow_data_model_file.Contains("Enumerate"))
                {
                    var pull_data_model = flow_files.FirstOrDefault(f => f == (flow_data_model_file.Replace("Enumerate", "Pull")));

                    if (pull_data_model != null)
                    {
                        log.Info("Enumerate pull fuzzing!!\nEnumerate data model: " + flow_data_model_file + "\nPull data model: " + pull_data_model);
                        DM_Name = getDataModelName(flow_data_model_file);
                        viewModelEnuerate = new DigestHttpVM(model, flow_data_model_file, Path.GetFileNameWithoutExtension(flow_data_model_file), DM_Name);
                        DM_Name = getDataModelName(pull_data_model);
                        viewModelPull = new DigestHttpVM(model, pull_data_model, Path.GetFileNameWithoutExtension(pull_data_model), DM_Name);
                        viewModel = new wsmanPartFlowVM(viewModelEnuerate, viewModelPull, wsmanPartFlowVM.FuzzItem.ENUMERATE);
                        view = new ConsoleVeiw(viewModel, testViewModel, pathToExpectedResponse, verbose, reproTestNumber);
                        log.Info("Starting to fuzzing Enumerate:");
                        view.Run();
                        viewModel.reset((int)wsmanPartFlowVM.FuzzItem.SECONDARY);
                        view = new ConsoleVeiw(viewModel, testViewModel, pathToExpectedResponse, verbose, reproTestNumber);
                        log.Info("Starting to fuzzing Pull:");
                        view.Run();
                        log.Info("Finished fuzzing for these data models!!\nEnumerate data model: " + flow_data_model_file + "\nPull data model: " + pull_data_model);
                    }
                    else
                    {
                        log.Error("Flow error, enumerate data model exists but pull or/and release don't.\n" + flow_data_model_file);
                    }

                }
            }
        }


        private static void run_enumerateRelease_DataModels()
        {
            flow_files = Directory.GetFiles(flow_file_folder);
            foreach (string flow_data_model_file in flow_files)
            {
                if (flow_data_model_file.Contains("Enumerate"))
                {
                    var release_data_model = flow_files.FirstOrDefault(f => f == (flow_data_model_file.Replace("Enumerate", "Release")));

                    if (release_data_model != null)
                    {
                        log.Info("Enumerate release fuzzing!!\nEnumerate data model: " + flow_data_model_file + "\nRelease data model: " + release_data_model);
                        DM_Name = getDataModelName(flow_data_model_file);
                        viewModelEnuerate = new DigestHttpVM(model, flow_data_model_file, Path.GetFileNameWithoutExtension(flow_data_model_file), DM_Name);
                        DM_Name = getDataModelName(release_data_model);
                        viewModelRelease = new DigestHttpVM(model, release_data_model, Path.GetFileNameWithoutExtension(release_data_model), DM_Name);
                        viewModel = new wsmanPartFlowVM(viewModelEnuerate, viewModelRelease, wsmanPartFlowVM.FuzzItem.ENUMERATE);
                        view = new ConsoleVeiw(viewModel, testViewModel, pathToExpectedResponse, verbose, reproTestNumber);
                        log.Info("Starting to fuzzing Enumerate:");
                        view.Run();
                        viewModel.reset((int)wsmanPartFlowVM.FuzzItem.SECONDARY);
                        view = new ConsoleVeiw(viewModel, testViewModel, pathToExpectedResponse, verbose, reproTestNumber);
                        log.Info("Starting to fuzzing Release:");
                        view.Run();
                        log.Info("Finished fuzzing for these data models!!\nEnumerate data model: " + flow_data_model_file + "\nRelease data model: " + release_data_model);
                    }
                    else
                    {
                        log.Error("Flow error, enumerate data model exists but release or/and release don't.\n" + flow_data_model_file);
                    }

                }
            }
        }

        private static void run_FullFlow_DataModels()
        {
            flow_files = Directory.GetFiles(flow_file_folder);
            foreach (string flow_data_model_file in flow_files)
            {
                if (flow_data_model_file.Contains("Enumerate"))
                {
                    var pull_data_model = flow_files.FirstOrDefault(f => f.Contains(flow_data_model_file.Replace("Enumerate", "Pull")));
                    var release_data_model = flow_files.FirstOrDefault(f => f.Contains(flow_data_model_file.Replace("Enumerate", "Release")));

                    if (pull_data_model != null && release_data_model != null)
                    {
                        log.Info("Enumerate pull release fuzzing!!\nEnumerate data model: " + flow_data_model_file + "\nPull data model: " + pull_data_model + "\nrelease data model: " + release_data_model);
                        DM_Name = getDataModelName(flow_data_model_file);
                        viewModelEnuerate = new DigestHttpVM(model, flow_data_model_file, Path.GetFileNameWithoutExtension(flow_data_model_file), DM_Name);
                        DM_Name = getDataModelName(pull_data_model);
                        viewModelPull = new DigestHttpVM(model, pull_data_model, Path.GetFileNameWithoutExtension(pull_data_model), DM_Name);
                        DM_Name = getDataModelName(release_data_model);
                        viewModelRelease = new DigestHttpVM(model, release_data_model, Path.GetFileNameWithoutExtension(release_data_model), DM_Name);

                        viewModel = new wsmanEnumeratePullReleaseVM(viewModelEnuerate, viewModelPull, viewModelRelease, wsmanEnumeratePullReleaseVM.FuzzItem.ENUMERATE);
                        view = new ConsoleVeiw(viewModel, testViewModel, pathToExpectedResponse, verbose, reproTestNumber);
                        log.Info("Starting to fuzzing Enumerate:");
                        view.Run();

                        viewModel.reset((int)wsmanEnumeratePullReleaseVM.FuzzItem.PULL);
                        view = new ConsoleVeiw(viewModel, testViewModel, pathToExpectedResponse, verbose, reproTestNumber);
                        log.Info("Starting to fuzzing Pull:");
                        view.Run();

                        viewModel.reset((int)wsmanEnumeratePullReleaseVM.FuzzItem.RELEASE);
                        view = new ConsoleVeiw(viewModel, testViewModel, pathToExpectedResponse, verbose, reproTestNumber);
                        log.Info("Starting to fuzzing Release:");
                        view.Run();

                        log.Info("Finished fuzzing for these data models!!\nEnumerate data model: " + flow_data_model_file + "\nPull data model: " + pull_data_model + "\nrelease data model: " + release_data_model);
                    }
                    else
                    {
                        log.Error("Flow error, enumerate data model exists but pull or/and release don't.\n" + flow_data_model_file);
                    }

                }
            }
        }

        private static void run_DataModels()
        {
            data_model_files = Directory.GetFiles(data_model_folder);
            foreach (string data_model_file in data_model_files)
            {
                log.Info("Starting to to fuzz data model: " + data_model_file);
                DM_Name = getDataModelName(data_model_file);
                viewModel = new DigestHttpVM(model, data_model_file, Path.GetFileNameWithoutExtension(data_model_file), DM_Name);
                view = new ConsoleVeiw(viewModel, testViewModel, pathToExpectedResponse, verbose, reproTestNumber);
                view.Run();
                log.Info("Finished to to fuzz data model: " + data_model_file);
            }
        }

        private static string getDataModelName(string data_model_file)
        {
            string line, DMName = "TheDataModel";
            int name_id, end_id;
            using (var reader = new StreamReader(data_model_file))
            {
                line = reader.ReadLine();
                while (!line.Contains("<DataModel name="))
                {
                    line = reader.ReadLine();
                }
                if (line.Contains("<DataModel name="))
                {
                    name_id = line.IndexOf("name=");
                    end_id = line.IndexOf("\">");
                    int i = end_id - name_id - 6;
                    DMName = line.Substring(name_id + 6, end_id - name_id - 6);
                }
            }
            return DMName;
        }
    }
}
