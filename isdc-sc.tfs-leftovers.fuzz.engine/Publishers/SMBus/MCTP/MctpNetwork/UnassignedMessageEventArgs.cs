using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using MctpCommonDataStructures;

namespace MCTPManager.MCTP.MctpNetwork
{
    public class UnassignedMessageEventArgs:EventArgs
    {
        /// <summary>
        /// Message header
        /// </summary>
        public MctpHeader MessageHeader { get; private set; }
        /// <summary>
        /// Message payload
        /// </summary>
        public byte[] MessagePayload { get; private set; }
        /// <summary>
        /// Initialize <see cref=" MCTPManager.MCTP.MctpNetwork.UnassignedMessageEventArgs"/>
        /// </summary>
        /// <param name="header"></param>
        /// <param name="payload"></param>
        public UnassignedMessageEventArgs(MctpHeader header, byte[] payload)
        {
            MessageHeader = header;
            MessagePayload = payload;
        }
    }
}
