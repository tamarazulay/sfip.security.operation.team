using System;
using System.Collections.Generic;
using System.IO.Pipes;
using System.Linq;
using System.Threading;
using System.Xml.Serialization;
using TotalPhase;

namespace MCTPManager.MCTP.Transport.Smbus.Aardvark
{
    using System.IO;

    /// <summary>
    /// Define aardvark connect status
    /// </summary>
    internal enum AardvarkInitStatus
    {
        Success,
        DeviceNotAvailabale,
        DeviceNotFound,
        NoConnectedDevices,
        InitFailure
    }

    /// <summary>
    /// Simple API to communicate with I2C configured aardvark device.
    /// </summary>
    internal class AardvarkDevice : IDisposable
    {
        #region Consts
        private const int DEFAULT_BIT_RATE = 100;
        private const short MAX_TRANSMIT_BYTES = 100;
        private const short MAX_RECEIVE_BYTES = 100;
        private const int MMS_AARDVARK_POLL_TIMEOUT = 100;
        private const string DEFAULT_LOG_NAME = "Output.log";

        
        #endregion    

        #region Private members and lockers
        private readonly object _aardvarkWriteReadContextLocker = new object();

        /// <summary>
        /// assumes that the incoming message parsing can take a time we don't want to get stack on aardvark
        /// </summary>
        private readonly object _parseIncommmingMessageLocker = new object();

        private readonly object _startStopPollingLocker = new object();

        private int _bitRate;
        private bool _disposed;
        private int _handle;
        private uint _identifier;
        private short _maxReceivedBytes;
        private short _maxTransmitBytes;
        private byte _slaveAddress;
        private NamedPipeServerStream _namedPipeServer;
        private PipeStatus _pipeStatus = PipeStatus.Closed;
        private readonly object _pipeStatusLock = new object();
        private const string DEFAULT_PIPE_NAME = "smbus_pipe";
        private enum PipeStatus { Connected, Connecting, Closed }
        private readonly AutoResetEvent _pipeOpenedEvent = new AutoResetEvent(false);
        private bool _writeToPipeEnabled=true;
        private string _pipeName = DEFAULT_PIPE_NAME;
        private bool _enableLog=true;
        private string _logName;
        private readonly object _locker = new object();
        private readonly object _pipeWriteLock = new object();
        private readonly object _pipeConnectLock = new object();

        #endregion

        #region Ctor
        /// <summary>
        /// Initialize instance of AardvarkDevice
        /// </summary>
        public AardvarkDevice()
            : this(0, 0)
        {
        }

        /// <summary>
        /// Initialize aardvark device instance
        /// </summary>
        /// <param name="identifier">unique identifier of aardvark device</param>
        /// <param name="slaveAddress">slave address of aardvark device on SMBUS</param>
        public AardvarkDevice(uint identifier, byte slaveAddress)
        {
            _identifier = identifier;
            _slaveAddress = slaveAddress;
            _bitRate = DEFAULT_BIT_RATE;
            Initilaized = false;
            _maxTransmitBytes = MAX_TRANSMIT_BYTES;
            _maxReceivedBytes = MAX_RECEIVE_BYTES;
            _logName = DEFAULT_LOG_NAME;
            LogFormat = DefaultLogFormat;
        }

        #endregion

        #region Setters/Getters


        #endregion

        #region Public methods
        /// <summary>
        /// Sends over the packet with size limited by the payload 
        /// </summary>
        /// <param name="pMessage">message to send</param>
        /// <param name="destinationAddress">Destination physical address on SMBUS to write the message</param>
        /// <returns></returns>
        public bool SendMessage(byte[] pMessage, short destinationAddress)
        {
            lock (_aardvarkWriteReadContextLocker)
            {
                short numWritten = 0;
                int length = pMessage.Length;
                int aaStatus = AardvarkApi.aa_i2c_write_ext
                    (
                        _handle,
                        destinationAddress,
                        AardvarkI2cFlags.AA_I2C_NO_FLAGS,
                        (short)length,
                        pMessage,
                        ref numWritten
                    );
                if(aaStatus==0)
                {
                    //WriteToLog(pMessage, false);

                }
                WriteToLog(pMessage,false);
                return (aaStatus == 0) && (numWritten == length);
            }
        }


