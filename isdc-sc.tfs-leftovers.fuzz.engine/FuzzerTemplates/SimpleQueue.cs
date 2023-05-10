using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using DataModelTestController;
using System.Collections;
using Peach.Core.Dom;

namespace FuzzerTemplates
{
    public class SimpleQueue
    {
        public int RandomSeed=0;
        private ArrayList dmtcQueue = new ArrayList();
        private string _xmlPath=null;
        private DMTestController.TestStrategy _strategy;
        private Dictionary<Object, List<Type>> _whiteList;
        private int activeQueueIndex = 0 ;
 
        public struct TestInformation
        {
            public string FuzzedDataModelName;
            public List<DMTestController.Elem_And_Mutator> FuzzedElementByMutator;
            public uint QueueTestIndex;
            public uint TestIndex;                     
        };
        public int QueueCount
        {
            get { return dmtcQueue.Count; }
        }


        /// <summary>
        /// Constructor for class
        /// </summary>
        /// <param name="XmlPath">Peach XML file path. Can be null if used in a quick mode fuzzer.</param>
        /// <param name="strategy">User need to give the wanted strategy mode.</param>
        /// <param name="Publisher">What will be the publisher to be used.</param>
        /// <param name="Seed">Seed will let you reproduce the test if needed.</param>
        public SimpleQueue(string XmlPath, DMTestController.TestStrategy Strategy = DMTestController.TestStrategy.Shuffle, int Seed = 0, Dictionary<Object, List<Type>> WhiteList = null)
        {
            _xmlPath = XmlPath;
            _strategy = Strategy;
            _whiteList = WhiteList;

            if (Seed == 0)
            {
                var rnd = new System.Random(DateTime.Now.Millisecond);
                RandomSeed = Seed = rnd.Next();
            }
            else
            {
                RandomSeed = Seed;
            }
        }

        /// <summary>
        /// Learn and crack list of commnads
        /// </summary>
        /// <param name="LearnList">
        /// String 1 Key: File Path to crack
        /// String 2 Value: DataModle name to crack data with
        /// </param>
        public void LearnListOfCommands(Dictionary<string, string> LearnList)
        {
            if( _xmlPath != null)
            {
                foreach (var item in LearnList)
                {
                    dmtcQueue.Add(new DMTestController(_xmlPath, item.Value , RandomSeed , _strategy ,null , item.Key,_whiteList));
                }
            }
            else
            {
                throw new Exception("Can't use this function if you don't give me first XML file path!!!");
            }
        }

        /// <summary>
        /// Learn and crack list of commnads
        /// </summary>
        /// <param name="LearnList">
        /// Buffers to crack
        /// DataModle name to crack data with
        /// </param>
        public void LearnListOfCommands(Dictionary<byte[], string> LearnList)
        {
            if (_xmlPath != null)
            {
                foreach (var item in LearnList)
                {
                    dmtcQueue.Add(new DMTestController(_xmlPath, item.Value, RandomSeed, _strategy, item.Key, null, _whiteList));
                }
            }
            else
            {
                throw new Exception("Can't use this function if you don't give me first XML file path!!!");
            }
        }

        /// <summary>
        /// Learn and crack list of commnads with pre-defined xml for quick mode semi-smart fuzzer
        /// </summary>
        /// <param name="LearnList">List of File Paths</param>
        public void LearnListOfCommands(List<string> FilePaths, DMTestController.FuzzingType FuzzType)
        {
            if (_xmlPath == null)
            {
                foreach (var item in FilePaths)
                {
                    dmtcQueue.Add(new DMTestController(FuzzType, null, item, RandomSeed, _strategy));
                }
            }
            else
            {
                throw new Exception("Can't use this function if you gave me the XML!!!!");
            }
        }

        /// <summary>
        /// Learn and crack list of commnads with pre-defined xml for quick mode semi-smart fuzzer
        /// </summary>
        /// <param name="Buffers">List of binary buffers</param>
        public void LearnListOfCommands(List<byte[]> Buffers, DMTestController.FuzzingType FuzzType)
        {
            if (_xmlPath == null)
            {
                foreach (var item in Buffers)
                {
                    dmtcQueue.Add(new DMTestController(FuzzType, item, null, RandomSeed, _strategy));
                }
            }
            else
            {
                throw new Exception("Can't use this function if you gave me the XML!!!!");
            }
        }

