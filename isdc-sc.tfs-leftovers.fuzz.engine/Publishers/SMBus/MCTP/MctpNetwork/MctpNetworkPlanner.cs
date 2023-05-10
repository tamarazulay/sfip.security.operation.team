namespace MCTPManager.MCTP.MctpNetwork
{
    /// <summary>
    /// Planner of the MCTP network
    /// Provides static methods for manage MCTP network(like add endpoint to the network, remove endpoint from network and etc.)
    /// Assumes:
    /// 1. SMBUS owner already connected to the network and represented by single unique endpoint (ME endpoint in current FW)
    /// 2. Each endpoint connected to the 
    /// </summary>
    public static class MctpNetworkPlanner
    {
        /// <summary>
        /// Add device to the root (SMBUS owner)
        /// </summary>
        /// <param name="endpoint">Endpoint to add</param>
        public static void AddEndPointToRoot(MctpDevice endpoint)
        {
            
        }
        /// <summary>
        /// Add endpoint to existing endpoint
        /// Note that the connected device initialize the transport from the ascendant device
        /// </summary>
        /// <param name="existingBridge">Existing bridge to connect the device</param>
        /// <param name="newEndpoint">new endpoint to add</param>
        public static void AddDeviceToEndpoint(MctpBridge existingBridge,MctpDevice newEndpoint)
        {
            
        }
        /// <summary>
        /// Remove endpoint and all connect to this endpoint device from the network
        /// </summary>
        /// <param name="endpoint"></param>
        public static void RemoveEndpoint(MctpDevice endpoint)
        {
            
        }
        /// <summary>
        /// Refresh the network
        /// </summary>
        public static void Refresh()
        {
            
        }
    }
}
