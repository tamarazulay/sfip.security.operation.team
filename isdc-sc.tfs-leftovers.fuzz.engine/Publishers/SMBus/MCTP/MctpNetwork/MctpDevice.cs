//using GrasslakeSimulator.Applications;

using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading;
using System.Xml;
using System.Xml.Schema;
using System.Xml.Serialization;
using MctpCommonDataStructures;
using MctpCommonTools;
using MCTPManager.MCTP.Transport;

namespace MCTPManager.MCTP.MctpNetwork
{


    /// <summary>
    /// Mctp control message type
    /// </summary>
    public enum MctpControlMessageType:byte 
    {
        RESERVED = 0,
        SET_ENDPOINT_ID,
        GET_ENDPOINT_ID,
        GET_ENDPOINT_UUID,
        GET_MCTP_VERSION_SUPPORT,
        GET_MESSAGE_TYPE_SUPPORT,
        GET_VENDOR_DEFINED_MESSAGE_SUPPORT,
        RESOLVE_ENDPOINT_ID,
        ALLOCATE_ENDPOINT_I_DS,
        ROUTING_INFORMATION_UPDATE,
        GET_ROUTING_TABLES_ENTRIES,
        PREPARE_FOR_ENDPOINT_DISCOVERY,
        ENDPOINT_DISCOVERY,
        DISCOVERY_NOTIFY,
        GET_NETWORK_ID,
        QUERY_HOP,
    }


    /// <summary>
    /// Symbolizes a device in the MCTP network.
    /// </summary>
    [XmlInclude(typeof(MctpBridge))]
    public class MctpDevice:IXmlSerializable
    {
        #region Private data members
        /// <summary>
        /// name counter used for creation unique name for devices
        /// </summary>
        
        private static uint _nameCounter;

        private readonly EventWaitHandle _responseWaitHandle = new AutoResetEvent(false);

        private readonly Dictionary<byte, MctpVersion[]> _supportedVersions =
            new Dictionary<byte, MctpVersion[]>();

        private readonly List<VendorDefinedMessage> _vdms =
            new List<VendorDefinedMessage>();

        private readonly object _waitResponseAccessLocker = new object();
        /// <summary>
        /// Devices connected to the bridge
        /// </summary>
        private MctpTransport _transport;
        private byte[] _lastResponseData;
        private MctpHeader _lastReceivedMessageHeader;
        private bool _responseExpected;
        private Mutex _sendMessageLocker;
        private MctpHeader _lastRequestMessageHeader;
        private byte _mctpEid;
        private bool _disposed;
        private bool _dynEIDAllocation=true;
        private readonly Mutex _rxCriticalMutex = new Mutex(false);
        private static readonly TimeSpan DefaultMctpResponseTimeout = TimeSpan.FromSeconds(1);
        protected EventHandler<UnassignedMessageEventArgs> _onUnassignedMessage;

        #endregion
        #region Constants
        private const int CONTROL_PACKET_FIXED_BYTES_COUNT = 3;/*Message Type + Rq_D_rsvd+Command_Code*/
        private const int CONTROL_PACKET_MESSAGE_TYPE = 0x00;
        protected const byte UNASSIGNED_EP_ADDRESS = 0x00;
        protected const byte BROADCAST_ADDRESS = 0xFF;
        private const int RESPONSE_SUCCESS = 0x00;
        private const int INITIAL_DEST_EP_ID = 0x92;

        #endregion

        /// <summary>
        /// <see cref="MctpDevice"/> unique name
        /// </summary>
        public string Name { set; get; }

        /// <summary>
        /// Transport supported by physical device (Aardvark)
        /// </summary>
        [XmlIgnore]
        public virtual MctpTransport Transport { 
            set
            {
                _transport = value;
                if (ParentDevice == null)//root
                {
                    SetDeviceTransport(this,value,true);
                }
                else
                {
                    ParentDevice.Transport = value;
                }
            }
            get { return _transport; }
        }
        internal MctpDevice ParentDevice { set; get; }

        /// <summary>
        /// Initialize instance of MctpDevice
        /// </summary>
        public MctpDevice()
        {
            MctpResponseTimeOut = DefaultMctpResponseTimeout;
            _mctpEid = UNASSIGNED_EP_ADDRESS;
            Name = GetType()+(_nameCounter++).ToString();
            DefaultDestinationEpId = INITIAL_DEST_EP_ID;
        }



        /// <summary>
        /// Define whether current device is discovered or not
        /// </summary>
        public bool Discovered { set; get; }


        /// <summary>
        /// Dynamic EID allocation
        /// </summary>
        public bool DynEIDAllocation
        {
            set
            {
                _dynEIDAllocation = value;
            }
            get
            {
                if (MctpEID == UNASSIGNED_EP_ADDRESS&&!_dynEIDAllocation)
                {
                    throw new MctpEpException("Logical error. Unassigned EP address in use while dynamic allocation disabled.");
                }
                return _dynEIDAllocation;
            }
        }
        /// <summary>
        /// Internal set EP ID (override propertie rools)
        /// </summary>
        /// <param name="eid">Device EID value</param>
        internal void InternalSetMctpEID(byte eid)
        {
            _mctpEid = eid;
        }

        /// <summary>
        /// Mctp endpoint ID
        /// </summary>
        public byte MctpEID
        {
            set
            {
                if(Discovered)
                    throw new MctpEpException("Cannot update Device Endpoint id. Device discovered");
                if (value == UNASSIGNED_EP_ADDRESS && !_dynEIDAllocation)
                {
                    throw new MctpEpException("Logical error. Unassigned EP address in use while dynamic allocation disabled.");
                }

                _mctpEid = value;
            }
            get { return _mctpEid; }

        }

        /// <summary>
        /// Get list of vendor defined messages
        /// </summary>
        [XmlIgnore]
        public VendorDefinedMessage[] VendorDefinedMessages
        {
            get { return _vdms.ToArray(); }
        }

        /// <summary>
        /// Default source physical address located on SMBUS
        /// Note:Usually this value will contain the address received by latest incoming message
        /// </summary>
        private IMctpTransportPhysicalAddress DefaultDestinationPhysicalAddress { get; set; }

        /// <summary>
        /// Default  EP address
        /// Note:Usually this value will contain the address received by latest incoming message
        /// </summary>
        private byte DefaultDestinationEpId { get; set; }

        /// <summary>
        /// Define whether response expected by send message thread or not
        /// </summary>
        private bool ResponseExpected
        {
            set
            {
                lock (_waitResponseAccessLocker)
                {
                    _responseExpected = value;
                }
            }
            get
            {
                lock (_waitResponseAccessLocker)
                {
                    return _responseExpected;
                }
            }
        }



        /// <summary>
        /// Close assigned MCTP transport
        /// </summary>
        public virtual void CloseAssignedTransport()
        {
            if (Transport != null)
            {
                Transport.DisableTransport();
            }
        }


        /// <summary>
        /// Execute the incoming message handler of <paramref name="mctpDevice"/>
        /// </summary>
        /// <param name="mctpDevice"></param>
        /// <param name="transport">The transport itself</param>
        /// <param name="header">Message header</param>
        /// <param name="payload">Message payload</param>
        /// <param name="senderAddress">sender address</param>
        /// <returns>true on success otherwise false</returns>
        protected static bool ExecuteRxCompleteCallbackOnDevice(MctpDevice mctpDevice, MctpTransport transport,
            MctpHeader header,
            byte[] payload, IMctpTransportPhysicalAddress senderAddress)
        {
            return mctpDevice.RxCompleteCallback(transport, header, payload, senderAddress);
        }

