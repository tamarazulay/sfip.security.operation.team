using System;
using System.Collections.Generic;
using MctpCommonDataStructures;
using MctpCommonTools;
using MCTPManager.MCTP.Transport.Smbus.Aardvark;

namespace MCTPManager.MCTP.Transport.Smbus
{
    /// <summary>
    /// SmBus (over Aardvark) implementation for the physical transport
    /// </summary>
    public class MctpSmbusTransport : MctpTransport
    {
        #region Private data memebers

        // The physical properties for this transport
        private const uint MCTP_MAX_PAYLOAD_LENGTH = 64;
        private const byte MCTP_COMMAND_BYTE = 0xF;
        private const uint MCTP_PACKET_MAX_TAG = 8;
        private const byte DEFAULT_SMBUS_DEST_PHYSICALL_ADDRESS = 0x62;

        private const uint SMBUS_MEDIUM_HEADER_LENGTH = 3;
        /*This value can be 4 but the aardvark device initiate the 0 byte by himself*/

        private const uint SMBUS_MEDIUM_TRAILER_LENGTH = 1; /*i.e. PEC*/
        private readonly AardvarkDevice _aardvark = new AardvarkDevice();

        private readonly TimeSpan _smbusDefaultAssemblyTimeout =
            TimeSpan.FromMilliseconds(1500);

        private TimeSpan _messageAssemblyTimeout;
        private int _tepmMessageTag;

        #endregion

        #region Ctor

        /// <summary>
        /// Initialize instance of MctpSmbusTransport
        /// </summary>
        public MctpSmbusTransport()
        {
            _aardvark.ReadCallback = HandleAardvarkReceivedMessage;
            _messageAssemblyTimeout = _smbusDefaultAssemblyTimeout;
        }

        #endregion

        #region Public methods

        /// <summary>
        /// Set transport physical address
        /// </summary>
        /// <param name="smbusAddress"></param>
        public void SetTransportPhysicalAddress(MctpTransportPhysicalSmbusAddress smbusAddress)
        {
            _aardvark.SetSlaveAddress(smbusAddress.SmbusAddress);
        }

        /// <summary>
        /// 
        /// </summary>
        /// <returns></returns>
        public override void DisableTransport()
        {
            _aardvark.CloseDevice();
        }


        /// <summary>
        /// Enable transport
        /// </summary>
        public override bool EnableTransport()
        {
            if (!_aardvark.SetMaxTransmitBytes((short) MaxTotalMessageLength))
                return false;
            if (!_aardvark.SetMaxReceiveBytes((short) MaxTotalMessageLength))
                return false;
            if (_aardvark.Initialize() != AardvarkInitStatus.Success)
                return false;
            _aardvark.StartListenPolling();
            return true;
        }

        /// <summary>
        /// Enable writing to log file
        /// </summary>
        /// <param name="logName">Log file name</param>
        public void EnableLogToFile(string logName)
        {
            _aardvark.EnableLogToFile(logName);
        }
        /// <summary>
        /// Enable writing to log file
        /// </summary>
        public void EnableLogToFile()
        {
            _aardvark.EnableLogToFile();
        }
                
        /// <summary>
        /// Enable named pipe
        /// </summary>
        public void EnabledPipe()
        {
            _aardvark.EnabledPipe();
        }
        /// <summary>
        /// Enable named pipe
        /// </summary>
        /// <param name="pipeName">Name of the pipe</param>
        public void EnabledPipe(string pipeName)
        {
            _aardvark.EnabledPipe(pipeName);
        }
        /// <summary>
        /// Log format method, where byte[] define raw data,bool whether the data written or readed,string formated string to write
        /// </summary>
        public Func<byte[], bool, string> LogFormat
        {
            get { return _aardvark.LogFormat; }
            set { _aardvark.LogFormat = value; }
        }

        /// <summary>
        /// Disable log to file
        /// </summary>
        public void DisableLogToFile()
        {
            _aardvark.DisableLogToFile();
        }
        /// <summary>
        /// Disable pipe
        /// </summary>
        public void DisablePipe()
        {
            _aardvark.DisablePipe();
        }

