namespace MctpCommonDataStructures
{
    /// <summary>
    /// Provides convertible to byte raw data object
    /// </summary>
    public interface IByteRawConvertible
    {
        /// <summary>
        /// Set the object data 
        /// </summary>
        byte[] ConvertToRawContext();

        /// <summary>
        /// Initialize the current object from raw data
        /// </summary>
        /// <param name="rawData">raw that represent the current object</param>
        bool InitializeFromRawContext(byte[] rawData);

    }
}
