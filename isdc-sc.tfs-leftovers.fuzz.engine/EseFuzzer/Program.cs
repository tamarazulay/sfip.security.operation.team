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
using EseFuzzer;
using Peach.Core.Xsd;
using System.Threading;
using System.Net;
using AFL;
using System.Diagnostics.SymbolStore;
using System.Net.Sockets;
using System.Threading.Tasks;

namespace EseFuzzer
{
    class Program
    {
        enum Fuzzer
        {
            AFL = 0,
            Smart = 1,
            Semi = 2
        }

        static void Main(string[] args)
        {
            ESEFuzzer(args);
        }

        static void ESEFuzzer(string[] args)
        {
            if (File.Exists("log.txt"))
            {
                // If file found, delete it    
                File.Delete("log.txt");
                Console.WriteLine("File deleted.");
            }
            if (args.Length < 5)
            {
                Console.WriteLine("Please add args: data model name, ip, seed, iteration, fuzzer) ");
            }
            else
            {
                try
                {
                    string HostName = Dns.GetHostName();
                    Console.WriteLine("Machine's name: " + HostName);
                    BaseHandler server;
                    var dataModel = args[0];
                    var ip = args[1];

                    if (int.TryParse(args[2], out var seed) && int.TryParse(args[3], out var iteration) && Enum.TryParse(args[4], ignoreCase: true, out Fuzzer fuzzer))
                    {
                        switch(fuzzer)
                        {
                            case Fuzzer.AFL:
                                BaseHandler.LogLine("[Program] Creating AFL instance");
                                server = new AFLHandler(dataModel, ip, seed: seed, iteration_number: iteration);
                                break;

                            case Fuzzer.Smart:
                                BaseHandler.LogLine("[Program] Creating Smart instance");
                                server = new SmartHandler(dataModel, ip, seed: seed, iteration_number: iteration);
                                break;

                            case Fuzzer.Semi:
                                BaseHandler.LogLine("[Program] Creating Semi Smart instance");
                                server = new SemiSmartHandler(ip, seed: seed, iteration_number: iteration);
                                break;

                            default:
                                break;
                        }
                    }
                    while (true)
                    {
                      
                        continue;
                    }
                }
                catch (Exception e)
                {
                    BaseHandler.LogLine("[ESEFuzzer] Exception in Main: " + e.Message);
                }
            }
        }
    }

}