using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Net.Sockets;
using System.Net;
using System.Threading;

namespace MonitorUtils
{
    public class FWResetMonitor:IMonitor
    {
        const String FW_RESET_EVENT = "FW_RESET_EVENT";
        //event hadlers
        public delegate void NotifyFWResetFailure();
        public static event NotifyFWResetFailure FWResetFailureEvent;

        private byte[] byteData = new byte[1024];
        private Socket serverSocket;
        private Thread runUdpServerThread;
        private string _bindIP, _bindProt;

        /// <summary>
        /// Initialize the IP and Port to bing the UDP monitoring to.
        /// </summary>
        /// <param name="ipToBind">IP address to bind</param>
        /// <param name="portToBind">Port to bing</param>
        public FWResetMonitor(string ipToBind,string portToBind)
        {
            _bindIP = ipToBind;
            _bindProt = portToBind;
        }

        public bool getCurrentStatus() 
        {
            throw new Exception("No implimented in this monitor");
        }

        /// <summary>
        /// Run the monitor thread in an endless loop.
        /// User can register to events success/fail notifications.
        /// </summary>
        public void runMonitor()
        {
            serverSocket = new Socket(AddressFamily.InterNetwork,
                                        SocketType.Dgram, ProtocolType.Udp);

            serverSocket.SetSocketOption(SocketOptionLevel.Socket, SocketOptionName.ReuseAddress, true);

            IPEndPoint ipEndPoint = new IPEndPoint(IPAddress.Parse(_bindIP), Convert.ToInt32(_bindProt));

            //Bind this address to the server
            serverSocket.Bind(ipEndPoint);

            runUdpServerThread = new Thread(runServer);
            runUdpServerThread.Start();            
        }

        /// <summary>
        /// Stop the FW Reset thread.
        /// </summary>
        public void stopMonitor()
        {
            try
            {
                runUdpServerThread.Abort();
            }
            catch (Exception) { }

            try
            {
                serverSocket.Close();
            }
            catch (Exception) { }
        }

        ~FWResetMonitor()
        {
            stopMonitor();
        }

        private void runServer()
        {
            while (true)
            {
                //Start receiving data
                int x = serverSocket.Receive(byteData);
                if( x>0)
                    FWResetFailureEvent();
                //String tmpStr = Encoding.GetEncoding(1251).GetString(byteData, 0, x);
                
                //if (tmpStr.StartsWith(FW_RESET_EVENT))
                //    FWResetFailureEvent();
            }
        }
    }
}
