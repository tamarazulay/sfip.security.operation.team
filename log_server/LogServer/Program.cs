using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Net;
using System.Text;
using System.Threading.Tasks;

using System.Globalization;
using System.IO;
using CsvHelper;
using CsvHelper.Configuration;
using static LogServer.Server;
using static LogServer.CsvHandle;

namespace LogServer
{
    class Program
    {
        static void Main(string[] args)
        {
            if (File.Exists("log.txt"))
            {
                // If file found, delete it    
                File.Delete("log.txt");
                Console.WriteLine("File log.txt deleted.");
            }
            if (args.Length < 1)
            {
                Console.WriteLine("Please add args: data model name, ip, seed, iteration, fuzzer) ");
            }
            else
            {
                try
                {
                    string HostName = Dns.GetHostName();
                    Console.WriteLine("Machine's name: " + HostName);
                    var ip = args[0];
                    Server server = new Server(ip, 8080);

                    while (true)
                    {
                        continue;
                    }
                }
                catch (Exception e)
                {
                    Server.LogLine("[ESEFuzzer] Exception in Main: " + e.Message);
                }
            }
        }
    }
}
