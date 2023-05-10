using System;   
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using Publishers.Driver;
using System.Runtime.InteropServices;
using NLog;
using System.Text.RegularExpressions;
using DataModelTestController;
using MonitorUtils;
using System.IO;



namespace FwHeciClientFuzzer
{
    class Program
    {
        static Logger logger = LogManager.GetCurrentClassLogger();
        static HeciDriver publisher = null;
        static System.Timers.Timer timer = new System.Timers.Timer();
        static Guid heciGuid = Guid.Empty;
        
        static FWResetMonitorLocalOnly hw_reset_monitor = new FWResetMonitorLocalOnly();

        static void Main(string[] args)
        {
            int ms_to_wait = 100;
            uint count_runs = 0;
            if (args.Length < 2)
            {
                //logger.Error("Usage: FwHeciClientFuzzer.exe <guid alias>");
                Console.WriteLine("Usage: FwHeciClientReplayFuzzer.exe <guid alias> <streams_vbinfile> [<ms_to_wait>] [<fuzzertype (dtmc\\regular)>] [<seed(decimal)>] [<jumpto>] [<count_runs>] [<\"debug\">]");
                return;
            }
            try
            {
                FwHeciClientReplayFuzzer.StreamInitializer stream = new FwHeciClientReplayFuzzer.StreamInitializer(args[1]);
                

                if (args.Length > 2)
                {
                    ms_to_wait = Convert.ToInt32(args[2]);
                }

                int seed = DateTime.Now.Ticks.GetHashCode();

                if (args.Length > 4)
                {
                    seed = Convert.ToInt32(args[4]);
                }


                uint jumpto = 0;
                if (args.Length > 5)
                {
                    jumpto = Convert.ToUInt32(args[5]);
                }

                FwHeciClientReplayFuzzer.ImsgMutator msg_mutator = new FwHeciClientReplayFuzzer.DefaultBitFlipMutator((float)0.5);

                if (args.Length > 3)
                {
                    if (args[3] == "dmtc")
                    {

                        msg_mutator = new FwHeciClientReplayFuzzer.DmtcEnabledMutator(dmtc_seed: seed, jumpto: jumpto, part_count:(uint)stream.stream.Length);
                        System.IO.File.WriteAllText(string.Format(@"seed.txt{0}", seed), string.Format("seed:{0}", seed));
                    }
                    else if (args[3] == "regular")
                    {
                        msg_mutator = new FwHeciClientReplayFuzzer.DefaultBitFlipMutator((float)0.5);
                    }
                    else
                    {
                    Console.WriteLine("bad mutator type specified: {0}", args[3]);
                    return;
                    }
                }

                if (args.Length > 6)
                {
                    count_runs = Convert.ToUInt32(args[6]);
                    if (count_runs == 0)
                    {
                        Console.WriteLine("Note: running infinite iteratios");
                    }
                }
                FwHeciClientReplayFuzzer.GlobalVars.debug = false;
                if (args.Length > 7)
                {
                    if (args[7] == "debug")
                    {
                        FwHeciClientReplayFuzzer.GlobalVars.debug = true;
                    }
                    else
                    {
                    Console.WriteLine("bad argument: {0}, did you mean to mention \"debug\" (type \"debug\" without quotes)", args[4]);
                    return;
                    }
                }


                FwHeciClientReplayFuzzer.StreamPlayer player = new FwHeciClientReplayFuzzer.StreamPlayer(args[0], ms_to_wait, jumpto:jumpto);

                FwHeciClientReplayFuzzer.StreamMutator stream_mutator = new FwHeciClientReplayFuzzer.StreamMutator(stream.stream, msg_mutator, jumpto: jumpto);
                
                byte[][] curr_stream = stream.stream;//FwHeciClientReplayFuzzer.Utils.deepCopy2db(orig_stream);

                bool reset = false;
                hw_reset_monitor.runMonitor();
                int cf = -1;
                bool do_count_runs = (count_runs > 0);
                while (null != curr_stream)
                {
                    
                    if ((cf>= 0) || (jumpto == 0))
                    {
                        player.playStream(curr_stream, cf);
                        if (do_count_runs)
                        {
                            if (--count_runs == 0)
                            {
                                Console.WriteLine("count runs done");
                                break;
                            }
                        }
                    }

                 

                    cf = stream_mutator.getCurrFuzzed();
                    curr_stream = stream_mutator.GetNextStream();
                    if (hw_reset_monitor.FWRestOccured())
                    {
                        /**/
                        var outfile = new FileStream(string.Format(@"Stream.bin{0}", cf), FileMode.Append);
                        for (int i = 0; i < stream.stream.GetLength(0); ++i) 
                        {
                            outfile.Write(stream.stream[i], 0, stream.stream[i].Length);
                            outfile.Write(Encoding.ASCII.GetBytes("___STREAM__"), 0 , Encoding.ASCII.GetBytes("___STREAM__").Length);
                        }
                        
                        string outputstr = "=================== RESET";
                        Console.WriteLine(outputstr);
                    }
                }
                hw_reset_monitor.stopMonitor();
                Console.WriteLine("Done.");

                }
            catch (Exception e)
            {
                Console.WriteLine(" --------------      Error     ------------- \n");
                Console.WriteLine(e.StackTrace);
                Console.WriteLine(e.Message);
                throw;
            }

             return;

        }

        private static void assert(bool v)
        {
            throw new NotImplementedException();
        }
    }
}
