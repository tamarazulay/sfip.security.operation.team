using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using Peach.Core.IO;
using Peach.Core;
using Peach.Core.Dom;
using System.IO;
using System.Reflection;
using Peach.Core.Runtime;
using Peach.Core.Analyzers;
using Peach.Core.Cracker;
using System.Collections;
using System.Text.RegularExpressions;
using System.Threading;

namespace DataModelTestController
{
    public class DMTestController
    {
        #region Peach Internal Core variablers

        class Iterations : List<Tuple<string, Mutator, string>> { }
        IEnumerator<Tuple<string, Mutator, string>> _enumerator = null;
        protected class ElementId
        {
            public ElementId(string InstanceName, string ElementName)
            {
                this.Mutators = new List<Mutator>();
                this.InstanceName = InstanceName;
                this.ElementName = ElementName;
            }

            public List<Mutator> Mutators { get; private set; }
            public string InstanceName { get; private set; }
            public string ElementName { get; private set; }
        }

        Dictionary<string, string> DefinedValues = new Dictionary<string, string>();
        RunConfiguration config = new RunConfiguration();
        Dictionary<string, object> parserArgs = new Dictionary<string, object>();
        Engine e = new Engine(new ConsoleWatcher());
        RunContext context = new RunContext();
        MutationStrategy mutationStrategy;

        Iterations _iterations;
        public Dom dom;

        #endregion

        #region DMTC Internal vars

        string _xmlPath;
        string _dataModelName;
        bool _withExternalXML = false;
        FuzzingType _fuzzingType;
        MethodInfo privateMethod_SeedRandom;
        TestStrategy _strategy;
        uint mutation_itration_index;
        List<ElementPerMutators> list_of_element_and_mutators = new List<ElementPerMutators>();
        int _minVal = 1, _maxVal = -1;
        string _elements_prefix = null;
        List<string> _elements_names = null;
        bool SkipToMode = false;
        System.Random rnd = null;
        private struct ElementPerMutators
        {
            public DataElement data_element;
            public List<Mutator> mutators;

            public ElementPerMutators(DataElement _data, List<Mutator> _mutator)
            {
                data_element = _data;
                mutators = new List<Mutator>(_mutator);
            }
        };
        private Dictionary<Object, List<Type>> _Whitelist = null;
        private bool noMoreTest = false;
        DataModel _origianlDataModel;
        #endregion

        #region DMTC Public vars

        public int RandomSeed = 0;
        public UInt64 TotalTestCount = 0;
        public UInt64 TestIndex = 0;
        public enum TestStrategy
        {
            Sequincial,
            Shuffle,
            Random
        };
        public enum FuzzingType
        {
            Binary = 0,
            BinaryAnalyzer = 1,
            String = 2,
            StringTokenAnalyzer = 3,
            XmlAnalyzer = 4
        };
        public struct Elem_And_Mutator
        {
            public string element_name;
            public string elemet_full_name;
            public string mutator;

            public Elem_And_Mutator(string elem, string full, string mut)
            {
                element_name = elem;
                elemet_full_name = full;
                mutator = mut;

            }
        };
        public List<Elem_And_Mutator> fuzzed_element_by_mutator = new List<Elem_And_Mutator>();
        public DataModel OriginalDataModel
        {
            get { return _origianlDataModel.Clone() as DataModel; }
        }

        #endregion

        #region Public API

        /// <summary>
        /// Constructor for external peach XML loading and gain full control over the test case generation
        /// </summary>
        /// <param name="XmlPath">File path for the Peach XML</param>
        /// <param name="DataModelName">The DataModel name of the wanted test case generation</param>
        /// <param name="Seed">Seed will be generated each run is 0, if diffrent then zero will use given argument</param>
        /// <param name="Strategy">Control the way data generation is done: Sequincial, Shuffle, Random. On Random need to use also RandomeInit function if need better control.</param>
        /// <param name="BufferToCrack">Byte array with data to parse into the wanted DataModel</param>
        /// <param name="FilePathDataToCrack">File path to the data to parse into the wanted DataModel</param>
        /// <param name="WhiteList">List of element type/name and wanted mutators to activate. User can use the Util class to generate BlackList automaticlly</param>
        public DMTestController(string XmlPath, string DataModelName, int Seed = 0, TestStrategy Strategy = TestStrategy.Shuffle,
            byte[] BufferToCrack = null, string FilePathDataToCrack = null,
            Dictionary<Object, List<Type>> WhiteList = null, List<Type> selected_mutators = null)
        {
            _withExternalXML = true;
            _xmlPath = XmlPath;
            _dataModelName = DataModelName;

            initCorePeach(XmlPath, Seed);
            _origianlDataModel = dom.dataModels[DataModelName].Clone() as DataModel;

            byte[] buffer = null;
            if (FilePathDataToCrack != null)
            {
                FileStream fileStream = File.OpenRead(FilePathDataToCrack);

                DataCracker cracker = new DataCracker();
                cracker.CrackData(_origianlDataModel, new BitStream(fileStream));

                using (MemoryStream ms = new MemoryStream())
                {
                    fileStream.Position = 0;
                    fileStream.CopyTo(ms);
                    buffer = ms.ToArray();
                }

                fileStream.Close();
            }
            else if (BufferToCrack != null)
            {
                DataCracker cracker = new DataCracker();
                cracker.CrackData(_origianlDataModel, new BitStream(BufferToCrack));
            }
            //origianlDataModel.evaulateAnalyzers();

            bool check = true;
            if (buffer != null)
            {
                check = validate_first_testcase(buffer, GetSerializedData((_origianlDataModel.Clone() as DataModel).Value));
            }
            else if (BufferToCrack != null)
            {
                check = validate_first_testcase(BufferToCrack, GetSerializedData((_origianlDataModel.Clone() as DataModel).Value));
            }

            //if (check == false)
            //{
            //    StringBuilder builder = new StringBuilder(150);
            //    builder.AppendLine("Fist test generation is diffrent then the given sample file!!!");
            //    builder.AppendFormat("size of the created one is {0} and the size of the original is {1} \n", buffer.Length, GetSerializedData((_origianlDataModel.Clone() as DataModel).Value).Length);
            //    throw new Exception(builder.ToString());
            //}
            GatherMutators(_origianlDataModel, selected_mutators);
            _strategy = Strategy;
            _Whitelist = WhiteList;

        }

