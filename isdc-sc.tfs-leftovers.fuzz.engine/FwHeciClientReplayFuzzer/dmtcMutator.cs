using DataModelTestController;
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;

namespace FwHeciClientReplayFuzzer
{
    class dmtcMutator : ImsgMutator
    {
        protected byte[] original_msg = null;
        static protected Dictionary<byte[], DMTestController> _testCaseControllers = new Dictionary<byte[], DMTestController>();
        protected string xml_filename;
        static protected Dictionary<Object, List<Type>> mutatorsBlackList = new Dictionary<object, List<Type>>();
        static protected List<Type> BlackedMutatorsType = new List<Type>();
        protected string dmName;
        protected DMTestController.Test_Strategy strategy;

        public dmtcMutator(string xml_filename, string dmName = "TheDataModel")
        {

            try
            {
                this.xml_filename = xml_filename;
                this.dmName = dmName;
                this.strategy = DMTestController.Test_Strategy.Sequential;
                //this._TestCaseControler = new DMTestController(xml_filename, dmName, DMTestController.Test_Strategy.Sequential);
            }
            catch (Exception e)
            {
                throw e;
            }
        }

        public byte[] Mutate(byte[] data)
        {
            if (!_testCaseControllers.ContainsKey(data))
            {
                DMTestController cdmtc = new DMTestController(this.xml_filename, this.dmName, data, this.strategy);
                _testCaseControllers[data] = cdmtc;
            }
            var test_case = _testCaseControllers[data].popTestCase();
            if (test_case == null)
                return null; //no more test cases left.

            return test_case.Value.Value;

        }

    }
}
                
                //This is the usage of the "white-list" mutator per element type/name:                
                //you can get the entire list of mutators and disable what ever you would like in the "white-list"
                    //List<Type> mutatorsTypeList = DMUtils.GetAllMutatorTypes();

                //or you can do it manually:
                    //Dictionary<Object, List<Type>> mutatorsWhitelist = new Dictionary<object, List<Type>>();
                    //List<Type> mutatorsList = new List<Type>();

                    //mutatorsList.Add(typeof(NumericalEdgeCaseMutator));
                    //mutatorsList.Add(typeof(NumericalVarianceMutator));

                    //mutatorsWhitelist.Add(typeof(Number), mutatorsList);
                    //or you can add by the element name and not only type:
                    //mutatorsWhitelist.Add("ElementName", mutatorsList);

                    //DM1_TestCaseControler = new DMTestController(myXMLfile, "DM5", DMTestController.Test_Strategy.Sequential, 0, mutatorsWhitelist);

                //you can also use the generate black list API to not include a specific mutation on an element type/name 
                    //BlackedMutatorsType.Add(typeof(DataElementRemoveMutator));
                    //mutatorsBlackList.Add(typeof(Number), BlackedMutatorsType);
                    //mutatorsBlackList = DMUtils.GenerateBlackListMutators(mutatorsBlackList);

                    //DM1_TestCaseControler = new DMTestController(myXMLfile, 
                    //                                             "DM5", 
                    //                                             DMTestController.Test_Strategy.Sequential, 
                    //                                             0, 
            


