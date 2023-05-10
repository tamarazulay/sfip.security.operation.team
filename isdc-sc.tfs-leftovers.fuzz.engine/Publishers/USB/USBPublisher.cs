using PublisherUtils;
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using LibUsbDotNet;
using LibUsbDotNet.Info;
using LibUsbDotNet.Main;
using System.Collections.ObjectModel;
using System.Threading;


namespace Publishers.USB
{
    public class USBPublisher
    {

        #region members

        private int _vendorID;
        private int _productID;
        private UsbDevice _myUsbDevice;
        private UsbDeviceFinder _myUsbFinder;
        private UsbEndpointReader reader;
        private UsbEndpointWriter writer;
        private int _USBInterface;
        private int _USBConfiguration;


        #endregion

        #region C-TOR

        public USBPublisher(int vendorID, int productID, int Interface = 1, int config = 1)
        {

            UsbEndpointWriter.MaxReadWrite = 1024;

            this._vendorID = vendorID;
            this._productID = productID;
            this._myUsbFinder = new UsbDeviceFinder(vendorID, productID);
            this._USBInterface = Interface;
            this._USBConfiguration = config;
        }

        #endregion

        #region interface implementation

        public void open()
        {
            _myUsbDevice = UsbDevice.OpenUsbDevice(_myUsbFinder);

            if (_myUsbDevice == null)
                throw new Exception("Device Not Found.");

            Console.WriteLine(_myUsbDevice.DriverMode.ToString());


            IUsbDevice wholeUsbDevice = _myUsbDevice as IUsbDevice;

            //basic config
            if (!ReferenceEquals(wholeUsbDevice, null))
            {
                wholeUsbDevice.SetConfiguration((byte)_USBConfiguration);
                wholeUsbDevice.ClaimInterface(_USBInterface);
            }
        }

        public void close()
        {
            if (_myUsbDevice != null)
                _myUsbDevice.Close();
        }

        public void output(Byte[] data, int EndPoint = 0)
        {
            if (EndPoint == 0) //send control msg 
            {
                sendControlMsg(data);
            }
            else if (EndPoint > 0 && EndPoint <= 15) // send bulk msg
            {
                sendBulkMsg(data, EndPoint);
            }
            else
                throw new Exception("Invalid EndPoint");
        }

        public void output(String data, int EndPoint = 0)
        {
            byte[] dataBytes = new byte[data.Length * sizeof(char)];
            System.Buffer.BlockCopy(data.ToCharArray(), 0, dataBytes, 0, data.Length);
            output(dataBytes, EndPoint);
        }

        public Byte[] input(int EndPoint = 0)
        {
            if (EndPoint == 0) //send control msg 
            {
                return readControlMsg();
            }
            else if (EndPoint > 129 && EndPoint <= 143) // send bulk msg
            {
                return readBulkMsg(EndPoint);
            }
            else
                throw new Exception("Invalid EndPoint");

        }

        public void accept()
        {
            //do nothing 
        }
        #endregion

        #region private functions

        private void sendControlMsg(byte[] data)
        {
            int writenBytes = 0;
            bool res = true;
            UsbSetupPacket setup = new UsbSetupPacket(0x21, 0, 0, 0, (short)data.Length);

            int bufLen = (data.Length > 0x0040) ? 0x0040 : data.Length;

            res = _myUsbDevice.ControlTransfer(ref setup, data, data.Length, out writenBytes);

            if (!res || writenBytes < data.Length)
            {
                throw new Exception("Error: Failed to send Control Msg");
            }
        }

        private void sendBulkMsg(byte[] data, int ep)
        {
            switch (ep)
            {
                case 1:
                    writer = _myUsbDevice.OpenEndpointWriter(WriteEndpointID.Ep01); //Ep1 is Ep 0x01 IRL
                    break;
                case 2:
                    writer = _myUsbDevice.OpenEndpointWriter(WriteEndpointID.Ep02); //Ep2 is Ep 0x02 IRL
                    break;
                case 3:
                    writer = _myUsbDevice.OpenEndpointWriter(WriteEndpointID.Ep03); //Ep3 is Ep 0x03 IRL
                    break;
                case 4:
                    writer = _myUsbDevice.OpenEndpointWriter(WriteEndpointID.Ep04); //Ep4 is Ep 0x04 IRL
                    break;
                case 5:
                    writer = _myUsbDevice.OpenEndpointWriter(WriteEndpointID.Ep05); //Ep5 is Ep 0x05 IRL
                    break;
                case 6:
                    writer = _myUsbDevice.OpenEndpointWriter(WriteEndpointID.Ep06); //Ep6 is Ep 0x06 IRL
                    break;
                case 7:
                    writer = _myUsbDevice.OpenEndpointWriter(WriteEndpointID.Ep07); //Ep7 is Ep 0x07 IRL
                    break;
                case 8:
                    writer = _myUsbDevice.OpenEndpointWriter(WriteEndpointID.Ep08); //Ep8 is Ep 0x08 IRL
                    break;
                case 9:
                    writer = _myUsbDevice.OpenEndpointWriter(WriteEndpointID.Ep09); //Ep9 is Ep 0x09 IRL
                    break;
                case 10:
                    writer = _myUsbDevice.OpenEndpointWriter(WriteEndpointID.Ep10); //Ep10 is Ep 0x0A IRL
                    break;
                case 11:
                    writer = _myUsbDevice.OpenEndpointWriter(WriteEndpointID.Ep11); //Ep11 is Ep 0x0B IRL
                    break;
                case 12:
                    writer = _myUsbDevice.OpenEndpointWriter(WriteEndpointID.Ep12); //Ep12 is Ep 0x0C IRL
                    break;
                case 13:
                    writer = _myUsbDevice.OpenEndpointWriter(WriteEndpointID.Ep13); //Ep13 is Ep 0x0D IRL
                    break;
                case 14:
                    writer = _myUsbDevice.OpenEndpointWriter(WriteEndpointID.Ep14); //Ep14 is Ep 0x0E IRL
                    break;
                case 15:
                    writer = _myUsbDevice.OpenEndpointWriter(WriteEndpointID.Ep15); //Ep15 is Ep 0x0F IRL
                    break;
                default:
                    throw new Exception("Failed to init Write EndPoint");
            }

            ErrorCode ecWrite;
            int bytesWritten = data.Length;
            ecWrite = writer.Write(data, 100, out bytesWritten);

            if (ecWrite != ErrorCode.None)
                throw new Exception(UsbDevice.LastErrorString);
        }