        /// <summary>
        /// Construct automatically datamodel with needed elemnt for super fast starting to fuzz a semi-smart fuzzer without the need build an XML
        /// </summary>
        public DMTestController(FuzzingType FuzzingType,
                                byte[] BufferToCrack = null,
                                string FilePathDataToCrack = null,
                                int Seed = 0,
                                TestStrategy Strategy = TestStrategy.Shuffle,
                                List<Type> selected_mutators = null)
        {
            //List<MethodInfo> methods = new List<MethodInfo>();
            //methods.Add(this.GetType().GetMethod("GetBinaryPIT", BindingFlags.Instance | BindingFlags.NonPublic));
            //methods.Add(this.GetType().GetMethod("GetBinaryAnalyzerPIT", BindingFlags.Instance | BindingFlags.NonPublic));
            //methods.Add(this.GetType().GetMethod("GetStringPIT", BindingFlags.Instance | BindingFlags.NonPublic));
            //methods.Add(this.GetType().GetMethod("GetStringAnalyzerPIT", BindingFlags.Instance | BindingFlags.NonPublic));
            //methods.Add(this.GetType().GetMethod("GetXmlAnalyzerPIT", BindingFlags.Instance | BindingFlags.NonPublic));
            //initCorePeach((string)methods[(int)FuzzingType].Invoke(this, null), Seed, true);
            _dataModelName = "TheDataModel";
            string xml = null;
            _fuzzingType = FuzzingType;

            switch (FuzzingType)
            {
                case FuzzingType.Binary:
                    xml = GetBinaryPIT();
                    break;
                case FuzzingType.BinaryAnalyzer:
                    xml = GetBinaryAnalyzerPIT();
                    break;
                case FuzzingType.String:
                    xml = GetStringPIT();
                    break;
                case FuzzingType.StringTokenAnalyzer:
                    xml = GetStringAnalyzerPIT();
                    break;
                case FuzzingType.XmlAnalyzer:
                    xml = GetXmlAnalyzerPIT();
                    break;
            }

            initCorePeach(xml, Seed, true);
            _origianlDataModel = dom.dataModels[_dataModelName].Clone() as DataModel;

            if (FilePathDataToCrack != null)
            {
                FileStream fileStream = File.OpenRead(FilePathDataToCrack);
                DataCracker cracker = new DataCracker();
                cracker.CrackData(_origianlDataModel, new BitStream(fileStream));
                fileStream.Close();
            }
            else if (BufferToCrack != null)
            {
                DataCracker cracker = new DataCracker();
                cracker.CrackData(_origianlDataModel, new BitStream(BufferToCrack));
            }

            //origianlDataModel.evaulateAnalyzers();
            GatherMutators(_origianlDataModel, selected_mutators);
            _strategy = Strategy;

        }

        /// <summary>
        /// Move to next test case and return it. If no more test cases availible return NULL.
        /// </summary>
        /// <returns>Return DataModel with fuzzed test case.</returns>
        public DataModel popTestCase()
        {
            if (noMoreTest)
                return null;


            TestIndex++;

            if (TestIndex == 1)
            {
                return (_origianlDataModel.Clone() as DataModel);
            }
            switch (_strategy)
            {
                case TestStrategy.Sequincial:
                    return popSequential();

                case TestStrategy.Shuffle:
                    return popShuffle();

                case TestStrategy.Random:
                    return popRandom();
            }

            return null;
        }

        /// <summary>
        /// Set custom minimum and maximum range of amount of elemet to mutate at once.
        /// </summary>
        /// <param name="Min">Should be not less then 1</param>
        /// <param name="Max">Should be not more then acctuall existing amount element.</param>
        public void RandomInitRange(int Min, int Max)
        {
            _minVal = Min;
            _maxVal = Max;
        }

        /// <summary>
        /// /// On given a prefix of an element name, the random will be done only on those elements
        /// </summary>
        /// <param name="elements_prefix">Provide the prefix of the element name</param>
        public void RandomInitElementPrefix(string elements_prefix)
        {
            _elements_prefix = elements_prefix;
        }

        /// <summary>
        /// On given a list of elements name the random will be done only on those elements
        /// </summary>
        /// <param name="elements_name">Provide element name / full name</param>
        public void RandomInitElementList(List<string> elements_name)
        {
            _elements_names = new List<string>(elements_name);
        }

        /// <summary>
        /// On given argument, returns the serialized representation of this object.
        /// </summary>
        public byte[] GetSerializedData(DataModel dm)
        {
            return DMUtils.GetSerializedData(dm.Value);
        }

        /// <summary>
        /// On given argument, returns the serialized representation of this object.
        /// </summary>
        public byte[] GetSerializedData(DataElement elem)
        {
            return DMUtils.GetSerializedData(elem.Value);
        }

        /// <summary>
        /// On given argument, returns the serialized representation of this object.
        /// </summary>
        public byte[] GetSerializedData(BitwiseStream value)
        {
            return DMUtils.GetSerializedData(value);
        }

        /// <summary>
        /// Skip to wanted test case. After this a popTest should be invoked to get the acctual test. You can only 
        /// skip forword and never backword!
        /// IMPORTANT: currently skipto only works for sequential pop!!!!!!!!!!!
        /// </summary>
        public void SkipTo(UInt64 TestNumber)
        {
            if (TestNumber == 0 || TestNumber > TotalTestCount)
            {
                return;
            }
            TestNumber--;
            if (TestIndex == 0)
                popTestCase();

            if (_enumerator == null)
            {
                _enumerator = _iterations.GetEnumerator();
                _enumerator.MoveNext();
            }

            UInt64 testCounter = 1;

            while (true)
            {
                testCounter += (uint)_enumerator.Current.Item2.count;

                if (testCounter > TestNumber)
                {
                    testCounter -= (uint)_enumerator.Current.Item2.count;
                    mutation_itration_index = 0;
                    mutationStrategy.Index = (uint)testCounter + 1;
                    privateMethod_SeedRandom.Invoke(mutationStrategy, null);
                    break;
                }

                _enumerator.MoveNext();
            }
            if (_enumerator.Current.Item2.name != "AluigiFuzzMutator")
            {
                if (testCounter < TestIndex)
                {
                    testCounter += TestIndex;
                }
                TestIndex = testCounter;
                while (testCounter < TestNumber)
                {
                    popTestCase();
                    testCounter++;
                }
            }
            else
            {
                TestIndex = TestNumber;
                if (TestNumber != 0)
                {
                    mutation_itration_index = (uint)(TestNumber - testCounter) /*- 1*/;
                }
            }

        }

        /// <summary>
        /// Preform again the cracking to the Original DataModel
        /// </summary>
        /// <param name="BufferToCrack">buffer to crack</param>
        /// <returns>If serialization was equal to the acctual buffer returns true, Else returns false.</returns>
        public bool reCrack(byte[] BufferToCrack)
        {
            _origianlDataModel = dom.dataModels[_dataModelName].Clone() as DataModel;

            DataCracker cracker = new DataCracker();
            cracker.CrackData(_origianlDataModel, new BitStream(BufferToCrack));

            var check = validate_first_testcase(BufferToCrack, GetSerializedData((_origianlDataModel.Clone() as DataModel).Value));

            return check;
        }

        #endregion

        #region Private class Fuctions