        /// <summary>
        /// Initialize the aardvark device
        /// </summary>
        /// <returns>Initialize status</returns>
        public AardvarkInitStatus Initialize()
        {
            Initilaized = false;
            if (Identifier == 0)
            {
                throw new InvalidOperationException("The Aardvark device identifier must be set prior to initialize");
            }
            const int DEVICES_TO_FIND = ushort.MaxValue;
            var ports = new short[DEVICES_TO_FIND];
            var ids = new int[DEVICES_TO_FIND];
            int devicesNumber = AardvarkApi.aa_find_devices_ext(DEVICES_TO_FIND, ports, DEVICES_TO_FIND, ids);
            if (devicesNumber <= 0)
            {
                return AardvarkInitStatus.NoConnectedDevices;
            }
            ushort port = 0;
            bool found = false;
            for (int i = 0; i < devicesNumber; i++)
            {
                if ((uint)ids[i] == Identifier)
                {
                    port = (ushort)ports[i];
                    if ((port & 0x8000) != 0)
                        return AardvarkInitStatus.DeviceNotAvailabale;
                    found = true;
                    break;
                }
                
            }
            if (!found)
            {
                return AardvarkInitStatus.DeviceNotFound;
            }
            _handle = AardvarkApi.aa_open(port);
            try
            {
                if (AardvarkApi.aa_i2c_slave_enable(_handle,
                                                    SlaveAddress, MaxTransmitBytes, MaxReceiveBytes) !=
                    (int)AardvarkStatus.AA_OK)
                {
                    return AardvarkInitStatus.InitFailure;
                }
                if (BitRate != DEFAULT_BIT_RATE &&
                    AardvarkApi.aa_i2c_bitrate(_handle, BitRate) != (int)AardvarkStatus.AA_OK)
                {
                    return AardvarkInitStatus.InitFailure;
                }
                Initilaized = true;
            }
            catch (Exception)
            {
                Initilaized = false;
            }
            finally
            {
                if(!Initilaized)
                    AardvarkApi.aa_close(_handle);
            }

            return AardvarkInitStatus.Success;
        }
        /// <summary>
        /// Close device, stop listen thread and release handle
        /// </summary>
        public void CloseDevice()
        {
            try
            {
                StopListenPolling();
            }
            finally
            {
                AardvarkApi.aa_close(_handle);
                Initilaized = false;
            }
        }

        /// <summary>
        /// Stop aardvark listen polling
        /// </summary>
        public void StopListenPolling()
        {
            lock (_startStopPollingLocker)
            {
                Polling = false;
            }
        }

        /// <summary>
        /// Start aardvark listen polling
        /// </summary>
        public void StartListenPolling()
        {
            lock (_startStopPollingLocker)
            {
                Polling = true;
                var thread = new Thread(ListenPollingEntry) {IsBackground = true};
                thread.Start();
            }
        }

        /// <summary>
        /// Set slave address on SMBUS
        /// </summary>
        /// <param name="slaveAddress">Slave address on SMBUS</param>
        /// <returns><see langword="true"/> if set succeeded otherwise <see langword="false"/></returns>
        public bool SetSlaveAddress(byte slaveAddress)
        {
            lock (_aardvarkWriteReadContextLocker)
            {
                if (_slaveAddress == slaveAddress)
                    return true;

                if (Initilaized)
                {
                    if (!UpdateSlaveData(slaveAddress, MaxTransmitBytes, MaxReceiveBytes, BitRate))
                        return false;
                }
                _slaveAddress = slaveAddress;
            }
            return true;
        }