        /// <summary>
        /// Return the list of all commands in order but with a test cases in one of them.
        /// in order to know more details call GetTestInfo for more information.
        /// </summary>
        /// <returns>List of tests</returns>
        public List<byte[]> GetTest()
        {
            List<byte[]> testQueue = new List<byte[]>();
            DataModel test;

            do
            {
                if (activeQueueIndex < dmtcQueue.Count)
                {
                    var dmtc = (DMTestController)dmtcQueue[activeQueueIndex];
                    test = dmtc.popTestCase();

                    if (test == null)
                    {
                        activeQueueIndex++;
                    }
                }
                else
                    return null;
            } while (test == null);


            for (int i = 0; i < dmtcQueue.Count ; i++)
            {
                DMTestController dmtc = (DMTestController)dmtcQueue[i];

                if (i == activeQueueIndex)
                {
                    //we already done a pop test case for this and no need to do it again...
                    testQueue.Add(dmtc.GetSerializedData(test));
                }
                else
                {
                    testQueue.Add(dmtc.GetSerializedData(dmtc.OriginalDataModel));
                }

            }

            return testQueue;
        }

        /// <summary>
        /// Get the next test case from within a command in queue
        /// </summary>
        /// <param name="TestQueue">Queue index</param>
        /// <returns></returns>
        public byte[] GetTestManually(int TestQueue)
        {
            if (TestQueue >= dmtcQueue.Count)
                throw new Exception("End of the Queue! No more tests for you...");

            DMTestController dmtc = (DMTestController)dmtcQueue[TestQueue];

            return dmtc.GetSerializedData(dmtc.popTestCase());
        }

        /// <summary>
        /// Get the next test case from within a command in queue with an option to also reCrack
        /// the data to start with a new base value
        /// </summary>
        /// <param name="TestQueue">Queue index</param>
        /// <param name="DataToReCrack">Buffer to re-Crack to the DataModel</param>
        /// <returns></returns>
        public byte[] GetTestManually(int TestQueue, byte[] DataToReCrack)
        {
            if (TestQueue >= dmtcQueue.Count)
                throw new Exception("End of the Queue! No more tests for you...");

            DMTestController dmtc = (DMTestController)dmtcQueue[TestQueue];

            dmtc.reCrack(DataToReCrack);
            return dmtc.GetSerializedData(dmtc.popTestCase());
        }

        /// <summary>
        /// Return full information about the current generated test case.
        /// </summary>
        public TestInformation GetTestInfo()
        {
            TestInformation tInfo = new TestInformation();
            tInfo.FuzzedDataModelName = ((DMTestController)dmtcQueue[activeQueueIndex]).OriginalDataModel.name;
            tInfo.FuzzedElementByMutator = ((DMTestController)dmtcQueue[activeQueueIndex]).fuzzed_element_by_mutator;
            tInfo.QueueTestIndex = (uint)activeQueueIndex;
            tInfo.TestIndex = (uint)((DMTestController)dmtcQueue[activeQueueIndex]).TestIndex;

            return tInfo;
        }

        /// <summary>
        /// Will return the printable text with all information about the generated test for logging
        /// </summary>
        public string GetPrintableTestInfo()
        {
            TestInformation tInfo = GetTestInfo(); 
            string log="";

            log += "Fuzzing test in queue: " + tInfo.QueueTestIndex + "\n";
            log += "Fuzzed DataModel name: " + tInfo.FuzzedDataModelName + "\n";
            log += "Fuzzed Test Index: " + tInfo.TestIndex + "\n";
            foreach (var item in tInfo.FuzzedElementByMutator)
	        {
                log += "Fuzzing Element: " + item.element_name + "\tWith mutator: " + item.mutator + "\n";
	        }
            
            return log;
        }

        /// <summary>
        /// Jump to wanted test case
        /// </summary>
        /// <param name="FuzzedTest">The index queue of fuzzed test</param>
        /// <param name="TestIndex">The test index of the wanted fuzzed test in queue</param>
        public void SkipTo(uint QueueTestIndex, int TestIndex)
        {
            activeQueueIndex = (int)QueueTestIndex;

            ((DMTestController)dmtcQueue[activeQueueIndex]).SkipTo((uint)TestIndex);
        }

    }
}
