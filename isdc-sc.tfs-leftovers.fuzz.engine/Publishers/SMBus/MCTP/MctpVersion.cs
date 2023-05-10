using System;

namespace MctpCommonDataStructures
{
    /// <summary>
    /// Represents MCTP version according to <see cref="http://www.dmtf.org/sites/default/files/standards/documents/DSP0236_1.1.0.pdf"/> and <see cref="http://www.dmtf.org/sites/default/files/standards/documents/DSP4004_1.8.0.pdf"/> defintions
    /// </summary>
    public class MctpVersion
    {
        private byte? _update;
        private char? _alpha;

        /// <summary>
        /// Major version byte
        /// </summary>
        public byte Major
        {
            get;
            set;
        }


        /// <summary>
        /// Minor version byte
        /// </summary>
        public byte Minor
        {
            get;
            set;
        }


        /// <summary>
        /// Update byte
        /// </summary>
        public byte Update
        {
            set
            {
                IsUpdateExists = true;
                _update = value;
            }
            get { return GetNullableValue(_update, "Update"); }
        }



        /// <summary>
        /// Alpha byte
        /// </summary>
        public char Alpha
        {
            set
            {
                IsAlphaExists = true;
                _alpha = value;
            }
            get { return GetNullableValue(_alpha, "Alpha"); }
        }


        /// <summary>
        /// Gets whether minor version byte exists
        /// </summary>
        public bool IsAlphaExists { get; private set; }
        /// <summary>
        /// Gets whether update version byte exists
        /// </summary>
        public bool IsUpdateExists { get; private set; }
        /// <summary>
        /// Remove update version
        /// </summary>
        public void RemoveUpdate()
        {
            IsUpdateExists = false;
            _update = null;
        }
        /// <summary>
        /// Remove update version
        /// </summary>
        public void RemoveAlpha()
        {
            IsAlphaExists = false;
            _alpha = null;
        }



        private static byte ToBcd(byte? b)
        {
            if (!b.HasValue)
                return 0xFF;
            byte newByte = Byte.Parse(((b & 0xF0) >> 4) + (b & 0x0F).ToString());
            if (newByte <= 9)
            {
                // single digit!
                newByte += 0xF0;
            }
            return newByte;
        }
        private static byte ToBcd(char ? c)
        {
            if (!c.HasValue)
                return 0x00;
            return ToBcd((byte) c.Value);
        }

        /// <summary>
        /// Defines implicit casting of version to integer
        /// </summary>
        /// <param name="mctpVersion"></param>
        /// <returns></returns>
        public static implicit operator uint (MctpVersion mctpVersion)
        {
            return (uint)((ToBcd(mctpVersion.Major) << 24) | (ToBcd(mctpVersion.Minor) << 16) | (ToBcd(mctpVersion._update) << 8) | ToBcd(mctpVersion._alpha)); 
        }


        public override string ToString()
        {
            String result = "";

            do
            {
                if (Major == 0xFF)
                    break;
                result += String.Format("{0}", Major);

                result += String.Format(".{0}", Minor);

                if (_update == 0xFF)
                    break;
                result += String.Format(".{0}", _update);

                if (_alpha == 0xFF)
                    break;
                result += _alpha;

            } while (false);

            return result;
        }

        public override bool Equals(object obj)
        {
            if (obj == null)
                return false;

            if (!obj.GetType().Equals(typeof(MctpVersion)))
                return false;

            MctpVersion other = (MctpVersion)obj;

            return (other._alpha == _alpha &&
                    other.Major == Major &&
                    other.Minor == Minor &&
                    other._update == _update);
        }

        /// <summary>
        /// Gets a hashcode
        /// </summary>
        /// <returns></returns>
        public override int GetHashCode()
        {
            return base.GetHashCode();
        }

        private static byte GetNullableValue(byte? value, string byteName)
        {
            if (!value.HasValue)
                throw new InvalidOperationException(string.Format("The value for the {0} byte is not set.", byteName));
            return value.Value;
        }
        private static char GetNullableValue(char ? value, string byteName)
        {
            if (!value.HasValue)
                throw new InvalidOperationException(string.Format("The value for the {0} byte is not set.", byteName));
            return value.Value;
        }
    }
}
