using System;
using MctpCommonDataStructures;
using MctpCommonTools;

namespace MCTPManager.MCTP.MctpNetwork
{
    /// <summary>
    /// Mctp routing entry type
    /// </summary>
    public enum MctpRoutingEntryType
    {
        SimpleEndpoint,
        BridgeEndpoint,
        BridgePool
    }
    /// <summary>
    /// Routing entry for as it defined in routing table in spec DSP0236
    /// </summary>
    public class RoutingEntry : IByteRawConvertible
    {
        private readonly MctpDevice _device;
        private readonly byte _portNumber;
        private readonly MctpRoutingEntryType _entryType;
        /// <summary>
        /// Initialize instance of  RoutingEntry
        /// </summary>
        /// <param name="portNumber">Port number for entry</param>
        /// <param name="device">device connected</param>
        /// <param name="entryType">entry type</param>
        public RoutingEntry(byte portNumber, MctpDevice device, MctpRoutingEntryType entryType)
        {
            _portNumber = portNumber;
            _device = device;
            _entryType = entryType;
        }
        /// <summary>
        /// Set the object data 
        /// </summary>
        public byte[] ConvertToRawContext()
        {
            if (_device.Transport == null)
            {
                return new byte[0];
            }

            byte[] address =_device.Transport.TransportPhysicalAddress.ConvertToRawContext();
            byte[] result = new byte[6 + address.Length];

            if (_entryType == MctpRoutingEntryType.BridgePool)
            {
                var bridge = _device as MctpBridge;
                if (bridge==null)
                {
                    return null;
                }

                result[0] = (bridge.EidPool == null) ? (byte)0x00 : bridge.EidPool.Size;
                result[1] = (bridge.EidPool == null) ? (byte)0x00 : bridge.EidPool[0];
                result[2] = 0xC0;
            }
            else
            {
                result[0] = 1;
                result[1] = _device.MctpEID;
                result[2] = (byte)(_device is MctpBridge ? 0x80 : 0x00);
            }

            result[2] |= (byte)((_device.DynEIDAllocation ? 0x00 : 0x20) | /* Dynamic or Static */
                                (_portNumber & 0x0F));
            result[3] = _device.Transport.TransportPhysicalAddress.PhysicalTransportBinding;
            result[4] = _device.Transport.TransportPhysicalAddress.PhysicalMediaTypeIdentifier;
            result[5] = (byte)address.Length;
            for (int i = 0; i < address.Length; i++)
            {
                result[6 + i] = address[i];
            }
            return result;
        }

        /// <summary>
        /// Initialize the current object from raw data
        /// </summary>
        /// <param name="rawData">raw that represent the current object</param>
        public bool InitializeFromRawContext(byte[] rawData)
        {
            throw new NotImplementedException();
        }
    }
}
