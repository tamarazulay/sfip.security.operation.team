using System;

namespace MCTPManager.MCTP.Transport.Smbus
{
    /// <summary>
    /// Represents Mctp transport physical address on the SMBUS
    /// </summary>
    public class MctpTransportPhysicalSmbusAddress : IMctpTransportPhysicalAddress
    {
        private readonly byte _smbusAddress;

        /// <summary>
        /// Initialize instance of MctpTransportPhysicalSmbusAddress
        /// </summary>
        /// <param name="smBusAddress">Physical address on SMBUS</param>
        public MctpTransportPhysicalSmbusAddress(byte smBusAddress)
        {
            _smbusAddress = smBusAddress;
        }

        /// <summary>
        /// Physical address on SMBUS
        /// </summary>
        public byte SmbusAddress
        {
            get { return _smbusAddress; }
        }

        #region IMctpTransportPhysicalAddress Members

        /// <summary>
        /// Returns the Medium Specific byte as needed for the
        /// GetEndpointID control message
        /// </summary>
        /// <returns></returns>
        public byte EndpointIDMediumSpecificInfoByte
        {
            get { return 0x1; /* Aardvark device supports fairness arbitration! */ }
        }

        /// <summary>
        /// Returns the Physical Transport Binding as requested by the Get Routing
        /// Table entries control message
        /// </summary>
        /// <returns></returns>
        public byte PhysicalTransportBinding
        {
            get { return 0x01; /* MCTP over SMBus (from DSP0239 1.1.0) */ }
        }

        /// <summary>
        /// Returns the Physical Media Type Identifier as requested by the
        /// Get Routing Table entries control message
        /// </summary>
        /// <returns></returns>
        public byte PhysicalMediaTypeIdentifier
        {
            get { return 0x02; /* SMBus 2.0 + I2C 100 kHz compatible (from DSP0239 1.1.0) */ }
        }

        #endregion

        #region Implementation of IByteRawConvertible

        /// <summary>
        /// Set the object data 
        /// </summary>
        public byte[] ConvertToRawContext()
        {
            var result = new byte[1];
            result[0] = (byte) (_smbusAddress<<1);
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

        #endregion
    }
}
