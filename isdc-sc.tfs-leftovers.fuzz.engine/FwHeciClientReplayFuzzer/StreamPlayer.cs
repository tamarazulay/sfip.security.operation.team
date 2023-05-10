using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using Publishers.Driver;
using System.Runtime.InteropServices;
using NLog;
using System.Text.RegularExpressions;
using System.Threading;


namespace FwHeciClientReplayFuzzer
{
    class StreamPlayer
    {
        static Logger logger = LogManager.GetCurrentClassLogger();
        Publishers.Driver.HeciDriver publisher = null;
        Guid heciGuid = Guid.Empty;
        int interval;
        int iteration = 0;
        Dictionary<String, Guid> MyDic = new Dictionary<string, Guid>();
        static int maxMsgLength = 0x8000;
        protected int first_time = 1;
        protected string heciServiceName;
        public StreamPlayer(string heciServiceName = "", int send_interval = 100, uint jumpto = 0)
        {
            this.heciServiceName = heciServiceName;

            MyDic.Add("CLS", HeciDriver.CLS_GUID);
            MyDic.Add("HCIFIXED", HeciDriver.HCI_FIXED_GUID);
            MyDic.Add("HCI", HeciDriver.HCI_GUID);
            MyDic.Add("AACS", HeciDriver.AACS_GUID);
            MyDic.Add("ACDS", HeciDriver.ACDS_GUID);
            MyDic.Add("FPF", HeciDriver.FPF_GUID);
            MyDic.Add("FWU", HeciDriver.FW_UPDATE_GUID);
            MyDic.Add("GC", HeciDriver.GC_GUID);
            MyDic.Add("HDCP", HeciDriver.HDCP_GUID);
            MyDic.Add("PTHI", HeciDriver.HECI_PTHI_GUID);
            MyDic.Add("WATCHDOG", HeciDriver.HECI_WATCHDOG_GUID);
            MyDic.Add("MDES", HeciDriver.MDES_GUID);
            MyDic.Add("MKHIFIXED", HeciDriver.MKHI_FIXED_GUID);
            MyDic.Add("MKHI", HeciDriver.MKHI_GUID);
            MyDic.Add("NFC", HeciDriver.NFC_GUID);
            MyDic.Add("NFCINFO", HeciDriver.NFC_INFO_GUID);
            MyDic.Add("PAVP", HeciDriver.PAVP_GUID);
            MyDic.Add("WIDI", HeciDriver.WIDI_GUID);
            MyDic.Add("EWS", HeciDriver.EWS_GUID);
            MyDic.Add("IPT", HeciDriver.IPT_GUID);
            MyDic.Add("DAL", HeciDriver.DAL_GUID);
            MyDic.Add("AFWS", HeciDriver.AFWS_GUID);
            MyDic.Add("ICC", HeciDriver.ICC_GUID_DYN);
            MyDic.Add("ICC_DYN", HeciDriver.ICC_GUID_DYN);
            MyDic.Add("ICC_FIX", HeciDriver.ICC_GUID_FIX);
            MyDic.Add("AMTHI", HeciDriver.AMTHI_GUID);

            MyDic.Add("LPB", HeciDriver.LPB_GUID);

            this.first_time = 1;
            this.iteration = 0;
            this.interval = send_interval;
            foreach (KeyValuePair<String, Guid> entry in MyDic)
            {
                if (entry.Key == heciServiceName)
                {
                    this.heciGuid = entry.Value;
                    this.publisher = new HeciDriver(this.heciGuid, false);
                    break;
                }
            }
            if (this.heciGuid == Guid.Empty)
            {
                string listGuid = string.Empty;
                foreach (KeyValuePair<String, Guid> entry in MyDic)
                {
                    listGuid += entry.Key + ", ";
                }
                throw new Exception(String.Format("Invalid or no GUID Alias provided. List of supported GUID are {0}", listGuid));
                //return;
            }

            /* reset log file*/
            System.IO.File.WriteAllText(@"ReplayFuzzer.log","");
            this.iteration = (int)jumpto;
            return;

        }


