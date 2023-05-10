using System;
using System.Collections.Generic;
using MctpCommonDataStructures;
using MctpCommonTools;

namespace MCTPManager.MCTP.Transport
{
    /// <summary>
    /// MctpMessageReceived prototype
    /// </summary>
    /// <param name="transport">Transport that sent the message</param>
    /// <param name="header">Mctp header of message received</param>
    /// <param name="payload">payload in the message transport</param>
    /// <param name="senderAddress">packet sender physical address</param>
    public delegate bool MctpRxComplete(
        MctpTransport transport, MctpHeader header, byte[] payload, IMctpTransportPhysicalAddress senderAddress);

    /// <summary>
    /// Transport level error type
    /// </summary>
    public enum TransportErrorType
    {
        /// <summary>
        /// Physical data  layer (e.g. PCI, SMBUS or etc) specific eror
        /// </summary>
        PhysicalLayerDataError,
        /// <summary>
        /// Data intefrity check error
        /// </summary>
        DataIntegrity,
        /// <summary>
        /// The size of received data is too small or it increased the size allowed by current physical layer
        /// </summary>
        InsufficientDataSize,
        /// <summary>
        /// The data packet lost, the sequence in packets disrupted or data packet received with timeout
        /// </summary>
        TransactionSequenceError,

    }


    /// <summary>
    /// MCTP Transport is responsible for receiving and sending MCTP
    /// messages, including splitting and un-splitting packets and parsing
    /// raw received from physical medium raw data to MCTP relevant structures.
    /// </summary>
    public abstract class MctpTransport
    {
        #region Ctor

        /// <summary>
        /// Initialize instance of MctpTransport
        /// </summary>
        protected MctpTransport()
        {
            MaxPacketSequence = MAX_SEQUENCE;
        }

        #endregion

        #region Constants

        private const byte MAX_SEQUENCE = 4;

        #endregion

        #region Private data members

        private readonly Dictionary<MctpHeader, AssemblyMessage> _incomingMessagesStore =
            new Dictionary<MctpHeader, AssemblyMessage>(new MessageComparer());

        private readonly object _parseReceivedMessageLocker = new object();
        private readonly object _sendMessageLocker = new object();

        /// <summary>
        /// callback called on incoming messages
        /// </summary>
        protected MctpRxComplete ReceivedMessagesCallback;

        #endregion

        #region Private Methdos

        /// <summary>
        /// When overrides in inherited returns a new, unused message tag (used to send new requests)
        /// </summary>
        /// <returns>New message tag</returns>
        protected abstract int MctpGetNewMessageTag();

        /// <summary>
        /// Returns message tag based on current tag
        /// </summary>
        /// <returns></returns>
        private int MctpGetNewMessageSequence(byte currentSequence)
        {
            return (int) ((currentSequence + 1)%MaxPacketSequence);
        }

        /// <summary>
        /// Calculate the field represents the physical addressing and framing
        /// information that is used for transferring MCTP packets between
        /// devices on a particular physical medium. The size and type of any
        /// sub-fields or data within this field are defined by the
        /// corresponding transport binding specification for MCTP messaging on
        /// a given medium (for example, MCTP over SMBus, MCTP over PCIe, and so
        /// on).
        /// </summary>
        /// <param name="pMessage">message to send over MCTP(this message include MCTP payload data only)</param>
        /// <param name="messageLength">message length</param>
        /// <param name="mctpHeader">MCTP message header</param>
        /// <param name="sourcePhysicalAddress">Source physical address</param>
        /// <param name="targetPhysicalAddress">physical medium target address</param>
        /// <returns>byte array represents the medium header</returns>
        protected abstract byte[] CalculatePhysicalMediumSpecificHeader(byte[] pMessage, uint messageLength,
                                                                        MctpHeader mctpHeader,
                                                                        IMctpTransportPhysicalAddress
                                                                            sourcePhysicalAddress,
                                                                        IMctpTransportPhysicalAddress
                                                                            targetPhysicalAddress);