        /// <summary>
        /// Set device transport for specific device and initialize callback
        /// </summary>
        /// <param name="device">Device to update</param>
        /// <param name="mctpTransport">Transport</param>
        /// <param name="setCallBack">true for set callback otherwise false</param>
        protected static void SetDeviceTransport(MctpDevice device,MctpTransport mctpTransport ,bool setCallBack)
        {
            device._transport = mctpTransport;
            if(setCallBack)
                device._transport.SetTransportCallback(device.RxCompleteCallback);
        }


        /// <summary>
        /// Handle the transport callback of the message incoming
        /// </summary>
        /// <param name="transport">The transport itself</param>
        /// <param name="header">Message header</param>
        /// <param name="payload">Message payload</param>
        /// <param name="senderAddress">sender address</param>
        /// <returns>true on success otherwise false</returns>
        protected virtual bool RxCompleteCallback(
            MctpTransport transport,
            MctpHeader header,
            byte[] payload, IMctpTransportPhysicalAddress senderAddress)
        {
            _rxCriticalMutex.WaitOne();
            
            if (payload == null || payload.Length == 0)
                throw new MctpEpException("Payload cannot be null or empty.");

            // If the packet was addressed (physically, by broadcast or by EID) to this
            // endpoint/bridge - let's handle it!
            if (header.DestinationEndpointId == MctpEID ||
                header.DestinationEndpointId == UNASSIGNED_EP_ADDRESS ||
                header.DestinationEndpointId == BROADCAST_ADDRESS)
            {
                byte mctpType = payload[0];

                // Create a new packet without the header
                _lastReceivedMessageHeader = header;
                DefaultDestinationEpId = header.SourceEndpointId;
                DefaultDestinationPhysicalAddress = senderAddress;
                //if (mctpType == CONTROL_PACKET_MESSAGE_TYPE)
                //{
                //    byte[] controlPacketContent = null;
                //    if (payload.Length < CONTROL_PACKET_FIXED_BYTES_COUNT)
                //    {
                //        _rxCriticalMutex.ReleaseMutex();
                //        if (RxControlMessageFailure != null)
                //            RxControlMessageFailure(this,
                //                                    new RxControlMessageProcessFailureEventArgs(
                //                                        RxControlMessageProcessFailureReason.
                //                                            InsufficientControlMessageData, header, payload));
                //        return false;
                //    }
                //    if (payload.Length > CONTROL_PACKET_FIXED_BYTES_COUNT)
                //    {
                //        controlPacketContent = new byte[payload.Length - CONTROL_PACKET_FIXED_BYTES_COUNT];
                //        Array.Copy(payload, CONTROL_PACKET_FIXED_BYTES_COUNT,
                //                   controlPacketContent, 0, controlPacketContent.Length);
                //    }
                //    var response = HandleMctpControlCommand(header, payload[2],
                //                                            controlPacketContent, new MctpCtrlCommon(payload[2]), senderAddress);
                //    if (response != ControlMessageCompletionCode.Success)
                //    {
                //        RxControlMessageProcessFailureReason reason =
                //            RxControlMessageProcessFailureReason.ControlMessageProcessError;
                //        switch (response)
                //        {
                //            case ControlMessageCompletionCode.ProcessError:
                //                break;
                //            case ControlMessageCompletionCode.SendFailure:
                //                reason =
                //                    RxControlMessageProcessFailureReason.ControlMessageSendFailure;
                //                break;
                //            case ControlMessageCompletionCode.NotRequest:
                //                reason =
                //                    RxControlMessageProcessFailureReason.WrongControlMessageTagOwnerType;
                //                break;
                //        }
                //        if (RxControlMessageFailure != null)
                //        {
                //            _rxCriticalMutex.ReleaseMutex();
                //            RxControlMessageFailure(this,
                //                                    new RxControlMessageProcessFailureEventArgs(
                //                                        reason, header, payload));

                //        }
                //        return false;
                //    }
                //    return true;
                //}
                // if (MctpType != 0x00)
                if (header.TagOwner == 0 && ResponseExpected && header.MessageTag ==
                    _lastRequestMessageHeader.MessageTag)//Request waiting for response store data in temporary variable if it valid 
                {
                    _lastResponseData = payload; //payload null means not expected response incoming
                    _responseWaitHandle.Set();
                    _rxCriticalMutex.ReleaseMutex();
                }
                else
                {
                    if (MctpMessageReceived != null) //no request are waiting pass the data to event subscribers
                    {
                        _rxCriticalMutex.ReleaseMutex();
                        MctpMessageReceived(this,
                                            new MctpMessageReceivedEventArgs(transport, header, payload,
                                                                             senderAddress));
                    }

                }
                return true;
            }
            if(_onUnassignedMessage!=null)
                _onUnassignedMessage(this,new UnassignedMessageEventArgs(header,payload));
            return false;
        }

        /// <summary>
        /// The MctpMessageReceived signaled on the incoming MCTP message from the MCTP network
        /// </summary>
        public event EventHandler<MctpMessageReceivedEventArgs> MctpMessageReceived;

        /// <summary>
        /// The RxControlMessageFailure usually signaled on control message process failure
        /// </summary>
        public event EventHandler<RxControlMessageProcessFailureEventArgs> RxControlMessageFailure;

        /// <summary>
        /// The RxControlMessageFailure usually signaled on unassigned message received
        /// </summary>
        public event EventHandler<UnassignedMessageEventArgs> UnassignedMessageReceived
        {
            add
            {
                _onUnassignedMessage += value;
            }
            remove { _onUnassignedMessage -= value; }
        }


