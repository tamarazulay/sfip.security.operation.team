using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using PublisherUtils;
using System.Net.Sockets;
using System.Net;

namespace Publishers
{
    public class Tcp:IPublisher
    {

        protected string _ip;
        protected int _timeout, _port;
        protected Socket socket;
        protected IPEndPoint ipEP;

        public Tcp(string ip,int port,int timeout=5000)
        {
            _ip = ip;
            _port = port;
            _timeout = timeout;
        }
        #region IPublisher Members

        public void open()
        {
            ipEP = new IPEndPoint(IPAddress.Parse(_ip), _port);
            socket = new Socket(AddressFamily.InterNetwork, SocketType.Stream, ProtocolType.Tcp);
            socket.Connect(ipEP);
            socket.SendTimeout = _timeout;
            socket.ReceiveTimeout = _timeout;        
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
            socket.Send(data);
        }

        public void output(string data)
        {
            socket.Send(System.Text.Encoding.UTF8.GetBytes(data));
        }

        /// <summary>
        /// Receive data from the TCP socket
        /// </summary>
        /// <param name="sizeOfBuffer">The size of the buffer</param>
        /// <returns></returns>
        public byte[] input(int sizeOfBuffer)
        {
           
            byte[] data = new byte[sizeOfBuffer];
            socket.Receive(data);

            return data;
        }

        /// <summary>
        /// Receive data from the TCP socket, 
        /// the buffer size it will be the maximum size of the socket buffer
        /// </summary>
        /// <returns></returns>
        public byte[] input()
        {
            return input(socket.ReceiveBufferSize);
        }

        public void accept()
        {
            throw new NotImplementedException();
        }

        ~Tcp()
        {
            this.close();
        }

        #endregion
    }

    public class TcpServer : Tcp
    {
        TcpListener _TcpListener;
        IPAddress ipAd;

        public TcpServer(string ip, int port, int timeout = 5000) :
            base(ip, port, timeout)
        {

        }

        public void open()
        {
            ipAd = IPAddress.Parse(_ip);
            _TcpListener = new TcpListener(ipAd, _port);
            _TcpListener.Start();
        }

        public void accept()
        {
            socket = _TcpListener.AcceptSocket();
        }

        public void close()
        {
            if (socket != null)
            {
                socket.Shutdown(SocketShutdown.Both);
                socket.Close();
            }

            if (_TcpListener != null)
            {
                _TcpListener.Stop();
            }
        }

        ~TcpServer()
        {
            this.close();
        }

    }
}