        /// <summary>
        /// This field represents any additional medium-specific trailer fields
        /// (if any) that are required for transferring MCTP packets between
        /// devices on a particular physical medium. A typical use of this field
        /// would be to hold per-packet data integrity fields (for example CRC,
        /// checksum, and so on) that would be specified for the particular
        /// medium
        /// </summary>
        /// <param name="pMessage">message to send over MCTP(this message include MCTP payload data only)</param>
        /// <param name="messageLength">message length</param>
        /// <param name="mctpHeader">MCTP message header</param>
        /// <param name="sourcePhysicalAddress">Source physical address</param>
        /// <param name="targetPhysicalAddress">physical medium target address</param>
        /// <returns>byte array represents the medium trailer</returns>
        protected abstract byte[] CalculatePhysicalMediumSpecificTrailer(byte[] pMessage, uint messageLength,
                                                                         MctpHeader mctpHeader,
                                                                         IMctpTransportPhysicalAddress
                                                                             sourcePhysicalAddress,
                                                                         IMctpTransportPhysicalAddress
                                                                             targetPhysicalAddress);

        protected abstract byte[] CalculatePhysicalMediumSpecificHeader(byte[] pMessage, uint messageLength,
                                                                         IMctpTransportPhysicalAddress
                                                                             sourcePhysicalAddress,
                                                                         IMctpTransportPhysicalAddress
                                                                             targetPhysicalAddress);

        protected abstract byte[] CalculatePhysicalMediumSpecificTrailer(byte[] pMessage, uint messageLength,
                                                                         IMctpTransportPhysicalAddress
                                                                             sourcePhysicalAddress,
                                                                         IMctpTransportPhysicalAddress
                                                                             targetPhysicalAddress);

        /// <summary>
        /// Execute transport error event
        /// </summary>
        /// <param name="args">Transport error event args</param>
        protected void ExecuteTransportError(TransportLayerErrorEventArgs args)
        {
            if (TransportError != null)
            {
                TransportError(this, args);
            }
        }

