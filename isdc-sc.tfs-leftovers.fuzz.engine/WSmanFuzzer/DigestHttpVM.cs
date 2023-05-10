using DataModelTestController;
using Peach.Core;
using Peach.Core.Dom;
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Net;
using System.Text;
using System.Threading.Tasks;
using System.Text.RegularExpressions;

namespace WSmanFuzzer
{
    class DigestHttpVM : IViewModel
    {
        public IModel model;
        public string Response { get; private set; }
        public string FuzzedFileName { get; private set; }
        public byte[] Request { get; private set; }
        public ulong TestIndex { get { return (dmtc != null) ? dmtc.TestIndex : 0; } }
        public ulong TotalTestCount { get { return (dmtc != null) ? dmtc.TotalTestCount : 0; } }
        public DataModel UnFuzzed { get { return unFuzzedTest; } }
        private DMTestController dmtc;
        private DataModel _test, unFuzzedTest;
        public DataModel Test { get { return _test; } }
        public List<DMTestController.Elem_And_Mutator> ElementByMutator { get { return dmtc.fuzzed_element_by_mutator; } }
        private bool firstPop = true;
        public byte[] prevRequest { get; private set; }
        private string _data_model_file, _DM_name;

        public DigestHttpVM()
        {
        }

        public DigestHttpVM(IModel _model, string data_model_file, string dmFunction, string DM_Name)
        {
            model = _model;
            _data_model_file = data_model_file;
            _DM_name = DM_Name;
   
           List<Type> mutatorList = new List<Type>();
           mutatorList.Add(typeof(MutatorsCollection.AluigiFuzz));

        // There are many mutors to choose from. I don't know what each means. I am sure Google will be happy to tell you.
        // It sounded as if you can add a list of Mutators to "mutatorList", but at least by my experience this did NOT 
        // cause them to run back to back. Fuzzing stopped after the tests of the first mutator in the least was finished.

            //  mutatorList.Add(typeof(Peach.Core.Mutators.UnicodeBomMutator));   
            //  mutatorList.Add(typeof(Peach.Core.Mutators.DataElementRemoveMutator));
            //  mutatorList.Add(typeof(Peach.Core.Mutators.DataElementSwapNearNodesMutator));

        // Use this line for "Shuffle" test strategy
            // dmtc = new DMTestController(data_model_file, DM_Name, 1, DMTestController.TestStrategy.Shuffle);

        // Use this line for Sequential test strategy (allows reproduction, since tests follow the same order each time
        // Not that the 3rd parameter in the next line is the seed value. If it is set to 0, then each run will use a different
        // seed, which will create a different sequence of tests. So you want to  use there some number.
        // Note also that the last 4 parameters are optional. If you don't state them, they take a default. 
        // From experience, this will set the mutator to be "AliigiFuzz".
            dmtc = new DMTestController(data_model_file, DM_Name, 1, DMTestController.TestStrategy.Sequincial, null, null, null, mutatorList);
            unFuzzedTest = dmtc.popTestCase();
            _test = null;
            Request = new byte[0];
            FuzzedFileName = dmFunction;
        }

        public bool PopTestCase()
        {
            bool result = false;
            prevRequest = Request;
            if (firstPop && dmtc != null)
            {
                _test = unFuzzedTest;
                Request = DMUtils.GetSerializedData(_test);
                result = true;
                firstPop = false;
            }
            else if (dmtc != null && dmtc.TestIndex != dmtc.TotalTestCount)
            {
                _test = dmtc.popTestCase();
                result = (_test != null) ? true : false;
                Request = (result) ? DMUtils.GetSerializedData(_test) : new byte[0];
            }
            return result;
        }

        public string Run()
        {
            if (model == null || _test == null)
                throw new Exception("Something went wrong....\nEither did not receive model or there are no more test cases");
            Byte[] xmlData = DMUtils.GetSerializedData(_test);
            try
            {
                Response = model.WebServiceCall(xmlData);
                return Response;
            }
            catch (Exception e)
            {
                if (e.ToString().Contains("(400) Bad Request"))
                {
                    Response = "------------Bad Request (400) ------------";
                }
                else if (e.ToString().Contains("(500) Internal Server Error"))
                {
                    Response = "ERROR!!!\n------------Internal Server Error (500) ------------";
                }
                else if (e.ToString().Contains("(503) Server Unavailable"))
                {
                    Response = "ERROR!!!\n------------(503) Server Unavailable ------------";
                }
                else
                {
                    Response = "ERROR!!!\n Unknown error type!!!\n" + string.Format("Faild because: {0}", e.ToString());
                }
                return Response;
            }
        }

        public void SetTestToUnFuzzed()
        {
            _test = unFuzzedTest;
            Request = DMUtils.GetSerializedData(_test);
        }

        public void ReplaceByElemName(string elementName, string replacement)
        {
            var data = _test.find(elementName);
            if (data != null)
            {
                data.DefaultValue = new Variant(replacement);
            }

        }

        public string GetResponseElementName(string regex)
        {
            Regex reg = new Regex(regex);
            return reg.Match(Response).ToString();
        }

        public int CheckRequest()
        {
            int result = 0;
            byte[] unfuzzedRequest = DMUtils.GetSerializedData(unFuzzedTest);
            byte[] unfuzz = unfuzzedRequest.Take(16).ToArray();
            byte[] original = Request.Take(16).ToArray();
            if (!unfuzz.SequenceEqual(original))
            {
                result = 1;
            }
            else if (unfuzzedRequest.SequenceEqual(Request))
            {
                result = 2;
            }
            else if (prevRequest.SequenceEqual(Request))
            {
                result = 3;
            }
            return result;
        }

        public void SkipTo(UInt64 testNum)
        {
            if(dmtc != null && dmtc.TestIndex < testNum && dmtc.TotalTestCount >= testNum)
            {
                dmtc.SkipTo(testNum);
            }
            else
            {
                throw new Exception("Could not preform the skip to.\nAttention: Can only skip forward and not backwards.");
            }
        }

        /// <summary>
        /// reset the fuzzer to start from the beginning.
        /// </summary>
        /// <param name="help">In this case we do not need the help</param>
        public void reset(int help)
        {
            dmtc = new DMTestController(_data_model_file, _DM_name, 1, DMTestController.TestStrategy.Sequincial);
           // firstPop = true;
        }
    }
}