        /// <summary>
        /// Send message over the transport.
        /// Note: This method cares for message fragmentation and update the message header accordingly 
        /// </summary>
        /// <param name="pMessage">message to be sent in the payload</param>
        /// <param name="messageLength">message length</param>
        /// <param name="mctpHeader">MCTP header in message</param>
        /// <param name="targetPhysicalAddress">Message destination physical address</param>
        /// <returns><see langword="true"/> if sent successfully otherwise <see langword="false"/></returns>
        public override bool MctpSendMessage(byte[] pMessage, uint messageLength, MctpHeader mctpHeader,
                                             IMctpTransportPhysicalAddress targetPhysicalAddress)
        {
            if (targetPhysicalAddress == null)
                targetPhysicalAddress =
                    new MctpTransportPhysicalSmbusAddress(DEFAULT_SMBUS_DEST_PHYSICALL_ADDRESS);
            else if (!(targetPhysicalAddress is MctpTransportPhysicalSmbusAddress))
                throw new InvalidOperationException(
                    "Use transport address from type MctpTransportPhysicalSmbusAddress to send the messages with MctpSmbusTransport");

            return base.MctpSendMessage(pMessage, messageLength, mctpHeader, targetPhysicalAddress);
        }

        #endregion

        #region Public properties

        /// <summary>
        /// Returns transport unique identifier
        /// </summary>
        /// <value></value>
        public override uint UniqueIdentifier
        {
            get { return _aardvark.Identifier; }
            set { _aardvark.Identifier = value; }
        }
                
        /// <summary>
        /// Set device bitrate in KHz
        /// </summary>
        /// <param name="bitRate">device bitrate in KHz  </param>
        /// <returns><see langword="true"/> if set succeeded otherwise <see langword="false"/></returns>
        public bool SetBitRate(short bitRate)
        {
            return _aardvark.SetBitRate(bitRate);
        }

        /// <summary>
        /// Minimum total message length
        /// </summary>
        public override uint MinTotalMessageLength
        {
            get { return SMBUS_MEDIUM_HEADER_LENGTH + SMBUS_MEDIUM_TRAILER_LENGTH + MctpHeader.MCTP_HEADER_SIZE; }
        }

        /// <summary>
        /// Transport physical address
        /// </summary>
        public override IMctpTransportPhysicalAddress TransportPhysicalAddress
        {
            get { return new MctpTransportPhysicalSmbusAddress(_aardvark.SlaveAddress); }
        }

        #endregion

        #region Protected and private properties

        /// <summary>
        /// 
        /// </summary>
        /// <value></value>
        public override bool Enabled
        {
            get { return _aardvark.Initilaized && _aardvark.Polling; }
        }

        /// <summary>
        /// Message assembly timeout
        /// </summary>
        public override TimeSpan MessageAssemblyTimeout
        {
            get { return _messageAssemblyTimeout; }
            set { _messageAssemblyTimeout = value; }
        }

        /// <summary>
        /// Max payload size Limitations on message body sizes are message
        /// type-specific and are documented in the specifications for each
        /// message type
        /// </summary>
        protected override uint MaxPayloadLength
        {
            get { return MCTP_MAX_PAYLOAD_LENGTH; }
        }

        /// <summary>
        /// Max message length included Medium specific header
        /// </summary>
        protected override uint MaxMediumSpecificHeaderLength
        {
            get { return SMBUS_MEDIUM_HEADER_LENGTH; }
        }

        /// <summary>
        /// Max message length included Medium specific header
        /// </summary>
        protected override uint MaxMediumSpecificTrailerLength
        {
            get { return SMBUS_MEDIUM_TRAILER_LENGTH; }
        }

        #endregion

        #region Private and protected methods

        /// <summary>
        /// When overrides in inherited returns a new, unused message tag (used to send new requests)
        /// </summary>
        /// <returns>New message tag</returns>
        protected override sealed int MctpGetNewMessageTag()
        {
            int tag = (byte)((_tepmMessageTag++ ) % MCTP_PACKET_MAX_TAG);
            return tag;
        }

