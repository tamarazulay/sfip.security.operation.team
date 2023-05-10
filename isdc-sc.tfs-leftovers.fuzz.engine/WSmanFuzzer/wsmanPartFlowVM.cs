using DataModelTestController;
using Peach.Core.Dom;
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading.Tasks;

namespace WSmanFuzzer
{
    class wsmanPartFlowVM : IViewModel
    {
        IViewModel enumerateVM, secondaryVM, fuzzedVM;
        public string Response { get; private set; }
        public string FuzzedFileName { get { return fuzzedVM.FuzzedFileName; } }
        public byte[] Request { get { return fuzzedVM.Request; } }
        public ulong TestIndex { get { return fuzzedVM.TestIndex; } }
        private Random rnd { get; set; }
        public DataModel UnFuzzed { get { return fuzzedVM.UnFuzzed; } }
        public DataModel Test { get { return fuzzedVM.Test; } }
        public bool firstPop = true;
        private static NLog.Logger log = NLog.LogManager.GetCurrentClassLogger();
        private string _elementName = "";
        public ulong TotalTestCount { get { return fuzzedVM.TotalTestCount; }  }
        public List<DMTestController.Elem_And_Mutator> ElementByMutator { get { return fuzzedVM.ElementByMutator; } }

        public wsmanPartFlowVM() { }
        public enum SecondayCount { ONCE, MANY};
        public enum FuzzItem { ENUMERATE, SECONDARY };
        private int _secondayCount = 1;
        private FuzzItem _fuzzItem;

        /// <summary>
        /// c-tor 
        /// </summary>
        /// <param name="enumerate">enumeration vm</param>
        /// <param name="secondary">secondart vm: should be either a pull vm or a release vm/param>
        /// <param name="fuzzItem">which of the two vm's to fuzz (enumerate or secondary)</param>
        /// <param name="secondaryCount">how many times to send the seconday vm (once or until amt returns error)</param>
        public wsmanPartFlowVM(IViewModel enumerate, IViewModel secondary, FuzzItem fuzzedItem, SecondayCount secondaryCount = SecondayCount.MANY)
        {
            enumerateVM = enumerate;
            secondaryVM = secondary;
            _fuzzItem = fuzzedItem;

            enumerateVM.PopTestCase();
            secondaryVM.PopTestCase();
            switch(fuzzedItem)
            {
                case FuzzItem.ENUMERATE:
                    fuzzedVM = enumerateVM;
                    break;
                case FuzzItem.SECONDARY:
                    fuzzedVM = secondaryVM;
                    break;
            }

            ArgumentSection config =
            (ArgumentSection)System.Configuration.ConfigurationManager.GetSection(
            "pageAppearanceGroup/pageAppearance");
            _elementName = config.PullEnumerationContextNameTag;
            if(secondaryCount == SecondayCount.MANY)
            {
                _secondayCount = config.Pull.MaxNumOfPulls;
            }
        }

        public bool PopTestCase()
        {
            if (firstPop)
            {
                firstPop = false;
                return true;
            }
            return fuzzedVM.PopTestCase();
        }

        public string Run()
        {
            string objectId;
            string tag = ":EnumerationContext>";
            Regex rgxOpen = new Regex(tag), rgxClose = new Regex("</(.*)");
            string currentResponse = "";
            int secondaryCount = _secondayCount - 1;

            Response = "\n-----------enumerate--------------\n";
            Response += enumerateVM.Run();
            objectId = enumerateVM.GetResponseElementName(tag + "(.*)</(.*)" + tag);
            objectId = rgxOpen.Replace(objectId, "");
            objectId = rgxClose.Replace(objectId, "");

            secondaryVM.ReplaceByElemName(_elementName, objectId);
            Response += "\n------------- " + secondaryVM.FuzzedFileName + " -----------------\n";
            currentResponse = secondaryVM.Run();
            if (secondaryCount > 0)
            {
                do
                {
                    Response += currentResponse;
                    if(_fuzzItem == FuzzItem.SECONDARY)
                    {
                        PopTestCase();
                        secondaryVM.ReplaceByElemName(_elementName, objectId);
                    }
                    currentResponse = secondaryVM.Run();
                    secondaryCount--;
                } while (secondaryCount > 0 && !currentResponse.Contains("ERROR!"));
                if(secondaryCount == 0 && !currentResponse.Contains("ERROR!"))
                {
                    Response += currentResponse;
                }
            }
            else
            {
                Response += currentResponse;
            }

            return Response;
        }

        public void SetTestToUnFuzzed()
        {
            fuzzedVM.SetTestToUnFuzzed();
        }

        public int CheckRequest()
        {
            throw new NotImplementedException();
        }

        public void ReplaceByElemName(string elementName, string replacement)
        {
            throw new NotImplementedException();
        }

        public string GetResponseElementName(string elementName)
        {
            throw new NotImplementedException();
        }
        /// <summary>
        /// Must do a popTest after the skipto in order for the test to run test number testNum.
        /// Attention: When fuzzing the secondary VM if SecondayCount.MANY is selected - after each round the test number may jump in more than one.
        /// The user should enter the test index (can be found in the log) desired and not the number of the test! 
        /// </summary>
        /// <param name="testNum"></param>
        public void SkipTo(ulong testNum)
        {
            if (testNum > 0)
            {
                fuzzedVM.SkipTo(testNum);
                firstPop = false;
            }

        }

        public void reset(int changeFuzzItem)
        {
            enumerateVM.reset();
            secondaryVM.reset();
            if (changeFuzzItem != -1)
            {
                FuzzItem fuzzItem = (FuzzItem)Enum.ToObject(typeof(FuzzItem), changeFuzzItem);
                switch (fuzzItem)
                {
                    case FuzzItem.ENUMERATE:
                        fuzzedVM = enumerateVM;
                        secondaryVM.PopTestCase();
                        break;
                    case FuzzItem.SECONDARY:
                        fuzzedVM = secondaryVM;
                        enumerateVM.PopTestCase();
                        break;
                    default:
                        throw new Exception("incorrect parameter for reset()");
                }
            }
        }
    }
}