        private DataModel popSequential()
        {
            if (_enumerator == null)
            {
                _enumerator = _iterations.GetEnumerator();
                _enumerator.MoveNext();
                mutation_itration_index = 0;
                //invoke the protected sub that initialized the random object
                mutationStrategy.Index = (uint)TestIndex;
                privateMethod_SeedRandom.Invoke(mutationStrategy, null);
            }
            else
            {
                if (_enumerator.Current.Item2.count <= mutation_itration_index)
                {
                    mutation_itration_index = 0;
                    _enumerator.MoveNext();
                    //invoke the protected sub that initialized the random object
                    mutationStrategy.Index = (uint)TestIndex;
                    privateMethod_SeedRandom.Invoke(mutationStrategy, null);
                }
            }

            if (_enumerator.Current == null)
            {
                noMoreTest = true;
                return null;
            }
            //Item1 is the element need to be fuzzed in the DM
            var fullName = _enumerator.Current.Item1;
            //we need to duplicate the obj of TestDM so we will not loose the origianl data!!!
            DataModel dataModel = _origianlDataModel.Clone() as DataModel;
            var dataElement = dataModel.find(fullName);
            var mutator = _enumerator.Current.Item2;

            if (!SkipToMode)
            {
                mutator.mutation = ((uint)mutation_itration_index); //always test index will be 2 and we need to start from 0 the index cound of the mutation
                fuzzed_element_by_mutator.Clear();
                try
                {
                    mutator.sequentialMutation(dataElement);
                    //make sure peach successfully created the data mutation serialized
                    DMUtils.GetSerializedData(dataModel);
                    //Console.WriteLine(  System.Text.Encoding.Default.GetString(DMUtils.GetSerializedData(dataModel)));
                    fuzzed_element_by_mutator.Add(new Elem_And_Mutator(dataElement.name, dataElement.fullName, mutator.name));
                }
                catch (SoftException exp)
                {
                    dataModel = _origianlDataModel.Clone() as DataModel;
                }
                catch (OutOfMemoryException)
                {
                    dataModel = _origianlDataModel.Clone() as DataModel;
                }
            }
            mutation_itration_index++;

            return dataModel;
        }
        private DataModel popShuffle()
        {
            if (_enumerator == null)
            {
                var rng = new Peach.Core.Random((uint)RandomSeed);
                var elements = rng.Shuffle(_iterations.ToArray());
                _iterations.Clear();
                _iterations.AddRange(elements);

                _enumerator = _iterations.GetEnumerator();
                _enumerator.MoveNext();
                mutation_itration_index = 0;

                if (mutationStrategy.Random == null)
                    privateMethod_SeedRandom.Invoke(mutationStrategy, null);

            }

            return popSequential();
        }
        private DataModel popRandom()
        {
            //REMEMBER IN RANDOM NEXT: it's less than MaxValue !!!


            if (rnd == null)
            {
                rnd = new System.Random(RandomSeed);



                if (_elements_prefix != null)
                {
                    for (int i = 0; i < list_of_element_and_mutators.Count; i++)
                    {
                        if (!list_of_element_and_mutators[i].data_element.fullName.Contains(_elements_prefix))
                        {

                            list_of_element_and_mutators.RemoveAt(i);
                            i--;

                        }
                    }
                }
                else if (_elements_names != null)
                {
                    for (int i = 0; i < list_of_element_and_mutators.Count; i++)
                    {
                        if (!_elements_names.Contains(list_of_element_and_mutators[i].data_element.fullName))
                        {

                            list_of_element_and_mutators.RemoveAt(i);
                            i--;
                        }
                    }
                }
            }



            //List<string> marked_chosen_element = new List<string>();  

            if (_maxVal == (-1) || _maxVal > list_of_element_and_mutators.Count)
                _maxVal = list_of_element_and_mutators.Count;

            int rnd_elements = rnd.Next(_minVal, _maxVal + 1);
            DataModel test = _origianlDataModel.Clone() as DataModel;

            //create list with list of numbers to shuffle
            List<int> list_numbers = new List<int>();
            for (int i = 0; i < list_of_element_and_mutators.Count; i++)
            {
                list_numbers.Add(i);
            }

            fuzzed_element_by_mutator.Clear();

            for (int i = 0; i < rnd_elements; i++)
            {
                var index = rnd.Next(0, list_numbers.Count);
                var elem_index = list_numbers[index];

                list_numbers.RemoveAt(index);

                var fullName = list_of_element_and_mutators[elem_index].data_element.fullName;
                var elem = test.find(fullName);

                if (elem != null)
                {
                    var mutator_index = rnd.Next(0, list_of_element_and_mutators[elem_index].mutators.Count);
                    var mutator = list_of_element_and_mutators[elem_index].mutators[mutator_index];


                    if (!SkipToMode)
                    {
                        if (mutationStrategy.Random == null)
                            privateMethod_SeedRandom.Invoke(mutationStrategy, null);

                        try
                        {
                            if (elem is DataModel)
                            {
                                test = _origianlDataModel.Clone() as DataModel;
                                elem = test.find(fullName);
                                fuzzed_element_by_mutator.Clear();

                                //force the for loop to end and the get serialized to to continue and adding the mutator and elements
                                i = rnd_elements;
                            }

                            mutator.randomMutation(elem);
                            DMUtils.GetSerializedData(test);
                            fuzzed_element_by_mutator.Add(new Elem_And_Mutator(elem.name, elem.fullName, mutator.name));
                        }
                        catch (SoftException exp)
                        {
                            fuzzed_element_by_mutator.Clear();
                            test = _origianlDataModel.Clone() as DataModel;
                            break;
                        }
                        catch (OutOfMemoryException)
                        {
                            fuzzed_element_by_mutator.Clear();
                            test = _origianlDataModel.Clone() as DataModel;
                            break;
                        }
                    }
                }
            }

            return test;
        }
        private bool validate_first_testcase(byte[] arg1, byte[] arg2)
        {
            return StructuralComparisons.StructuralEqualityComparer.Equals(arg1, arg2);
        }