        /// <summary>
        /// Handles a MCTP control message
        /// </summary>
        /// <param name="header">The MCTP header of the request</param>
        /// <param name="controlCode">MCTP control code</param>
        /// <param name="packet">The body of the message</param>
        /// <param name="ctrlCommon"></param>
        /// <param name="senderAddress">The physical address of the sender of the request. This
        /// shall be passed back to the transport when sending a response.</param>
        /// <returns></returns>
        private ControlMessageCompletionCode HandleMctpControlCommand(
            MctpHeader header,
            byte controlCode,
            byte[] packet,
            MctpCtrlCommon ctrlCommon,
            IMctpTransportPhysicalAddress senderAddress)
        {
            byte[] responsePacket = null;
            int completionCode = RESPONSE_SUCCESS;
            // We call this 
            // Create the response
            if (header.TagOwner==1) // If this is a request
            {
                bool requestHandled = false;
                if (Enum.IsDefined(typeof(MctpControlMessageType), controlCode))
                {
                    requestHandled = true;
                    MctpControlMessageType mctpControlMessageType = (MctpControlMessageType)controlCode;
                    Console.WriteLine(@"Control command from type {0} received",mctpControlMessageType);
                    switch (mctpControlMessageType)
                    {
                        case MctpControlMessageType.SET_ENDPOINT_ID:
                            SetEndpointIDRequestHandler(header, packet, ctrlCommon, senderAddress, out responsePacket,
                                                        ref completionCode);
                            break;
                        case MctpControlMessageType.GET_ENDPOINT_ID:
                            GetEndPointIdRequestHandler(header, packet, ctrlCommon, senderAddress, out responsePacket,
                                                        ref completionCode);
                            break;
                        case MctpControlMessageType.GET_ENDPOINT_UUID:
                            GetEndpointUUID(header, packet, ctrlCommon, senderAddress, out responsePacket,
                                            ref completionCode);
                            break;
                        case MctpControlMessageType.GET_MCTP_VERSION_SUPPORT:
                            GetMctpVersionSupportRequestHandler(header, packet, ctrlCommon, senderAddress,
                                                                out responsePacket,
                                                                ref completionCode);
                            break;
                        case MctpControlMessageType.GET_MESSAGE_TYPE_SUPPORT:
                            GetMessageTypeSupportRequestHandler(header, packet, ctrlCommon, senderAddress,
                                                                out responsePacket,
                                                                ref completionCode);
                            break;
                        case MctpControlMessageType.GET_VENDOR_DEFINED_MESSAGE_SUPPORT:
                            GetVendorDefinedMessageSupportRequestHandler(header, packet, ctrlCommon, senderAddress,
                                                                         out responsePacket,
                                                                         ref completionCode);
                            break;
                        case MctpControlMessageType.RESOLVE_ENDPOINT_ID:
                            ResolveEndpointID(header, packet, ctrlCommon, senderAddress, out responsePacket,
                                              ref completionCode);
                            break;
                        case MctpControlMessageType.ALLOCATE_ENDPOINT_I_DS:
                            AllocateEndPointIdRequestHandler(header, packet, ctrlCommon, senderAddress,
                                                             out responsePacket,
                                                             ref completionCode);
                            break;
                        case MctpControlMessageType.ROUTING_INFORMATION_UPDATE:
                            RoutingInformationUpdate(header, packet, ctrlCommon, senderAddress, out responsePacket,
                                                     ref completionCode);
                            break;
                        case MctpControlMessageType.GET_ROUTING_TABLES_ENTRIES:
                            GetRoutingTablesEntriesRequestHandler(header, packet, ctrlCommon, senderAddress,
                                                                  out responsePacket,
                                                                  ref completionCode);
                            break;
                        case MctpControlMessageType.PREPARE_FOR_ENDPOINT_DISCOVERY:
                            PrepareForEndpointDiscoveryRequestHandler(header, packet, ctrlCommon, senderAddress,
                                                                      out responsePacket,
                                                                      ref completionCode);
                            break;
                        case MctpControlMessageType.ENDPOINT_DISCOVERY:
                            EndpointDiscoveryRequestHandler(header, packet, ctrlCommon, senderAddress,
                                                            out responsePacket,
                                                            ref completionCode);
                            break;
                        case MctpControlMessageType.DISCOVERY_NOTIFY:
                            DiscoveryNotifyRequestHandler(header, packet, ctrlCommon, senderAddress, out responsePacket,
                                                          ref completionCode);
                            break;
                        case MctpControlMessageType.GET_NETWORK_ID:
                            GetNetworkIDRequestHandler(header, packet, ctrlCommon, senderAddress, out responsePacket,
                                                       ref completionCode);
                            break;
                        case MctpControlMessageType.QUERY_HOP:
                            QueryHopsRequestHandler(header, packet, ctrlCommon, senderAddress, out responsePacket,
                                                    ref completionCode);
                            break;
                        default:
                            completionCode = 0x05; /* ERROR_UNSUPPORTED_CMD */
                            break;
                    }
                }
                if(!requestHandled)
                {
                    if (controlCode >= 0xF0 && controlCode <= 0xFF)
                    {
                        TransportSpecificRequestHandler(header, packet, ctrlCommon, senderAddress,
                                                        out responsePacket,
                                                        ref completionCode);
                    }
                    else
                        completionCode = 0x05; /* ERROR_UNSUPPORTED_CMD */
                    
                }

                // Now - we prepare and send the response
                if (Transport != null)
                {
                    // Generate header for the response
                    var newHeader = new MctpHeader
                                        {
                                            DestinationEndpointId = header.SourceEndpointId,
                                            SourceEndpointId = MctpEID,
                                            EOM = 1,
                                            SOM = 1,
                                            Sequence = header.Sequence,
                                            TagOwner = 0,
                                            Reserved = 0,
                                            MessageTag = header.MessageTag
                                        };

                    // Create the final response packet
                    const int RESPONSE_FIXED_PACKET_LENGTH = + CONTROL_PACKET_FIXED_BYTES_COUNT + 1
                        /*Completion code*/;
                    var finalPacket =
                        new byte[
                            (responsePacket == null ? 0 : responsePacket.Length) + RESPONSE_FIXED_PACKET_LENGTH];

                    // Copy the packet body
                    if (responsePacket != null)
                    {
                        Array.Copy(responsePacket, 0, finalPacket, RESPONSE_FIXED_PACKET_LENGTH,
                            responsePacket.Length);
                    }
                    // Fill in the ctrl header
                    finalPacket[0] = CONTROL_PACKET_MESSAGE_TYPE; /* Mctp Control Message */
                    finalPacket[1] =
                        new MctpCtrlCommon(ctrlCommon.InstanceID, false, false).AsByte();
                    finalPacket[2] = controlCode; /* Control command */
                    finalPacket[3] = (byte) completionCode; /* completion code */

                    // Send the response
                    if(!Transport.MctpSendMessage(finalPacket, (uint) finalPacket.Length,
                                              newHeader, senderAddress))
                        return ControlMessageCompletionCode.SendFailure;

                }
                else
                {
                    throw new MctpEpException("Transport is not enabled.");
                }
            }
            else // If this is a response
            {
                return ControlMessageCompletionCode.NotRequest;
            }

            return completionCode == RESPONSE_SUCCESS
                       ? ControlMessageCompletionCode.Success
                       : ControlMessageCompletionCode.ProcessError;
        }

        /// <summary>
        /// Set EndpointID request handler for MCTP control messages
        /// </summary>
        /// <param name="header">header of received message</param>
        /// <param name="dataPacket">incoming data packet</param>
        /// <param name="senderAddress">Sender address byte</param>
        /// <param name="responsePacket">response packets; should be ignored if operation failed</param>
        /// <param name="completionCode">completion code</param>
        /// <param name="ctrlCommon">control common byte of MCTP message</param>
        /// <returns>operation status:<paramref name="responsePacket"/> should be ignored if status is <see langword="false"/> </returns>
        protected virtual bool SetEndpointIDRequestHandler(MctpHeader header, byte[] dataPacket,
                                                           MctpCtrlCommon ctrlCommon,
                                                           IMctpTransportPhysicalAddress senderAddress,
                                                           out byte[] responsePacket, ref int completionCode)
        {
            responsePacket = null;
            if (dataPacket == null || dataPacket.Length != 2)
            {
                completionCode = 0x3; /* ERROR_INVALID_LENGTH */
                return false;
            }

            if ((dataPacket[0] & 0x3) != 0x3) /* Set Discoverd Flag */
            {
                // We do not support Reset EID (2 lower bits in byte 0 == 10b)
                if (((dataPacket[0] & 0x3) == 2) || dataPacket[1] == 0x00 ||
                    dataPacket[1] == 0xFF)
                {
                    completionCode = 0x2; /* ERROR_INVALID_DATA */
                    return false;
                }
                _mctpEid = dataPacket[1];
            }
            else
            {
                Discovered = true;
            }

            completionCode = 0x00;
            responsePacket = new byte[3];
            responsePacket[0] = 0x00;
            responsePacket[1] = MctpEID;
            responsePacket[2] = 0;
            return true;
        }

        /// <summary>
        /// Get EndpointID request handler for MCTP control messages
        /// </summary>
        /// <param name="header">header of received message</param>
        /// <param name="dataPacket">incoming data packet</param>
        /// <param name="senderAddress">Sender address byte</param>
        /// <param name="responsePacket">response packets; should be ignored if operation failed</param>
        /// <param name="completionCode">completion code</param>
        /// <param name="ctrlCommon">control common byte of MCTP message</param>
        /// <returns>operation status:<paramref name="responsePacket"/> should be ignored if status is <see langword="false"/> </returns>
        protected virtual bool GetEndPointIdRequestHandler(MctpHeader header, byte[] dataPacket,
                                                           MctpCtrlCommon ctrlCommon,
                                                           IMctpTransportPhysicalAddress senderAddress,
                                                           out byte[] responsePacket, ref int completionCode)
        {
            responsePacket = null;
            if (dataPacket != null)
            {
                completionCode = 0x3; /* ERROR_INVALID_LENGTH */
                return false;
            }

            responsePacket = new byte[3];
            responsePacket[0] = MctpEID;
            responsePacket[1] =
                (byte)
                ((byte) (DynEIDAllocation ? 0x00 : 0x01) | 0x00 /*Not a bridge*/);
            responsePacket[2] = senderAddress.EndpointIDMediumSpecificInfoByte;
            return true;
        }