        /// <summary>
        /// Handle incoming message data and assemble the messages if message is valid forward the message over the callback
        /// </summary>
        /// <param name="initialDataBuffer">Initial data received by physical</param>
        /// <param name="header">Message header</param>
        /// <param name="payload">Message payload</param>
        /// <param name="senderAddress">sender address of incoming message</param>
        protected void HandleIncomingMessage(byte[] initialDataBuffer, MctpHeader header, byte[] payload,
                                             IMctpTransportPhysicalAddress senderAddress)
        {
            lock (_parseReceivedMessageLocker)
            {
                byte som = header.SOM;
                byte eom = header.EOM;
                byte ep = header.SourceEndpointId;
                /*************************transaction not stored******************************************************/
                if (!_incomingMessagesStore.ContainsKey(header))
                {
                    if (eom == 1)
                    {
                        if (som == 1)
                        {
                            //deliver to EP(single message trasaction)
                            // Pass the rx to the application););
                            if (ReceivedMessagesCallback != null)
                            {
                                ReceivedMessagesCallback(this, header, payload,
                                                         senderAddress);
                            }

                            return;
                        } //eom==1 som==0
                        string errorString =
                            string.Format(
                                "MCTP messages assembly error. EOM={0}, SOM={1} ." +
                                " \"Last\" packet of fragmented transaction received while packet of fragmented transaction received while the" +
                                " transaction with the same combination of TagOwner SourceIP and Message Tag was never started or dropped.",
                                som, eom);
                        ExecuteTransportError(
                            new TransportLayerErrorEventArgs(
                                TransportErrorType.TransactionSequenceError, initialDataBuffer,
                                senderAddress, errorString));
                        //protocol error the message should beguine with EOM==0 or first packet was missed -  drop the packet
                        return;
                    }
                    if (som == 0) //eom==0 som==0
                    {
                        //protocol error middle packet received
                        string errorString =
                            string.Format(
                                "MCTP messages assembly error. EOM={0}, SOM={1} ." +
                                " \"Middle\" packet of fragmented transaction received while the" +
                                " transaction with the same combination of TagOwner SourceIP and Message Tag was never started or dropped.",
                                som, eom);
                        ExecuteTransportError(
                            new TransportLayerErrorEventArgs(
                                TransportErrorType.TransactionSequenceError, initialDataBuffer,
                                senderAddress, errorString));
                        return;
                    }
                    //eom==0 som==1
                    //add the first transaction packet
                    _incomingMessagesStore.Add(header, new AssemblyMessage(header, payload));
                    return;
                }
                /*************************transaction stored******************************************************/
                AssemblyMessage assemblyMessage = _incomingMessagesStore[header];
                if (eom == 1)
                {
                    if (som == 1) //som==1 eom==1 - single packet transaction
                    {
                        //deliver to EP(single message trasaction)
                        // Pass the rx to the application););
                        if (ReceivedMessagesCallback != null)
                        {
                            ReceivedMessagesCallback(this, header, payload,
                                                     senderAddress);
                        }
                        _incomingMessagesStore.Remove(header);
                        //protocol error  - end message not received for stored transaction messages
                        string errorString =
                            string.Format(
                                "MCTP messages assembly error. EOM={0}, SOM={1} . New packet received while the current started transaction not ended." +
                                " Transaction with MessageTag={2} and EP={3} dropped",
                                som, eom, assemblyMessage.Header.MessageTag, ep);
                        ExecuteTransportError(
                            new TransportLayerErrorEventArgs(
                                TransportErrorType.TransactionSequenceError,
                                initialDataBuffer, senderAddress, errorString));
                        return;
                    }
                    //som==0 eom==1 - last packet of started transaction

                    if (CheckIncomingPacketTimeoutSequence(header, initialDataBuffer, senderAddress))
                    {
                        assemblyMessage.AssemblyData(ep, payload); //update data
                        // send updated message data
                        // Pass the rx to the application););
                        if (ReceivedMessagesCallback != null)
                        {
                            ReceivedMessagesCallback(this, assemblyMessage.Header, assemblyMessage.Payload,
                                                     senderAddress);
                        }
                        _incomingMessagesStore.Remove(header); //clean updated data
                    }
                    return;
                }
                if (som == 0) //middle packet som==0 eom==0
                {
                    if (CheckIncomingPacketTimeoutSequence(header, initialDataBuffer, senderAddress))
                    {
                        assemblyMessage.AssemblyData(ep, payload); //update data
                    }
                }
                else //som==1 eom==0 new transaction started
                {
                    //Protocol error  - transaction not completed while the new started drop the transaction
                    string errorString =
                        string.Format(
                            "MCTP messages assembly error. EOM={0}, SOM={1} . New packet received while the current started transaction not ended." +
                            " Transaction with MessageTag={2} and EP={3} dropped",
                            som, eom, assemblyMessage.Header.MessageTag, ep);
                    ExecuteTransportError(
                        new TransportLayerErrorEventArgs(
                            TransportErrorType.TransactionSequenceError,
                            initialDataBuffer, senderAddress, errorString));
                    _incomingMessagesStore.Remove(header);
                    //add the first transaction packet
                    _incomingMessagesStore.Add(header, new AssemblyMessage(header, payload));
                }
            }
        }


