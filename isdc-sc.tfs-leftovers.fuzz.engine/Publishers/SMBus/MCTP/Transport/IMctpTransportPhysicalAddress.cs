using MctpCommonDataStructures;
using MctpCommonTools;

namespace MCTPManager.MCTP.Transport
{
    /// <summary>
    /// Provides data members requires for manipulations with Mctp transport physical address
    /// </summary>
    public interface IMctpTransportPhysicalAddress : IByteRawConvertible
    {
        /// <summary>
        /// Returns the Medium Specific byte as needed for the
        /// GetEndpointID control message
        /// </summary>
        /// <returns></returns>
        byte EndpointIDMediumSpecificInfoByte { get; }

        /// <summary>
        /// Returns the Physical Transport Binding as requested by the Get Routing
        /// Table entries control message
        /// </summary>
        /// <returns></returns>
        byte PhysicalTransportBinding { get; }

        /// <summary>
        /// Returns the Physical Media Type Identifier as requested by the
        /// Get Routing Table entries control message
        /// </summary>
        /// <returns></returns>
        byte PhysicalMediaTypeIdentifier { get; }




    }
}
