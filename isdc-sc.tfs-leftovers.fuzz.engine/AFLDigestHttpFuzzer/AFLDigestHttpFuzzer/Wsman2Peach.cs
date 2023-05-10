using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using System.Xml;
using System.Xml.Linq;

namespace DigestHttpFuzzer
{
    class Wsman2Peach
    {
       //private string inFileName;//= @"C:\Users\tkatz\Documents\WIAMT\earase.txt";//wiman_xmls-latest.xml"; //C:\Users\tkatz\Documents\WIAMT\wiman_xmls.xml";//@"C:\Users\tkatz\Documents\Visual Studio 2013\Projects\wsman_to_peach\wsman_to_peach\bin\stamstam.txt";                  //"C:\Users\tkatz\Desktop\this.xml";    //wsman_dump\xmls\missingFunctions.txt";
        private string outFileName = "";
        private string outFileName2 = "";
        private String newLinePreFix = "\r\n";
        private Boolean inHeader = false;
        private Boolean inBody = false;
        private String tagMutation = "\"false\"";
        private String dataMutation = "\"false\"";
        private List<string> outFileList = new List<string>();
        private Dictionary<string, string> xmlDictionary = new Dictionary<string, string>();
        private bool skipXml = false;
        private string data_model_folder;
        private string flow_file_folder;

        public Wsman2Peach()
        {
            ArgumentSection config =
           (ArgumentSection)System.Configuration.ConfigurationManager.GetSection(
           "pageAppearanceGroup/pageAppearance");
            data_model_folder = Directory.GetCurrentDirectory() + config.DMFolders.RegularDataModel;
            flow_file_folder = Directory.GetCurrentDirectory() + config.DMFolders.EPRFlowDataModel;
        }

        public void convert(string inFileName)
        {
            string xmlString;
            int count = 0;
            System.IO.StreamReader file = new System.IO.StreamReader(inFileName);
            XmlDocument doc = new XmlDocument();
            XmlNode XMLMainNode;

            //getInfileName();
            xmlString = getXml(file, count);

            while (xmlString != "")
            {
                count++;
                doc.LoadXml(xmlString);
                getLocationOfOutFile(outFileName);
                XMLMainNode = doc.DocumentElement;
                if (!skipXml)
                {
                    if ((outFileName.Split('_')).Length != 3)
                    {
                        Console.WriteLine("strange\n" + xmlString);
                    }

                    xmlDictionary.Add(outFileName, xmlString);
                    string tmp = getLocationOfOutFile(outFileName) + "\\" + outFileName;
                    using (StreamWriter outputFile = new StreamWriter(getLocationOfOutFile(outFileName) + "//" + outFileName))
                    {
                        CreateDataModel(XMLMainNode, outputFile);
                    }
                }
                skipXml = false;
               xmlString = getXml(file, count);
            }
            file.Close();
            Console.ReadLine();
        }

        string getLocationOfOutFile(string fileName)
        {
            if(fileName.Contains("_Pull") || fileName.Contains("_Enumerate") || fileName.Contains("_Release"))
            {
                return flow_file_folder;
            }
            return data_model_folder;
        }


        void CreateDataModel(XmlNode XMLMainNode, StreamWriter outputFile)
        {
            dataMutation = "\"true\"";
            tagMutation = "\"false\"";

            outputFile.Write("<Peach>" + "\r\n");
            outputFile.Write("<DataModel name=\"SoapEnvelope\">" + "\r\n");
            ConvertXmlToPeachRequest(XMLMainNode, "    ", outputFile);
            outputFile.Write("\r\n</DataModel>");
            addStateModelAndTest(outputFile);
            outputFile.Write("</Peach>" + "\r\n");

        }

        private void addStateModelAndTest(StreamWriter outputFile)
        {
            outputFile.Write("  <StateModel name=\"TheState\" initialState=\"Initial\">" + "\r\n" +
                             "      <State name=\"Initial\">" + "\r\n" +
                             "          <Action type=\"output\" publisher=\"fileW\">" + "\r\n" +
                             "              <DataModel ref=\"SoapEnvelope\"/>" + "\r\n" +
                             "          </Action>" + "\r\n" +
                             "          <Action type=\"close\" publisher=\"fileW\" />" + "\r\n" +
                             "      </State>" + "\r\n" +
                             "  </StateModel>" + "\r\n" +
                             "  <Test name=\"TheTest\">" + "\r\n" +
                             "      <StateModel ref=\"TheState\"/>" + "\r\n" +
                             "      <Publisher name=\"fileW\" class=\"file.FileWriter\">" + "\r\n" +
                             "          <Param name=\"FileName\" value=\"fuzzed.xml\" />" + "\r\n" +
                             "      </Publisher>" + "\r\n" +
                             "  </Test>");
        }

