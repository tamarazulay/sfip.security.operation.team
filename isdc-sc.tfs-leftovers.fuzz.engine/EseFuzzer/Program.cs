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

namespace EseFuzzer
{
    class Program
    {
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
            if (args.Length < 2)
            {
                Console.WriteLine("Please add args: data model name, ip, OPTIONAL seed, OPTIONAL iteration) ");
            }
            else
            {
                try
                {
                    AFLHandler server;
                    SmartHandler smartHandler;
                    var dataModel = args[0];
                    var ip = args[1];

                    if (args.Length >= 4 && int.TryParse(args[2], out var seed) && int.TryParse(args[3], out var iteration))
                    {
                        smartHandler = new SmartHandler(dataModel, ip, seed: seed, iteration_number: iteration);
                    }
                    else
                    {
                        smartHandler = new SmartHandler(dataModel, ip);
                    }
                    while (true)
                    {
                        Thread.Sleep(100);
                        continue;
                    }
                }
                catch (Exception e)
                {
                    ServerHandler.LogLine("[ESEFuzzer] Exception in Main: " + e.Message);
                }
            }
        }
    }
}