        /// <summary>
        /// Set max number of bytes to receive per transaction 
        /// </summary>
        /// <param name="maxReceiveBytes">max number of bytes to receive per transaction </param>
        /// <returns><see langword="true"/> if set succeeded otherwise <see langword="false"/></returns>
        public bool SetMaxReceiveBytes(short maxReceiveBytes)
        {
            lock (_aardvarkWriteReadContextLocker)
            {
                if (_maxReceivedBytes == maxReceiveBytes)
                    return true;
                if (Initilaized)
                {
                    if (!UpdateSlaveData(SlaveAddress, MaxTransmitBytes, maxReceiveBytes, BitRate))
                        return false;
                    _maxReceivedBytes = maxReceiveBytes;
                }
            }
            return true;
        }

        /// <summary>
        /// Set max number of bytes to receive per transaction 
        /// </summary>
        /// <param name="maxTransmitBytes">max number of bytes to receive per transaction  </param>
        /// <returns><see langword="true"/> if set succeeded otherwise <see langword="false"/></returns>
        public bool SetMaxTransmitBytes(short maxTransmitBytes)
        {
            lock (_aardvarkWriteReadContextLocker)
            {
                if (_maxTransmitBytes == maxTransmitBytes)
                    return true;
                if (Initilaized)
                {
                    if (!UpdateSlaveData(SlaveAddress, maxTransmitBytes, MaxReceiveBytes, BitRate))
                        return false;
                    _maxTransmitBytes = maxTransmitBytes;
                }
            }
            return true;
        }

        /// <summary>
        /// Set device bitrate in KHz
        /// </summary>
        /// <param name="bitRate">device bitrate in KHz  </param>
        /// <returns><see langword="true"/> if set succeeded otherwise <see langword="false"/></returns>
        public bool SetBitRate(short bitRate)
        {
            lock (_aardvarkWriteReadContextLocker)
            {
                if (_bitRate == bitRate)
                    return true;
                if (Initilaized)
                {
                    if (!UpdateSlaveData(SlaveAddress, MaxTransmitBytes, MaxReceiveBytes, bitRate))
                        return false;
                    _bitRate = bitRate;
                }
            }
            return true;
        }

        /// <summary>
        /// Set unique identifier for aardvark device
        /// and update listener
        /// </summary>
        /// <param name="identifier"></param>
        /// <returns></returns>
        public AardvarkInitStatus SetIdentifier(uint identifier)
        {
            if (!Initilaized)
            {
                _identifier = identifier;
                return AardvarkInitStatus.Success;
            }
            CloseDevice();
            AardvarkInitStatus status = Initialize();
            if (status == AardvarkInitStatus.Success)
            {
                if (Polling)
                    StartListenPolling();
            }
            return status;
        }

        /// <summary>
        /// Callback to handle incoming messages
        /// </summary>
        [XmlIgnore]
        public Action<byte[]> ReadCallback { get; set; }

        /// <summary>
        /// max number of bytes to transmit per transaction 
        /// </summary>
        [XmlIgnore]
        public short MaxTransmitBytes
        {
            get
            {
                lock (_aardvarkWriteReadContextLocker)
                {
                    return _maxTransmitBytes;
                }
            }
        }

        /// <summary>
        /// max number of bytes to receive per transaction 
        /// </summary>
        [XmlIgnore]
        public short MaxReceiveBytes
        {
            get
            {
                lock (_aardvarkWriteReadContextLocker)
                {
                    return _maxReceivedBytes;
                }
            }
        }

        /// <summary>
        /// Get device address on SMBUS
        /// </summary>
        public byte SlaveAddress
        {
            get
            {
                lock (_aardvarkWriteReadContextLocker)
                {
                    return _slaveAddress;
                }
            }
            set
            {
                lock (_aardvarkWriteReadContextLocker)
                {
                    if (Initilaized)
                        throw new InvalidOperationException(
                            "The device is initialized please use SetSlaveAddress to update the device slave address");
                    _slaveAddress = value;
                }
                
            }
        }

        /// <summary>
        /// Get device bitrate in KHz
        /// </summary>
        public int BitRate
        {
            get
            {
                lock (_aardvarkWriteReadContextLocker)
                {
                    return _bitRate;
                }
            }
        }