        /// <summary>
        /// When implemented in inherited classes sends over the packet with size limited by the payload 
        /// </summary>
        /// <param name="pMessage"></param>
        /// <param name="messageLength"></param>
        /// <param name="mctpHeader"></param>
        /// <param name="targetPhysicalAddress"></param>
        /// <returns></returns>
        protected override bool PhysicalMediumSendPacket(byte[] pMessage, uint messageLength, MctpHeader mctpHeader,
                                                         IMctpTransportPhysicalAddress targetPhysicalAddress)
        {
            return _aardvark.SendMessage(pMessage,
                                         ((MctpTransportPhysicalSmbusAddress) targetPhysicalAddress).SmbusAddress);
        }

        protected override bool PhysicalMediumSendPacket(byte[] pMessage, IMctpTransportPhysicalAddress targetPhysicalAddress)
        {
            return _aardvark.SendMessage(pMessage,
                                         ((MctpTransportPhysicalSmbusAddress)targetPhysicalAddress).SmbusAddress);
        }


        /// <summary>
        /// handle aardvark device incoming message
        /// </summary>
        /// <param name="readBuffer">Buffer received</param>
        private void HandleAardvarkReceivedMessage(byte[] readBuffer)
        {
            int bufferLength = readBuffer.Length;
            // pass buffer (bytes followed byte count) and the byte count
            if (bufferLength >= MinTotalMessageLength)
            {
                const uint HEADER_SIZE = SMBUS_MEDIUM_HEADER_LENGTH +
                                         MctpHeader.MCTP_HEADER_SIZE;
                var smbusMctpHeader = new SmbusMctpHeader();
                if(!smbusMctpHeader.InitializeFromRawContext(readBuffer))
                {
                    ExecuteTransportError(new TransportLayerErrorEventArgs(TransportErrorType.PhysicalLayerDataError,
                                                                           readBuffer, TransportPhysicalAddress,
                                                                           "Cannot parse physical data layer bytes or mctp header."));
                    return;
                    
                }
                var payload = new byte[bufferLength - HEADER_SIZE - SMBUS_MEDIUM_TRAILER_LENGTH];
                Array.Copy(readBuffer, HEADER_SIZE, payload, 0, payload.Length);
                if (smbusMctpHeader.BlockWriteCommand != MCTP_COMMAND_BYTE)
                {
                    //handle for wrong MCTP_COMMAND_BYTE
                    ExecuteTransportError(new TransportLayerErrorEventArgs(TransportErrorType.PhysicalLayerDataError,
                                                                           readBuffer, TransportPhysicalAddress,
                                                                           "Wrong BlockWriteCommand value in SMBUS layer request header"));
                }
                byte[] pec = CalculatePhysicalMediumSpecificTrailer(payload, (uint) payload.Length,
                                                                    smbusMctpHeader.MctpHeader,
                                                                    new MctpTransportPhysicalSmbusAddress(
                                                                        smbusMctpHeader.SlaveAddress),
                                                                    TransportPhysicalAddress);
                var receivedPec = new byte[SMBUS_MEDIUM_TRAILER_LENGTH];

                Array.Copy(readBuffer, readBuffer.Length - SMBUS_MEDIUM_TRAILER_LENGTH, receivedPec, 0,
                           SMBUS_MEDIUM_TRAILER_LENGTH);
                for (int i = 0; i < receivedPec.Length; i++)
                {
                    if (pec[i] != receivedPec[i])
                    {
                        ExecuteTransportError(new TransportLayerErrorEventArgs(
                                                  TransportErrorType.PhysicalLayerDataError, readBuffer,
                                                  TransportPhysicalAddress,
                                                  "Wrong PEC for received data"));
                        //handle for wrong PEC incoming
                    }
                }
                HandleIncomingMessage(readBuffer, smbusMctpHeader.MctpHeader, payload,
                                      new MctpTransportPhysicalSmbusAddress(smbusMctpHeader.SlaveAddress));
                return;
            }
            //add some handle for wrong data size
            ExecuteTransportError(new TransportLayerErrorEventArgs(TransportErrorType.InsufficientDataSize, readBuffer,
                                                                   TransportPhysicalAddress,
                                                                   "The data size incoming is too small."));
        }