        /// <summary>
        /// Helper method for <see cref="HandleIncomingMessage"/> check if incoming message data is valid to currently stored data
        /// </summary>
        /// <param name="mctpHeader">header of incoming message</param>
        /// <param name="initialDataBuffer">Physical medium initial data</param>
        /// <param name="senderAddress">Packet sender address</param>
        /// <returns><see langword="true"/> if data is valid otherwise <see langword="false"/></returns>
        private bool CheckIncomingPacketTimeoutSequence(MctpHeader mctpHeader, byte[] initialDataBuffer,
                                                        IMctpTransportPhysicalAddress senderAddress)
        {
            byte som = mctpHeader.SOM;
            byte eom = mctpHeader.EOM;
            byte ep = mctpHeader.SourceEndpointId;
            byte seq = mctpHeader.Sequence;
            bool status = true;
            AssemblyMessage assemblyMessage = _incomingMessagesStore[mctpHeader];
            if (DateTime.Now.Subtract(assemblyMessage.IncomingDateTime) > MessageAssemblyTimeout)
            {
                //protocol error  - timeout expired drop the packet, drop the transaction
                string errorString =
                    string.Format(
                        "MCTP messages assembly error. EOM={0}, SOM={1} . Last stored transaction packet received {4}" +
                        " Transaction with MessageTag={2} and EP={3} timeout exceeded dropped",
                        som, eom, assemblyMessage.Header.MessageTag, ep, assemblyMessage.IncomingDateTime);
                ExecuteTransportError(
                    new TransportLayerErrorEventArgs(
                        TransportErrorType.TransactionSequenceError,
                        initialDataBuffer, senderAddress, errorString));
                status = false;
            }
            else if (seq != MctpGetNewMessageSequence(assemblyMessage.Header.Sequence))
            {
                string errorString =
                    string.Format(
                        "MCTP messages assembly error. EOM={0}, SOM={1} . Packet with sequence {2} received while  transaction with tag {3} stored" +
                        " The transaction with message tag dropped {4} dropped.",
                        som, eom, seq, assemblyMessage.Header.Sequence, assemblyMessage.Header.MessageTag);
                ExecuteTransportError(
                    new TransportLayerErrorEventArgs(
                        TransportErrorType.TransactionSequenceError,
                        initialDataBuffer, senderAddress, errorString));
                //protocol error sequence disrupted discard the message
                status = false;
            }
            if (!status)
                _incomingMessagesStore.Remove(mctpHeader);
            return status;
        }

        #endregion

        #region Properties and Events

        /// <summary>
        /// Max message length included Medium specific header
        /// </summary>
        protected abstract uint MaxMediumSpecificHeaderLength { get; }

        /// <summary>
        /// Max message length included Medium specific header
        /// </summary>
        protected abstract uint MaxMediumSpecificTrailerLength { get; }

        /// <summary>
        /// Max total message length(Can be used for send polling buffers allocation)
        /// </summary>
        public uint MaxTotalMessageLength
        {
            get
            {
                return MaxMediumSpecificHeaderLength + MaxMediumSpecificTrailerLength +
                       MaxPayloadLength + MctpHeader.MCTP_HEADER_SIZE;
            }
        }

        /// <summary>
        /// Minimum total message length
        /// </summary>
        public abstract uint MinTotalMessageLength { get; }

        /// <summary>
        /// Transport physical address
        /// </summary>
        public abstract IMctpTransportPhysicalAddress TransportPhysicalAddress { get; }

        /// <summary>
        /// Max payload size Limitations on message body sizes are message
        /// type-specific and are documented in the specifications for each
        /// message type
        /// </summary>
        protected abstract uint MaxPayloadLength { get; }

        /// <summary>
        /// Max packet sequence
        /// </summary>
        protected uint MaxPacketSequence { get; set; }

        /// <summary>
        /// Thrown on transport error
        /// </summary>
        public event EventHandler<TransportLayerErrorEventArgs> TransportError;

        /// <summary>
        /// When implemented in inherited classes sends over the packet with size limited by the payload 
        /// </summary>
        /// <param name="pMessage">Message to send over physical medium</param>
        /// <param name="messageLength">Message length</param>
        /// <param name="mctpHeader">MCTP header to send with message</param>
        /// <param name="targetPhysicalAddress">Target physical address</param>
        /// <returns><see langword="true"/> if message sent successfully otherwise <see langword="false"/></returns>
        protected abstract bool PhysicalMediumSendPacket(byte[] pMessage, uint messageLength,
                                                         MctpHeader mctpHeader,
                                                         IMctpTransportPhysicalAddress targetPhysicalAddress);