        private byte[] readBulkMsg(int ep)
        {
            switch (ep)
            {
                case 129: //0x81
                    reader = _myUsbDevice.OpenEndpointReader(ReadEndpointID.Ep01); //Ep1 is Ep 81 IRL
                    break;
                case 130: //0x82
                    reader = _myUsbDevice.OpenEndpointReader(ReadEndpointID.Ep02); //Ep1 is Ep 81 IRL
                    break;
                case 131: //0x83
                    reader = _myUsbDevice.OpenEndpointReader(ReadEndpointID.Ep03); //Ep1 is Ep 81 IRL
                    break;
                case 132: //0x84
                    reader = _myUsbDevice.OpenEndpointReader(ReadEndpointID.Ep04); //Ep1 is Ep 81 IRL
                    break;
                case 133: //0x85
                    reader = _myUsbDevice.OpenEndpointReader(ReadEndpointID.Ep05); //Ep1 is Ep 81 IRL
                    break;
                case 134: //0x86
                    reader = _myUsbDevice.OpenEndpointReader(ReadEndpointID.Ep06); //Ep1 is Ep 81 IRL
                    break;
                case 135: //0x87
                    reader = _myUsbDevice.OpenEndpointReader(ReadEndpointID.Ep07); //Ep1 is Ep 81 IRL
                    break;
                case 136: //0x88
                    reader = _myUsbDevice.OpenEndpointReader(ReadEndpointID.Ep08); //Ep1 is Ep 81 IRL
                    break;
                case 137: //0x89
                    reader = _myUsbDevice.OpenEndpointReader(ReadEndpointID.Ep09); //Ep1 is Ep 81 IRL
                    break;
                case 138: //0x8A
                    reader = _myUsbDevice.OpenEndpointReader(ReadEndpointID.Ep10); //Ep1 is Ep 81 IRL
                    break;
                case 139: //0x8B
                    reader = _myUsbDevice.OpenEndpointReader(ReadEndpointID.Ep11); //Ep1 is Ep 81 IRL
                    break;
                case 140: //0x8C
                    reader = _myUsbDevice.OpenEndpointReader(ReadEndpointID.Ep12); //Ep1 is Ep 81 IRL
                    break;
                case 141: //0x8D
                    reader = _myUsbDevice.OpenEndpointReader(ReadEndpointID.Ep13); //Ep1 is Ep 81 IRL
                    break;
                case 142: //0x8E
                    reader = _myUsbDevice.OpenEndpointReader(ReadEndpointID.Ep14); //Ep1 is Ep 81 IRL
                    break;
                case 143: //0x8F
                    reader = _myUsbDevice.OpenEndpointReader(ReadEndpointID.Ep15); //Ep1 is Ep 81 IRL
                    break;
                default:
                    throw new Exception("Failed to init Read EndPoint");
            }

            ErrorCode ecRead = ErrorCode.None;
            byte[] readBuffer = new byte[512];
            int bytesRead;
            ecRead = reader.Read(readBuffer, 100, out bytesRead);

            if (ecRead == ErrorCode.IoTimedOut)
                throw new TimeoutException("faild to read data from specified EndPoint");

            if (bytesRead == 512)
                return readBuffer;
            else
            {
                byte[] rBytes = new byte[bytesRead];
                Buffer.BlockCopy(readBuffer, 0, rBytes, 0, bytesRead);
                return rBytes;
            }
        }

        private byte[] readControlMsg()
        {
            int bytesRead;
            byte[] readBuffer = new byte[512];
            UsbSetupPacket setupRead = new UsbSetupPacket(0xA1, 1, 0, 0, 0);

            bool res = _myUsbDevice.ControlTransfer(ref setupRead, readBuffer, readBuffer.Length, out bytesRead);


            if (bytesRead == 512)
                return readBuffer;
            else
            {
                byte[] rBytes = new byte[bytesRead];
                Buffer.BlockCopy(readBuffer, 0, rBytes, 0, bytesRead);
                return rBytes;
            }
        }

        #endregion
    }
}
