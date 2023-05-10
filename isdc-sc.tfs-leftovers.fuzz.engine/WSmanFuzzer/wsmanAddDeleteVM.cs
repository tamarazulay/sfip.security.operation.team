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
    class wsmanAddDeleteVM : IViewModel
    {
        private IViewModel _addVM, _deleteVM, _fuzzedVM;
        public int fuzzOrder;
        public string Response { get; private set; }
        public string FuzzedFileName { get { return _fuzzedVM.FuzzedFileName; } }
        public byte[] Request { get { return _fuzzedVM.Request; } }
        public ulong TestIndex { get { return _fuzzedVM.TestIndex; } }
        public DataModel Test { get { return _fuzzedVM.Test; } }
        public DataModel UnFuzzed { get { return _fuzzedVM.UnFuzzed; } }
        public bool firstPop = true;
        public bool secondaryFuzz = false;
        public bool repeatSecondary = false;
        private static NLog.Logger log = NLog.LogManager.GetCurrentClassLogger();
        public ulong TotalTestCount { get { return _fuzzedVM.TotalTestCount; } }
        public List<DMTestController.Elem_And_Mutator> ElementByMutator { get { return _fuzzedVM.ElementByMutator; } }
        public bool deleteAll = false;
        private string _elementName = "";

        public enum FuzzItem { ADD, DELETE };
        private FuzzItem _fuzzItem;

        public wsmanAddDeleteVM() { }

        public wsmanAddDeleteVM(IViewModel addVM, IViewModel deleteVM, FuzzItem fuzzItem, bool delAll = false)
        {
            _addVM = addVM;
            _deleteVM = deleteVM;
            deleteAll = delAll;

            _addVM.PopTestCase();
            _deleteVM.PopTestCase();

            switch(fuzzItem)
            {
                case FuzzItem.ADD:
                    _fuzzedVM = addVM;
                    break;
                case FuzzItem.DELETE:
                    _fuzzedVM = deleteVM;
                    break;
            }
            ArgumentSection config =
(ArgumentSection)System.Configuration.ConfigurationManager.GetSection(
"pageAppearanceGroup/pageAppearance");
            _elementName = config.DeleteAddNameTag;
        }

        public bool PopTestCase()
        {
            if(firstPop)
            {
                firstPop = false;
                return true;
            }
            return _fuzzedVM.PopTestCase();
        }

        /// <summary>
        /// in order for function to work must set name = "InstanceID" in data model -> where name of profile is.
        /// </summary>
        /// <returns></returns>
        public string Run()
        {
            string objectId;
            Response = "\nAdd:\n\n";
            Response += _addVM.Run();
            objectId = getProfileNameFromResponse(_addVM);
            if (objectId != null)
            {
                _deleteVM.ReplaceByElemName(_elementName, objectId);
            }
            Response += "\n\nsecondary:\n\n";
            Response += _deleteVM.Run();
            return Response;
        }

        private string getProfileNameFromResponse(IViewModel vm)
        {
            string objectId = null;
            string tag = "Selector Name=\"InstanceID\">";
            Regex rgxOpen = new Regex(tag), rgxClose = new Regex("</(.*)");

            if (!deleteAll && Response.Contains("Selector Name=\"InstanceID\""))
            {
                objectId = vm.GetResponseElementName(tag + "(.*)</(.*)" + "Selector>");
                objectId = rgxOpen.Replace(objectId, "");
                objectId = rgxClose.Replace(objectId, "");
            }
            return objectId;
        }

        public void SetTestToUnFuzzed()
        {
            _fuzzedVM.SetTestToUnFuzzed();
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
                _fuzzedVM.SkipTo(testNum);
                firstPop = false;
            }
        }

        public void reset(int changeFuzzItem)
        {
            _addVM.reset();
            _deleteVM.reset();
            if (changeFuzzItem != -1)
            {
                FuzzItem fuzzItem = (FuzzItem)Enum.ToObject(typeof(FuzzItem), changeFuzzItem);
                switch (fuzzItem)
                {
                    case FuzzItem.ADD:
                        _fuzzedVM = _addVM;
                        _deleteVM.PopTestCase();
                        break;
                    case FuzzItem.DELETE:
                        _fuzzedVM = _deleteVM;
                        _addVM.PopTestCase();
                        break;
                    default:
                        throw new Exception("incorrect parameter for reset()");
                }
            }
        }
    }
}
