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
using DataModelTestController;
using FuzzerTemplates;

namespace ExampleMain
{
    class Program
    {
        static void Main(string[] args)
        {

            bool ConfigOnlyBasic = true;
            ESEFuzzer();
            BasicFuzzer();

            if (!ConfigOnlyBasic)
            {
                QuickSemiSmartFuzzer();

                RandomFuzzer();

                QueryValueOfElements();

                ChangeValueOfElement();

                WhiteListUsage();

                BlackListUsage();

                TemplateUsageSmart();

                TemplateUsageSemiSmart();

                TemplateUsageManually();
            }
        }

        static void BasicFuzzer()
        {
            string xmlPath = @"..\..\..\ExampleXML\HelloWorld.xml";
            string DM_Name = "TheDataModel";
            //you can give it also a byte[] instead.. but in this example we are showing text file
            string crack_file_path = @"..\..\..\ExampleXML\Hello.txt";

            //Only use specifc mutators
            List<Type> selected = null;// new List<Type>();
            //selected.Add(typeof(AluigiFuzz));
            //selected.Add(typeof(kFuzz));

            //selected.Add(typeof(MutatorsCollection.kFuzz);

            DMTestController dmtc = new DMTestController(xmlPath, DM_Name, 1, DMTestController.TestStrategy.Sequincial, null, crack_file_path, null, selected);

            DataModel test;
            test = dmtc.popTestCase();
            //dmtc.SkipTo(135778);

            while (test != null)
            {
                Console.WriteLine("Test: {0}  out of: {1}", dmtc.TestIndex, dmtc.TotalTestCount);

                //this is in a "foreach" due to possability of Random strategy that can change multiple elements with diffrent mutators
                foreach (var item in dmtc.fuzzed_element_by_mutator)
                {
                    Console.WriteLine("Fuzzing Element: {0}    With mutator: {1}", item.element_name, item.mutator);
                }

                //Console.WriteLine("\n\n" + HexDump(dmtc.GetSerializedData(test)));
                Console.WriteLine("\nFull info:\n====================");
                //DMUtils.PrintColoredDiff(dmtc.OriginalDataModel, test);
                Console.WriteLine("\n\nHex dump:\n===================");
                //DMUtils.PrintColoredHexDiff(dmtc.OriginalDataModel, test);
                Console.WriteLine("--------------------------------------------------------------------------\n\n");

                test = dmtc.popTestCase();
                
            }

            Console.WriteLine("Done.\nPress Enter to exit...");
            Console.ReadLine();

        }


        static void ESEFuzzer()
        {
            string xmlPath = @"C:\Temp\1\cpd_V2.xml";
            
            string DM_Name = "BPDT_DM";
            //you can give it also a byte[] instead.. but in this example we are showing text file
            string crack_file_path = @"C:\Temp\1\CPD.bin";

            DMTestController dmtc = new DMTestController(xmlPath, DM_Name, 0, DMTestController.TestStrategy.Sequincial, null, crack_file_path);

            DataModel test;
            test = dmtc.popTestCase();


            while (test != null)
            {
                Console.WriteLine("Test: {0}  out of: {1}", dmtc.TestIndex, dmtc.TotalTestCount);

                //this is in a "foreach" due to possability of Random strategy that can change multiple elements with diffrent mutators
                foreach (var item in dmtc.fuzzed_element_by_mutator)
                {
                    Console.WriteLine("Fuzzing Element: {0}    With mutator: {1}", item.element_name, item.mutator);
                }

                Console.WriteLine("\n\n" + HexDump(dmtc.GetSerializedData(test)));

                test = dmtc.popTestCase();

            }

            Console.WriteLine("Done.\nPress Enter to exit...");
            Console.ReadLine();

        }


        static void QuickSemiSmartFuzzer()
        {
            //LOOK MOM: No DataModel!
            //this is an example of how to crate a fast semi-smart fuzzer with only file to crack
            //you can choose any analyzers you want accurding to the data 
            //this example uses text so using string token analyzer for it.
            
            string crack_file_path = @"..\..\..\ExampleXML\Hello.txt";

            //ssf - Super Fast Fuzzer :-)
            DMTestController sff = new DMTestController(DMTestController.FuzzingType.StringTokenAnalyzer, null, crack_file_path);

            DataModel test;
            test = sff.popTestCase();
            //.. you can continue as usual from here...

            Console.WriteLine( HexDump(sff.GetSerializedData(test)));
        }

        static void RandomFuzzer()
        {
            string xmlPath = @"..\..\..\ExampleXML\HelloWorld.xml";
            string DM_Name = "TheDataModel";
            //you can give it also a byte[] instead.. but in this example we are showing text file
            string crack_file_path = @"..\..\..\ExampleXML\Hello.txt";

            DMTestController dmtc = new DMTestController(xmlPath, DM_Name, 0, DMTestController.TestStrategy.Random, null, crack_file_path);

            //after setting random fuzzer need to set wanted min and max range of element to fuzz at once
            dmtc.RandomInitRange(1, 2);

            //user can also give predefine rules on which elements to fuzz
            //can be by prefix of an element name or a list of strings of actual element names
            dmtc.RandomInitElementPrefix("first");

            DataModel test;
            test = dmtc.popTestCase();

            //.. you can continue as usual from here...
            Console.WriteLine(HexDump(dmtc.GetSerializedData(test)));
        }

