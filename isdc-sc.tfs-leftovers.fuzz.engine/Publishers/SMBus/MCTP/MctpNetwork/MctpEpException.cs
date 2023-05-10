using System;

namespace MCTPManager.MCTP.MctpNetwork
{
    /// <summary>
    /// Exception thrown when MCTP EP error occurs
    /// </summary>
    public class MctpEpException:Exception
    {
        /// <summary>
        /// Initialize instance of MctpEpException
        /// </summary>
        /// <param name="message">Exception message</param>
        public MctpEpException(string  message):base(message)
        {
            
        }
    }
}
