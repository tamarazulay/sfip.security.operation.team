using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;

namespace MctpCommonDataStructures
{
    /// <summary>
    /// Mctp send message completion codes
    /// </summary>
    public enum MctpSendMessageStatus
    {
        /// <summary>
        /// Message successefully sent
        /// </summary>
        Success,
        /// <summary>
        /// Mctp transport failed to send the message. (Usualy the root cause is the physical medium failure)
        /// </summary>
        MctpTransportSendFailure,
        /// <summary>
        /// The device is busy with other messages transmit
        /// </summary>
        DeviceSendBusyTimeout,
        /// <summary>
        /// The response message is not received in defined timeout
        /// </summary>
        ResponseTimeout,
        /// <summary>
        /// Mctp network transport is disabled
        /// </summary>
        MctpTransportDisabled,
        /// <summary>
        /// The current endpoint is not discovered
        /// </summary>
        EndpointNotDiscovered,
        /// <summary>
        /// Incoming message is not valid for request sent
        /// </summary>
        ResponseNotValidForRequest
    }

}
