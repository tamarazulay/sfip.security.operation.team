using System;
using System.Collections.Generic;
using System.Text;
using System.Diagnostics;
using System.Net.NetworkInformation;
using System.IO;
using System.Threading;


namespace MonitorUtils
{
    public class PingMonitor : IMonitor
    {
        private const String PING_FAILURE_REQUEST_TIMED_OUT = "request timed out.";
        private const String PING_FAILURE_DESTINATION_HOST_UNREACHABLE = "destination host unreachable.";
        private const String PING_FAILURE_HARDWARE_ERROR = "hardware error.";
        private const String PING_FAILURE_UNKNOWN_HOST = "unknown host.";

        private Process proc;
        private string _dstIP;
        private Boolean done = false;
        private bool status = false;

        //event hadlers
        public delegate void NotifyPingFailure();
        public delegate void NotifyPingSuccess();
        public static event NotifyPingFailure PingFailureEvent;
        public static event NotifyPingSuccess PingSuccessEvent;

        /// <summary>
        /// Get the current status of the monitor in a sync mode
        /// </summary>
        /// <returns>true/false</returns>
        public bool getCurrentStatus()
        {
            done = false;
            status = false;

            proc = new Process();
            proc.StartInfo.FileName = Environment.SystemDirectory + "\\ping.exe";
            proc.StartInfo.Arguments = _dstIP + " -n 1";
            runApplication();

            while (!done)
            {
                Thread.Sleep(100);
            }
            return status;
        }
        /// <summary>
        /// Init the target address to ping
        /// </summary>
        /// <param name="dstIP">Destination address to ping</param>
        public PingMonitor(string dstIP)
        {
            _dstIP = dstIP;
        }

        /// <summary>
        /// Start a monitor thread in an endless loop.
        /// User can register to a event for fail/success notification.
        /// </summary>
        public void runMonitor()
        {
            proc = new Process();
            proc.StartInfo.FileName = Environment.SystemDirectory + "\\ping.exe";
            proc.StartInfo.Arguments = _dstIP + " -t";
            runApplication(); 
        }

        private void runApplication()
        {
            // set up output redirection 
            proc.StartInfo.RedirectStandardOutput = true;
            proc.StartInfo.RedirectStandardError = true;
            proc.EnableRaisingEvents = true;
            proc.StartInfo.CreateNoWindow = true;
            proc.StartInfo.UseShellExecute = false;
            // see below for output handler 
            proc.ErrorDataReceived += proc_DataReceived;
            proc.OutputDataReceived += proc_DataReceived;
            Directory.SetCurrentDirectory(proc.StartInfo.FileName.Substring(0, proc.StartInfo.FileName.LastIndexOf("\\")));
            proc.Start();

            proc.BeginErrorReadLine();
            proc.BeginOutputReadLine();

            //proc.WaitForExit(); 
        }

        /// <summary>
        /// Stop ping monitor thread.
        /// </summary>
        public void stopMonitor()
        {
            if (proc != null && !proc.HasExited)
            {
                Directory.SetCurrentDirectory(proc.StartInfo.FileName.Substring(0, proc.StartInfo.FileName.LastIndexOf("\\")));
                proc.Kill();
            }
        }

        private void proc_DataReceived(object sender, DataReceivedEventArgs e)
        {
            if (e.Data != null && e.Data.ToString() != "")
            {
                //need to update the event handler 
                //when lost of ping occured
                if (e.Data.ToString().ToLower().Contains(PING_FAILURE_REQUEST_TIMED_OUT) ||
                    e.Data.ToString().ToLower().Contains(PING_FAILURE_DESTINATION_HOST_UNREACHABLE) ||
                    e.Data.ToString().ToLower().Contains(PING_FAILURE_HARDWARE_ERROR) ||
                    e.Data.ToString().ToLower().Contains(PING_FAILURE_UNKNOWN_HOST) ||
                    e.Data.ToString().ToLower().Contains("ping request could not find host")
                    )
                {
                    if( null != PingFailureEvent)
                        PingFailureEvent();
                    status = false;

                    lock((object)done)
                    {
                        done = true;
                    }
                }
                else if (e.Data.ToString().IndexOf(("Reply from")) >= 0)
                {
                    if (null != PingSuccessEvent)
                        PingSuccessEvent();
                    status = true;
                    lock ((object)done)
                    {
                        done = true;
                    }
                }
            }
        }

        ~PingMonitor()
        {
            try
            {
                Directory.SetCurrentDirectory(proc.StartInfo.FileName.Substring(0, proc.StartInfo.FileName.LastIndexOf("\\")));
                proc.Kill();
            }
            catch (Exception) { }
        }
    }
}