        protected abstract bool PhysicalMediumSendPacket(byte[] pMessage, IMctpTransportPhysicalAddress targetPhysicalAddress);

        #endregion

        #region Public Methdos

        /// <summary>
        /// Returns a string  uniquely identifies
        /// a specific physical device
        /// </summary>
        /// <value></value>
        public abstract uint UniqueIdentifier { get; set; }

        /// <summary>
        /// Whether transport is enabled or not
        /// </summary>
        /// <value></value>
        public abstract bool Enabled { get; }

        /// <summary>
        /// Timeout used in messages assembly. If the current timeout passed between last and currently
        /// received packets  - all relevant to current transaction packets discarded
        /// </summary>
        public abstract TimeSpan MessageAssemblyTimeout { get; set; }

        /// <summary>
        /// Send message over the transport.
        /// Note: This method cares for message fragmentation and update the message header accordingly 
        /// </summary>
        /// <param name="pMessage">message to be sent in the payload</param>
        /// <param name="messageLength">message length</param>
        /// <param name="mctpHeader">MCTP header in message</param>
        /// <param name="targetPhysicalAddress">Message destination physical address</param>
        /// <returns><see langword="true"/> if sent successfully otherwise <see langword="false"/></returns>
        public virtual bool MctpSendMessage(byte[] pMessage, uint messageLength,
                                            MctpHeader mctpHeader, IMctpTransportPhysicalAddress targetPhysicalAddress)
        {
            lock (_sendMessageLocker)
            {

                uint bytesSent = 0;
                bool firstMessage = true;
                bool request = mctpHeader.TagOwner != 0;
                if (request)
                {
                    mctpHeader.MessageTag = (byte) MctpGetNewMessageTag();
                }
                int currentIndex = 0;
                do
                {
                    uint blockLength = messageLength - bytesSent;
                    if (blockLength > MaxPayloadLength)
                    {
                        blockLength = MaxPayloadLength;
                    }
                    if (firstMessage)
                    {
                        mctpHeader.Sequence = 0;
                        firstMessage = false;
                        mctpHeader.SetSOM(true);
                    }
                    else
                    {
                        mctpHeader.Sequence = (byte)(MctpGetNewMessageSequence(mctpHeader.Sequence));
                        mctpHeader.SetSOM(false);
                    }
                    mctpHeader.SetEOM(((bytesSent + blockLength) == messageLength) ? true : false);
                    byte[] payload = new byte[blockLength];
                    Array.Copy(pMessage,currentIndex,payload,0,(int)blockLength);
                    currentIndex = (int)blockLength;
                    var message = new List<byte>();
                    message.AddRange(CalculatePhysicalMediumSpecificHeader(payload, messageLength, mctpHeader,
                                                                           TransportPhysicalAddress,
                                                                           targetPhysicalAddress));
                    message.AddRange(mctpHeader.ConvertToRawContext());
                    message.AddRange(payload);
                    message.AddRange(CalculatePhysicalMediumSpecificTrailer(payload, messageLength, mctpHeader,
                                                                            TransportPhysicalAddress,
                                                                            targetPhysicalAddress));
                    if (
                        !PhysicalMediumSendPacket(message.ToArray(), (uint) message.Count, mctpHeader,
                                                  targetPhysicalAddress))
                    {
                        return false;
                    }
                    mctpHeader.SetEOM(false);
                    bytesSent += blockLength;
                } 
                while (bytesSent < messageLength);
            }
            return true;
        }