        private void initCorePeach(string xmlPath, int seed, bool UseMemoryStream = false)
        {
            if (seed == 0)
            {
                var rnd = new System.Random(DateTime.Now.Millisecond);
                RandomSeed = seed = rnd.Next();
            }
            else RandomSeed = seed;

            config.debug = 0;
            config.pitFile = xmlPath;
            AddNewDefine("Peach.Cwd=" + Environment.CurrentDirectory);
            AddNewDefine("Peach.Pwd=" + Path.GetDirectoryName(Assembly.GetCallingAssembly().Location));
            parserArgs[PitParser.DEFINED_VALUES] = DefinedValues;
            context.engine = e;
            context.config = config;
            if (UseMemoryStream == false)
            {
                dom = Analyzer.defaultParser.asParser(parserArgs, xmlPath);
            }
            else
            {
                PitParser parser = new PitParser();
                dom = parser.asParser(null, new MemoryStream(System.Text.ASCIIEncoding.ASCII.GetBytes(xmlPath)));
            }
            context.dom = dom;
            Thread.Sleep(1000);
            context.test = dom.tests[0];
            mutationStrategy = new Peach.Core.MutationStrategies.Sequential(null);//dom.tests[0].strategy;

            //seed!!!
            //inorder to all the mutators to get the seed in the init we need to deliver the seed!
            context.config.randomSeed = (uint)seed;
            mutationStrategy.Initialize(context, e);
            mutationStrategy.Context.config.randomSeed = (uint)seed;
            dom.context = context;

            //MY HACK WITH REFLECTION
            privateMethod_SeedRandom = mutationStrategy.GetType().GetMethod("SeedRandom", BindingFlags.Instance | BindingFlags.NonPublic);
            if (privateMethod_SeedRandom == null)
                throw new Exception("Can't do privateMethod_SeedRandom refection...");
            //END HACK
        }
        private void GatherMutators(DataModel dm, List<Type> selected_mutators = null)
        {
            List<Type> _mutators = new List<Type>();
            _mutators.AddRange(EnumerateValidMutators());
            _iterations = new Iterations();

            if (null != selected_mutators)
            {
                _mutators = _mutators.FindAll(m => selected_mutators.Contains(m));
                if (_mutators.Count != selected_mutators.Count)
                {
                    throw new Exception("Some selected mutators not found");
                }
            }


            List<DataElement> allElements = new List<DataElement>();
            RecursevlyGetElements(dm, allElements);

            ElementPerMutators elem_per_mutators;
            elem_per_mutators.mutators = new List<Mutator>();

            foreach (DataElement elem in allElements)
            {
                var elementName = elem.fullName;
                // HOOK FOR ITEM 
                elem_per_mutators.data_element = elem;
                //END HOOK                
                foreach (Type t in _mutators)
                {
                    // can add specific mutators here
                    if (SupportedDataElement(t, elem) && checkWhiteList(elem, t))
                    {
                        var mutator = GetMutatorInstance(t, elem);

                        // HOOK FOR MUTATOR LIST
                        elem_per_mutators.mutators.Add(mutator);
                        //END HOOK
                        _iterations.Add(new Tuple<string, Mutator, string>(elementName, mutator, dm.name));
                        TotalTestCount += (uint)mutator.count;
                    }
                }
                // HOOK FOR MUTATOR AND ELEMENT LIST GENERATION
                if (elem_per_mutators.mutators.Count > 0)
                {
                    var xxx = new ElementPerMutators(elem_per_mutators.data_element, new List<Mutator>(elem_per_mutators.mutators));
                    list_of_element_and_mutators.Add(xxx);
                    elem_per_mutators.mutators.Clear(); // clear it so the count will be 0 each time in the "foreach" unless there is really data.
                }
                //END HOOK
            }

            //add one more for the good test case in the start
            TotalTestCount++;
        }
        private bool checkWhiteList(DataElement elem, Type t)
        {
            //todo: ?check if 't' is a mutator

            //meaning, there is no mutatorsWhitelist...
            if (null == _Whitelist)
            {
                return true;
            }

            try
            {
                //if the elements name is in the list, compare against its whitelist
                if (_Whitelist.ContainsKey(elem.name))
                {
                    return _Whitelist[elem.name].Contains(t);
                }
                //if the element itself is there, compare its whitelist.
                else if (_Whitelist.ContainsKey(elem.GetType()))
                {
                    return _Whitelist[elem.GetType()].Contains(t);
                }
                else
                    return true;
            }
            catch
            {
                //instead of crashing when the key wasn't found due to an error of the user sending not a string or not a Peach element type
                //we will ignor the user and will continue like nothing happened.
                return true;
            }
        }
        private void RecursevlyGetElements(DataElementContainer d, List<DataElement> all)
        {
            all.Add(d);

            foreach (DataElement elem in d)
            {
                var cont = elem as DataElementContainer;

                if (cont != null)
                    RecursevlyGetElements(cont, all);
                else
                    all.Add(elem);
            }
        }
        private IEnumerable<Type> EnumerateValidMutators()
        {
            if (context.test == null)
                throw new ArgumentException("Error, _context.test == null");

            Func<Type, MutatorAttribute, bool> predicate = delegate (Type type, MutatorAttribute attr)
            {
                if (context.test.includedMutators.Count > 0 && !context.test.includedMutators.Contains(type.Name))
                    return false;

                if (context.test.excludedMutators.Count > 0 && context.test.excludedMutators.Contains(type.Name))
                    return false;

                return true;
            };
            var ret = new List<Type>(ClassLoader.GetAllTypesByAttribute(predicate));

            // Different environments enumerate the mutators in different orders.
            // To ensure mutation strategies run mutators in the same order everywhere
            // we have to have a well defined order.
            ret.Sort(new Comparison<Type>(CompareMutator));
            return ret;
        }
        private int CompareMutator(Type lhs, Type rhs)
        {
            return string.Compare(lhs.Name, rhs.Name, StringComparison.Ordinal);
        }
        private bool SupportedDataElement(Type mutator, DataElement elem)
        {
            MethodInfo supportedDataElement = mutator.GetMethod("supportedDataElement", BindingFlags.Public | BindingFlags.Static | BindingFlags.FlattenHierarchy);

            object[] args = new object[1];
            args[0] = elem;

            return (bool)supportedDataElement.Invoke(null, args);
        }
        private Mutator GetMutatorInstance(Type t, DataElement obj)
        {
            try
            {
                Mutator mutator = (Mutator)t.GetConstructor(new Type[] { typeof(DataElement) }).Invoke(new object[] { obj });
                mutator.context = mutationStrategy;
                return mutator;
            }
            catch (TargetInvocationException ex)
            {
                if (ex.InnerException != null)
                    throw ex.InnerException;
                else
                    throw;
            }
        }