        static void QueryValueOfElements()
        {
            string xmlPath = @"..\..\..\ExampleXML\HelloWorld.xml";
            string DM_Name = "TheDataModel";
            //you can give it also a byte[] instead.. but in this example we are showing text file
            string crack_file_path = @"..\..\..\ExampleXML\Hello.txt";

            DMTestController dmtc = new DMTestController(xmlPath, DM_Name, 0, DMTestController.TestStrategy.Shuffle, null, crack_file_path);

            DataModel test;
            test = dmtc.popTestCase();


            //in order to access a specific element, the element should be wraped with a "Block" and the block should be 
            //not mutable!!! (See HelloWorld.xml)
            //only then one can access the data through the wapper block as so:

            Console.WriteLine(@"Query value of element ""First"" : ");
            var data = test.find("WrapperBlock1");
            Console.WriteLine(HexDump(dmtc.GetSerializedData(data)));
            Console.WriteLine();
            Console.WriteLine(@"Query value of element ""TheRest"" : ");
            data = test.find("WrapperBlock2");
            Console.WriteLine(HexDump(dmtc.GetSerializedData(data)));
        }

        static void ChangeValueOfElement()
        {
            string xmlPath = @"..\..\..\ExampleXML\HelloWorld.xml";
            string DM_Name = "TheDataModel";
            //you can give it also a byte[] instead.. but in this example we are showing text file
            string crack_file_path = @"..\..\..\ExampleXML\Hello.txt";

            DMTestController dmtc = new DMTestController(xmlPath, DM_Name, 0, DMTestController.TestStrategy.Shuffle, null, crack_file_path);

            DataModel test;
            test = dmtc.popTestCase();


            //We want to change the element value only if it's not fuzzed so change value of a fuzzed element will not work!!!
            //================================================================================================================


            //The assing value should not be bigger then the acctual definition of the size of the element
            //this is why we will change it to "12345" since the size was defined to "5" bytes
            Console.WriteLine(@"Changing the value of element ""First"" : ");
            var data = test.find("First");
            
            //since this element is a string type element neeed to use the variant with string object!
            //since data is passed be ref, we acctually changing the test object content...
            data.DefaultValue = new Variant("12345");

            //.. you can continue as usual from here...
            Console.WriteLine(HexDump(dmtc.GetSerializedData(test)));
        }

        static void WhiteListUsage()
        {
            string xmlPath = @"..\..\..\ExampleXML\HelloWorld.xml";
            string DM_Name = "TheDataModel";
            //you can give it also a byte[] instead.. but in this example we are showing text file
            string crack_file_path = @"..\..\..\ExampleXML\Hello.txt";

            //Create here the white list acuring to elemnt type but you can do it also by element name
            //this is why this is an "obj" because inside the functions we will test to see if its an type of DOM
            //or a string... 
            Dictionary<Object, List<Type>> WhiteList = new Dictionary<object,List<Type>>();
            List<Type> allowed_mutator = new List<Type>();            
            
            allowed_mutator.Add(typeof(Peach.Core.Mutators.StringCaseMutator));
            allowed_mutator.Add(typeof(Peach.Core.Mutators.StringMutator));
            
            WhiteList.Add(typeof(Peach.Core.Dom.String),allowed_mutator);

            DMTestController dmtc = new DMTestController(xmlPath,
                                                         DM_Name,
                                                         0,
                                                         DMTestController.TestStrategy.Shuffle,
                                                         null,
                                                         crack_file_path, 
                                                         WhiteList);

            DataModel test;
            test = dmtc.popTestCase();

            //.. you can continue as usual from here...
            Console.WriteLine(HexDump(dmtc.GetSerializedData(test)));
        }

        static void BlackListUsage()
        {
            string xmlPath = @"..\..\..\ExampleXML\HelloWorld.xml";
            string DM_Name = "TheDataModel";
            //you can give it also a byte[] instead.. but in this example we are showing text file
            string crack_file_path = @"..\..\..\ExampleXML\Hello.txt";

            //The idea of Black List is that we want all the existing mutators except of a specific one or more
            Dictionary<Object, List<Type>> BlackList = new Dictionary<object, List<Type>>();
            List<Type> Dont_allow_mutators = new List<Type>();

            Dont_allow_mutators.Add(typeof(Peach.Core.Mutators.DataElementRemoveMutator));
            Dont_allow_mutators.Add(typeof(Peach.Core.Mutators.DataElementSwapNearNodesMutator));
            
            BlackList.Add(typeof(Peach.Core.Dom.String), Dont_allow_mutators);         

            //we will use an auto-whitelist generator util function for the constructor:
            DMTestController dmtc = new DMTestController(xmlPath,
                                                         DM_Name,
                                                         0,
                                                         DMTestController.TestStrategy.Shuffle,
                                                         null,
                                                         crack_file_path,
                                                         DMUtils.GenerateBlackListMutators(BlackList));

            DataModel test;
            test = dmtc.popTestCase();

            //.. you can continue as usual from here...
            Console.WriteLine(HexDump(dmtc.GetSerializedData(test)));
        }

