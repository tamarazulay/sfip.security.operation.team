using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using DataModelTestController;

namespace WSmanFuzzer
{
    class ConsoleVeiw : IVeiw
    {
        public IViewModel vm;
        private static NLog.Logger log = NLog.LogManager.GetCurrentClassLogger();
        private string response;
        private string expectedResponse;
        private IViewModel testViewModel;
        private bool _verbose;
        private ulong _reproTestNum;

        public ConsoleVeiw(IViewModel _vm, IViewModel testVM, string pathToExpectedResponse, bool verbose = false, ulong reproTestNum = 0)
        {
            vm = _vm;
            testViewModel = testVM;
            _reproTestNum = reproTestNum;
            if (!File.Exists(pathToExpectedResponse))
            {
                throw new Exception("Error, file with expected respose does not exist!");
            }
            expectedResponse = File.ReadAllText(pathToExpectedResponse);
            _verbose = verbose;
        }

        private void reproduce()
        {
            if (vm.TestIndex < _reproTestNum)
            {
                vm.SkipTo(_reproTestNum);
            }
        }

        public void Run()
        {
            if (_reproTestNum > 0)
            {
                reproduce();
            }
            bool moreTestsFlag = vm.PopTestCase();
            string testResponse = "";
            while (moreTestsFlag)
            {
                if (_verbose)
                {
                    Console.WriteLine("Fuzzed function: {0} Test: {1}  out of: {2}", vm.FuzzedFileName, vm.TestIndex, vm.TotalTestCount);
                }
                log.Info(String.Format("Fuzzed function: {0} Test: {1}  out of: {2}", vm.FuzzedFileName, vm.TestIndex, vm.TotalTestCount));
                foreach (var item in vm.ElementByMutator)
                {
                    if (_verbose)
                    {
                        Console.WriteLine("Fuzzing Element: {0}    With mutator: {1}\n", item.element_name, item.mutator);
                    }
                    log.Info(String.Format("Fuzzing Element: {0}    With mutator: {1}\n", item.element_name, item.mutator));
                }
                log.Info("The Request is:\n\n" + System.Text.Encoding.Default.GetString(vm.Request));
                log.Info("In bsae 64:\n\n" + Convert.ToBase64String(vm.Request));
                //Console.WriteLine(System.Text.Encoding.Default.GetString(vm.Request));
                if (_verbose)
                {
                    Console.WriteLine("******************The request is:******************************\n");
                    DMUtils.PrintColoredHexDiff(vm.ElementByMutator, vm.UnFuzzed, vm.Test, false);
                }
                response = vm.Run();
                if (_verbose)
                {
                    Console.WriteLine("\n******************The response is:******************************\n");
                    Console.WriteLine(response);
                    Console.WriteLine("\n---------------------------------------------------------------\n\n");
                }
                log.Info("The Response is:\n\n" + response);
                //make sure AMT is still running correctly
                testViewModel.SetTestToUnFuzzed();
                testResponse = testViewModel.Run();
                if (testResponse == null || !(testResponse.Contains(expectedResponse)))
                {
                    log.Fatal("AMT did not respond correctly!!!!!!!");
                    Console.ReadKey();
                }
                moreTestsFlag = vm.PopTestCase();
            }
            Console.WriteLine("Finished test cases for this data model\n");
        }
    }
}
