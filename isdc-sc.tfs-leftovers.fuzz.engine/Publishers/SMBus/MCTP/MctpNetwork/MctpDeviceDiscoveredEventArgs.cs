using System;
using MCTPManager.MCTP.Transport;

namespace MCTPManager.MCTP.MctpNetwork
{
    /// <summary>
    /// Used in MctpNetworkDiscovered event
    /// </summary>
    public class MctpDeviceDiscoveredEventArgs : EventArgs
    {
        public byte DiscoveredMctpEid { get; private set; }
        public byte MeMctpEid { get; private set; }
        public IMctpTransportPhysicalAddress MeSmbusAddress { get; private set; }

        internal MctpDeviceDiscoveredEventArgs(byte discoveredEid, IMctpTransportPhysicalAddress meSmbusAddress, byte meMctpEid)
        {
            DiscoveredMctpEid = discoveredEid;
            MeMctpEid = meMctpEid;
            MeSmbusAddress = meSmbusAddress;
        }
    }
}