        /// <summary>
        /// Get Mctp Version Support request handler for MCTP control messages
        /// </summary>
        /// <param name="header">header of received message</param>
        /// <param name="dataPacket">incoming data packet</param>
        /// <param name="senderAddress">Sender address byte</param>
        /// <param name="responsePacket">response packets; should be ignored if operation failed</param>
        /// <param name="completionCode">completion code</param>
        /// <param name="ctrlCommon">control common byte of MCTP message</param>
        /// <returns>operation status:<paramref name="responsePacket"/> should be ignored if status is <see langword="false"/> </returns>
        /// <remarks>note that MCTP data transmitted using big Endian (most significant byte FIRST) the trasnsmition starts from the major byte</remarks>
        protected virtual bool GetMctpVersionSupportRequestHandler(MctpHeader header, byte[] dataPacket,
                                                                   MctpCtrlCommon ctrlCommon,
                                                                   IMctpTransportPhysicalAddress senderAddress,
                                                                   out byte[] responsePacket, ref int completionCode)
        {
            responsePacket = null;
            if (dataPacket == null || dataPacket.Length != 1)
            {
                completionCode = 0x3; /* ERROR_INVALID_LENGTH */
                return false;
            }

            var listOfVersions = new List<MctpVersion>();
            if (dataPacket[0] == 0x00)
            {
                listOfVersions.Add(new MctpVersion { Major = 1, Minor = 0 });
            }
            else if (dataPacket[0] == 0xFF)
            {
                listOfVersions.Add(new MctpVersion { Major = 1, Minor = 0 });
            }
            else if (_supportedVersions.ContainsKey(dataPacket[0]))
            {
                listOfVersions.AddRange(_supportedVersions[dataPacket[0]]);
            }

            if (listOfVersions.Count == 0)
            {
                completionCode = 0x80; /* COMMAND_NOT_SUPPORTED */
                return false;
            }

            responsePacket =
                new byte[1 + listOfVersions.Count*4 /* 4 bytes per version*/];
            responsePacket[0] = (byte) listOfVersions.Count;
            //note that MCTP data transmitted using big Endian (most significant byte FIRST) the trasnsmition starts from the major byte
            for (int i = 0; i < listOfVersions.Count; i++)
            {
                responsePacket[i*4 + 4] =
                    (byte) ((listOfVersions[i] & 0x000000FF));
                responsePacket[i*4 + 3] =
                    (byte) ((listOfVersions[i] & 0x0000FF00) >> 8);
                responsePacket[i*4 + 2] =
                    (byte) ((listOfVersions[i] & 0x00FF0000) >> 16);
                responsePacket[i*4 + 1] =
                    (byte) ((listOfVersions[i] & 0xFF000000) >> 24);
            }
            return true;
        }

        /// <summary>
        /// Get Message Type Support request handler for MCTP control messages
        /// </summary>
        /// <param name="header">header of received message</param>
        /// <param name="dataPacket">incoming data packet</param>
        /// <param name="senderAddress">Sender address byte</param>
        /// <param name="responsePacket">response packets; should be ignored if operation failed</param>
        /// <param name="completionCode">completion code</param>
        /// <param name="ctrlCommon">control common byte of MCTP message</param>
        /// <returns>operation status:<paramref name="responsePacket"/> should be ignored if status is <see langword="false"/> </returns>
        protected virtual bool GetMessageTypeSupportRequestHandler(MctpHeader header, byte[] dataPacket,
                                                                   MctpCtrlCommon ctrlCommon,
                                                                   IMctpTransportPhysicalAddress senderAddress,
                                                                   out byte[] responsePacket, ref int completionCode)
        {
            responsePacket = null;
            if (dataPacket != null)
            {
                completionCode = 0x3; /* ERROR_INVALID_LENGTH */
                return false;
            }

            var types = new List<byte>(_supportedVersions.Keys);
            // Now we can reply with all types!
            responsePacket = new byte[1 + types.Count];
            responsePacket[0] = (byte) types.Count;
            for (int i = 0; i < types.Count; i++)
            {
                responsePacket[i + 1] = types[i];
            }
            return true;
        }

        /// <summary>
        /// Get Vendor Defined Message Support request handler for MCTP control messages
        /// </summary>
        /// <param name="header">header of received message</param>
        /// <param name="dataPacket">incoming data packet</param>
        /// <param name="senderAddress">Sender address byte</param>
        /// <param name="responsePacket">response packets; should be ignored if operation failed</param>
        /// <param name="completionCode">completion code</param>
        /// <param name="ctrlCommon">control common byte of MCTP message</param>
        /// <returns>operation status:<paramref name="responsePacket"/> should be ignored if status is <see langword="false"/> </returns>
        protected virtual bool GetVendorDefinedMessageSupportRequestHandler(MctpHeader header, byte[] dataPacket,
                                                                            MctpCtrlCommon ctrlCommon,
                                                                            IMctpTransportPhysicalAddress senderAddress,
                                                                            out byte[] responsePacket,
                                                                            ref int completionCode)
        {
            responsePacket = null;
            if (dataPacket == null || dataPacket.Length != 1)
            {
                completionCode = 0x3; /* ERROR_INVALID_LENGTH */
                return false;
            }

            // Get the list of all VDMs

            if (dataPacket[0] >= _vdms.Count)
            {
                completionCode = 0x02; /* ERROR_INVALID_DATA */
            }
            else
            {
                byte[] vdm =
                    responsePacket =
                    _vdms[dataPacket[0]].GetMctpFormattedVendorID();
                if (vdm == null)
                {
                    completionCode = 0x01; /* ERROR */
                }
                else
                {
                    responsePacket = new byte[vdm.Length + 1];
                    for (int i = 0; i < vdm.Length; i++)
                    {
                        responsePacket[i + 1] = vdm[i];
                    }
                    responsePacket[0] =
                        (byte)
                        ((dataPacket[0] < _vdms.Count - 1)
                             ? dataPacket[0] + 1
                             : 0xFF);
                }
            }
            return true;
        }

        /// <summary>
        /// Allocate EndPointId request handler for MCTP control messages
        /// Note: This command support by endpoint from bridge type only
        /// </summary>
        /// <param name="header">header of received message</param>
        /// <param name="dataPacket">incoming data packet</param>
        /// <param name="senderAddress">Sender address byte</param>
        /// <param name="responsePacket">response packets; should be ignored if operation failed</param>
        /// <param name="completionCode">completion code</param>
        /// <param name="ctrlCommon">control common byte of MCTP message</param>
        /// <returns>operation status:<paramref name="responsePacket"/> should be ignored if status is <see langword="false"/> </returns>
        protected virtual bool AllocateEndPointIdRequestHandler(MctpHeader header, byte[] dataPacket,
                                                                MctpCtrlCommon ctrlCommon,
                                                                IMctpTransportPhysicalAddress senderAddress,
                                                                out byte[] responsePacket, ref int completionCode)
        {
            responsePacket = null;
            completionCode = 0x05;
            return false;
        }

        /// <summary>
        /// Get Routing Tables Entries request handler for MCTP control messages
        /// Note: This command support by endpoint from bridge type only
        /// </summary>
        /// <param name="header">header of received message</param>
        /// <param name="dataPacket">incoming data packet</param>
        /// <param name="senderAddress">Sender address byte</param>
        /// <param name="responsePacket">response packets; should be ignored if operation failed</param>
        /// <param name="completionCode">completion code</param>
        /// <param name="ctrlCommon">control common byte of MCTP message</param>
        /// <returns>operation status:<paramref name="responsePacket"/> should be ignored if status is <see langword="false"/> </returns>
        protected virtual bool GetRoutingTablesEntriesRequestHandler(MctpHeader header, byte[] dataPacket,
                                                                     MctpCtrlCommon ctrlCommon,
                                                                     IMctpTransportPhysicalAddress senderAddress,
                                                                     out byte[] responsePacket, ref int completionCode)
        {
            responsePacket = null;
            completionCode = 0x05;
            return false;
        }

