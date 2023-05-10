using DataModelTestController;
using Peach.Core.Dom;
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using System.Text.RegularExpressions;

namespace DigestHttpFuzzer
{
    class wsmanEnumeratePullReleaseVM : IViewModel
    {
        IViewModel enumerateVM, pullVM, releaseVM;
        private static NLog.Logger log = NLog.LogManager.GetCurrentClassLogger();
        public string Response { get; private set; }
        public string FuzzedFileName { get; private set; }
        public byte[] Request { get; private set; }
        public ulong TestIndex { get; private set; }
        private Random rnd { get; set; }
        public bool firstPop = true;
        private string _elementName = "";

        public wsmanEnumeratePullReleaseVM() { }

        public wsmanEnumeratePullReleaseVM(IViewModel enumerate, IViewModel pull, IViewModel release)
        {
            enumerateVM = enumerate;
            pullVM = pull;
            releaseVM = release;
            TestIndex = enumerateVM.TestIndex;
            rnd = new Random();
            FuzzedFileName = enumerateVM.FuzzedFileName;

            enumerateVM.PopTestCase();
            pullVM.PopTestCase();
            releaseVM.PopTestCase();
       
            Request = enumerateVM.Request;

            ArgumentSection config =
                (ArgumentSection)System.Configuration.ConfigurationManager.GetSection(
                "pageAppearanceGroup/pageAppearance");
            _elementName = config.PullEnumerationContext;
        }

        public bool PopTestCase()
        {
            bool done = false;
            int faultCount = 0;
            int rand = rnd.Next(0, 3);
            if (firstPop)
            {
                done = true;
                firstPop = false;
            }
            while (!done && faultCount < 3)
            {
                switch (rand)
                {
                    case 0:
                        if (enumerateVM.PopTestCase() == true)
                        {
                            pullVM.SetTestToUnFuzzed();
                            releaseVM.SetTestToUnFuzzed();
                            done = true;
                            TestIndex = enumerateVM.TestIndex;
                            Request = enumerateVM.Request;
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
                        if (pullVM.PopTestCase() == true)
                        {
                            enumerateVM.SetTestToUnFuzzed();
                            releaseVM.SetTestToUnFuzzed();
                            done = true;
                            TestIndex = pullVM.TestIndex;
                            Request = pullVM.Request;
                            faultCount = 0;
                            FuzzedFileName = pullVM.FuzzedFileName;
                            log.Info("fuzzing pull now!!!!!!!!!");
                        }
                        else
                        {
                            faultCount++;
                        }
                        break;
                    case 2:
                        if (releaseVM.PopTestCase() == true)
                        {
                            enumerateVM.SetTestToUnFuzzed();
                            pullVM.SetTestToUnFuzzed();
                            done = true;
                            TestIndex = releaseVM.TestIndex;
                            Request = releaseVM.Request;
                            faultCount = 0;
                            FuzzedFileName = releaseVM.FuzzedFileName;
                            log.Info("fuzzing release now!!!!!!!!!");
                        }
                        else
                        {
                            faultCount++;
                        }
                        break;
                    default:
                        throw new Exception("Something went wrong random is not supposed to be: " + rand);
                }
                rand = (rand + 1) % 3;
            }
            return done;
        }

        public string Run()
        {
            Response = "\n-----------enumerate--------------\n";
            Response += enumerateVM.Run();
            Response += "\n-------------pull-----------------\n";
            Response += pullVM.Run();
            Response += "\n------------release---------------\n";
            Response += releaseVM.Run();
            return Response;
        }

        public void SetTestToUnFuzzed()
        {
            throw new NotImplementedException();
        }

    }
}