        private void timer_callback(Object source, System.Timers.ElapsedEventArgs e)
        {
            Console.WriteLine("The Elapsed event was raised at {0}", e.SignalTime);
            
            try
            {
                this.publisher.close();
                this.publisher.close();
                Thread.Sleep(1000);
                this.publisher = new HeciDriver(this.heciGuid, false);
            }
            catch (Exception e1)
            {
                Console.WriteLine("Heci problem");
                try
                {
                    Thread.Sleep(1000);
                    this.publisher.close();
                    this.publisher = new HeciDriver(this.heciGuid, false);
                }
                catch (Exception e2)
                {
                    Console.WriteLine("Heci problem 2");
                    try
                    {
                        Thread.Sleep(1000);
                        this.publisher.close();
                        this.publisher = new HeciDriver(this.heciGuid, false);
                    }
                    catch (Exception e3)
                    {
                        Console.WriteLine("Heci problem 2");
                    }
                    
                }
            }

        }
              
        public void playStream(byte[][] stream, int curr_fuzzed = -1)
        {
            string output_str;
            if (/*1 == this.first_time*/ curr_fuzzed < 0)
            {
                output_str = string.Format("Playing Stream, iteration: (ORIGINAL)\n");
                this.first_time = 0;
            }
            else
            {
                output_str = string.Format("Playing Stream, iteration: ({0})\n", this.iteration);
                this.iteration += 1;
            }
            Console.Write(output_str);
            System.IO.File.AppendAllText(@"ReplayFuzzer.log", output_str);
            
            for (int i = 0; i < stream.GetLength(0); ++i) 
            {
                byte [] msg = new byte[maxMsgLength];
                if (i == curr_fuzzed)
                {
                    output_str = string.Format("\tSending part ({0}*)\n", i);
                    Console.Write(output_str);
                    System.IO.File.AppendAllText(@"ReplayFuzzer.log", output_str);
                    if (true == FwHeciClientReplayFuzzer.GlobalVars.debug)
                    {
                        Console.WriteLine(String.Format("\t{0}", Encoding.Default.GetString(stream[i])));
                    }

                }
                else
                {
                    output_str = string.Format("\tSending part ({0})\n", i);
                    Console.Write(output_str);
                    System.IO.File.AppendAllText(@"ReplayFuzzer.log", output_str);
                    if (true == FwHeciClientReplayFuzzer.GlobalVars.debug)
                    {
                        Console.WriteLine(String.Format("\t{0}", Encoding.Default.GetString(stream[i])));
                    }
                }
                try
                {
                    if (false== FwHeciClientReplayFuzzer.GlobalVars.debug)
                    {
                        /*
                        if (0 == this.iteration % 500)
                        {
                            try
                            {
                                this.publisher.close();
                                this.publisher = new HeciDriver(this.heciGuid, false);
                            }
                            catch (Exception e)
                            {
                                Console.WriteLine("Heci problem");
                                try
                                {
                                    this.publisher.close();
                                    this.publisher = new HeciDriver(this.heciGuid, false);
                                }
                                catch (Exception e2)
                                {
                                    Console.WriteLine("Heci problem 2");
                                }
                            }

                        }
                        */
                        //Console.WriteLine('\t' + Encoding.Default.GetString(stream[i]));
                        //this.publisher.SendMessage(stream[i], interval);
                        int send_interval = 1500;

                        var timer = new System.Timers.Timer(send_interval);
                        timer.AutoReset = false;
                        timer.Elapsed += timer_callback;
                        //timer.Start();
                        
                        //timer.Stop();

                        try
                        {
                            this.publisher.SendMessage(stream[i], interval);
                            //Thread.Sleep(2);
                            this.publisher.ReadMessage(ref msg, interval);
                         //this.publisher.ReadMessageAsync(ref msg, send_interval);
                        }
                        catch (Exception e)
                        {
                        }
                    }
                   
                 
                }
                catch (Exception e)
                {
                    if (e.Message.Contains("I/O operation has been aborted"))
                    {
                        Console.WriteLine("I/O was cancelled");
                        //continue;
                    }
                    else if (e.Message.Contains("The operation has timed out"))
                    {
                        Console.WriteLine("timeout");
                        continue;
                    }
                    else
                    {
                        Console.WriteLine("\t\tException --- " + e.Message);
                        Thread.Sleep(30);
                    }
                    
                    foreach (KeyValuePair<String, Guid> entry in MyDic)
                    {
                        if (entry.Key == this.heciServiceName)
                        {
                            this.heciGuid = entry.Value;
                            this.publisher.close();
                            //this.publisher = null;
                            this.publisher = new HeciDriver(heciGuid, false);
                            break;
                        }
                    }
                    
                    
                    continue;

                }

            }
        }
    }
}

 