        /// <summary>
        /// Get Endpoint UUID MCTP message request handler
        /// </summary>
        /// <param name="header">header of received message</param>
        /// <param name="dataPacket">incoming data packet</param>
        /// <param name="senderAddress">Sender address byte</param>
        /// <param name="responsePacket">response packets; should be ignored if operation failed</param>
        /// <param name="completionCode">completion code</param>
        /// <param name="ctrlCommon">control common byte of MCTP message</param>
        /// <returns>operation status:<paramref name="responsePacket"/> should be ignored if status is <see langword="false"/> </returns>
        protected virtual bool GetEndpointUUID(MctpHeader header, byte[] dataPacket, MctpCtrlCommon ctrlCommon,
                                               IMctpTransportPhysicalAddress senderAddress, out byte[] responsePacket,
                                               ref int completionCode)
        {
            responsePacket = null;
            completionCode = 0x05;
            return false;
        }

        /// <summary>
        ///Resolve Endpoint ID MCTP message request handler
        /// </summary>
        /// <param name="header">header of received message</param>
        /// <param name="dataPacket">incoming data packet</param>
        /// <param name="senderAddress">Sender address byte</param>
        /// <param name="responsePacket">response packets; should be ignored if operation failed</param>
        /// <param name="completionCode">completion code</param>
        /// <param name="ctrlCommon">control common byte of MCTP message</param>
        /// <returns>operation status:<paramref name="responsePacket"/> should be ignored if status is <see langword="false"/> </returns>
        protected virtual bool ResolveEndpointID(MctpHeader header, byte[] dataPacket, MctpCtrlCommon ctrlCommon,
                                                 IMctpTransportPhysicalAddress senderAddress, out byte[] responsePacket,
                                                 ref int completionCode)
        {
            responsePacket = null;
            completionCode = 0x05;
            return false;
        }

        /// <summary>
        ///Routing Information Update MCTP message request handler
        /// Note: This command support by endpoint from bridge type only
        /// </summary>
        /// <param name="header">header of received message</param>
        /// <param name="dataPacket">incoming data packet</param>
        /// <param name="senderAddress">Sender address byte</param>
        /// <param name="responsePacket">response packets; should be ignored if operation failed</param>
        /// <param name="completionCode">completion code</param>
        /// <param name="ctrlCommon">control common byte of MCTP message</param>
        /// <returns>operation status:<paramref name="responsePacket"/> should be ignored if status is <see langword="false"/> </returns>
        protected virtual bool RoutingInformationUpdate(MctpHeader header, byte[] dataPacket, MctpCtrlCommon ctrlCommon,
                                                        IMctpTransportPhysicalAddress senderAddress,
                                                        out byte[] responsePacket, ref int completionCode)
        {
            responsePacket = null;
            completionCode = 0x05;
            return false;
        }

        /// <summary>
        ///Prepare for Endpoint Discovery MCTP message request handler
        /// </summary>
        /// <param name="header">header of received message</param>
        /// <param name="dataPacket">incoming data packet</param>
        /// <param name="senderAddress">Sender address byte</param>
        /// <param name="responsePacket">response packets; should be ignored if operation failed</param>
        /// <param name="completionCode">completion code</param>
        /// <param name="ctrlCommon">control common byte of MCTP message</param>
        /// <returns>operation status:<paramref name="responsePacket"/> should be ignored if status is <see langword="false"/> </returns>
        protected virtual bool PrepareForEndpointDiscoveryRequestHandler(MctpHeader header, byte[] dataPacket,
                                                                         MctpCtrlCommon ctrlCommon,
                                                                         IMctpTransportPhysicalAddress senderAddress,
                                                                         out byte[] responsePacket,
                                                                         ref int completionCode)
        {
            responsePacket = null;
            completionCode = 0x05;
            return false;
        }

        /// <summary>
        ///Endpoint Discovery message request handler
        /// </summary>
        /// <param name="header">header of received message</param>
        /// <param name="dataPacket">incoming data packet</param>
        /// <param name="senderAddress">Sender address byte</param>
        /// <param name="responsePacket">response packets; should be ignored if operation failed</param>
        /// <param name="completionCode">completion code</param>
        /// <param name="ctrlCommon">control common byte of MCTP message</param>
        /// <returns>operation status:<paramref name="responsePacket"/> should be ignored if status is <see langword="false"/> </returns>
        protected virtual bool EndpointDiscoveryRequestHandler(MctpHeader header, byte[] dataPacket,
                                                               MctpCtrlCommon ctrlCommon,
                                                               IMctpTransportPhysicalAddress senderAddress,
                                                               out byte[] responsePacket, ref int completionCode)
        {
            responsePacket = null;
            completionCode = 0x05;
            return false;
        }

        /// <summary>
        ///Discovery Notify MCTP message request handler
        /// </summary>
        /// <param name="header">header of received message</param>
        /// <param name="dataPacket">incoming data packet</param>
        /// <param name="senderAddress">Sender address byte</param>
        /// <param name="responsePacket">response packets; should be ignored if operation failed</param>
        /// <param name="completionCode">completion code</param>
        /// <param name="ctrlCommon">control common byte of MCTP message</param>
        /// <returns>operation status:<paramref name="responsePacket"/> should be ignored if status is <see langword="false"/> </returns>
        protected virtual bool DiscoveryNotifyRequestHandler(MctpHeader header, byte[] dataPacket,
                                                             MctpCtrlCommon ctrlCommon,
                                                             IMctpTransportPhysicalAddress senderAddress,
                                                             out byte[] responsePacket, ref int completionCode)
        {
            responsePacket = null;
            completionCode = 0x05;
            return false;
        }

        /// <summary>
        ///Get Network ID MCTP message request handler
        /// </summary>
        /// <param name="header">header of received message</param>
        /// <param name="dataPacket">incoming data packet</param>
        /// <param name="senderAddress">Sender address byte</param>
        /// <param name="responsePacket">response packets; should be ignored if operation failed</param>
        /// <param name="completionCode">completion code</param>
        /// <param name="ctrlCommon">control common byte of MCTP message</param>
        /// <returns>operation status:<paramref name="responsePacket"/> should be ignored if status is <see langword="false"/> </returns>
        protected virtual bool GetNetworkIDRequestHandler(MctpHeader header, byte[] dataPacket,
                                                          MctpCtrlCommon ctrlCommon,
                                                          IMctpTransportPhysicalAddress senderAddress,
                                                          out byte[] responsePacket, ref int completionCode)
        {
            responsePacket = null;
            completionCode = 0x05;
            return false;
        }

        /// <summary>
        ///Query Hop MCTP message request handler
        /// </summary>
        /// <param name="header">header of received message</param>
        /// <param name="dataPacket">incoming data packet</param>
        /// <param name="senderAddress">Sender address byte</param>
        /// <param name="responsePacket">response packets; should be ignored if operation failed</param>
        /// <param name="completionCode">completion code</param>
        /// <param name="ctrlCommon">control common byte of MCTP message</param>
        /// <returns>operation status:<paramref name="responsePacket"/> should be ignored if status is <see langword="false"/> </returns>
        protected virtual bool QueryHopsRequestHandler(MctpHeader header, byte[] dataPacket, MctpCtrlCommon ctrlCommon,
                                                       IMctpTransportPhysicalAddress senderAddress,
                                                       out byte[] responsePacket, ref int completionCode)
        {
            responsePacket = null;
            completionCode = 0x05;
            return false;
        }

