using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using PublisherUtils;
using MCTPManager.MCTP.MctpNetwork;
using MCTPManager.MCTP.Transport;
using MCTPManager.MCTP.Transport.Smbus;
using System.Threading;
using TotalPhase;

namespace Publishers
{

    /*
     * The Boolean value determines if we add the SMBUS header and trailer.
     * Note: the first byte, which determines the physical SMBUS destination address is still added by the publisher,
     * no matter what the boolean setting is!
     * */
    public class SMBus:IPublisher
    {
        public static uint _aardvarkUniqueIdentifier;
        public static short _aardvarkIi2CBitrate;
        private MctpDevice _mctpDevice;
        private MctpSmbusTransport _transport;
        private Boolean _addSmbusHeaderAndTrailer;
        private Byte[] _lastInput;
        private AutoResetEvent are = new AutoResetEvent(false);
        private IMctpTransportPhysicalAddress _lastSenderAddress = new MctpTransportPhysicalSmbusAddress(0x62);


        #region IPublisher Members
        //need to impliment this
        public SMBus(uint aardvarkUniqueIdentifier = 0, short aardvarkIi2CBitrate = 250, Boolean addSmbusHeaderAndTrailer = false)
        {
            _aardvarkUniqueIdentifier = aardvarkUniqueIdentifier;
            _aardvarkIi2CBitrate = aardvarkIi2CBitrate;
            _addSmbusHeaderAndTrailer = addSmbusHeaderAndTrailer;
            _transport = new MctpSmbusTransport();
            _transport.SetTransportPhysicalAddress(new MctpTransportPhysicalSmbusAddress(0x64));
            _transport.UniqueIdentifier = _aardvarkUniqueIdentifier;
            if (_aardvarkIi2CBitrate != 0)
            {
                if (!_transport.SetBitRate(_aardvarkIi2CBitrate))
                {
                    Console.WriteLine("Failed to set the device bitrate");
                    _transport = null;
                }
            }
            _transport.EnableLogToFile();     
            _transport.EnabledPipe();
            _transport.EnableTransport();
            
            _mctpDevice = new MctpDevice();
            _mctpDevice.Transport = _transport;
            _mctpDevice.MctpMessageReceived += IncomingMessageHandler;
        }

        public void open()
        {
            throw new NotImplementedException();
        }

        public void close()
        {
            throw new NotImplementedException();
        }

        public void output(byte[] data)
        {
            _transport.MctpSendRawMessage(data, (uint)data.Length, _lastSenderAddress, _addSmbusHeaderAndTrailer);
        }

        public void output(string data)
        {
            throw new NotImplementedException();
        }

        public byte[] input()
        {
            Byte[] data;
            if (_lastInput == null)
            {
                if (!are.WaitOne(10000))
                    return null;
            }
            try
            {
                data = new Byte[_lastInput.Length];
                Array.Copy(_lastInput, data, _lastInput.Length);
                _lastInput = null;
            }
            catch (Exception e)
            {
                return null;
            }
            return data;
        }

        public void accept()
        {
            throw new NotImplementedException();
        }

        #endregion

        protected void IncomingMessageHandler(object sender, MctpMessageReceivedEventArgs e)
        {
            var message = new List<Byte>();
            message.AddRange(e.Header.ConvertToRawContext());
            message.AddRange(e.Payload);
            _lastInput = message.ToArray();
            _lastSenderAddress = e.SenderAddress;
            are.Set();
        }

    }
}