        /// <summary>
        /// Get if device initialized or not
        /// </summary>
        [XmlIgnore]
        public bool Initilaized { get; private set; }
        /// <summary>
        /// Log format method, where byte[] define raw data,bool whether the data written or readed,string formated string to write
        /// </summary>
        public Func<byte[], bool, string> LogFormat { get; set; }

        /// <summary>
        /// Get list of identifier of available for connection devices 
        /// </summary>
        [XmlIgnore]
        public static uint[] AvailableDeviceIds
        {
            get
            {
                const int DEVICES_TO_FIND = ushort.MaxValue;
                var ports = new short[DEVICES_TO_FIND];
                var ids = new int[DEVICES_TO_FIND];
                int devicesNumber = AardvarkApi.aa_find_devices_ext(DEVICES_TO_FIND, ports, DEVICES_TO_FIND, ids);
                var devices = new List<uint>();
                for (int i = 0; i < devicesNumber; i++)
                {
                    var port = (ushort)ports[i];
                    if ((port & 0x8000) == 0)
                        devices.Add((uint)ids[i]);
                }
                return devices.ToArray();
            }
        }

        /// <summary>
        /// Get whether polling listener is enabled or not
        /// </summary>
        [XmlIgnore]
        public bool Polling { get; private set; }

        /// <summary>
        /// Device unique identifier
        /// </summary>
        public uint Identifier
        {
            get { return _identifier; }
            set
            {
                lock (_aardvarkWriteReadContextLocker)
                {
                    if (Initilaized)
                        throw new InvalidOperationException(
                            "The device is initialized please use SetIdentifier to update the device identifier.");
                    _identifier = value;
                }

            }

        }
        /// <summary>
        /// Enable named pipe
        /// </summary>
        public void EnabledPipe()
        {
            EnabledPipe(DEFAULT_PIPE_NAME);
        }
        /// <summary>
        /// Enable named pipe
        /// </summary>
        /// <param name="pipeName">Name of the pipe</param>
        public void EnabledPipe(string pipeName)
        {
            _writeToPipeEnabled = true;
            if (PipeCurStat == PipeStatus.Connected || (_pipeStatus == PipeStatus.Connecting))
            {
                if (_pipeName == pipeName)
                    return;
                DisablePipe();
            }
            _pipeName = pipeName;
            StartPipeThread();
        }

        /// <summary>
        /// Enable writing to log file
        /// </summary>
        /// <param name="logName">Log file name</param>
        public void EnableLogToFile(string logName)
        {
            _logName = logName;
            _enableLog = true;
        }
        /// <summary>
        /// Enable writing to log file
        /// </summary>
        public void EnableLogToFile()
        {
            if(string.IsNullOrEmpty(_logName))
                _logName = DEFAULT_LOG_NAME;
            if(File.Exists(_logName))//clear file data
            {
                File.Delete(_logName);
            }
            _enableLog = true;
        }
        /// <summary>
        /// Disable log to file
        /// </summary>
        public void DisableLogToFile()
        {
            _enableLog = true;
            
        }
        /// <summary>
        /// Disable pipe
        /// </summary>
        public void DisablePipe()
        {
            try
            {
                switch (PipeCurStat)
                {
                    case PipeStatus.Connected:
                        _namedPipeServer.Close();
                        break;
                    case PipeStatus.Connecting:
                        _pipeOpenedEvent.Set();
                        break;
                    case PipeStatus.Closed:
                        break;
                }

            }
            catch (Exception)
            {
            }
            finally
            {
                _pipeStatus = PipeStatus.Closed;
                _writeToPipeEnabled = false;
            }
        }

        #endregion

        #region Implementation of IDisposable

        /// <summary>
        /// Performs application-defined tasks associated with freeing, releasing, or resetting unmanaged resources.
        /// </summary>
        /// <filterpriority>2</filterpriority>
        public void Dispose()
        {
            Dispose(true);
            GC.SuppressFinalize(this);
        }

