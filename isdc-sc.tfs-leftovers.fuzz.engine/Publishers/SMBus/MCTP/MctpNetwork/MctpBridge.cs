using System;
using System.Collections.Generic;
using System.Xml;
using System.Xml.Serialization;
using System.Linq;
using MctpCommonDataStructures;
using MctpCommonTools;
using MCTPManager.MCTP.Transport;

namespace MCTPManager.MCTP.MctpNetwork
{
    /// <summary>
    /// Defines MCTP Bridge in the MCTP network
    /// </summary>
    [XmlRoot("MctpDevice")]
    public class MctpBridge : MctpDevice
    {
        private readonly List<MctpDevice> _connectedDevices = new List<MctpDevice>();

        /// <summary>
        /// Devices connected to the bridge
        /// </summary>
        public MctpDevice[] ChildDevices
        {
            get { return _connectedDevices.ToArray(); }
        }


        /// <summary>
        /// Pool of end point id's assigned to current bridge device
        /// </summary>
        [XmlIgnore]
        public MctpEIDPool EidPool { get; private set; }

        /// <summary>
        /// Transport supported by physical device (Aardvark)
        /// </summary>
        public sealed override MctpTransport Transport
        {
            get
            {
                return base.Transport;
            }
            set
            {
                base.Transport = value;
                SetBridgeTransport(value);
                //foreach (MctpDevice connectedDevice in _connectedDevices)
                //{
                //    SetDeviceTransport(connectedDevice, value, false);
                //}
            }
        }

        /// <summary>
        /// Set transport for devices connected to MCTP bridge
        /// </summary>
        /// <param name="transport">Connected transport</param>
        private void SetBridgeTransport(MctpTransport transport)
        {
            if (Transport == null)
                SetDeviceTransport(this, transport, false);
            foreach (MctpDevice connectedDevice in _connectedDevices)
            {
                var connectedBridge = connectedDevice as MctpBridge;
                if(connectedBridge==null)
                {
                    SetDeviceTransport(connectedDevice, transport, false);
                }
                else
                {
                    connectedBridge.SetBridgeTransport(transport);
                }
                
            }
            
        }


