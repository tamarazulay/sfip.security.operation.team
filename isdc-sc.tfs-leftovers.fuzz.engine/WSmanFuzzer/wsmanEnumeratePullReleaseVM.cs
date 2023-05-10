using DataModelTestController;
using Peach.Core.Dom;
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using System.Text.RegularExpressions;

namespace WSmanFuzzer
{
    class wsmanEnumeratePullReleaseVM : IViewModel
    {
        IViewModel enumerateVM, pullVM, releaseVM, fuzzedVM;
        private static NLog.Logger log = NLog.LogManager.GetCurrentClassLogger();
        public string Response { get; private set; }
        public string FuzzedFileName { get; private set; }
        public byte[] Request { get { return fuzzedVM.Request; } }
        public ulong TestIndex { get { return fuzzedVM.TestIndex; } }
        public DataModel UnFuzzed { get { return fuzzedVM.UnFuzzed; } }
        public DataModel Test { get { return fuzzedVM.Test; } }
        public bool firstPop = true;
        private string _elementName = "";
        public ulong TotalTestCount { get { return fuzzedVM.TotalTestCount; } }
        public List<DMTestController.Elem_And_Mutator> ElementByMutator { get; private set; }

        public enum FuzzItem { ENUMERATE, PULL, RELEASE };

        public wsmanEnumeratePullReleaseVM() { }

        public wsmanEnumeratePullReleaseVM(IViewModel enumerate, IViewModel pull, IViewModel release, FuzzItem fuzzedItem)
        {
            enumerateVM = enumerate;
            pullVM = pull;
            releaseVM = release;
            ElementByMutator = enumerateVM.ElementByMutator;
            FuzzedFileName = enumerateVM.FuzzedFileName;

            enumerateVM.PopTestCase();
            pullVM.PopTestCase();
            releaseVM.PopTestCase();

            switch(fuzzedItem)
            {
                case FuzzItem.ENUMERATE:
                    fuzzedVM = enumerate;
                    break;
                case FuzzItem.PULL:
                    fuzzedVM = pull;
                    break;
                case FuzzItem.RELEASE:
                    fuzzedVM = release;
                    break;
            }

            ArgumentSection config =
            (ArgumentSection)System.Configuration.ConfigurationManager.GetSection(
            "pageAppearanceGroup/pageAppearance");
            _elementName = config.PullEnumerationContextNameTag;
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

            Response = "\n-----------enumerate--------------\n";
            Response += enumerateVM.Run();
            objectId = enumerateVM.GetResponseElementName(tag + "(.*)</(.*)" + tag);
            objectId = rgxOpen.Replace(objectId, "");
            objectId = rgxClose.Replace(objectId, "");

            pullVM.ReplaceByElemName(_elementName, objectId);
            Response += "\n-------------pull-----------------\n";
            Response += pullVM.Run();
            Response += "\n------------release---------------\n";
            releaseVM.ReplaceByElemName(_elementName, objectId);
            Response += releaseVM.Run();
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
            pullVM.reset();
            releaseVM.reset();
            if (changeFuzzItem != -1)
            {
                FuzzItem fuzzItem = (FuzzItem)Enum.ToObject(typeof(FuzzItem), changeFuzzItem);
                switch (fuzzItem)
                {
                    case FuzzItem.ENUMERATE:
                        fuzzedVM = enumerateVM;
                        pullVM.PopTestCase();
                        releaseVM.PopTestCase();
                        break;
                    case FuzzItem.PULL:
                        fuzzedVM = pullVM;
                        enumerateVM.PopTestCase();
                        releaseVM.PopTestCase();
                        break;
                    case FuzzItem.RELEASE:
                        fuzzedVM = releaseVM;
                        enumerateVM.PopTestCase();
                        pullVM.PopTestCase();
                        break;
                    default:
                        throw new Exception("incorrect parameter for reset()");
                }
            }
        }
    }
}