        void ConvertXmlToPeachRequest(XmlNode XMLMainNode, String LevelDepth, StreamWriter outputFile)
        {
            if (XMLMainNode == null)
                return;

            if (XMLMainNode.OwnerDocument.FirstChild != XMLMainNode) // first node
                outputFile.Write(newLinePreFix);

            outputFile.Write(LevelDepth + "<String");
            outputFile.Write(" value=");
            outputFile.Write("\"&lt;" + XMLMainNode.Name);

            if (XMLMainNode.Name.Equals("soap:Header"))
                inHeader = true;


            if (XMLMainNode.Name.Equals("soap:Body"))
                inBody = true;



            if (XMLMainNode.Attributes.Count > 0)
            {
                foreach (XmlAttribute x in XMLMainNode.Attributes)
                {
                    outputFile.Write(" " + x.Name + "=" + "&quot;" + x.Value + "&quot;");
                }
            }

            outputFile.Write("&gt;\"");
            outputFile.Write(" mutable=");
 
            AppendMutation(tagMutation, true, outputFile);

            outputFile.Flush();

            if (XMLMainNode.InnerText == null) // empty node
            {
                return;
            }

            XmlNodeList xmlNodeList = XMLMainNode.ChildNodes;

            foreach (XmlNode x in xmlNodeList)
            {
                if (x.NodeType == XmlNodeType.Element)
                {
                    ConvertXmlToPeachRequest(x, LevelDepth + "   ", outputFile);
                }
                else if (x.NodeType == XmlNodeType.Text)
                {
                    outputFile.Write(newLinePreFix + LevelDepth + "<String");
                    outputFile.Write(" value=");
                    outputFile.Write("\"" + (x.Value).Trim() + "\" ");

                    outputFile.Write(" mutable=");
                    //outputFile.Write(dataMutation);
                    AppendMutation(dataMutation, false, outputFile);

                    outputFile.Flush();

                    float result = 0;
                    if (float.TryParse(x.Value, out result))
                    {
                        outputFile.Write(">");
                        outputFile.Write(newLinePreFix + LevelDepth + LevelDepth + "<Hint name=\"NumericalString\" ");
                        outputFile.Write(" value=");
                        outputFile.Write("\"true\" />");

                        outputFile.Write(newLinePreFix + LevelDepth + "</String>");
                    }
                    else
                    {
                        outputFile.Write("/>");
                    }
                }
            }

            outputFile.Write(newLinePreFix + LevelDepth);
            outputFile.Write("<String");
            outputFile.Write(" value=");
            outputFile.Write("\"&lt;/" + XMLMainNode.Name + "&gt;\"");
            outputFile.Write(" mutable=");
            //outputFile.Write( tagMutation+ "/>");
            AppendMutation(tagMutation, true, outputFile);

            if (XMLMainNode.Name.Equals("soap:Header"))
                inHeader = false;

            if (XMLMainNode.Name.Equals("soap:Body"))
                inBody = false;

        }

        void AppendMutation(string mutation, Boolean close, StreamWriter outputFile)
        {
            if ((inBody) || (!(inHeader) && !(inBody)))
                outputFile.Write(mutation);
            else
                outputFile.Write("\"false\"");

            if (close)
                outputFile.Write("/>");

        }