        /// <summary>
        ///Transport Specific MCTP message request handler
        /// </summary>
        /// <param name="header">header of received message</param>
        /// <param name="dataPacket">incoming data packet</param>
        /// <param name="senderAddress">Sender address byte</param>
        /// <param name="responsePacket">response packets; should be ignored if operation failed</param>
        /// <param name="completionCode">completion code</param>
        /// <param name="ctrlCommon">control common byte of MCTP message</param>
        /// <returns>operation status:<paramref name="responsePacket"/> should be ignored if status is <see langword="false"/> </returns>
        protected virtual bool TransportSpecificRequestHandler(MctpHeader header, byte[] dataPacket,
                                                               MctpCtrlCommon ctrlCommon,
                                                               IMctpTransportPhysicalAddress senderAddress,
                                                               out byte[] responsePacket, ref int completionCode)
        {
            responsePacket = null;
            completionCode = 0x05;
            return false;
        }


        /// <summary>
        /// Add vendor defined message to the list
        /// </summary>
        /// <param name="vendorDefinedMessage">Vendor defined message</param>
        /// <param name="sendDiscoveryNotify"><see langword="true"/> if send discovery notify
        /// message if vendor defined messages list updated; otherwise <see langword="false"/>
        /// </param>
        public void AddVendorDefinedMessages(VendorDefinedMessage vendorDefinedMessage, bool sendDiscoveryNotify)
        {
            if (!_vdms.Contains(vendorDefinedMessage))
            {
                _vdms.Add(vendorDefinedMessage);
            }
            if (sendDiscoveryNotify)
                SendDiscoveryOnPropertiesUpdate();
        }

        /// <summary>
        /// Remove vendor defined message from the list
        /// </summary>
        /// <param name="vendorDefinedMessage"></param>
        /// <param name="sendDiscoveryNotify"><see langword="true"/> if send discovery notify
        /// message if vendor defined messages list updated; otherwise <see langword="false"/>
        /// </param>
        public void RemoveVendorDefinedMessage(VendorDefinedMessage vendorDefinedMessage, bool sendDiscoveryNotify)
        {
            _vdms.Remove(vendorDefinedMessage);
            if (sendDiscoveryNotify)
                SendDiscoveryOnPropertiesUpdate();
        }

        /// <summary>
        /// Remove message type
        /// </summary>
        /// <param name="messageType">message type to remove</param>
        /// <param name="sendDiscoveryNotify"><see langword="true"/> if send discovery notify
        /// message if vendor defined messages list updated; otherwise <see langword="false"/>
        /// </param>
        public void RemoveSupportedMessageType(byte messageType, bool sendDiscoveryNotify)
        {
            if (_supportedVersions.Remove(messageType) && sendDiscoveryNotify)
                SendDiscoveryOnPropertiesUpdate();
        }

        /// <summary>
        /// Remove message type
        /// </summary>
        /// <param name="messageType">message type associated to version</param>
        /// <param name="version">version to remove</param>
        /// <param name="sendDiscoveryNotify"><see langword="true"/> if send discovery notify
        /// message if vendor defined messages list updated; otherwise <see langword="false"/>
        /// </param>
        public void RemoveSupportedVersionByMessageType(byte messageType,MctpVersion version, bool sendDiscoveryNotify)
        {
            if(!_supportedVersions.ContainsKey(messageType))
                return;
            List<MctpVersion> types =  new List<MctpVersion>(_supportedVersions[messageType]);
            int index = types.FindIndex(element => element.Equals(version));
            if(index==-1)
                return;
            types.RemoveAt(index);
            if (sendDiscoveryNotify)
                SendDiscoveryOnPropertiesUpdate();
        }
        /// <summary>
        /// Send discovery message if device discovered otherwise ignores it
        /// </summary>
        private void SendDiscoveryOnPropertiesUpdate()
        {
            if (Discovered)
            {
                Discovered = false;
            }
            DiscoveryNotify();

        }

        /// <summary>
        /// Discovery notify request
        /// Usually send for update the network about topology changes
        /// </summary>
        public bool DiscoveryNotify()
        {
            var arr = new byte[] {CONTROL_PACKET_MESSAGE_TYPE, new MctpCtrlCommon(0,false,true).AsByte(), 0x0D};
            var h = new MctpHeader
                        {
                            TagOwner = 1,
                            HeaderVersion = 1,
                            SourceEndpointId = MctpEID,
                            DestinationEndpointId = DefaultDestinationEpId
                        };
            h.SOM = h.EOM = 1;
            return Transport.MctpSendMessage(arr, (uint) arr.Length, h,DefaultDestinationPhysicalAddress);
        }

        /// <summary>
        /// Send message originated by current EP and waiting for response if <paramref name="oneWayMessage"/> defined to <see langword="false"/>
        /// </summary>
        /// <param name="mctpRequestHeader">Request header</param>
        /// <param name="requestPayload">Request payload</param>
        /// <param name="mctpSourcePhysicalAddress">Source physical address</param>
        /// <param name="mctpResponseHeader">Response header</param>
        /// <param name="responsePayload">Response payload</param>
        /// <param name="oneWayMessage"><see langword="true"/> for one way message; <see langword="false"/> if response expected</param>
        private MctpSendMessageStatus SendMessage(MctpHeader mctpRequestHeader, byte[] requestPayload,
                                 IMctpTransportPhysicalAddress mctpSourcePhysicalAddress,
                                 out MctpHeader mctpResponseHeader, out byte[] responsePayload, bool oneWayMessage)
        {
            try
            {
                using (_sendMessageLocker = new Mutex(true))
                {
                    mctpResponseHeader = default(MctpHeader);
                    responsePayload = null;
                    if (!_sendMessageLocker.WaitOne())
                    {
                        return MctpSendMessageStatus.DeviceSendBusyTimeout;
                    }
                    if (Transport == null || !Transport.Enabled)
                    {
                        return MctpSendMessageStatus.MctpTransportDisabled;
                    }
                    if (Discovered == false)
                    {
                        return MctpSendMessageStatus.EndpointNotDiscovered;
                    }
                    bool status = Transport.MctpSendMessage(requestPayload, (uint) requestPayload.Length,
                                                                  mctpRequestHeader,
                                                                  mctpSourcePhysicalAddress);
                    if (!status)
                    {
                        return MctpSendMessageStatus.MctpTransportSendFailure;

                    }
                    if (oneWayMessage)
                        return MctpSendMessageStatus.Success;
                    try
                    {
                        ResponseExpected = true;
                        _lastRequestMessageHeader = mctpRequestHeader;
                        if (!_responseWaitHandle.WaitOne(MctpResponseTimeOut))
                        {
                            return MctpSendMessageStatus.ResponseTimeout;
                        }
                        if (_lastResponseData == null)
                        {
                            return MctpSendMessageStatus.ResponseNotValidForRequest;
                        }
                        responsePayload = _lastResponseData;
                        mctpResponseHeader = _lastReceivedMessageHeader;
                        return MctpSendMessageStatus.Success;

                    }
                    finally
                    {
                        ResponseExpected = false;
                    }
                }
            }
            finally
            {
                _lastResponseData = null;
            }
        }

        /// <summary>
        /// Send message originated by current EP and waiting for response
        /// </summary>
        /// <param name="mctpRequestHeader">Request header</param>
        /// <param name="requestPayload">Request payload</param>
        /// <param name="mctpSourcePhysicalAddress">Source physical address</param>
        /// <param name="mctpResponseHeader">Response header</param>
        /// <param name="responsePayload">Response payload</param>
        public MctpSendMessageStatus SendMessage(MctpHeader mctpRequestHeader, byte[] requestPayload,
                                IMctpTransportPhysicalAddress mctpSourcePhysicalAddress,
                                out MctpHeader mctpResponseHeader, out byte[] responsePayload)
        {
            return SendMessage(mctpRequestHeader, requestPayload, mctpSourcePhysicalAddress, out mctpResponseHeader,
                        out responsePayload, false);
        }