        static void TemplateUsageSmart()
        {
            SimpleQueue QFuzzer = new SimpleQueue("Dummy.xml");

            //since we gave a xml we want probably a smart data model so we will need to give each file it's needed to parse 
            //DataModel name

            //You can also user a list of pre-loaded buffers as byte[] instead of file paths 

            Dictionary<string,string> itemsToCrack = new Dictionary<string,string>();
            itemsToCrack.Add("FilePath_With_Data_To_Crack_1", "DataModel_Name_To_Crack_The_Data_With_1");
            itemsToCrack.Add("FilePath_With_Data_To_Crack_2", "DataModel_Name_To_Crack_The_Data_With_2");
            itemsToCrack.Add("FilePath_With_Data_To_Crack_3", "DataModel_Name_To_Crack_The_Data_With_3");


            //teach our templete the commands we would like to fuzzer and it's order.
            QFuzzer.LearnListOfCommands(itemsToCrack);

            //if needed can skip to a test to reproduce:
            SimpleQueue.TestInformation tInfo = QFuzzer.GetTestInfo();
            var queueIndex = tInfo.QueueTestIndex;
            QFuzzer.SkipTo(queueIndex, 666);

            List<byte[]> fuzzedTest = QFuzzer.GetTest();

            while (fuzzedTest != null)
            {
                Console.WriteLine(QFuzzer.GetPrintableTestInfo());

                foreach (var item in fuzzedTest)
                {
                    //Act as a publilser for now..
                    Console.WriteLine(HexDump(item));
                }

                fuzzedTest = QFuzzer.GetTest();
            }
        }

        static void TemplateUsageSemiSmart()
        {
            //setting to NULL since we want to move to semi-smart fuzzer so no need in XML...
            SimpleQueue QFuzzer = new SimpleQueue(null);

            //since we gave a xml we want probably a smart data model so we will need to give each file it's needed to parse 
            //DataModel name
            List<string> FilesToUse = new List<string>();

            FilesToUse.Add("FilePath_With_Data_To_Crack_1");
            FilesToUse.Add("FilePath_With_Data_To_Crack_2");
            FilesToUse.Add("FilePath_With_Data_To_Crack_3");

            //teach our templete the commands we would like to fuzzer and it's order.
            QFuzzer.LearnListOfCommands(FilesToUse, DMTestController.FuzzingType.BinaryAnalyzer);

            List<byte[]> fuzzedTest = QFuzzer.GetTest();

            while (fuzzedTest != null)
            {
                Console.WriteLine(QFuzzer.GetPrintableTestInfo());

                foreach (var item in fuzzedTest)
                {
                    //Act as a publilser for now..
                    Console.WriteLine(HexDump(item));
                }

                fuzzedTest = QFuzzer.GetTest();
            }


        }

        static void TemplateUsageManually()
        {
            //setting to NULL since we want to move to semi-smart fuzzer so no need in XML...
            SimpleQueue QFuzzer = new SimpleQueue(null);

            //since we gave a xml we want probably a smart data model so we will need to give each file it's needed to parse 
            //DataModel name
            List<string> FilesToUse = new List<string>();

            FilesToUse.Add("FilePath_With_Data_To_Crack_1");
            FilesToUse.Add("FilePath_With_Data_To_Crack_2");
            FilesToUse.Add("FilePath_With_Data_To_Crack_3");

            //teach our templete the commands we would like to fuzzer and it's order.
            QFuzzer.LearnListOfCommands(FilesToUse, DMTestController.FuzzingType.BinaryAnalyzer);


            //controlling the test access manually
            int qIndex = 0;
            byte[] test;

            while (qIndex < QFuzzer.QueueCount)
            {
                test = QFuzzer.GetTestManually(qIndex);

                if (test != null)
                {
                    Console.WriteLine(QFuzzer.GetPrintableTestInfo());
                    Console.WriteLine(HexDump(test));
                }
                else
                {
                    qIndex++;
                }

            }
        }

        #region Utils

        static byte[] GetData(Variant x)
        {
            BitStream y = (BitStream)x;
            Stream streamObj = new System.IO.MemoryStream();
            y.CopyTo(streamObj);
            byte[] bb;
            using (MemoryStream ms = new MemoryStream())
            {
                streamObj.CopyTo(ms);
                bb = ms.ToArray();
            }

            return bb;
        }

        static string HexDump(byte[] bytes, int bytesPerLine = 16)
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
    }
}
