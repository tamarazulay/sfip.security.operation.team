using MctpCommonDataStructures;

namespace MCTPManager.MCTP.Transport
{
    using System;

    /// <summary>
    /// Used in MctpMessageReceived event
    /// </summary>
    public class TransportLayerErrorEventArgs : EventArgs               
    {
        /// <summary>
        /// Initialize instance of TransportLayerErrorEventArgs
        /// </summary>
        /// <param name="transportErrorType">Error type</param>
        /// <param name="physicalLayerData">Physical medium data</param>
        /// <param name="messageHeader">MCTP error cause message header</param>
        /// <param name="payloadData">MCTP error cause message payload data</param>
        /// <param name="senderAddress">MCTP error cause message sender address</param>
        /// <param name="errorDescription">Error description</param>
        internal TransportLayerErrorEventArgs(
            TransportErrorType transportErrorType,
            byte[] physicalLayerData,
            MctpHeader messageHeader,
            byte[] payloadData,
            IMctpTransportPhysicalAddress senderAddress,
            string errorDescription)
        {
            ErrorType = transportErrorType;
            MessageHeader = messageHeader;
            PhysicalLayerData = physicalLayerData;
            Payload = payloadData;
            SenderAddress = senderAddress;
            ErrorDescription = errorDescription;

        }
        internal TransportLayerErrorEventArgs(
            TransportErrorType transportErrorType,byte[] physicalLayerData, IMctpTransportPhysicalAddress senderAddress,string errorDescription)
            : this(transportErrorType, physicalLayerData, null, null, senderAddress, errorDescription) { }
        internal TransportLayerErrorEventArgs(
            TransportErrorType transportErrorType,            
            MctpHeader messageHeader,
            byte[] payloadData,
            IMctpTransportPhysicalAddress senderAddress,
            string errorDescription):this(transportErrorType,null,messageHeader,payloadData,senderAddress,errorDescription) {}

        /// <summary>
        /// The error type
        /// </summary>
        public TransportErrorType ErrorType { private set; get; }
        /// <summary>
        /// MCTP error cause message header if parsed or null
        /// </summary>
        public MctpHeader MessageHeader { private set; get; }

        /// <summary>
        /// Physical layer data received by physical medium if available or null 
        /// </summary>
        public byte[] PhysicalLayerData { private set; get; }

        /// <summary>
        /// MCTP error cause sender address if parsed or <see langword="null"/>
        /// </summary>
        public IMctpTransportPhysicalAddress SenderAddress { private set; get; }

        /// <summary>
        /// MCTP error cause payload data if parsed or <see langword="null"/>
        /// </summary>
        public byte[] Payload { private set; get; }
        /// <summary>
        /// The error description
        /// </summary>
        public string ErrorDescription { private set; get; }
    }

}
