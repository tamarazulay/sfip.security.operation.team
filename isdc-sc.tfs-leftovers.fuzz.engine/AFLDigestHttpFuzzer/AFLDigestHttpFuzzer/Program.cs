using Peach.Core.Mutators;
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading.Tasks;

namespace DigestHttpFuzzer
{
    class Program
    {
        private static string ipAddress;
        private static string port;
        private static string DM_Name;
        private static string methodname;
        private static string userName;
        private static string password;

        private static string data_model_folder;
        private static string flow_file_folder;
        private static string testDataModel;
        private static string pathToExpectedResponse;
        private static string test_DM_Name;
        private static string wsmanFolder;
        private static string[] data_model_files;
        private static string[] flow_files;
        private static NLog.Logger log = NLog.LogManager.GetCurrentClassLogger();
        private static Wsman2Peach wsToPeach = new Wsman2Peach();


        public static IModel model;
        public static IViewModel viewModel, viewModelEnuerate, viewModelPull, viewModelRelease;
        public static IVeiw view;

        public static IViewModel testViewModel;

        static void Main(string[] args)
        {
            try 
            { 
                if (Wsman2Peach(args))
                {
                    string[] wsmanFiles = Directory.GetFiles(wsmanFolder, "*.xml");
                    foreach (string file in wsmanFiles)
                    {
                        wsToPeach.convert(file);
                    }
                }
                else
                {
                    startFuzzing();
                }
            }
            catch (Exception e)
            {
                Console.WriteLine("The process failed: {0}", e.ToString());
                log.Error("The process failed:\n" + e.Message);
                Console.ReadLine();
            }
        }

        private static bool Wsman2Peach(string[] args)
        {
            int folderIndex = Array.IndexOf(args, "-convert");
            if (folderIndex != -1)
            {
                if ((folderIndex + 1) > args.Length)
                    throw new ArgumentException("Missing folder...");
                wsmanFolder = args[folderIndex + 1];
            }
            return (folderIndex != -1);
        }

        private static void startFuzzing()
        {
            getArgs();

            model = new DigestHttpModel(ipAddress, port, methodname, userName, password);

            testViewModel = new DMTCDigestHttpVM(model, testDataModel, "Test", test_DM_Name);

            if (!Directory.Exists(data_model_folder))
            {
                Directory.CreateDirectory(data_model_folder);
            }

            if (!Directory.Exists(flow_file_folder))
            {
                Directory.CreateDirectory(flow_file_folder);
            }

            run_DataModels();

            run_FullFlow_DataModels();

            run_enumeratePull_DataModels();

            run_enumerateRelease_DataModels();

            Console.WriteLine("Done.\nPress Enter to exit...");
            Console.ReadLine();
        }

        private static void getArgs()
        {
            ArgumentSection config =
           (ArgumentSection)System.Configuration.ConfigurationManager.GetSection(
           "pageAppearanceGroup/pageAppearance");

            ipAddress = config.Address.Ip;
            port = config.Address.Port;
            methodname = config.Address.Method;
            userName = config.Credentials.UserName;
            password = config.Credentials.Password;

            data_model_folder = Directory.GetCurrentDirectory() + config.DMFolders.RegularDataModel;
            flow_file_folder = Directory.GetCurrentDirectory() + config.DMFolders.EPRFlowDataModel;
            testDataModel = Directory.GetCurrentDirectory() + config.TestDM.Path;
            pathToExpectedResponse = Directory.GetCurrentDirectory() + config.TestDM.ExpectedResponsePath;
            test_DM_Name = getDataModelName(testDataModel);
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

                        viewModelEnuerate = createViewModel(flow_data_model_file, "EP_");
                        viewModelPull = createViewModel(pull_data_model, "EP_");

                        viewModel = new wsmanPartFlowVM(viewModelEnuerate, viewModelPull, true);
                        view = new ConsoleVeiw(viewModel, testViewModel, pathToExpectedResponse);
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
                        viewModelEnuerate = createViewModel(flow_data_model_file, "ER_");
                        viewModelRelease = createViewModel(release_data_model, "ER_");

                        viewModel = new wsmanPartFlowVM(viewModelEnuerate, viewModelRelease);
                        view = new ConsoleVeiw(viewModel, testViewModel, pathToExpectedResponse);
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

                        viewModelEnuerate = createViewModel(flow_data_model_file, "EPR_");
                        viewModelPull = createViewModel(pull_data_model, "EPR_");
                        viewModelRelease = createViewModel(release_data_model, "EPR_");

                        viewModel = new wsmanEnumeratePullReleaseVM(viewModelEnuerate, viewModelPull, viewModelRelease);
                        view = new ConsoleVeiw(viewModel, testViewModel, pathToExpectedResponse);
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


        private static IViewModel createViewModel(string data_model_file, string prologue_folderName = "")
        {
            string outfolder, funcName;
            funcName = Path.GetFileNameWithoutExtension(data_model_file);
            outfolder = Directory.GetCurrentDirectory() + "\\" + prologue_folderName + funcName;
            System.IO.Directory.CreateDirectory(outfolder);
            DM_Name = getDataModelName(data_model_file);
            return new DigestHttpVM(model, data_model_file, outfolder, funcName, DM_Name);
        }

        private static void run_DataModels()
        {
            data_model_files = Directory.GetFiles(data_model_folder);
            foreach (string data_model_file in data_model_files)
            {
                log.Info("Starting to to fuzz data model: " + data_model_file);
                viewModel = createViewModel(data_model_file);
                view = new ConsoleVeiw(viewModel, testViewModel, pathToExpectedResponse);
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
