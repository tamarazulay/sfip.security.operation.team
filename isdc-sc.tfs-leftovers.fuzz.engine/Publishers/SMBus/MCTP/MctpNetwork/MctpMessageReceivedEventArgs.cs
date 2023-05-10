using System;
using MctpCommonDataStructures;
using MCTPManager.MCTP.Transport;

namespace MCTPManager.MCTP.MctpNetwork
{
    /// <summary>
    /// Used in MctpMessageReceived event
    /// </summary>
    public class MctpMessageReceivedEventArgs : EventArgs               
    {
        /// <summary>
        /// Initialize the new instance of  MctpMessageReceivedEventArgs
        /// </summary>
        /// <param name="transport">Mctp transport of incoming message </param>
        /// <param name="header">Header of received message</param>
        /// <param name="payload">Payload that coming with received message</param>
        /// <param name="senderAddress">Sender address of incoming message</param>
        internal MctpMessageReceivedEventArgs(
            MctpTransport transport,
            MctpHeader header,
            byte[] payload,
            IMctpTransportPhysicalAddress senderAddress)
        {
            Transport = transport;
            Header = header;
            Payload = payload;
            SenderAddress = senderAddress;
        }

        /// <summary>
        /// Mctp transport of incoming message 
        /// </summary>
        public MctpTransport Transport { private set; get; }
        
        /// <summary>
        ///Incoming message header 
        /// </summary>
        public MctpHeader Header { private set; get; }


        /// <summary>
        /// Payload that coming with received message
        /// </summary>
        public byte[] Payload { private set; get; }

        /// <summary>
        /// Sender address of incoming message
        /// </summary>
        public IMctpTransportPhysicalAddress SenderAddress { private set; get; }
    }

}
