using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using DataModelTestController;
using Peach.Core;
using Peach.Core.Dom;

namespace DigestHttpFuzzer
{
    class DMTCDigestHttpVM:IViewModel
    {
        public IModel model;
        public string Response { get; private set; }
        public string FuzzedFileName { get; private set; }
        public byte[] Request { get; private set; }
        public ulong TestIndex { get { return (dmtc != null) ? dmtc.TestIndex : 0; } }
        public ulong TotalTestCount { get { return (dmtc != null) ? dmtc.TotalTestCount : 0; } }
        private DMTestController dmtc;
        private DataModel _test;
        public DataModel Test { get { return _test; } }
        public List<DMTestController.Elem_And_Mutator> ElementByMutator { get { return dmtc.fuzzed_element_by_mutator; } }

        public DMTCDigestHttpVM()
        {
        }

        public DMTCDigestHttpVM(IModel _model, string data_model_file, string dmFunction, string DM_Name)
        {
            model = _model;
            dmtc = new DMTestController(data_model_file, DM_Name, 1, DMTestController.TestStrategy.Shuffle);
            _test = null;
            Request = new byte[0];
            FuzzedFileName = dmFunction;
        }

        public bool PopTestCase()
        {
            bool result = false;
            if (dmtc != null && dmtc.TestIndex != dmtc.TotalTestCount)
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
                    Response = "------------Bat Request (400) ------------";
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
            _test = dmtc.OriginalDataModel;
            Request = DMUtils.GetSerializedData(_test);
        }
    }
}
