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
using static EseFuzzer.ServerHandler;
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
                                BaseHandler.LogLine("[Program] Creating Semi instance");
                                break;

                            default:
                                break;
                        }
                    }
                    while (true)
                    {
                        Thread.Sleep(100);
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

    public abstract class BaseHandler
    {
        protected int seed;
        protected int iter_num;
        protected const int BufferSize = 1024;
        protected string data_model_name;

        public static string LogPath = Path.Combine(Directory.GetCurrentDirectory(), "log.txt");
        protected static object logLock = new object();

        protected byte[] buffer_result = null;
        protected string xml_data;
        protected string xml_file;
        protected string crack_bin_file;
        protected bool RECEIVED_XML_FLAG = false;
        protected bool RECEIVED_BIN_FLAG = false;
        private string crack_bin_base_name = "crack_bin_file_{0}.bin";
        private int RECEIVED_BIN_COUNT = 0;

        public enum SmartFuzzerCommand : uint
        {
            SEND_XML = 0,
            SEND_BIN = 1,
            GET_TEST_CASE = 2,
            SET_STRATEGY = 3,
            SET_BITMAP = 4
        }

        public enum SmartFuzzerStatus : uint
        {
            Success = 200,
            Failure = 0xFFFFFFFF,
        }

        public async Task StartServerAsync(string ip, int port)
        {
            IPAddress ipAddress = IPAddress.Parse(ip);
            using (Socket serverSocket = new Socket(AddressFamily.InterNetwork, SocketType.Stream, ProtocolType.Tcp))
            {
                serverSocket.Bind(new IPEndPoint(ipAddress, port));
                serverSocket.Listen(10);

                LogLine("Server listening on {0}:{1}" + ipAddress + "" + port);

                while (true)
                {
                    Socket clientSocket = await serverSocket.AcceptAsync();
                    Task.Run(() => HandleClientAsync(clientSocket));
                }
            }
        }

        public abstract Task HandleClientAsync(Socket clientSocket);

        public abstract byte[] handleCommand(byte[] buff_msg, SmartFuzzerCommand command, int size, bool to_aggregate = false);

        public UInt32 BuffToUInt32(byte[] x)
        {
            if (x == null || x.Length < 4)
                throw new ArgumentException(@"BuffToUInt32 needs a 4 byte input", @"x");

            return (UInt32)x[0] + (UInt32)(x[1] << 8) + (UInt32)(x[2] << 16) + (UInt32)(x[3] << 24);
        }

        public int getCommandIdFromBuffer()
        {
            var command = buffer_result.Take(4);
            var temp_buff = command.ToArray();
            int result = BitConverter.ToInt32(temp_buff, 0);
            return result;
        }

        public int getMessageSize(byte[] buff)
        {
            var size = buff.Skip(4).Take(4);
            var temp_buff = size.ToArray();
            int result = BitConverter.ToInt32(temp_buff, 0);
            return result;
        }

        public static void LogLine(string message, bool file = true, bool console = false)
        {
            if (string.IsNullOrWhiteSpace(message)) return;
            if (file)
            {
                try
                {
                    lock (logLock)
                    {
                        using (StreamWriter outputFile = new StreamWriter(LogPath, true))
                        {
                            outputFile.WriteLine("{0}", message);
                        }
                    }
                }
                catch { }
            }

            if (console)
            {
                try
                {
                    Console.WriteLine("{0}", message);
                }
                catch { }
            }
        }
    }
}