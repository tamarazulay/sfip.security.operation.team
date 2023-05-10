using System;
using System.Runtime.InteropServices;
using MctpCommonTools;

namespace MctpCommonDataStructures
{
    /// <summary>
    /// Define MCTP header according to  DSP0236,DSP0237<see cref="http://www.dmtf.org/standards/published_documents/DSP0236_1.0.0.pdf"></see>
    /// </summary>
    [StructLayout(LayoutKind.Sequential)]
    public class MctpHeader : IByteRawConvertible
    {

        private const byte MCTP_HEADER_HEADER_VERSION_DEFAULT_VALUE = 1;
        private const byte MCTP_HEADER_RESERVED_DEFAULT_VALUE = 0;

        /// <summary>
        /// Size of of MCTP header according to DSP definitions
        /// </summary>
        public const int MCTP_HEADER_SIZE = 4;
        /// <summary>
        /// Default value for all <see cref="DestinationEndpointId"/>
        /// </summary>
        public static byte DefaultDestinationEndpointId { set; get; }

        /*************************/
        //HeaderVersion : 4
        //Reserved : 4
        //DestinationEndpointId : 8
        //SourceEndpointId : 8
        //MessageTag : 3
        //TagOwner : 1
        //Sequence : 2
        //EOM : 1
        //SOM : 1
        /***************************/
        private byte[] _headerData = new byte[4];
        /// <summary>
        /// MCTP header fields definitions for details review DSP0236 <see cref="http://www.dmtf.org/standards/published_documents/DSP0236_1.0.0.pdf"/>
        /// </summary>
        public byte Reserved
        {
            get
            {
                byte data;
                MctpUtils.GetBitField(_headerData[0], 4, 4, out data);
                return data;
            }
            set
            {
                MctpUtils.SetBitfield(ref _headerData[0], value, 4, 4);
            }
        }

        /// <summary>
        /// MCTP header fields definitions for details review DSP0236 <see cref="http://www.dmtf.org/standards/published_documents/DSP0236_1.0.0.pdf"/>
        /// </summary>
        public byte HeaderVersion
        {
            get
            {
                byte data;
                MctpUtils.GetBitField(_headerData[0], 0, 4, out data);
                return data;
            }
            set
            {
                MctpUtils.SetBitfield(ref _headerData[0], value, 0, 4);
            }

        }

        /// <summary>
        /// MCTP header fields definitions for details review DSP0236 <see cref="http://www.dmtf.org/standards/published_documents/DSP0236_1.0.0.pdf"/>
        /// </summary>
        public byte DestinationEndpointId
        {
            get { return _headerData[1]; }
            set { _headerData[1] = value; }
        }

        /// <summary>
        /// MCTP header fields definitions for details review DSP0236 <see cref="http://www.dmtf.org/standards/published_documents/DSP0236_1.0.0.pdf"/>
        /// </summary>
        public byte SourceEndpointId
        {
            get { return _headerData[2]; }
            set { _headerData[2] = value; }
        }

        /// <summary>
        /// MCTP header fields definitions for details review DSP0236 <see cref="http://www.dmtf.org/standards/published_documents/DSP0236_1.0.0.pdf"/>
        /// </summary>
        public byte MessageTag
        {
            get
            {
                byte data;
                MctpUtils.GetBitField(_headerData[3], 0, 3, out data);
                return data;
            }
            set
            {
                MctpUtils.SetBitfield(ref _headerData[3], value, 0, 3);
            }
        }


        /// <summary>
        /// MCTP header fields definitions for details review DSP0236 <see cref="http://www.dmtf.org/standards/published_documents/DSP0236_1.0.0.pdf"/>
        /// </summary>
        public byte TagOwner
        {
            get
            {
                byte data;
                MctpUtils.GetBitField(_headerData[3], 3, 1, out data);
                return data;
            }
            set
            {
                MctpUtils.SetBitfield(ref _headerData[3], value, 3, 1);
            }
        }

        /// <summary>
        /// MCTP header fields definitions for details review DSP0236 <see cref="http://www.dmtf.org/standards/published_documents/DSP0236_1.0.0.pdf"/>
        /// </summary>
        public byte Sequence
        {
            get
            {
                byte data;
                MctpUtils.GetBitField(_headerData[3], 4, 2, out data);
                return data;
            }
            set
            {
                MctpUtils.SetBitfield(ref _headerData[3], value, 4, 2);
            }
        }

        /// <summary>
        /// MCTP header fields definitions for details review DSP0236 <see cref="http://www.dmtf.org/standards/published_documents/DSP0236_1.0.0.pdf"/>
        /// </summary>
        public byte EOM
        {
            get
            {
                byte data;
                MctpUtils.GetBitField(_headerData[3], 6, 1, out data);
                return data;
            }
            set
            {
                MctpUtils.SetBitfield(ref _headerData[3], value, 6, 1);
            }
        }

        /// <summary>
        /// MCTP header fields definitions for details review DSP0236 <see cref="http://www.dmtf.org/standards/published_documents/DSP0236_1.0.0.pdf"/>
        /// </summary>
        public byte SOM
        {
            get
            {
                byte data;
                MctpUtils.GetBitField(_headerData[3], 7, 1, out data);
                return data;
            }
            set
            {
                MctpUtils.SetBitfield(ref _headerData[3], value, 7, 1);
            }
        }


        /// <summary>
        /// Build new instance of MctpHeader and set default value according to Intel internal MCTP and PLDM specs 
        /// </summary>
        public MctpHeader()
        {
            HeaderVersion =
                MCTP_HEADER_HEADER_VERSION_DEFAULT_VALUE;
            Reserved =
                MCTP_HEADER_RESERVED_DEFAULT_VALUE;
            DestinationEndpointId =
                DefaultDestinationEndpointId;
        }

        static MctpHeader()
        {
            DefaultDestinationEndpointId = 0x92;
        }
        /// <summary>
        /// Set SOM byte in MCTP message header
        /// </summary>
        /// <param name="value"><see langword="true"/> if SOM byte is enabled otherwise <see langword="false"/> </param>
        public void SetSOM(bool value)
        {
            SOM = (byte)(value ? 1 : 0);
        }
        /// <summary>
        /// Set EOM byte in MCTP message header
        /// </summary>
        /// <param name="value"><see langword="true"/> if EOM byte is enabled otherwise <see langword="false"/> </param>
        public void SetEOM(bool value)
        {
            EOM = (byte)(value ? 1 : 0);
        }
        /// <summary>
        /// EOM byte value as boolean
        /// </summary>
        /// <returns>EOM byte value as boolean</returns>
        public bool GetEOMAsBool()
        {
            return EOM > 0;
        }

        #region Implementation of IByteRawConvertible

        /// <summary>
        /// Set the object data 
        /// </summary>
        public byte[] ConvertToRawContext()
        {
            return _headerData;
        }

        /// <summary>
        /// Initialize the current object from raw data
        /// </summary>
        /// <param name="rawData">raw that represent the current object</param>
        public bool InitializeFromRawContext(byte[] rawData)
        {
            if (rawData.Length != MCTP_HEADER_SIZE)
                return false;
            _headerData = rawData;
            return true;
        }

        #endregion
    }
}