        private string GetBinaryPIT()
        {
            string xml = @"<?xml version=""1.0"" encoding=""utf-8""?>
                            <Peach>
	                            <DataModel name=""TheDataModel"">
		                            <Blob/>
	                            </DataModel>

	                            <StateModel name=""State"" initialState=""State1"" >
		                            <State name=""State1""  >
			                            <Action type=""output"" >
				                            <DataModel ref=""TheDataModel""/>
			                            </Action>
		                            </State>
	                            </StateModel>

	                            <Test name=""Default"">
		                            <StateModel ref=""State""/>
		                            <Strategy class=""Sequential"" />
		                            <Publisher class=""Console"" />
	                            </Test>
                            </Peach>";
            return xml;
        }
        private string GetBinaryAnalyzerPIT()
        {
            string xml = @"<?xml version=""1.0"" encoding=""utf-8""?>
                            <Peach>
	                            <DataModel name=""TheDataModel"">
		                            <Blob>
			                            <Analyzer class=""Binary"" />
                                    </Blob>
	                            </DataModel>

	                            <StateModel name=""State"" initialState=""State1"" >
		                            <State name=""State1""  >
			                            <Action type=""output"" >
				                            <DataModel ref=""TheDataModel""/>
			                            </Action>
		                            </State>
	                            </StateModel>

	                            <Test name=""Default"">
		                            <StateModel ref=""State""/>
		                            <Strategy class=""Sequential"" />
		                            <Publisher class=""Console"" />
	                            </Test>
                            </Peach>";

            return xml;
        }
        private string GetStringPIT()
        {
            string xml = @"<?xml version=""1.0"" encoding=""utf-8""?>
                            <Peach>
	                            <DataModel name=""TheDataModel"">
                                    <String/>
	                            </DataModel>

	                            <StateModel name=""State"" initialState=""State1"" >
		                            <State name=""State1""  >
			                            <Action type=""output"" >
				                            <DataModel ref=""TheDataModel""/>
			                            </Action>
		                            </State>
	                            </StateModel>

	                            <Test name=""Default"">
		                            <StateModel ref=""State""/>
		                            <Strategy class=""Sequential"" />
		                            <Publisher class=""Console"" />
	                            </Test>
                            </Peach>";

            return xml;
        }
        private string GetStringAnalyzerPIT()
        {
            string xml = @"<?xml version=""1.0"" encoding=""utf-8""?>
                            <Peach>
	                            <DataModel name=""TheDataModel"">
		                            <String>
                                        <Analyzer class=""StringToken"" />
                                    </String>
	                            </DataModel>

	                            <StateModel name=""State"" initialState=""State1"" >
		                            <State name=""State1""  >
			                            <Action type=""output"" >
				                            <DataModel ref=""TheDataModel""/>
			                            </Action>
		                            </State>
	                            </StateModel>

	                            <Test name=""Default"">
		                            <StateModel ref=""State""/>
		                            <Strategy class=""Sequential"" />
		                            <Publisher class=""Console"" />
	                            </Test>
                            </Peach>";
            return xml;
        }
        private string GetXmlAnalyzerPIT()
        {
            string xml = @"<?xml version=""1.0"" encoding=""utf-8""?>
                            <Peach>
	                            <DataModel name=""TheDataModel"">
		                            <String>
                                        <Analyzer class=""Xml"" />
                                    </String>
	                            </DataModel>

	                            <StateModel name=""State"" initialState=""State1"" >
		                            <State name=""State1""  >
			                            <Action type=""output"" >
				                            <DataModel ref=""TheDataModel""/>
			                            </Action>
		                            </State>
	                            </StateModel>

	                            <Test name=""Default"">
		                            <StateModel ref=""State""/>
		                            <Strategy class=""Sequential"" />
		                            <Publisher class=""Console"" />
	                            </Test>
                            </Peach>";

            return xml;
        }

        #endregion

        #region Peach Internal Utils

        private BitwiseStream PadBits(BitwiseStream data)
        {
            long lengthBits = data.LengthBits;

            int extra = 8 - (int)(lengthBits % 8);
            if (extra != 8)
            {
                BitStreamList lst = new BitStreamList();
                lst.Add(data);

                BitStream pad = new BitStream();
                pad.WriteBits(0, extra);
                lst.Add(pad);
                lengthBits += extra;

                data = lst;
            }

            return data;
        }
        private void AddNewDefine(string value)
        {
            if (value.IndexOf("=") < 0)
                throw new PeachException("Error, defined values supplied via -D/--define must have an equals sign providing a key-pair set.");

            var kv = value.Split('=');
            DefinedValues[kv[0]] = kv[1];
        }

        #endregion
    }

    public static class DMUtils
    {
        private static Regex regex = new Regex(@"(_\d+)$", RegexOptions.Compiled | RegexOptions.CultureInvariant);

        #region Public API

        public static System.Xml.XmlDocument getDMAsxml(DataModel dm, bool addElementAttribute = true)
        {
            if (dm == null)
                throw new Exception("provided Data model is null, can't create xml");

            System.Xml.XmlDocument res = new System.Xml.XmlDocument();
            System.Xml.XmlNode rootNode = res.CreateElement(dm.getRoot().name);
            getAsXml((DataElementContainer)dm, res, rootNode, addElementAttribute);

            res.AppendChild(rootNode);

            return res;
        }



        /// <summary>
        /// Get a list of all availible mutators
        /// </summary>
        public static List<Type> GetAllMutatorTypes()
        {
            List<Type> mutators = new List<Type>();
            Assembly a = Assembly.Load("Peach.Core");

            foreach (Type t in a.GetExportedTypes())
            {
                foreach (object attrib in t.GetCustomAttributes(true))
                {
                    if (attrib is MutatorAttribute)
                    {
                        mutators.Add(t);
                    }
                }
            }

            a = Assembly.Load("MutatorsCollection");

            foreach (Type t in a.GetExportedTypes())
            {
                foreach (object attrib in t.GetCustomAttributes(true))
                {
                    if (attrib is MutatorAttribute)
                    {
                        mutators.Add(t);
                    }
                }
            }

            return mutators;
        }

        /// <summary>
        /// On given a list of element type/name and a mutator list to be disabiled, will generate a whitelist object structure.
        /// </summary>
        public static Dictionary<Object, List<Type>> GenerateBlackListMutators(Dictionary<Object, List<Type>> BlackListedElementMutations)
        {
            List<Type> mutatorsList = new List<Type>();

            foreach (var item in BlackListedElementMutations)
            {
                mutatorsList = GetAllMutatorTypes();

                for (int x = 0; x < item.Value.Count; x++)
                {
                    try
                    {
                        mutatorsList.Remove(item.Value[x]);
                    }
                    catch { }
                }

                item.Value.Clear();
                item.Value.AddRange(mutatorsList);
            }

            return BlackListedElementMutations;
        }

        /// <summary>
        /// On given argument, returns the serialized representation of this object.
        /// </summary>
        public static byte[] GetSerializedData(DataModel dm)
        {
            return GetSerializedData(dm.Value);
        }

        /// <summary>
        /// On given argument, returns the serialized representation of this object.
        /// </summary>
        public static byte[] GetSerializedData(DataElement elem)
        {
            return GetSerializedData(elem.Value);
        }

        /// <summary>
        /// On given argument, returns the serialized representation of this object.
        /// </summary>
        public static byte[] GetSerializedData(BitwiseStream value)
        {
            BitwiseStream data = PadBits(value);
            data.Position = 0;

            byte[] raw_test;
            using (var streamReader = new MemoryStream())
            {
                ((Stream)data).CopyTo(streamReader);
                raw_test = streamReader.ToArray();
                data.Position = 0;
            }

            return raw_test;
        }


        public static string MyprettyPrint(DataElementContainer dm, StringBuilder sb = null, int indent = 0)
        {
            if (sb == null)
                sb = new StringBuilder();

            stringPrintLineWithIndent(sb, dm.name + ": " + dm.GetType().Name, indent);

            foreach (DataElement child in dm)
            {
                if (child is DataElementContainer)
                {
                    //stringPrintLineWithIndent(sb, child.name + ": " + child.GetType().Name, indent);
                    MyprettyPrint((DataElementContainer)child, sb, indent + 1);
                }
                else
                {
                    stringPrintLineWithIndent(sb, child.name + ": " + child.GetType().Name, indent);
                }
            }

            return sb.ToString();
        }

        private static void stringPrintLineWithIndent(StringBuilder sb, string line, int indent)
        {
            for (int i = 0; i < indent; i++)
                sb.Append(' ');

            sb.Append(line);
            sb.Append("\n");
        }

