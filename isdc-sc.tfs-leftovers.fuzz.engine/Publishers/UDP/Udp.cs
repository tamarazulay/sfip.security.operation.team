using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using PublisherUtils;
using System.Net;
using System.Net.Sockets;

namespace Publishers
{
    public class Udp:IPublisher
    {
        string  _DstIP, _DstPort, _BindIP,_BindPort;
        int _timeout;
        Socket socket;
        IPEndPoint ipEP;
        EndPoint ipEP_Bind;

        public Udp(string DstIP, string DstPort, string BindIP, string BindPort, int timeout = 5000)
        {
            _DstIP = DstIP;
            _DstPort = DstPort;
            _BindIP = BindIP;
            _BindPort = BindPort;
            _timeout = timeout;
        }
        #region IPublisher Members

        public void open()
        {
            socket = new Socket(AddressFamily.InterNetwork, SocketType.Dgram, ProtocolType.Udp);
            ipEP = new IPEndPoint(IPAddress.Parse(_DstIP), Convert.ToInt32(_DstPort));
            ipEP_Bind = (EndPoint)(new IPEndPoint(IPAddress.Parse(_BindIP), Convert.ToInt32(_BindPort)));
            socket.ReceiveTimeout = _timeout;
            socket.SendTimeout = _timeout;
        }

        public void close()
        {
            if (socket != null)
            {
                socket.Shutdown(SocketShutdown.Both);
                socket.Close();
            }
        }

        public void output(byte[] data)
        {
            if (socket != null)
            {
                socket.SendTo(data, ipEP);
            }
        }

        public void output(string data)
        {
            if (socket != null)
            {
                socket.SendTo(System.Text.Encoding.UTF8.GetBytes(data), ipEP);
            }
        }

        public byte[] input()
        {
            byte[] data = new byte[0];
            socket.ReceiveFrom(data, ref ipEP_Bind);

            return data;
        }

        public void accept()
        {
            throw new NotImplementedException();
        }

        #endregion

        ~Udp()
        {
            this.close();
        }
    }

    public class UdpServer:IPublisher
    {
        string  _BindIP,_BindPort;
        int _timeout;
        Socket socket;
        IPEndPoint ipEP;
        EndPoint ep;

        public UdpServer(string BindIP, string BindPort, int timeout = 5000)
        {
            _BindIP = BindIP;
            _BindPort = BindPort;
            _timeout = timeout;
        }


        #region IPublisher Members

        public void open()
        {
            socket = new Socket(AddressFamily.InterNetwork, SocketType.Dgram, ProtocolType.Udp);
            ipEP = new IPEndPoint(IPAddress.Parse(_BindIP), Convert.ToInt32(_BindPort));
            ep = (EndPoint)ipEP;
            socket.Bind(ipEP);
            socket.ReceiveTimeout = _timeout;
            socket.SendTimeout = _timeout;
        }

        public void close()
        {
            if (socket != null)
            {
                socket.Shutdown(SocketShutdown.Both);
                socket.Close();
            }
        }

        public void output(byte[] data)
        {
            socket.SendTo(data, ep);
        }

        public void output(string data)
        {
            throw new NotImplementedException();
        }

        public byte[] input()
        {
            byte[] data = new byte[0];
            socket.ReceiveFrom(data, ref ep);

            return data;
        }

        public void accept()
        {
            throw new NotImplementedException();
        }

        #endregion

        ~UdpServer()
        {
            this.close();
        }
    }
}
