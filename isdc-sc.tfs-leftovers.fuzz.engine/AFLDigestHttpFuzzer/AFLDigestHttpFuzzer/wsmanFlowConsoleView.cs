//using System;
//using System.Collections.Generic;
//using System.IO;
//using System.Linq;
//using System.Text;
//using System.Threading.Tasks;

//namespace DigestHttpFuzzer
//{
//    class wsmanFlowConsoleView : IVeiw
//    {
//        public IViewModel vm;
//        private static NLog.Logger log = NLog.LogManager.GetCurrentClassLogger();
//        private string response;
//        private string expectedResponse;

//        private string test_DM_Name = "TheDataModel";
//        private IViewModel testViewModel;

//        public wsmanFlowConsoleView(IViewModel _vm, IViewModel testVM, string pathToExpectedResponse)
//        {
//            vm = _vm;
//            testViewModel = testVM;
//            if (!File.Exists(pathToExpectedResponse))
//            {
//                throw new Exception("Error, file with expected respose does not exist!");
//            }
//            expectedResponse = File.ReadAllText(pathToExpectedResponse);
//        }

//        public void run()
//        {
//            bool moreTestsFlag = vm.popTestCase();
//            string testResponse = "";
//            while (moreTestsFlag)
//            {
//                foreach (var item in vm.ElementByMutator)
//                {
//                    Console.WriteLine("Fuzzing Element: {0}    With mutator: {1}\n", item.element_name, item.mutator);
//                    log.Info(String.Format("Fuzzing Element: {0}    With mutator: {1}\n", item.element_name, item.mutator));
//                }
//                Console.WriteLine("******************The request is:******************************\n");
//                log.Info("The Request is:\n\n" + DMUtils.HexDump(vm.request));
//                Console.WriteLine(System.Text.Encoding.Default.GetString(vm.request));
//                //Console.WriteLine(DMUtils.HexDump(vm.request));
//                //DMUtils.PrintColoredHexDiff(vm.ElementByMutator, vm.UnFuzzed, vm.test, false);
//                Console.WriteLine("\n******************The response is:******************************\n");
//                response = vm.run();
//                Console.WriteLine(response);
//                log.Info("The Response is:\n\n" + response);
//                Console.WriteLine("\n---------------------------------------------------------------\n\n");
//                //make sure AMT is still running correctly
//                testViewModel.setTestToUnFuzzed();
//                testResponse = testViewModel.run();
//                if (testResponse == null || !(testResponse.Contains(expectedResponse)))
//                {
//                    log.Fatal("AMT did not respond correctly!!!!!!!");
//                }
//                moreTestsFlag = vm.popTestCase();
//            }
//            Console.WriteLine("Finished test cases for this data model\n");
//        }
//    }
//}
