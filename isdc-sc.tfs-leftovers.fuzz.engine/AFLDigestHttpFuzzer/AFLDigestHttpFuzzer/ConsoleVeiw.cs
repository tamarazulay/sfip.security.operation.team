using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using DataModelTestController;

namespace DigestHttpFuzzer
{
    class ConsoleVeiw : IVeiw
    {
        public IViewModel vm;
        private static NLog.Logger log = NLog.LogManager.GetCurrentClassLogger();
        private string response;
        private string expectedResponse;
        private IViewModel testViewModel;

        public ConsoleVeiw(IViewModel _vm, IViewModel testVM, string pathToExpectedResponse)
        {
            vm = _vm;
            testViewModel = testVM;
            if (!File.Exists(pathToExpectedResponse))
            {
                throw new Exception("Error, file with expected respose does not exist!");
            }
            expectedResponse = File.ReadAllText(pathToExpectedResponse);
        }

        public void Run()
        {
            bool moreTestsFlag = vm.PopTestCase();
            string testResponse = "";
            testViewModel.PopTestCase();
            while (moreTestsFlag)
            {
                Console.WriteLine("Fuzzed function: {0} Test: {1}", vm.FuzzedFileName, vm.TestIndex);
                log.Info(String.Format("Fuzzed function: {0} Test: {1}", vm.FuzzedFileName, vm.TestIndex));

                Console.WriteLine("******************The request is:******************************\n");
                log.Info("The Request is:\n\n" + System.Text.Encoding.Default.GetString(vm.Request));
                log.Info("In bsae 64:\n\n" + Convert.ToBase64String(vm.Request));
                Console.WriteLine(System.Text.Encoding.Default.GetString(vm.Request));
                //Console.WriteLine(DMUtils.HexDump(vm.request));
                Console.WriteLine("\n******************The response is:******************************\n");
                response = vm.Run();
                Console.WriteLine(response);
                log.Info("The Response is:\n\n" + response);
                Console.WriteLine("\n---------------------------------------------------------------\n\n");
                //make sure AMT is still running correctly
                //testViewModel.SetTestToUnFuzzed();
                testResponse = testViewModel.Run();
                if (testResponse == null || !(testResponse.Contains(expectedResponse)))
                {
                    log.Fatal("AMT did not respond correctly!!!!!!!");
                }
                moreTestsFlag = vm.PopTestCase();
            }
            Console.WriteLine("Finished test cases for this data model\n");
        }
    }
}