        /// <summary>
        /// Will print the entire DataModel element tree with it's original value and
        /// the mutated value and the compare will be done according to the FullCompare arg.
        /// </summary>
        /// <param name="Original">The Original DataModel without changes</param>
        /// <param name="TestCase">The Mutated test case</param>
        /// <param name="FullCompare">If true, will compare each byte (takes a lot longer). If false, will just print the complete line (faster)</param>             
        static public string PrintColoredDiff(List<DataModelTestController.DMTestController.Elem_And_Mutator> fuzzed, DataModel Original, DataModel TestCase, bool FullCompare = true, bool OnlyReturnString = false)
        {
            List<Tuple<string, string>> original_DM_Tree = new List<Tuple<string, string>>();
            List<Tuple<string, string>> testCase_DM_Tree = new List<Tuple<string, string>>();

            DataModelFullTreeBuilder(fuzzed, Original, original_DM_Tree);
            DataModelFullTreeBuilder(fuzzed, TestCase, testCase_DM_Tree);

            FixIfDataModelLevelFuzzerActivated(original_DM_Tree, testCase_DM_Tree);

            buildedPrint.Clear();
            CompareAndPrintColoredDiff(original_DM_Tree, testCase_DM_Tree, FullCompare, OnlyReturnString);

            return buildedPrint.ToString();
        }

        /// <summary>
        /// Will print the full hex dump of a compared DataModel with a mutated DataModel.
        /// Tthe mutated value will be printed and compared according to the FullCompare arg.
        /// </summary>
        /// <param name="Original">The Original DataModel without changes</param>
        /// <param name="TestCase">The Mutated test case</param>
        /// <param name="FullCompare">If true, will compare each byte (takes a lot longer). If false, will just print the complete line (faster)</param>
        static public void PrintColoredHexDiff(List<DataModelTestController.DMTestController.Elem_And_Mutator> fuzzed, DataModel Original, DataModel TestCase, bool FullCompare = true)
        {
            List<Tuple<string, string>> original_DM_Tree = new List<Tuple<string, string>>();
            List<Tuple<string, string>> testCase_DM_Tree = new List<Tuple<string, string>>();

            DataModelFullTreeBuilder(fuzzed, Original, original_DM_Tree);
            DataModelFullTreeBuilder(fuzzed, TestCase, testCase_DM_Tree);

            FixIfDataModelLevelFuzzerActivated(original_DM_Tree, testCase_DM_Tree);

            //since Hexdump compare can be made in the data model level no need to build all 
            //so removing all elements and leaving only the DataModel serialization.
            //original_DM_Tree.RemoveRange(1, original_DM_Tree.Count - 1);
            //testCase_DM_Tree.RemoveRange(1, testCase_DM_Tree.Count - 1);

            buildedPrint.Clear();
            CompareAndPrintColoredHexDiff(original_DM_Tree, testCase_DM_Tree, FullCompare);
        }

        /// <summary>
        /// Will return a string with represantation in Hex dump of given data
        /// </summary>
        public static string HexDump(byte[] bytes, int bytesPerLine = 16)
        {
            if (bytes == null) return "<null>";
            int bytesLength = bytes.Length;

            char[] HexChars = "0123456789ABCDEF".ToCharArray();

            int firstHexColumn =
                  8                   // 8 characters for the address
                + 3;                  // 3 spaces

            int firstCharColumn = firstHexColumn
                + bytesPerLine * 3       // - 2 digit for the hexadecimal value and 1 space
                + (bytesPerLine - 1) / 8 // - 1 extra space every 8 characters from the 9th
                + 2;                  // 2 spaces 

            int lineLength = firstCharColumn
                + bytesPerLine           // - characters to show the ascii value
                + Environment.NewLine.Length; // Carriage return and line feed (should normally be 2)

            char[] line = (new System.String(' ', lineLength - 2) + Environment.NewLine).ToCharArray();
            int expectedLines = (bytesLength + bytesPerLine - 1) / bytesPerLine;
            StringBuilder result = new StringBuilder(expectedLines * lineLength);

            for (int i = 0; i < bytesLength; i += bytesPerLine)
            {
                line[0] = HexChars[(i >> 28) & 0xF];
                line[1] = HexChars[(i >> 24) & 0xF];
                line[2] = HexChars[(i >> 20) & 0xF];
                line[3] = HexChars[(i >> 16) & 0xF];
                line[4] = HexChars[(i >> 12) & 0xF];
                line[5] = HexChars[(i >> 8) & 0xF];
                line[6] = HexChars[(i >> 4) & 0xF];
                line[7] = HexChars[(i >> 0) & 0xF];

                int hexColumn = firstHexColumn;
                int charColumn = firstCharColumn;

                for (int j = 0; j < bytesPerLine; j++)
                {
                    if (j > 0 && (j & 7) == 0) hexColumn++;
                    if (i + j >= bytesLength)
                    {
                        line[hexColumn] = ' ';
                        line[hexColumn + 1] = ' ';
                        line[charColumn] = ' ';
                    }
                    else
                    {
                        byte b = bytes[i + j];
                        line[hexColumn] = HexChars[(b >> 4) & 0xF];
                        line[hexColumn + 1] = HexChars[b & 0xF];
                        line[charColumn] = (b < 32 ? '·' : (char)b);
                    }
                    hexColumn += 3;
                    charColumn++;
                }
                result.Append(line);
            }
            return result.ToString();
        }

        #endregion

        #region Private Functions

        private static void getAsXml(DataElementContainer dm, System.Xml.XmlDocument xmlDoc, System.Xml.XmlNode node, bool addElementAttribute = false)
        {
            foreach (DataElement child in dm)
            {
                if (child is DataElementContainer)
                {
                    if (child.GetType().Name.Equals("DataModel") || child.GetType().Name.Equals("Block") || child.GetType().Name.Equals("Flags"))
                    {
                        string newNodeName = child.name.Trim(new char[] { '\0', ' ' });


                        if (child.parent is Peach.Core.Dom.Array)
                        {
                            Match m = regex.Match(newNodeName);
                            if (!m.Success)
                            {
                                newNodeName = newNodeName + "_0";
                            }
                        }


                        System.Xml.XmlNode newNode = xmlDoc.CreateElement(newNodeName);
                        if (addElementAttribute)
                        {
                            System.Xml.XmlAttribute newNodeAttr = xmlDoc.CreateAttribute("type");
                            newNodeAttr.Value = child.GetType().Name;
                            newNode.Attributes.Append(newNodeAttr);
                        }
                        node.AppendChild(newNode);


                        getAsXml((DataElementContainer)child, xmlDoc, newNode);
                    }
                    else
                        getAsXml((DataElementContainer)child, xmlDoc, node);
                }
                else
                {
                    System.Xml.XmlNode newLeaf = xmlDoc.CreateElement(child.name.Trim(new char[] { '\0', ' ' }));

                    if (child.GetType() == typeof(Peach.Core.Dom.Number))
                    {
                        //(Peach.Core.Dom.Number)child.valuet
                        newLeaf.InnerText = toHexString(child.InternalValue.ToString());
                    }
                    else if (child.GetType() == typeof(Peach.Core.Dom.Blob))
                        newLeaf.InnerText = PureHexDump(GetSerializedData(child.Value));
                    else// (child.GetType() == typeof(Peach.Core.Dom.String))
                        newLeaf.InnerText = child.InternalValue.ToString().Trim(new char[] { '\0', ' ' });

                    if (child.isMutable)
                    {
                        System.Xml.XmlAttribute leafAttr = xmlDoc.CreateAttribute("show");
                        leafAttr.Value = "true";
                        newLeaf.Attributes.Append(leafAttr);
                    }

                    if (addElementAttribute)
                    {
                        System.Xml.XmlAttribute leafAttr = xmlDoc.CreateAttribute("type");
                        leafAttr.Value = child.GetType().Name;
                        newLeaf.Attributes.Append(leafAttr);
                    }
                    node.AppendChild(newLeaf);
                }
            }
        }

