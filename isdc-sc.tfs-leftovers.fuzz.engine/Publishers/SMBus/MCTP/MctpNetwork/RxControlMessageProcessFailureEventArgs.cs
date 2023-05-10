using System;
using MctpCommonDataStructures;
using MCTPManager.MCTP.Transport;

namespace MCTPManager.MCTP.MctpNetwork
{
    /// <summary>
    /// Define control message failure error type
    /// </summary>
    public enum RxControlMessageProcessFailureReason
    {
        InsufficientControlMessageData,
        ControlMessageProcessError,
        ControlMessageSendFailure,
        WrongControlMessageTagOwnerType

    }
    /// <summary>
    /// Used in <see cref="MctpDevice.RxControlMessageFailure"/> event
    /// </summary>
    public class RxControlMessageProcessFailureEventArgs : EventArgs
    {
        //MctpControlMessageType MessageType, MctpControlMessageActivity Activity, MCTP_HEADER Header, byte[] packet

        /// <summary>
        /// Initialize the new instance of  <see cref="RxControlMessageProcessFailureEventArgs"/>
        /// </summary>
        /// <param name="header"></param>
        /// <param name="packet">Payload that coming with received message</param>
        /// <param name="messageType"></param>
        internal RxControlMessageProcessFailureEventArgs(
            RxControlMessageProcessFailureReason messageType,
            MctpHeader header,
            byte[] packet)
        {
            FailureReason = messageType;
            Header = header;
            Payload = packet;
        }

        /// <summary>
        /// Control message failure type
        /// </summary>
        public RxControlMessageProcessFailureReason FailureReason { private set; get; }


        /// <summary>
        /// Mctp header of control message
        /// </summary>
        public MctpHeader Header { private set; get; }

        /// <summary>
        /// Payload that coming with received message
        /// </summary>
        public byte[] Payload { private set; get; }
    }
}