        /// <summary>
        /// Send message originated by current EP and waiting for response
        /// </summary>
        /// <param name="mctpSourcePhysicalAddress">Source physical address</param>
        /// <param name="requestPayload">Request payload</param>
        /// <param name="mctpResponseHeader">Response header</param>
        /// <param name="responsePayload">Response payload</param>
        public MctpSendMessageStatus SendMessage(IMctpTransportPhysicalAddress mctpSourcePhysicalAddress, byte[] requestPayload,
                                out MctpHeader mctpResponseHeader, out byte[] responsePayload)
        {
            var header = new MctpHeader
                             {
                                 DestinationEndpointId = DefaultDestinationEpId,
                                 HeaderVersion = 1,
                                 MessageTag = 0,
                                 SourceEndpointId = MctpEID,
                                 TagOwner = 1
                             };

            return  SendMessage(header, requestPayload, DefaultDestinationPhysicalAddress, out mctpResponseHeader,
                        out responsePayload, false);
        }

        /// <summary>
        /// Send message originated by current EP and waiting for response
        /// </summary>
        /// <param name="mctpRequestHeader">Request header</param>
        /// <param name="requestPayload">Request payload</param>
        /// <param name="mctpResponseHeader">Response header</param>
        /// <param name="responsePayload">Response payload</param>
        public MctpSendMessageStatus SendMessage(MctpHeader mctpRequestHeader, byte[] requestPayload,
                                out MctpHeader mctpResponseHeader, out byte[] responsePayload)
        {
            return SendMessage(mctpRequestHeader, requestPayload, DefaultDestinationPhysicalAddress, out mctpResponseHeader,
                        out responsePayload, false);
        }

        /// <summary>
        /// Send message originated by current EP and waiting for response
        /// </summary>
        /// <param name="requestPayload">Request payload</param>
        /// <param name="mctpResponseHeader">Response header</param>
        /// <param name="responsePayload">Response payload</param>
        public MctpSendMessageStatus SendMessage(byte[] requestPayload,
                                out MctpHeader mctpResponseHeader, out byte[] responsePayload)
        {
            var header = new MctpHeader
                             {
                                 DestinationEndpointId = DefaultDestinationEpId,
                                 HeaderVersion = 1,
                                 MessageTag = 0,
                                 SourceEndpointId = MctpEID,
                                 TagOwner = 1
                             };
            return SendMessage(header, requestPayload, out mctpResponseHeader,
                        out responsePayload);
        }


        /// <summary>
        /// Send message originated by current EP
        /// </summary>
        /// <param name="mctpRequestHeader">Request header</param>
        /// <param name="requestPayload">Request payload</param>
        /// <param name="mctpSourcePhysicalAddress">Source physical address</param>
        public MctpSendMessageStatus SendMessage(MctpHeader mctpRequestHeader, byte[] requestPayload,
                                IMctpTransportPhysicalAddress mctpSourcePhysicalAddress)
        {
            byte[] responsePayload;
            MctpHeader mctpResponseHeader;
            return SendMessage(mctpRequestHeader, requestPayload, mctpSourcePhysicalAddress, out mctpResponseHeader,
                        out responsePayload, true);
        }

        /// <summary>
        /// Send message originated by current EP
        /// </summary>
        /// <param name="requestMessage">true if message is request; otherwise false</param>
        /// <param name="messageTag">Message tag in MCTP message header</param>
        /// <param name="requestPayload">Request payload</param>
        /// <param name="mctpSourcePhysicalAddress">Source physical address</param>
        public MctpSendMessageStatus SendMessage(bool requestMessage,byte messageTag, byte[] requestPayload,
                                IMctpTransportPhysicalAddress mctpSourcePhysicalAddress)
        {
            var header = new MctpHeader
            {
                DestinationEndpointId = DefaultDestinationEpId,
                HeaderVersion = 1,
                MessageTag = messageTag,
                SourceEndpointId = MctpEID,
                TagOwner = (byte)(requestMessage ? 1 : 0),
            };
            return SendMessage(header, requestPayload, mctpSourcePhysicalAddress);
        }
        /// <summary>
        /// Send message originated by current EP
        /// </summary>
        /// <param name="requestMessage">true if message is request; otherwise false</param>
        /// <param name="requestPayload">Request payload</param>
        /// <param name="mctpSourcePhysicalAddress">Source physical address</param>
        public MctpSendMessageStatus SendMessage(bool requestMessage,byte[] requestPayload,
                                IMctpTransportPhysicalAddress mctpSourcePhysicalAddress)
        {
            var header = new MctpHeader
                             {
                                 DestinationEndpointId = DefaultDestinationEpId,
                                 HeaderVersion = 1,
                                 MessageTag = 0,
                                 SourceEndpointId = MctpEID,
                                 TagOwner = (byte) (requestMessage ? 1 : 0),
                             };
            return SendMessage(header, requestPayload, mctpSourcePhysicalAddress);
        }

        /// <summary>
        /// Send message originated by current EP
        /// </summary>
        /// <param name="mctpRequestHeader">Request header</param>
        /// <param name="requestPayload">Request payload</param>
        public MctpSendMessageStatus SendMessage(MctpHeader mctpRequestHeader, byte[] requestPayload)
        {
            return SendMessage(mctpRequestHeader, requestPayload, DefaultDestinationPhysicalAddress);
        }

        /// <summary>
        /// Send message originated by current EP
        /// </summary>
        /// <param name="requestMessage">true if message is request; otherwise false</param>
        /// <param name="requestPayload">Request payload</param>
        public MctpSendMessageStatus SendMessage(bool requestMessage, byte[] requestPayload)
        {
            return SendMessage(requestMessage, requestPayload, DefaultDestinationPhysicalAddress);
        }

        /// <summary>
        /// Send message originated by current EP
        /// </summary>
        /// <param name="requestMessage">true if message is request; otherwise false</param>
        /// <param name="messageTag">Message tag in MCTP message header</param>
        /// <param name="requestPayload">Request payload</param>
        public MctpSendMessageStatus SendMessage(bool requestMessage,byte messageTag ,byte[] requestPayload)
        {
            return SendMessage(requestMessage,messageTag, requestPayload, DefaultDestinationPhysicalAddress);
        }


        /// <summary>
        /// Add MCTP version by message type
        /// </summary>
        /// <param name="mctpMsgType">type of message of defined version</param>
        /// <param name="version">Version to add to message type defined in <paramref name="mctpMsgType"/></param>
        /// <param name="sendDiscoveryNotify"><see langword="true"/> if send discovery notify
        /// message if vendor defined messages list updated; otherwise <see langword="false"/>
        /// </param>
        public void AddMctpSupportedVersionByMsgType(
            byte mctpMsgType, MctpVersion version, bool sendDiscoveryNotify)
        {
            if (!_supportedVersions.ContainsKey(mctpMsgType))
            {
                _supportedVersions.Add(mctpMsgType, new[] { version });
                if (sendDiscoveryNotify)
                    SendDiscoveryOnPropertiesUpdate();
                return;
            }
            MctpVersion[] versions = _supportedVersions[mctpMsgType];
            if (versions.Contains(version))
            {
                return;
            }
            var mctpVersions = new List<MctpVersion>(versions) {version};
            _supportedVersions[mctpMsgType] = mctpVersions.ToArray();
            if (sendDiscoveryNotify)
                SendDiscoveryOnPropertiesUpdate();
        }