        /// <summary>
        /// Handle the transport callback of the message incoming
        /// </summary>
        /// <param name="transport">The transport itself</param>
        /// <param name="header">Message header</param>
        /// <param name="payload">Message payload</param>
        /// <param name="senderAddress">sender address</param>
        /// <returns>true on success otherwise false</returns>
        protected sealed override bool RxCompleteCallback(MctpTransport transport, MctpHeader header, byte[] payload, IMctpTransportPhysicalAddress senderAddress)
        {
            if (header.DestinationEndpointId == MctpEID ||
                header.DestinationEndpointId == UNASSIGNED_EP_ADDRESS ||
                header.DestinationEndpointId == BROADCAST_ADDRESS)
            {
                return base.RxCompleteCallback(transport, header, payload, senderAddress);
            }
            var nextDevice = GetNextAddressPoint(header.DestinationEndpointId);
            if(nextDevice==null)
            {
                if(_onUnassignedMessage!=null)
                    _onUnassignedMessage(this,new UnassignedMessageEventArgs(header,payload));
                return false;
            }
            return ExecuteRxCompleteCallbackOnDevice(nextDevice, transport, header, payload, senderAddress);
            //var directDevice = _connectedDevices.FirstOrDefault(device => device.MctpEID == header.DestinationEndpointId);
            //if (directDevice != null)
            //{
            //    return ExecuteRxCompleteCallbackOnDevice(directDevice, transport, header, payload,
            //                                             senderAddress);
            //}
            //foreach (MctpBridge connectedDevice in _connectedDevices.OfType<MctpBridge>())
            //{
            //    ExecuteRxCompleteCallbackOnDevice(connectedDevice, transport, header, payload, senderAddress);
            //}
            //return true;
        }
        /// <summary>
        /// Gets next address point in the rout for the incoming message
        /// </summary>
        /// <param name="destAddress">destination address</param>
        /// <returns>found device</returns>
        private MctpDevice GetNextAddressPoint(byte destAddress)
        {
            var directDevice = _connectedDevices.FirstOrDefault(device => device.MctpEID == destAddress);
            if(directDevice!=null)
            {
                return directDevice;
            }
            return _connectedDevices.OfType<MctpBridge>().FirstOrDefault(connectedDevice => connectedDevice.GetNextAddressPoint(destAddress) != null);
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
        protected override bool SetEndpointIDRequestHandler(MctpHeader header, byte[] dataPacket, MctpCtrlCommon ctrlCommon, IMctpTransportPhysicalAddress senderAddress, out byte[] responsePacket, ref int completionCode)
        {
            if (!base.SetEndpointIDRequestHandler(header, dataPacket,ctrlCommon ,senderAddress,out responsePacket, ref completionCode))
                return false;
            responsePacket[0] = 0x01;
            /* EID Accepted, Allocate EID pool for bridges */
            responsePacket[2] =
                 (byte) ChildDevices.Length;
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
        protected override bool GetEndPointIdRequestHandler(MctpHeader header, byte[] dataPacket, MctpCtrlCommon ctrlCommon, IMctpTransportPhysicalAddress senderAddress, out byte[] responsePacket, ref int completionCode)
        {
            if (!base.GetEndPointIdRequestHandler(header, dataPacket, ctrlCommon,senderAddress, out responsePacket, ref completionCode))
                return false;
            responsePacket[1] = (byte) (responsePacket[1] | 0x10);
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
        protected override bool AllocateEndPointIdRequestHandler(MctpHeader header, byte[] dataPacket, MctpCtrlCommon ctrlCommon, IMctpTransportPhysicalAddress senderAddress, out byte[] responsePacket, ref int completionCode)
        {
            responsePacket = null;
            if (dataPacket == null || dataPacket.Length != 3)
            {
                completionCode = 0x3; /* ERROR_INVALID_LENGTH */
                return false;
            }

            if (dataPacket[0] == 0x00 /* Allocate EIDs */|| dataPacket[0] == 0x01
                /* Force Allocation */|| dataPacket[0] == 0x02
                /* Get Allocation Information */)
            {
                if (dataPacket[0] != 0x02)
                {
                    EidPool = new MctpEIDPool(dataPacket[2], dataPacket[1]);
                    RebuildRoutingTable();
                }
                responsePacket = new byte[3];
                responsePacket[0] = 0x00; /* Allocation accepted */
                responsePacket[1] = dataPacket[1];
                responsePacket[2] = dataPacket[2];
            }
            else
            {
                completionCode = 0x02; /* ERROR_INVALID_DATA */
                return false;
            }
            return true;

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
        protected override bool GetRoutingTablesEntriesRequestHandler(MctpHeader header, byte[] dataPacket, MctpCtrlCommon ctrlCommon, IMctpTransportPhysicalAddress senderAddress, out byte[] responsePacket, ref int completionCode)
        {
            responsePacket = null;
            if (dataPacket == null || dataPacket.Length != 1)
            {
                completionCode = 0x3; /* ERROR_INVALID_LENGTH */
                return false;
            }

            List<RoutingEntry> routingTable = GetRoutingEntries();
            if (routingTable == null)
            {
                completionCode = 0x01; /* ERROR */
                return false;
            }

            if (routingTable.Count == 0)
            {
                responsePacket = new byte[2];
                responsePacket[0] = 0xFF;
                responsePacket[1] = 0x00;
                return false;
            }

            if (dataPacket[0] >= routingTable.Count)
            {
                // Request for too big index
                completionCode = 0x02; /* ERROR_INVALID_DATA */
                return false;
            }

            int newSize = 2;
            byte j;
            for (j = dataPacket[0]; j < routingTable.Count && newSize < 65; j++)
            {
                newSize += routingTable[j].ConvertToRawContext().Length;
            }
            var entriesCount = (byte)(j - dataPacket[0]);

            responsePacket = new byte[newSize];
            responsePacket[0] = (byte)((j == routingTable.Count) ? 0xFF : j);
            responsePacket[1] = entriesCount;
            int index = 2;
            for (j = 0; j < entriesCount; j++)
            {
                byte[] entry = routingTable[j + dataPacket[0]].ConvertToRawContext();
                Array.Copy(entry, 0, responsePacket, index, entry.Length);
                index += entry.Length;
            }
            return true;
        }


        /// <summary>
        /// 
        /// </summary>
        /// <param name="device"></param>
        public void AddDevice(MctpDevice device)
        {
            if (ChildDevices.Length != 0)
            {
                if (ChildDevices.Contains(device))
                {
                    return;
                }
            }
            device.ParentDevice = this;
            if (Transport != null)
                device.Transport = Transport;
            _connectedDevices.Add(device);
        }

        /// <summary>
        /// Removes a device from the list of devices behind that bridge
        /// </summary>
        /// <param name="device"></param>
        public void RemoveDevice(MctpDevice device)
        {
            if (ChildDevices.Contains(device))
            {
                _connectedDevices.Remove(device);
            }
        }
        /// <summary>
        /// Close assigned MCTP transport
        /// </summary>
        public override void CloseAssignedTransport()
        {
            base.CloseAssignedTransport();
            foreach (MctpDevice dev in ChildDevices)
            {
                dev.CloseAssignedTransport();
            }
        }




        /// <summary>
        /// Redistribute EIDs
        /// </summary>
        public void RebuildRoutingTable()
        {
            if(ChildDevices.Length!=EidPool.Size)
            {
                throw new MctpEpException("EP pool size is not equal to child devices number.");
            }
            int i = 0;
            foreach (MctpDevice device in ChildDevices)
            {
                device.InternalSetMctpEID(EidPool[i++]);
                /* Only 1 hop, and only on the buses which are "owned" by this bridge
                if (device.DynEIDAllocation)
                {
                    device.MctpEID = _eidPool.GetEID().GetEID();
                }

                if (device.isBridge())
                {
                    MctpBridge mb = ((MctpBridge)device);
                    mb._eidPool = _eidPool.GetRange(mb.GetUnderlyingMctpDevicesCount());
                    mb.RebuildRoutingTable();
                }
                 */
            }
        }



        ///// <summary>
        ///// This method assumes that for Bridge have to send the connected devices EID's and 
        ///// if connected device is bridge it's routings entries shoud be send by the same reuest
        ///// </summary>
        ///// <returns></returns>
        //internal List<RoutingEntry> GetRoutingEntries()
        //{
        //    List<RoutingEntry> result = new List<RoutingEntry>();

        //    if (ChildDevices != null)
        //    {
        //        for (byte port = 0; port < ChildDevices.Length; port++ )
        //        {
        //            var bridge = ChildDevices[port] as MctpBridge;
        //            if (bridge!=null)
        //            {
        //                result.Add(new RoutingEntry(port, bridge, MctpRoutingEntryType.BridgeEndpoint));
        //                result.Add(new RoutingEntry(port, bridge, MctpRoutingEntryType.BridgePool));
        //            }
        //            else
        //            {
        //                result.Add(new RoutingEntry(port, ChildDevices[port], MctpRoutingEntryType.BridgeEndpoint));
        //            }
        //        }
        //    }
        //    return result;
        //}




        /// <summary>
        /// The method adds it's own routing range and each EID for each EP in range, but skips the EP's own range
        /// </summary>
        /// <returns></returns>
        internal List<RoutingEntry> GetRoutingEntries()
        {
            List<RoutingEntry> result = new List<RoutingEntry> { new RoutingEntry(0, this, MctpRoutingEntryType.BridgePool) };

            if (ChildDevices != null)
            {
                for (byte port = 0; port < ChildDevices.Length; port++)
                {
                    var bridge = ChildDevices[port] as MctpBridge;
                    result.Add(bridge != null
                                   ? new RoutingEntry(port, bridge, MctpRoutingEntryType.SimpleEndpoint)
                                   : new RoutingEntry(port, ChildDevices[port], MctpRoutingEntryType.BridgeEndpoint));
                }
            }
            return result;
        }


        #region Implementation of IXmlSerializable

        /// <summary>
        /// Extend regular <see cref="IXmlSerializable.ReadXml"/> with onUnknownElement action
        /// </summary>
        /// <param name="reader">The stream to initialize the object</param>
        /// <param name="onUnknownElement">Method triggered on unknown <see cref="XmlElement"/> found</param>
        public override void ExtendedReadXml(XmlReader reader, Action<XmlReader,string,MctpDevice > onUnknownElement)
        {
            base.ExtendedReadXml(reader, delegate(XmlReader xmlReader, string elementName,MctpDevice mctpDevice)
                                             {                                                 
                                               if (elementName == "ChildDevices")
                                                   ReadChildDevices(xmlReader, elementName,onUnknownElement);
                                               else if(onUnknownElement!=null)
                                               {
                                                   onUnknownElement(xmlReader,elementName,this);
                                               }
                                           });
        }


        /// <summary>
        /// Read child network devices
        /// </summary>
        private void ReadChildDevices(XmlReader reader, string connectedDevicesSectionName, Action<XmlReader, string, MctpDevice> onUnknownElement)
        {
            reader.MoveToContent();
            if ( reader.LocalName == connectedDevicesSectionName)
            {
                if (reader.IsEmptyElement)
                    return;
                reader.Read();
            }

            do
            {
                if (reader.MoveToContent() == XmlNodeType.Element)
                {
                    Object createdData = MctpUtils.CreateTypeByNextElement(reader, delegate(string deviceType)
                            {
                                var parent = typeof(MctpDevice);
                                Type returnType;
                                if (deviceType != parent.Name)
                                {
                                    var parentTypes = parent.Assembly.GetTypes();
                                    returnType =
                                        parentTypes.FirstOrDefault(
                                            typeElement =>
                                            typeElement.Name == deviceType &&
                                            typeElement.IsSubclassOf(parent));
                                }
                                else
                                {
                                    returnType = parent;
                                }
                                return returnType;

                            });
                    if(createdData==null)
                        throw new XmlException(MctpUtils.BuildXmlExceptionString(reader, string.Format(
                                                                                  "The type is not inherit from MctpDevice and can not be initialized.")));
                    MctpDevice readData = (MctpDevice)createdData;
                    readData.ExtendedReadXml(reader, onUnknownElement);
                    AddDevice(readData);
                }
            }
            while (
                !(reader.MoveToContent() == XmlNodeType.EndElement &&
                    reader.LocalName ==
                        connectedDevicesSectionName))
                ;

        }




        #endregion
    }

}
