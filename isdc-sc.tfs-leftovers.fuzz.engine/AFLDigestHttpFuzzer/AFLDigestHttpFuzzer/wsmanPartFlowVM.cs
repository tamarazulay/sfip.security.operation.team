using DataModelTestController;
using Peach.Core.Dom;
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading.Tasks;

namespace DigestHttpFuzzer
{
    class wsmanPartFlowVM : IViewModel
    {
        IViewModel enumerateVM, secondaryVM;
        public string Response { get; private set; }
        public string FuzzedFileName { get; private set; }
        public byte[] Request { get; private set; }
        public ulong TestIndex { get; private set; }
        private Random rnd { get; set; }
        public bool firstPop = true;
        public bool secondaryFuzz = false;
        public bool repeatSecondary = false;
        private static NLog.Logger log = NLog.LogManager.GetCurrentClassLogger();

        public wsmanPartFlowVM() { }

        public wsmanPartFlowVM(IViewModel enumerate, IViewModel secondary, bool repeat_secondary = false)
        {
            enumerateVM = enumerate;
            secondaryVM = secondary;
            repeatSecondary = repeat_secondary;
            TestIndex = enumerateVM.TestIndex;
            rnd = new Random();
            FuzzedFileName = enumerateVM.FuzzedFileName;

            enumerateVM.PopTestCase();
            secondaryVM.PopTestCase();

            Request = enumerateVM.Request;
        }

        public bool PopTestCase()
        {
            bool done = false;
            int faultCount = 0;
            int rand = rnd.Next(0, 2);
            if (firstPop)
            {
                done = true;
                firstPop = false;
            }
            while (!done && faultCount < 2)
            {
                switch (rand)
                {
                    case 0:
                        if (enumerateVM.PopTestCase() == true)
                        {
                            secondaryVM.SetTestToUnFuzzed();
                            done = true;
                            TestIndex = enumerateVM.TestIndex;
                            Request = enumerateVM.Request;
                            secondaryFuzz = false;
                            faultCount = 0;
                            FuzzedFileName = enumerateVM.FuzzedFileName;
                            log.Info("fuzzing enumerate now!!!!!!!!!");
                        }
                        else
                        {
                            faultCount++;
                        }
                        break;
                    case 1:
                        if (secondaryVM.PopTestCase() == true)
                        {
                            enumerateVM.SetTestToUnFuzzed();
                            done = true;
                            TestIndex = secondaryVM.TestIndex;
                            Request = secondaryVM.Request;
                            secondaryFuzz = true;
                            faultCount = 0;
                            FuzzedFileName = secondaryVM.FuzzedFileName;
                            log.Info("fuzzing " + secondaryVM.FuzzedFileName + " now!!!!!!!!!");
                        }
                        else
                        {
                            faultCount++;
                        }
                        break;
                    default:
                        throw new Exception("Something went wrong random is not supposed to be: " + rand);
                }
                rand = (rand + 1) % 2;
            }
            return done;
        }

        public string Run()
        {
            int rand = rnd.Next(0, 5);

            Response = "\n-----------enumerate--------------\n";
            Response += enumerateVM.Run();
            Response += "\n------------- " + secondaryVM.FuzzedFileName + " -----------------\n";
            Response += secondaryVM.Run();
            if (repeatSecondary)
            {
                for (int i = 0; i <= rand; i++)
                {
                    secondaryVM.SetTestToUnFuzzed();
                    Response += "\n------------- " + secondaryVM.FuzzedFileName + " -----------------\n";
                    Response += secondaryVM.Run();
                }
            }
            return Response;
        }

        public void SetTestToUnFuzzed()
        {
            throw new NotImplementedException();
        }
    }
}