        /// <summary>
        /// Calculate the PEC
        /// </summary>
        /// <param name="buffer">Message buffer</param>
        /// <param name="smbusDestAddress">Smbus destination address</param>
        /// <returns></returns>
        private static byte CalcPEC(byte[] buffer, byte smbusDestAddress)
        {
            var buff = new byte[buffer.Length + 1];
            buff[0] = (byte) (0xFF & (smbusDestAddress << 1));
            Array.Copy(buffer, 0, buff, 1, buffer.Length);
            return MctpUtils.Crc8(buff);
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
        protected override byte[] CalculatePhysicalMediumSpecificHeader(byte[] pMessage, uint messageLength,
                                                                        MctpHeader mctpHeader,
                                                                        IMctpTransportPhysicalAddress
                                                                            sourcePhysicalAddress,
                                                                        IMctpTransportPhysicalAddress
                                                                            targetPhysicalAddress)
        {
            var header = new SmbusMctpHeader
                             {
                                 BlockWriteCommand = MCTP_COMMAND_BYTE,
                                 BlockWriteByteCount =
                                     (byte) (pMessage.Length + MctpHeader.MCTP_HEADER_SIZE + 1),
                                 SlaveAddress =
                                     ((MctpTransportPhysicalSmbusAddress) sourcePhysicalAddress).
                                     SmbusAddress
                             };
            return header.SmbusBytes;
        }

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
        protected override byte[] CalculatePhysicalMediumSpecificTrailer(byte[] pMessage, uint messageLength,
                                                                         MctpHeader mctpHeader,
                                                                         IMctpTransportPhysicalAddress
                                                                             sourcePhysicalAddress,
                                                                         IMctpTransportPhysicalAddress
                                                                             targetPhysicalAddress)
        {
            byte[] messageHeader = CalculatePhysicalMediumSpecificHeader(pMessage,
                                                                         messageLength, mctpHeader,
                                                                         sourcePhysicalAddress, targetPhysicalAddress);
            var messageForPec = new List<byte>();
            messageForPec.AddRange(messageHeader);
            messageForPec.AddRange(mctpHeader.ConvertToRawContext());
            messageForPec.AddRange(pMessage);
            return new[]
                       {
                           CalcPEC(messageForPec.ToArray(),
                                   ((MctpTransportPhysicalSmbusAddress) targetPhysicalAddress).SmbusAddress)
                       };
        }

        protected override byte[] CalculatePhysicalMediumSpecificHeader(byte[] pMessage, uint messageLength, 
                                                                            IMctpTransportPhysicalAddress sourcePhysicalAddress, 
                                                                            IMctpTransportPhysicalAddress targetPhysicalAddress)
        {
            var header = new SmbusMctpHeader
            {
                BlockWriteCommand = MCTP_COMMAND_BYTE,
                BlockWriteByteCount =
                    (byte)(pMessage.Length + 1),
                SlaveAddress =
                    ((MctpTransportPhysicalSmbusAddress)sourcePhysicalAddress).
                    SmbusAddress
            };
            return header.SmbusBytes;
        }

        protected override byte[] CalculatePhysicalMediumSpecificTrailer(byte[] pMessage, uint messageLength, 
                                                                        IMctpTransportPhysicalAddress sourcePhysicalAddress, 
                                                                        IMctpTransportPhysicalAddress targetPhysicalAddress)
        {
            byte[] messageHeader = CalculatePhysicalMediumSpecificHeader(pMessage,
                                                                         messageLength,
                                                                         sourcePhysicalAddress, targetPhysicalAddress);
            var messageForPec = new List<byte>();
            messageForPec.AddRange(messageHeader);
            messageForPec.AddRange(pMessage);
            return new[]
                       {
                           CalcPEC(messageForPec.ToArray(),
                                   ((MctpTransportPhysicalSmbusAddress) targetPhysicalAddress).SmbusAddress)
                       };
        }

        #endregion

        #region Nested type: SmbusMctpHeader

        /// <summary>
        /// SMBUS MCTP header includes all requested data for <see cref="MctpSmbusTransport"/>
        /// Not includes payload and PEC
        /// </summary>
        private sealed class SmbusMctpHeader : IByteRawConvertible
        {
            /// <summary>
            /// This bit shall be set to 1b. The value enables MCTP to be differentiated from IPMI over SMBus and IPMB (IPMI over I2C) protocols.
            /// </summary>
            private const byte SLAVE_ADDRESS_DEFAULT_FIRST_BIT = 1;


            private byte _slaveAddressByte;

            /// <summary>
            /// Command Code: SMBus Command Code All MCTP over SMBus messages use a command code of 0x0F.
            /// </summary>
            public byte BlockWriteCommand { set; get; }

            /// <summary>
            /// Byte Count: Byte count for the SMBus Block Write protocol
            /// transaction that is carrying the MCTP packet content.This value
            /// is the count of bytes that follow the Byte Count field up to,
            /// but not including, the PEC byte. For example, if the MCTP packet
            /// payload length (starting with byte 9) is 64 bytes, the value in
            /// the Byte Count field would be 69. (The count of 69 accounts for
            /// 64 bytes of MCTP packet payload plus the five bytes [bytes 4
            /// through 8, inclusive] that comprise the bytes of the
            /// SMBus-specific header and MCTP header that follow the Byte Count
            /// field.)
            /// </summary>
            public byte BlockWriteByteCount { set; get; }

            /// <summary>
            /// Mctp Message header
            /// </summary>
            public MctpHeader MctpHeader { set; get; }

            /// <summary>
            /// SMBus Destination Slave Address: The slave address of the target device for the local SMBus link
            /// </summary>
            public byte SlaveAddress
            {
                get
                {
                    byte data;
                    MctpUtils.GetBitField(_slaveAddressByte, 1, 7, out data);
                    return data;
                }
                set
                {
                    MctpUtils.SetBitfield(ref _slaveAddressByte, SLAVE_ADDRESS_DEFAULT_FIRST_BIT, 0, 1);
                    MctpUtils.SetBitfield(ref _slaveAddressByte, value, 1, 7);
                }
            }

            /// <summary>
            /// SMBUS header byte raw data
            /// </summary>
            public byte[] SmbusBytes
            {
                get { return new[] {BlockWriteCommand, BlockWriteByteCount, _slaveAddressByte}; }
            }

            #region Implementation of IByteRawConvertible

            /// <summary>
            /// Set the object data 
            /// </summary>
            public byte[] ConvertToRawContext()
            {
                var data = new List<byte>();
                data.AddRange(SmbusBytes);
                data.AddRange(MctpHeader.ConvertToRawContext());
                return data.ToArray();
            }

            /// <summary>
            /// Initialize the current object from raw data
            /// </summary>
            /// <param name="rawData">raw that represent the current object</param>
            public bool InitializeFromRawContext(byte[] rawData)
            {
                if (rawData.Length < 3 + MctpHeader.MCTP_HEADER_SIZE)
                {
                    return false;
                    //throw new ArgumentOutOfRangeException("rawData", "Passed raw data less then minimum object size.");
                }
                BlockWriteCommand = rawData[0];
                BlockWriteByteCount = rawData[1];
                _slaveAddressByte = rawData[2];
                var mctpHeaderData = new byte[MctpHeader.MCTP_HEADER_SIZE];
                Array.Copy(rawData, 3, mctpHeaderData, 0, MctpHeader.MCTP_HEADER_SIZE);
                MctpHeader = new MctpHeader();
                return MctpHeader.InitializeFromRawContext(mctpHeaderData);
            }

            #endregion
        }

        #endregion
    }
}