        private static string toHexString(string p)
        {
            long number = long.Parse(p);
            string hex = number.ToString("x");
            return "0x" + hex;
        }

        static private StringBuilder buildedPrint = new StringBuilder();
        static private void CompareAndPrintColoredDiff(List<Tuple<string, string>> original,
                                 List<Tuple<string, string>> changed,
                                 bool FullCompare = true,
                                 bool OnlyReturnString = false,
                                 ConsoleColor Same = ConsoleColor.Green,
                                 ConsoleColor Diffrent = ConsoleColor.Red,
                                 bool LimitedPrint = false,
                                 int AmountOfBytesToShow = 48)
        {
            Align16ByteCounter = 0;
            int counter;
            if (original.Count > changed.Count)
                counter = original.Count;
            else
                counter = changed.Count;

            int originalIndex = 0;
            int changedIndex = 0;
            int maxPerLine = 0;
            int lineCounter = 0;

            for (int i = 0; i < counter; i++)
            {
                Align16ByteCounter = 0;
                //full name
                if (changed.Count > changedIndex && original.Count > originalIndex && original[originalIndex].Item1 == changed[changedIndex].Item1)
                {
                    AppendToLog(original[originalIndex].Item1 + ": \n", OnlyReturnString);

                    //data
                    if (original[originalIndex].Item2 == changed[changedIndex].Item2)
                    {
                        AppendToLog("\tOriginal: \n", OnlyReturnString);
                        colorPrint(original[originalIndex].Item2, Same, false, true, OnlyReturnString);
                    }
                    else
                    {
                        AppendToLog("\tOriginal: \n", OnlyReturnString);
                        colorPrint(original[originalIndex].Item2, Same, false, true, OnlyReturnString);
                        Align16ByteCounter = 0;
                        AppendToLog("\n\tMutated : \n", OnlyReturnString);
                        if (!FullCompare)
                            colorPrint(changed[changedIndex].Item2, Diffrent, false, true, OnlyReturnString);
                        else
                            comparedColoredPrint(original[originalIndex].Item2, changed[changedIndex].Item2, Same, Diffrent, false, true, OnlyReturnString);
                    }

                    originalIndex++;
                    changedIndex++;
                }
                else
                {
                    //element removed
                    if (original.Count > changed.Count)
                    {
                        colorPrint("Missing: ", Diffrent, true, false, OnlyReturnString);
                        colorPrint(original[originalIndex].Item1, Diffrent, false, false, OnlyReturnString);


                        AppendToLog("\n\tOriginal: \n", OnlyReturnString);
                        Align16ByteCounter = 0;
                        colorPrint(original[originalIndex].Item2, Same, false, true, OnlyReturnString);

                        AppendToLog("\n\tMutated : ", OnlyReturnString);
                        colorPrint("N/A", Diffrent, true, false, OnlyReturnString);

                        originalIndex++;
                    }
                    //element duplicaed or swaped
                    else if (original.Count <= changed.Count)
                    {
                        colorPrint(changed[changedIndex].Item1, Diffrent, false, false, OnlyReturnString);


                        //duplicated
                        if (original.Count < changed.Count)
                        {
                            //AppendToLog("\n\tOriginal: \n", OnlyReturnString);
                            //Align16ByteCounter = 0;
                            //colorPrint(original[originalIndex - 1].Item2, Diffrent, false, true, OnlyReturnString);

                            //useless check ... but to be safe.. 
                            AppendToLog("\n\tMutated : \n", OnlyReturnString);
                            Align16ByteCounter = 0;
                            if (original[originalIndex - 1].Item2 != changed[changedIndex].Item2)
                            {
                                if (!FullCompare)
                                    colorPrint(changed[changedIndex].Item2, Diffrent, false, true, OnlyReturnString);
                                else
                                    comparedColoredPrint(original[originalIndex - 1].Item2, changed[changedIndex].Item2, Same, Diffrent, false, true, OnlyReturnString);
                            }
                            else
                            {
                                colorPrint(changed[changedIndex].Item2, Diffrent, false, true, OnlyReturnString);
                            }
                        }
                        //swaped
                        if (original.Count == changed.Count)
                        {
                            AppendToLog("\n\tOriginal: \n", OnlyReturnString);
                            Align16ByteCounter = 0;
                            colorPrint(original[originalIndex].Item2, Same, false, true, OnlyReturnString);
                            AppendToLog("\n\tMutated : ", OnlyReturnString);
                            Align16ByteCounter = 0;
                            if (!FullCompare)
                                colorPrint(changed[changedIndex].Item2, Diffrent, false, true, OnlyReturnString);
                            else
                                comparedColoredPrint(original[originalIndex].Item2, changed[changedIndex].Item2, Same, Diffrent, false, true, OnlyReturnString);
                        }


                        if (original.Count == changed.Count)
                            originalIndex++;

                        changedIndex++;

                    }
                }
                AppendToLog("\n", OnlyReturnString);
            }

        }


        static private string AppendToLog(string str, bool OnlyReturnString = false)
        {
            buildedPrint.Append(str);
            if (!OnlyReturnString)
                Console.Write(str);
            return str;
        }