        private  void Dispose(bool disposing)
        {
            // Check to see if Dispose has already been called.
            if (!_disposed)
            {
                // If disposing equals true, dispose all managed
                // and unmanaged resources.
                if (disposing)
                {
                    // Dispose managed resources.
                }

                // Dispose unmanaged resources here.
                CloseDevice();
                // Note disposing has been done.
                _disposed = true;
            }
        }

        #endregion

        #region Private Methods
        /// <summary>
        /// Update slave data
        /// In case of update failure close the device handle
        /// </summary>
        /// <returns>true for success; otherwise <see langword="false"/></returns>
        private bool UpdateSlaveData(byte slaveAddress, short maxTransmitBytes, short maxReceivedBytes, int bitRate)
        {
            lock (_aardvarkWriteReadContextLocker)
            {
                if (_slaveAddress != slaveAddress || _maxTransmitBytes != maxTransmitBytes ||
                    _maxReceivedBytes != maxReceivedBytes)
                {
                    if (AardvarkApi.aa_i2c_slave_enable(_handle, slaveAddress, maxTransmitBytes,
                                                        maxReceivedBytes) != (int)AardvarkStatus.AA_OK)
                    {
                        CloseDevice();
                        Initilaized = false;
                        return false;
                    }
                }
                if (_bitRate != bitRate)
                {
                    if (AardvarkApi.aa_i2c_bitrate(_handle, BitRate) != (int)AardvarkStatus.AA_OK)
                    {
                        CloseDevice();
                        Initilaized = false;
                        return false;
                    }
                }
                return true;
            }
        }
        /// <summary>
        /// Listen thread entry
        /// </summary>
        private void ListenPollingEntry()
        {
            byte slaveAddress = 0;
            short incomingMessageBufferSize = MaxReceiveBytes == 0 ? short.MaxValue : MaxReceiveBytes;
            var readBuffer = new byte[incomingMessageBufferSize];

            // loop until the 
            while (Polling)
            {
                //
                // poll the Aardvark device for incoming transaction
                //
                int aardvarkStatus;
                lock (_aardvarkWriteReadContextLocker)
                {
                    aardvarkStatus = AardvarkApi.aa_async_poll(_handle, MMS_AARDVARK_POLL_TIMEOUT);
                }
                switch (aardvarkStatus)
                {
                    case AardvarkApi.AA_ASYNC_NO_DATA:
                        continue;
                    case AardvarkApi.AA_ASYNC_I2C_READ:
                        // Get data written by master
                        int numBytes;
                        lock (_aardvarkWriteReadContextLocker)
                        {                           
                            numBytes = AardvarkApi.aa_i2c_slave_read
                                (
                                    _handle,
                                    ref slaveAddress,
                                    (short)readBuffer.Length,
                                    readBuffer
                                );
                            //disable battery requests 
                            //if(readBuffer[10]!=0x11)
                                WriteToLog(readBuffer,true);
                            if (slaveAddress != SlaveAddress)
                                continue;
                        }
                        lock (_parseIncommmingMessageLocker)
                        {
                            var receivedData = new byte[numBytes];
                            Array.Copy(readBuffer, receivedData, numBytes);
                            if (ReadCallback != null)
                                ReadCallback(receivedData);
                        }


                        break;
                    case AardvarkApi.AA_ASYNC_I2C_WRITE:
                        AardvarkApi.aa_i2c_slave_write_stats(_handle);
                        break;
                    case AardvarkApi.AA_ASYNC_SPI:
                        // Not supported! (should not happen)
                        break;
                    case AardvarkApi.AA_ASYNC_I2C_MONITOR:
                        // Not supported! (should not happen)
                        break;
                }
            }
        }
        /// <summary>
        /// Default format for log string
        /// </summary>
        /// <param name="data">Data to write</param>
        /// <param name="dataIn">true for data in; otherwise false</param>
        /// <returns>formated string</returns>
        private static string DefaultLogFormat(byte[] data, bool dataIn)
        {
            string dataString = data.Aggregate(string.Empty, (current, t) => current + string.Format("{0:x2} ", t));
            return string.Format("[{0:HH:mm:ss.ffff}] [{1}] {2}", DateTime.Now,
                                        dataIn ? "IN " : "OUT", dataString);

        }