        public virtual bool MctpSendRawMessage(byte[] pMessage, uint messageLength, IMctpTransportPhysicalAddress targetPhysicalAddress, Boolean addHeaderAndTrailer)
        {
            lock (_sendMessageLocker)
            {
                var message = new List<byte>();
                if (addHeaderAndTrailer)
                {
                    message.AddRange(CalculatePhysicalMediumSpecificHeader(pMessage, messageLength, TransportPhysicalAddress, targetPhysicalAddress));
                    message.AddRange(pMessage);
                    message.AddRange(CalculatePhysicalMediumSpecificTrailer(pMessage, messageLength, TransportPhysicalAddress, targetPhysicalAddress));
                }
                else
                    message.AddRange(pMessage);
                if (!PhysicalMediumSendPacket(message.ToArray(), targetPhysicalAddress))
                {
                    return false;
                }
            }
            return true;
        }


        /// <summary>
        /// Enables the transport with the existing configuration.
        /// </summary>
        /// <param name="receivedMessagesCallback">callback called on incoming messages</param>
        /// <returns></returns>
        public void SetTransportCallback(MctpRxComplete receivedMessagesCallback)
        {
            ReceivedMessagesCallback = receivedMessagesCallback;
        }


        /// <summary>
        /// Enables the transport with the existing configuration.
        /// </summary>
        /// <returns></returns>
        public abstract bool EnableTransport();


        /// <summary>
        /// Disables the transport. No exception should be thrown.
        /// </summary>
        /// <returns><see langword="true"/> if the interface is disabled as the method returns</returns>
        public abstract void DisableTransport();

        #endregion

        #region Nested Types

        #region Nested type: AssemblyMessage

        /// <summary>
        /// Message data required for message assembly
        /// </summary>
        private class AssemblyMessage
        {
            private readonly List<byte> _payloadData = new List<byte>();

            public AssemblyMessage(MctpHeader header, IEnumerable<byte> payload)
            {
                Header = header;
                IncomingDateTime = DateTime.Now;
                _payloadData.AddRange(payload);
            }

            public DateTime IncomingDateTime { private set; get; }
            public MctpHeader Header { private set; get; }

            public byte[] Payload
            {
                get { return _payloadData.ToArray(); }
            }

            public void AssemblyData(byte sequence, IEnumerable<byte> payload)
            {
                IncomingDateTime = DateTime.Now;
                Header.Sequence = sequence;
                _payloadData.AddRange(payload);
            }
        }

        #endregion

        #region Nested type: MessageComparer

        private class MessageComparer : IEqualityComparer<MctpHeader>
        {
            #region Implementation of IEqualityComparer<MctpHeader>

            /// <summary>
            /// Determines whether the specified objects are equal.
            /// </summary>
            /// <returns>
            /// <see langword="true"/> if the specified objects are equal; otherwise, <see langword="false"/>.
            /// </returns>
            /// <param name="x">The first object of type  to compare.</param>
            /// <param name="y">The second object of type  to compare.</param>
            public bool Equals(MctpHeader x, MctpHeader y)
            {
                return x.MessageTag == y.MessageTag &&
                       x.SourceEndpointId == y.SourceEndpointId &&
                       x.TagOwner == y.TagOwner;
            }

            /// <summary>
            /// Returns a hash code for the specified object.
            /// </summary>
            /// <returns>
            /// A hash code for the specified object.
            /// </returns>
            /// <param name="obj">The <see cref="T:System.Object"/> for which a hash code is to be returned.
            ///                 </param><exception cref="T:System.ArgumentNullException">The type of <paramref name="obj"/> is a reference type and <paramref name="obj"/> is null.
            ///                 </exception>
            public int GetHashCode(MctpHeader obj)
            {
                //obj.MessageTag
                uint field = 0;
                MctpUtils.SetBitfield(ref field, obj.SourceEndpointId, 0, 8);
                MctpUtils.SetBitfield(ref field, obj.TagOwner, 8, 1);
                MctpUtils.SetBitfield(ref field, obj.MessageTag, 9, 23);
                return (int) field;
            }

            #endregion
        }

        #endregion

        #endregion
    }
}