        static private int Align16ByteCounter = 0;
        static private void CompareAndPrintColoredHexDiff(List<Tuple<string, string>> original,
                         List<Tuple<string, string>> changed,
                         bool FullCompare = true,
                         ConsoleColor Same = ConsoleColor.Green,
                         ConsoleColor Diffrent = ConsoleColor.Red,
                         bool LimitedPrint = false,
                         int AmountOfLines = 48)
        {
            Align16ByteCounter = 0;
            int counter;
            if (original.Count > changed.Count)
                counter = original.Count;
            else
                counter = changed.Count;

            int originalIndex = 0;
            int changedIndex = 0;
            //int maxPerLine = 0;
            //int lineCounter = 0;

            for (int i = 0; i < counter; i++)
            {
                //full name
                if (changed.Count > changedIndex && original.Count > originalIndex && original[originalIndex].Item1 == changed[changedIndex].Item1)
                {
                    //data
                    if (original[originalIndex].Item2 == changed[changedIndex].Item2)
                    {
                        colorPrint(original[originalIndex].Item2, Same, false, true);
                    }
                    else if (changed[changedIndex].Item2 == "")
                    {
                        var temp = Console.BackgroundColor;
                        Console.BackgroundColor = ConsoleColor.Yellow;
                        colorPrint("NA", ConsoleColor.Red, false);
                        Console.BackgroundColor = temp;
                    }
                    else
                    {
                        if (!FullCompare)
                            colorPrint(changed[changedIndex].Item2, Diffrent, false, true);
                        else
                            comparedColoredPrint(original[originalIndex].Item2, changed[changedIndex].Item2, Same, Diffrent, false, true);
                    }

                    originalIndex++;
                    changedIndex++;
                }
                else
                {
                    //element removed
                    if (original.Count > changed.Count)
                    {
                        var temp = Console.BackgroundColor;
                        Console.BackgroundColor = ConsoleColor.Yellow;
                        colorPrint("NA", ConsoleColor.Red, false);
                        Console.BackgroundColor = temp;

                        originalIndex++;
                    }
                    //element duplicaed or swaped
                    else if (original.Count <= changed.Count)
                    {
                        //duplicated
                        if (original.Count < changed.Count)
                        {
                            colorPrint(changed[changedIndex].Item2, Diffrent, false, true);
                        }
                        //swaped
                        if (original.Count == changed.Count)
                        {
                            if (!FullCompare)
                                colorPrint(changed[changedIndex].Item2, Diffrent);
                            else
                                comparedColoredPrint(original[originalIndex].Item2, changed[changedIndex].Item2, Same, Diffrent, false, true);
                        }


                        if (original.Count == changed.Count)
                            originalIndex++;

                        changedIndex++;
                    }
                }
            }
            Console.WriteLine();
        }


        static private void DataModelFullTreeBuilder(List<DataModelTestController.DMTestController.Elem_And_Mutator> fuzzed, DataElementContainer DataModle, List<Tuple<string, string>> ListDataModleInfo)
        {
            if (ListDataModleInfo.Count == 0)
                ListDataModleInfo.Add(new Tuple<string, string>(DataModle.name, PureHexDump(DMUtils.GetSerializedData(DataModle))));

            foreach (DataElement child in DataModle)
            {
                if (child is DataElementContainer)
                {
                    if (fuzzed.Count > 0 && child.fullName == fuzzed[0].elemet_full_name)
                        ListDataModleInfo.Add(new Tuple<string, string>(child.name, PureHexDump(DMUtils.GetSerializedData(child))));
                    else
                        DataModelFullTreeBuilder(fuzzed, ((DataElementContainer)child), ListDataModleInfo);
                }
                else
                {
                    ListDataModleInfo.Add(new Tuple<string, string>(child.name, PureHexDump(DMUtils.GetSerializedData(child))));
                }
            }
        }

        static private void FixIfDataModelLevelFuzzerActivated(List<Tuple<string, string>> Original, List<Tuple<string, string>> Changed)
        {
            //meaning we have changes in the element level and need to remove the data model from being compared
            if (Original.Count != Changed.Count)
            {
                //remove the data model from being compared
                Original.RemoveAt(0);
                Changed.RemoveAt(0);
                return;
            }
            else
            {
                for (int i = 1; i < Original.Count; i++)
                {
                    if (Original[i].Item2 != Changed[i].Item2)
                    {
                        Original.RemoveAt(0);
                        Changed.RemoveAt(0);
                        return;
                    }
                }

                //if we got to this point meaning all was equal meaning need to only compare at the DataModel level
                Original.RemoveRange(1, Original.Count - 1);
                Changed.RemoveRange(1, Changed.Count - 1);
            }
        }

        static private void comparedColoredPrint(string original, string compared, ConsoleColor Same, ConsoleColor Diff, bool newLine = true, bool Align16Bytes = false, bool OnlyReturnString = false)
        {
            if (original.Length == 0 || compared.Length == 0)
                return;

            int counter;
            int originalIndex = 0;
            int comparedIndex = 0;

            string[] originalSplit = original.Split(' ');
            string[] comparedSplit = compared.Split(' ');

            if (originalSplit.Length > comparedSplit.Length)
                counter = originalSplit.Length;
            else
                counter = comparedSplit.Length;

            for (int i = 0; i < counter; i++)
            {
                if (originalSplit[originalIndex] == comparedSplit[comparedIndex] && originalIndex == comparedIndex)
                {
                    colorPrint(originalSplit[originalIndex], Same, false, Align16Bytes, OnlyReturnString);
                }
                else
                {
                    colorPrint(comparedSplit[comparedIndex], Diff, false, Align16Bytes, OnlyReturnString);
                }

                if (originalSplit.Length - 1 > originalIndex)
                    originalIndex++;

                if (comparedSplit.Length - 1 > comparedIndex)
                    comparedIndex++;
            }
            if (newLine)
                AppendToLog("\n", OnlyReturnString);
        }

        static private string PureHexDump(byte[] byteArray)
        {
            var hex = new StringBuilder(byteArray.Length * 2);
            foreach (var b in byteArray)
                hex.AppendFormat("{0:x2} ", b);
            return hex.ToString().ToUpper().Trim();
        }

        static private void colorPrint(string str, ConsoleColor color, bool newLine = true, bool Align16Bytes = false, bool OnlyReturnString = false)
        {
            var x = Console.ForegroundColor;
            Console.ForegroundColor = color;
            if (Align16Bytes && Align16ByteCounter == 0)
                AppendToLog("\t", OnlyReturnString);

            if (Align16Bytes)
            {
                string[] splitStr = str.Split(' ');

                for (int i = 0; i < splitStr.Length; i++)
                {
                    if (splitStr[i] != "" && splitStr[i] != " ")
                    {
                        AppendToLog(splitStr[i] + " ", OnlyReturnString);
                        Align16ByteCounter++;
                        if (Align16ByteCounter % 16 == 0)
                        {
                            AppendToLog("\n", OnlyReturnString);
                            AppendToLog("\t", OnlyReturnString);
                        }
                    }
                }
            }
            else
            {
                if (newLine)
                    AppendToLog(str + "\n", OnlyReturnString);
                else
                {
                    AppendToLog(str, OnlyReturnString);
                    Console.ForegroundColor = x;
                    AppendToLog(" ", OnlyReturnString);
                }
            }
            Console.ForegroundColor = x;
        }

        //being used for GetSerializedData function
        private static BitwiseStream PadBits(BitwiseStream data)
        {
            long lengthBits = data.LengthBits;

            int extra = 8 - (int)(lengthBits % 8);
            if (extra != 8)
            {
                BitStreamList lst = new BitStreamList();
                lst.Add(data);

                BitStream pad = new BitStream();
                pad.WriteBits(0, extra);
                lst.Add(pad);
                lengthBits += extra;

                data = lst;
            }

            return data;
        }

        #endregion

    }
}