        /// <summary>
        /// Write to static log file
        /// </summary>
        /// <param name="data">data to write</param>
        /// <param name="dataIn">true if aardvark read data;otherwise false </param>
        private void WriteToLog(byte[] data, bool dataIn)
        {
            lock (_locker)// we don't want more than one thread writes to log simulatneously
            {
                string lineToWrite = LogFormat(data, dataIn);
                if (_enableLog)
                {
                    using (FileStream fileStream = new FileStream(_logName, FileMode.Append, FileAccess.Write, FileShare.Read))
                    {
                        using (StreamWriter streamWriter = new StreamWriter(fileStream))
                        {
                            streamWriter.WriteLine(lineToWrite);
                        }
                    }

                }
                if (_writeToPipeEnabled)
                    WritePipe(lineToWrite);
            }

        }
        /// <summary>
        /// Current pipe status
        /// </summary>
        private PipeStatus PipeCurStat
        {
            get
            {
                lock (_pipeStatusLock)
                {
                    return _pipeStatus;
                }
            }
            set 
            {
                lock (_pipeStatusLock)
                {
                    _pipeStatus = value;
                }
            }
        }

        /// <summary>
        /// Connect to pipe thread entry (Blocking)
        /// </summary>
        /// <param name="pipeName">Pipe name</param>
        private void ConnectPipeThread(string pipeName)
        {
            lock (_pipeConnectLock)
            {
                if (PipeCurStat == PipeStatus.Connected || PipeCurStat == PipeStatus.Connecting)
                    return;
                if (PipeCurStat == PipeStatus.Closed)
                    _namedPipeServer = new NamedPipeServerStream(pipeName,
                                                                 PipeDirection.Out, 1,
                                                                 PipeTransmissionMode.Message,
                                                                 PipeOptions.Asynchronous);
                PipeCurStat = PipeStatus.Connecting;
                IAsyncResult asyncResult =
                    _namedPipeServer.BeginWaitForConnection(PipeConnectedCallback, null);
                _pipeOpenedEvent.WaitOne();
                if(asyncResult.IsCompleted)
                {
                    _namedPipeServer.EndWaitForConnection(asyncResult);
                    PipeCurStat = PipeStatus.Connected;
                    //_namedPipeServer.WriteByte(1);
                }
                else
                {
                    _namedPipeServer.Close();
                    PipeCurStat = PipeStatus.Closed;
                }
            }
        }
        /// <summary>
        /// Callback executed on pipe to client connect
        /// </summary>
        /// <param name="ar"></param>
        private void PipeConnectedCallback(IAsyncResult ar)
        {
            _pipeOpenedEvent.Set();
        }
        /// <summary>
        /// Starts the pipe thread
        /// </summary>
        private void StartPipeThread()
        {
            Thread connectThread = new Thread(() => ConnectPipeThread(_pipeName)) { IsBackground = true};
            connectThread.Start();            
        }
        /// <summary>
        /// Writes data to pipe
        /// </summary>
        /// <param name="data">data to write</param>
        private void WritePipe(string  data)
        {
            bool waitForWrite = false;
            if (PipeCurStat == PipeStatus.Closed)
            {
                waitForWrite = true;
                StartPipeThread();
            }
            else if (PipeCurStat == PipeStatus.Connecting)
            {
                waitForWrite = true;
            }
            if (waitForWrite)
                Thread.Sleep(5);
            if (PipeCurStat == PipeStatus.Connected)
            {
                lock (_pipeWriteLock)
                {
                    try
                    {
                        StreamWriter streamWriter = new StreamWriter(_namedPipeServer) { AutoFlush = true };
                        streamWriter.WriteLine(data);
                    }
                    catch (Exception)
                    {
                        PipeCurStat = PipeStatus.Closed;
                        _namedPipeServer.Close();
                    }

                }
            }
        }
        #endregion
    }
}