        /// <summary>
        /// Add MCTP message supported by current EP 
        /// </summary>
        /// <param name="mctpMsgType">message type to add</param>
        /// <param name="sendDiscoveryNotify"><see langword="true"/> if send discovery notify
        /// message if vendor defined messages list updated; otherwise <see langword="false"/>
        /// </param>
        public void AddMessageType(byte mctpMsgType, bool sendDiscoveryNotify)
        {
            if (_supportedVersions.ContainsKey(mctpMsgType))
            {
                return;
            }
            _supportedVersions.Add(mctpMsgType, new MctpVersion[0]);
            if(sendDiscoveryNotify)
                SendDiscoveryOnPropertiesUpdate();
        }
        /// <summary>
        /// Supported mctp versions by message type collection
        /// </summary>
        [XmlIgnore]
        public Dictionary<byte, MctpVersion[]> SupportedVersionByMessageTypeCollection
        {
            get
            {
                return new Dictionary<byte, MctpVersion[]>(_supportedVersions);
            }
        }
        /// <summary>
        /// Response timeout for MCTP messages
        /// </summary>
        public TimeSpan MctpResponseTimeOut { get; set; }

        /// <summary>
        /// 
        /// </summary>
        /// <returns></returns>
        public MctpTransport GetMctpTransport()
        {
            return Transport;
        }

        #region Nested type: MctpCtrlCommon
        private enum ControlMessageCompletionCode
        {
            Success,
            ProcessError,
            SendFailure,
            NotRequest

        }
        /// <summary>
        /// Internal class which describes and manipulates the byte which is common to
        /// all MCTP Control messages (after Message Type field in MCTP packet)
        /// </summary>
        protected class MctpCtrlCommon
        {
            /// <summary>
            /// Datagram bit
            /// </summary>
            private readonly bool _datagram;

            /// <summary>
            /// Instance ID bit
            /// </summary>
            public byte InstanceID { private set; get; }
            /// <summary>
            /// Request bit
            /// </summary>
            private readonly bool _request;
            
            //public byte Rsvd; /*Exists but never used*/

            /// <summary>
            /// Initialize instance of MctpCtrlCommon class
            /// </summary>
            /// <param name="instanceID">Instance ID in control byte</param>
            /// <param name="datagram">Datagram in control byte</param>
            /// <param name="request">Request in control byte</param>
            public MctpCtrlCommon(byte instanceID, bool datagram, bool request)
            {
                InstanceID = instanceID;
                _datagram = datagram;
                _request = request;
            }

            /// <summary>
            /// Initialize MctpCtrlCommon common class
            /// </summary>
            /// <param name="value">MctpCtrlCommon byte value</param>
            public MctpCtrlCommon(byte value)
            {
                _datagram = (value & 0x40) != 0;
                _request = (value & 0x80) != 0;
                InstanceID = (byte) (value & 0x1F);
            }
            /// <summary>
            /// Return control byte value
            /// </summary>
            /// <returns>Control common byte value</returns>
            public byte AsByte()
            {
                return
                    (byte)
                    (InstanceID | (_request ? 0x80 : 0x00) | (_datagram ? 0x40 : 0x00));
            }
        }

        #endregion
        #region Implementation of IDisposable
        /// <summary>
        /// Dispose the current object
        /// </summary>
        ~MctpDevice()
        {
            Dispose(false);
        }
        /// <summary>
        /// Performs application-defined tasks associated with freeing, releasing, or resetting unmanaged resources.
        /// </summary>
        /// <filterpriority>2</filterpriority>
        public void Dispose()
        {
            Dispose(true);
            GC.SuppressFinalize(this);
        }

        private void Dispose(bool disposing)
        {
            // Check to see if Dispose has already been called.
            if (!_disposed)
            {
                // If disposing equals true, dispose all managed
                // and unmanaged resources.
                if (disposing)
                {
                    if(Transport!=null)
                        CloseAssignedTransport();
                }

                // Dispose unmanaged resources here.
                // Note disposing has been done.
                _disposed = true;
            }
        }

        #endregion

        #region Implementation of IXmlSerializable
        /// <summary>
        /// Extend regular <see cref="IXmlSerializable.ReadXml"/> with onUnknownElement action
        /// </summary>
        /// <param name="reader">The stream to initialize the object</param>
        /// <param name="onUnknownElement">Method triggered on unknown <see cref="XmlElement"/> found</param>
        public virtual void ExtendedReadXml(XmlReader reader, Action<XmlReader,string,MctpDevice > onUnknownElement)
        {
            reader.MoveToContent();
            reader.Read();

            while (!(reader.MoveToContent() == XmlNodeType.EndElement &&
                (reader.LocalName == GetType().Name || reader.LocalName == (typeof(MctpDevice)).Name)))
            {
                reader.MoveToContent();
                string readValue;
                bool unknownName = false;
                switch (reader.LocalName)
                {
                    case "Name":
                        Name = reader.ReadString();
                        break;
                    case "DynEIDAllocation":
                        readValue = reader.ReadString();
                        bool dynAllocation;
                        if (!bool.TryParse(readValue, out dynAllocation))
                        {
                            throw new XmlException(
                                MctpUtils.BuildXmlExceptionString(reader,
                                    "Not valid type entered"));
                        }
                        DynEIDAllocation = dynAllocation;
                        break;
                    case "Discovered":
                        readValue = reader.ReadString();
                        bool discovered;
                        if (!bool.TryParse(readValue, out discovered))
                        {
                            throw new XmlException(
                                MctpUtils.BuildXmlExceptionString(reader,
                                    "Not valid type entered"));
                        }
                        Discovered = discovered;
                        break;
                    case "MctpEID":
                        readValue = reader.ReadString();
                        byte eid;
                        if (!byte.TryParse(readValue, out eid))
                        {
                            throw new XmlException(
                                MctpUtils.BuildXmlExceptionString(reader,
                                    "Not valid type entered"));
                        }
                        MctpEID = eid;
                        break;
                    case "MctpResponseTimeOut":
                        readValue = reader.ReadString();
                        TimeSpan responseTimeout;
                        if (!TimeSpan.TryParse(readValue, out responseTimeout))
                        {
                            throw new XmlException(
                                MctpUtils.BuildXmlExceptionString(reader,
                                    "Not valid type entered"));
                        }
                        MctpResponseTimeOut = responseTimeout;
                        break;
                    default:
                        unknownName = true;
                        XmlReader read =  reader.ReadSubtree();
                        if (onUnknownElement != null)
                            onUnknownElement(read, reader.LocalName,this);
                        reader.Skip();
                        break;
                }
                if(!unknownName)
                    reader.Read();
            }
            reader.Read();


        }

        /// <summary>
        /// This method is reserved and should not be used. When implementing the IXmlSerializable interface, you should return null (Nothing in Visual Basic) from this method, and instead, if specifying a custom schema is required, apply the <see cref="T:System.Xml.Serialization.XmlSchemaProviderAttribute"/> to the class.
        /// </summary>
        /// <returns>
        /// An <see cref="T:System.Xml.Schema.XmlSchema"/> that describes the XML representation of the object that is produced by the <see cref="M:System.Xml.Serialization.IXmlSerializable.WriteXml(System.Xml.XmlWriter)"/> method and consumed by the <see cref="M:System.Xml.Serialization.IXmlSerializable.ReadXml(System.Xml.XmlReader)"/> method.
        /// </returns>
        public XmlSchema GetSchema()
        {
            return null;
        }

        /// <summary>
        /// Generates an object from its XML representation.
        /// </summary>
        /// <param name="reader">The <see cref="T:System.Xml.XmlReader"/> stream from which the object is deserialized. 
        ///                 </param>
        public void ReadXml(XmlReader reader)
        {
            ExtendedReadXml(reader, null);
        }

        /// <summary>
        /// Converts an object into its XML representation.
        /// </summary>
        /// <param name="writer">The <see cref="T:System.Xml.XmlWriter"/> stream to which the object is serialized. 
        ///                 </param>
        public void WriteXml(XmlWriter writer)
        {
            throw new NotSupportedException();
        }

        #endregion
    }
}