        string getXml(StreamReader file, int count)
        {
            string line = "", xmlStr = "", temp ="";
            bool startFlag = false, endFlag = false, actionTabFlag = false, needResourceURI = false, resourceURI = false, ignoreResourceURI = false;
            int nameIndex = 0, ignoreTimes =0;
            outFileName = "";
            outFileName2 = "";
            while ((line = file.ReadLine()) != null && endFlag == false)
            {
                line = line.Replace("\r", "");
                line = line.Replace("\n", "");
                if (!startFlag && line.Contains("<Envelope") || line.Contains("<soap:Envelope"))
                {
                    startFlag = true;
                    xmlStr += line;
                }
                else if (startFlag && line.Contains("</Envelope") || line.Contains("</soap:Envelope"))
                {
                    endFlag = true;
                    xmlStr += line;
                }
                else if(startFlag)
                {
                    xmlStr += line;
                    if (actionTabFlag)
                    {
                        if ((line.Contains(@"http://intel.com/wbem/wscim/1/") || line.Contains(@"http://schemas.dmtf.org/wbem/wscim/1")) && line.Contains(@"-schema/"))
                        {
                            nameIndex = line.IndexOf(@"-schema/");
                            nameIndex += 10;
                            temp = outFileName;
                            outFileName = line.Substring(nameIndex);
                            if (outFileName.Contains("<"))
                            {
                                outFileName = outFileName.Split('<')[0];
                            }
                            outFileName = outFileName + temp + ".xml";
                            outFileName = outFileName.Replace("/", "_");
                            actionTabFlag = false;
                        }
                        else if(!line.Contains("xmlns") && line.Contains(@"http://"))
                        {
                            nameIndex = line.LastIndexOf("/");
                            outFileName = line.Substring(nameIndex + 1) + ".xml";
                            actionTabFlag = false;
                            needResourceURI = true;
                        }
                        else if (line.Contains("</") && line.Contains("Action>"))
                        {
                            actionTabFlag = false;
                            outFileName = "iDontKnow.xml";
                        }
                    }
                    else if (line.Contains("<Action") || line.Contains("<wsa:Action") || line.Contains("<a:Action") )
                    {
                        if (line.Contains("</"))
                        {
                            nameIndex = line.IndexOf(@"</");
                            do
                            {
                                nameIndex--;
                            } while (line[nameIndex] != '/');
                            outFileName = line.Substring(nameIndex);
                            outFileName = outFileName.Replace("/", "_");
                            if (outFileName.Contains("<"))
                            {
                                outFileName = outFileName.Split('<')[0];
                            }
                        }
                        actionTabFlag = true;
                    }
                    else if((line.Contains("<ReferenceParameters") && !line.Contains("/>") ))
                    {
                        ignoreResourceURI = true;
                        ignoreTimes = 0;
                    }
                    else if(ignoreResourceURI)
                    {
                        ignoreTimes++;

                        if(ignoreTimes == 1 && line.Contains("/>") && !line.Contains("<"))
                        {
                            ignoreResourceURI = false;
                        }
                        else if (line.Contains("</ReferenceParameters"))
                        {
                            ignoreResourceURI = false;
                        }
                    }
                    else if (!ignoreResourceURI && needResourceURI && (line.Contains("<wsman:ResourceURI") || line.Contains("<ResourceURI")))
                    {
                        resourceURI = true;
                    }
                    else if (!ignoreResourceURI && resourceURI && line.Contains(@"http://"))
                    {
                        if (!line.Contains("xmlns") || (line.Split('>').Length > 1 && line.Split('>')[1] != ""))
                        {
                            nameIndex = line.LastIndexOf("/");
                            temp = line.Substring(nameIndex + 1);
                            int i = temp.IndexOfAny(new char[] { '*', '/', '\\', '?' });
                            if (i == -1)
                            {
                                outFileName = temp + "_" + outFileName;
                            }
                            else
                            {
                                Console.WriteLine("what?  " + temp);
                            }
                            resourceURI = false;
                        }
                    }

                }
            }
            if ((outFileName.Split('_')).Length != 3 && (outFileName2.Split('_')).Length == 3)
            {
                outFileName = outFileName2;
            }
            skipXml = setFileName(xmlStr);
            return xmlStr;
        }

        private bool setFileName(string xmlStr)
        {
            int nameCount = 0;
            bool skip = false;
            string origianlFileName = outFileName;
            while (!skip && outFileList.Contains(outFileName))
            {
                skip = checkIfSkip(xmlDictionary[outFileName], xmlStr);
                nameCount++;
                outFileName = origianlFileName.Replace(".xml", nameCount + ".xml");
            }
            if(!skip)
            {
                outFileList.Add(outFileName);
            }
            return skip;
        }

        private bool checkIfSkip(string originalXml, string newXml)
        {
            string[] orginalXmlList, newXmlList;
            bool bodyFlag = false, skip = true;
            originalXml = originalXml.Replace(">", ">*");
            originalXml = originalXml.Replace("<", "*<");
            newXml = newXml.Replace(">", ">*");
            newXml = newXml.Replace("<", "*<");
            orginalXmlList = originalXml.Split('*');
            newXmlList = newXml.Split('*');
            if (newXmlList.Length == orginalXmlList.Length)
            {
                for (int i = 0; i < orginalXmlList.Length; i++)
                {
                    if (orginalXmlList[i].Contains("<Body>"))
                    {
                        bodyFlag = true;
                    }
                    else if (bodyFlag && orginalXmlList[i].Contains("</Body>"))
                    {
                        bodyFlag = false;
                    }
                    if ((!bodyFlag && !orginalXmlList[i].Contains("uuid:")) || (bodyFlag && orginalXmlList[i].Contains("<")))
                    {
                        if (orginalXmlList[i] != newXmlList[i])
                        {
                            if (!orginalXmlList[i].Contains("<") && !orginalXmlList[i].Contains(">"))
                            {
                                Console.WriteLine(orginalXmlList[i] + "!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!");
                                if(orginalXmlList[i].Contains("Intel(r) ME:"))
                                {
                                    Console.WriteLine("this");
                                }
                            }
                            else
                            {
                                skip = false;
                            }
                            
                        }
                    }
                }
            }
            else
            {
                skip = false;
            }
            return skip;
        }
    }
}