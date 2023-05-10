using System;
using System.Collections.Generic;

namespace MCTPManager.MCTP.MctpNetwork
{
    /// <summary>
    /// Define pool of endpoint id's
    /// </summary>
    public class MctpEIDPool
    {
        private readonly List<byte > _eids;
        /// <summary>
        /// Initialize EID pool with addresses in range
        /// </summary>
        /// <param name="firstAddress">first address in range</param>
        /// <param name="eidCount">addresses count</param>
        public MctpEIDPool(byte firstAddress, byte eidCount)
        {
            if (firstAddress + eidCount >= 0xFF)
                throw new ArgumentOutOfRangeException("eidCount", "The range upper limit can not greater then 0xFF");
            _eids = new List<byte>();
            for (int i = 0; i < eidCount; i++)
            {
                _eids.Add((byte) (firstAddress+i));
            }
        }


        /// <summary>
        /// Get EID allocated by specific index
        /// </summary>
        /// <param name="index">EID index in EID pool</param>
        public byte this[int index]
        {
            get { return _eids[index]; }
        }

        /// <summary>
        /// Get number of elements in current pool
        /// </summary>
        /// <returns></returns>
        public byte Size
        {
            get { return (byte) (_eids == null ? 0 : _eids.Count); }
        }
    }
}
