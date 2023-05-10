namespace MctpCommonDataStructures
{
    /// <summary>
    /// Abstract class which is used as base class to describe vendor ID instances
    /// </summary>
    public abstract class VendorDefinedMessage
    {
        /// <summary>
        /// Returns the format code of the VendorID format
        /// </summary>
        /// <returns></returns>
        public abstract byte GetFormatCode();

        /// <summary>
        /// Returns the data of the VendorID (should match the format returned
        /// from GetFormatCode(), as specified in MCTP Base Specification (DSP0236)
        /// section 8.8.1
        /// </summary>
        /// <returns></returns>
        public abstract byte[] GetVendorIdData();

        /// <summary>
        /// Returns the extra 16 bits value of the VendorID data, as specified
        /// in MCTP Base Specification (DSP0236) section 8.8 table 20 (last field)
        /// </summary>
        /// <returns></returns>
        public abstract ushort GetExtra16BitsValue();

        /// <summary>
        /// Returns the MCTP Message Type for this vendor defined message
        /// </summary>
        /// <returns></returns>
        public abstract byte GetMctpMessageType();

        /// <summary>
        /// Retruns the Vendor ID as needed by MCTP according to MCTP
        /// Base Specification (DSP0236) section 8.8 table 20
        /// </summary>
        /// <returns></returns>
        public byte[] GetMctpFormattedVendorID()
        {
            byte[] result = null;
            byte[] vendorIdData = null;
            ushort extraBits = GetExtra16BitsValue();

            // Check for legal Vendor ID data
            vendorIdData = GetVendorIdData();
            if (vendorIdData == null)
            {
                return null;
            }

            // Allocate space for the reponse
            result = new byte[3 + vendorIdData.Length];

            // Build the response
            result[0] = GetFormatCode();
            for (int i = 0; i < vendorIdData.Length; i++)
                result[i + 1] = vendorIdData[i];
            result[vendorIdData.Length + 2] = (byte)(extraBits & 0x00FF);
            result[vendorIdData.Length + 3] = (byte)((extraBits & 0xFF00) >> 8);

            return result;
        }
    }

    /// <summary>
    /// 
    /// </summary>
    public class VendorDefinedMessagePCI : VendorDefinedMessage
    {
        private readonly ushort _manuf;
        private readonly ushort _extraBits;
        
        public VendorDefinedMessagePCI(ushort manufacturer, ushort extra16Bits)
        {
            _manuf = manufacturer;
            _extraBits = extra16Bits;
        }

        public override byte GetFormatCode()
        {
            return 0;
        }

        public override byte[] GetVendorIdData()
        {
            byte[] result = new byte[2];
            result[0] = (byte)(_manuf & 0x00FF);
            result[1] = (byte)((_manuf & 0xFF00) >> 8);
            return result;
        }

        public override ushort GetExtra16BitsValue()
        {
            return _extraBits;
        }

        public override byte GetMctpMessageType()
        {
            return 0x7E;
        }

    }

    /// <summary>
    /// 
    /// </summary>
    public class VendorDefinedMessageIANA : VendorDefinedMessage
    {
        private uint _enterpriseNum = 0x00;
        private ushort _extraBits = 0x00;

        public VendorDefinedMessageIANA(uint EnterpriseNumber, ushort Extra16Bits)
        {
            _enterpriseNum = EnterpriseNumber;
            _extraBits = Extra16Bits;
        }

        public override byte GetFormatCode()
        {
            return 0;
        }

        public override byte[] GetVendorIdData()
        {
            byte[] result = new byte[4];
            result[0] = (byte)(_enterpriseNum & 0x000000FF);
            result[1] = (byte)((_enterpriseNum & 0x0000FF00) >> 8);
            result[2] = (byte)((_enterpriseNum & 0xFF0000) >> 16);
            result[3] = (byte)((_enterpriseNum & 0xFF000000) >> 24);
            return result;
        }

        public override ushort GetExtra16BitsValue()
        {
            return _extraBits;
        }

        public override byte GetMctpMessageType()
        {
            return 0x7F;
        }
    }
}
