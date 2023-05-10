using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Runtime.InteropServices;
using System.ComponentModel;

namespace Publishers.Driver
{
    public class HeciDriver : Driver
    {

        const uint METHOD_BUFFERED = 0;

        const uint FILE_DEVICE_HECI = 0x8000;
        const uint FILE_READ_ACCESS = 0x0001;
        const uint FILE_WRITE_ACCESS = 0x0002;
        

        // Define GUID used to find the HECI device
        // {E2D1FF34-3458-49A9-88DA-8E6915CE9BE5}
        static public readonly Guid GUID_DEVINTERFACE_HECI = new Guid(
			        0xE2D1FF34, 0x3458, 0x49A9, 0x88, 0xDA, 0x8E, 0x69, 0x15, 0xCE, 0x9B, 0xE5);

        #region FW Guids
        // Define GUID used to connect to the PTHI client (via the HECI device)
        // {12F80028-B4B7-4B2D-ACA8-46E0FF65814C}
        static public readonly Guid HECI_PTHI_GUID = new Guid(0x12F80028, 0xB4B7, 0x4b2d, 0xAC, 0xA8, 0x46, 0xE0, 0xFF, 0x65, 0x81, 0x4c);

        // Define GUID used to connect to the Watchdog client (via the HECI device)
        // {05B79A6F-4628-4D7F-899D-A91514CB32AB}
        static public readonly Guid HECI_WATCHDOG_GUID = new Guid(0x05B79A6F, 0x4628, 0x4D7F, 0x89, 0x9D, 0xA9, 0x15, 0x14, 0xCB, 0x32, 0xAB);

        // Define GUID used to connect to the FWUpdate client (via the HECI device)
        // {309DCDE8-CCB1-4062-8F78-600115A34327}
        static public readonly Guid FW_UPDATE_GUID = new Guid(0x309dcde8, 0xccb1, 0x4062, 0x8f, 0x78, 0x60, 0x1, 0x15, 0xa3, 0x43, 0x27);

        static public readonly Guid HCI_GUID = new Guid(0x8e6a6715, 0x9abc, 0x4043, 0x88, 0xef, 0x9e, 0x39, 0xc6, 0xf6, 0x3e, 0x0f);
        static public readonly Guid HCI_FIXED_GUID = new Guid(0x55213584, 0x9a29, 0x4916, 0xba, 0xdf, 0x0f, 0xb7, 0xed, 0x68, 0x2a, 0xeb);
        static public readonly Guid MKHI_GUID = new Guid(0x23f27e9b, 0x9d26, 0x4fce, 0x92, 0x27, 0xde, 0x06, 0x44, 0x6e, 0x5b, 0x06);
        static public readonly Guid MKHI_FIXED_GUID = new Guid(0x9b27fd6d, 0xef72, 0x4967, 0xbc, 0xc2, 0x47, 0x1a, 0x32, 0x67, 0x96, 0x20);
        static public readonly Guid PAVP_GUID = new Guid(0xfbf6fcf1, 0x96cf, 0x4e2e, 0xa6, 0xa6, 0x1b, 0xab, 0x8c, 0xbe, 0x36, 0xb1);
        //static public readonly Guid NFC_GUID = new Guid(0x0bb17a78, 0x2a8e, 0x4c50, 0x94, 0xd4, 0x50, 0x26, 0x67, 0x23, 0x77, 0x5c);
        static public readonly Guid NFC_GUID = new Guid(0x27b961db, 0x3057, 0x49bb, 0xbd, 0x0d, 0xac, 0xa9, 0xfd, 0x8f, 0xf6, 0x97);
        static public readonly Guid NFC_INFO_GUID = new Guid(0xd2de1625, 0x382d, 0x417d, 0x48, 0xa4, 0xef, 0xab, 0xba, 0x8a, 0x12, 0x06);
        static public readonly Guid FPF_GUID = new Guid(0x3893448c, 0xeab6, 0x4f4c, 0xb2, 0x3c, 0x57, 0xc2, 0xc4, 0x65, 0x8d, 0xfc);
        static public readonly Guid MDES_GUID = new Guid(0x2a13f92f, 0xb34c, 0x41af, 0xba, 0x0f, 0x33, 0xc4, 0x59, 0xa2, 0x8c, 0x10);
        static public readonly Guid HDCP_GUID = new Guid(0xC02e89fc, 0xc1c6, 0x46c9, 0xbc, 0xbc, 0x2e, 0xed, 0xe4, 0x5b, 0x66, 0x49);
        static public readonly Guid CLS_GUID = new Guid(0xf908627d, 0x13bf, 0x4a04, 0xb9, 0x1f, 0xa6, 0x4e, 0x92, 0x45, 0x32, 0x3d);
        static public readonly Guid ACDS_GUID = new Guid(0xafa19346, 0x7459, 0x4f09, 0x9d, 0xad, 0x36, 0x61, 0x1f, 0xe4, 0x28, 0x60);
        static public readonly Guid AACS_GUID = new Guid(0xafa19346, 0x7459, 0x4f09, 0x9d, 0xad, 0x36, 0x61, 0x1f, 0xe4, 0x28, 0x58);
        static public readonly Guid GC_GUID = new Guid(0x1e74e96a, 0x589b, 0x4f80, 0x80, 0xb5, 0x48, 0x90, 0x78, 0x91, 0xe0, 0xff);
        static public readonly Guid WIDI_GUID = new Guid(0xB638AB7E, 0x94E2, 0x4EA2, 0xA5, 0x52, 0xD1, 0xC5, 0x4B, 0x62, 0x7F, 0x04);
        static public readonly Guid IPT_GUID = new Guid(0xa62e16d1, 0x70bc, 0x47aa, 0xbe, 0xa8, 0x7e, 0x9e, 0x42, 0x0b, 0x7b, 0xb3);
        static public readonly Guid EWS_GUID = new Guid(0x33bfc4fd, 0xe099, 0x4150, 0xa2, 0xe5, 0x97, 0x6a, 0x0d, 0x32, 0x47, 0x65);
        static public readonly Guid LPB_GUID = new Guid(0x9fdd42c6, 0x4397, 0x49d6, 0x84, 0x17, 0x28, 0x58, 0x41, 0xe2, 0xcc, 0x26);
        //static public readonly Guid STOK_GUID       = new Guid(0xb32304d6, 0x5095, 0x4dde, 0xb7, 0x5a, 0x61, 0xa9, 0x9c, 0x10, 0xdb, 0xca);
        static public readonly Guid AFWS_GUID = new Guid(0xb32304d6, 0x5095, 0x4dde, 0xb7, 0x5a, 0x61, 0xa9, 0x9c, 0x10, 0xdb, 0xca);
        static public readonly Guid DAL_GUID = new Guid(0x3c4852d6, 0xd47b, 0x4f46, 0xb0, 0x5e, 0xb5, 0xed, 0xc1, 0xaa, 0x44, 0x0e);
        static public readonly Guid HCI_HECI_DYNAMIC_CLIENT_GUID = new Guid(0x8E6A6715, 0x9ABC, 0x4043, 0x88, 0xEF, 0x9E, 0x39, 0xC6, 0xF6, 0x3E, 0x0F);
        static public readonly Guid AMTHI_GUID = new Guid(0x12f80028, 0xb4b7, 0x4b2d, 0xac, 0xa8, 0x46, 0xe0, 0xff, 0x65, 0x81, 0x4c);
        static public readonly Guid ICC_GUID_DYN = new Guid(0x42b3ce2f, 0xbd9f, 0x485a, 0x96, 0xae, 0x26, 0x40, 0x62, 0x30, 0xb1, 0xff);
        static public readonly Guid ICC_GUID_FIX = new Guid(0x8c2f4425, 0x77d6, 0x4755, 0xac, 0xa3, 0x89, 0x1f, 0xdb, 0xc6, 0x6a, 0x58);
        #endregion


        #region IOCTL
        public const uint IOCTL_HECI_GET_VERSION = FILE_DEVICE_HECI << 16 | (FILE_READ_ACCESS | FILE_WRITE_ACCESS) << 14 | 0x800 << 2 | METHOD_BUFFERED;
        public const uint IOCTL_HECI_CONNECT_CLIENT = FILE_DEVICE_HECI << 16 | (FILE_READ_ACCESS | FILE_WRITE_ACCESS) << 14 | 0x801 << 2 | METHOD_BUFFERED;
        public const uint IOCTL_HECI_WD = FILE_DEVICE_HECI << 16 | (FILE_READ_ACCESS | FILE_WRITE_ACCESS) << 14 | 0x802 << 2 | METHOD_BUFFERED;
        public const uint IOCTL_HECI_GET_FW_STS = FILE_DEVICE_HECI << 16 | (FILE_READ_ACCESS | FILE_WRITE_ACCESS) << 14 | 0x803 << 2 | METHOD_BUFFERED;

        public enum IOCTL : uint
        {
            HECI_GET_VERSION = IOCTL_HECI_GET_VERSION,
            HECI_CONNECT_CLIENT = IOCTL_HECI_CONNECT_CLIENT,
            HECI_WD = IOCTL_HECI_WD,
            HECI_GET_FW_STS = IOCTL_HECI_GET_FW_STS
        }

        #endregion

        public HECI_CLIENT Client { get { return _Client; } }
        private HECI_CLIENT _Client = new HECI_CLIENT();

        public static Guid[] FwClient { get { return _FwClient; } }
        private static Guid[] _FwClient = {FW_UPDATE_GUID, HCI_GUID, HCI_FIXED_GUID, PAVP_GUID, MKHI_GUID, MKHI_FIXED_GUID, NFC_GUID, NFC_INFO_GUID,
                                          FPF_GUID, MDES_GUID, HDCP_GUID, CLS_GUID, ACDS_GUID, AACS_GUID, GC_GUID, WIDI_GUID, ICC_GUID_FIX, ICC_GUID_DYN };

        public HECI_VERSION Version { get { return _Version; } }
        private HECI_VERSION _Version;

        private Guid _currGuid;
        private bool _asyncMode;
        private System.Timers.Timer readTimer;

        public HeciDriver()
            : base(GUID_DEVINTERFACE_HECI)
        {
            open(EFileAccess.GenericRead | EFileAccess.GenericWrite, EFileShare.None, IntPtr.Zero, ECreationDisposition.CreateAlways, EFileAttributes.Normal, IntPtr.Zero);
        }

        public HeciDriver(Guid fwHECIGuid, bool async = true) 
            : base(GUID_DEVINTERFACE_HECI)
        {
            this._currGuid = fwHECIGuid;
            this._asyncMode = async;

            establishGuidConnection(fwHECIGuid);

            //Console.WriteLine("Driver name: " + this._filename);
        }

        private void establishGuidConnection(Guid fwHECIGuid)
        {
            if (_asyncMode)
                open(EFileAccess.GenericRead | EFileAccess.GenericWrite, EFileShare.Read | EFileShare.Write, IntPtr.Zero, ECreationDisposition.OpenExisting, EFileAttributes.Overlapped, IntPtr.Zero);
            else
            {
                open(EFileAccess.GenericRead | EFileAccess.GenericWrite, EFileShare.None, IntPtr.Zero, ECreationDisposition.CreateAlways, EFileAttributes.Normal, IntPtr.Zero);
                this.readTimer = new System.Timers.Timer();
                this.readTimer.AutoReset = false;
                this.readTimer.Elapsed += readTimer_Elapsed;
            }

            if (!_currGuid.Equals(Guid.Empty))
            {
                object client = _Client;
                object version = _Version;

                SendIOControl(IOCTL_HECI_GET_VERSION, fwHECIGuid, ref version);

                _Version = (HECI_VERSION)version;

                SendIOControl(IOCTL_HECI_CONNECT_CLIENT, fwHECIGuid, ref client);

                _Client = (HECI_CLIENT)client;
            }
        }

        private void readTimer_Elapsed(object sender, System.Timers.ElapsedEventArgs e)
        {
            readTimer.Stop();
            bool x = CancelIoEx(_hdl, IntPtr.Zero);
            if (!x)
                throw new Exception("Heci driver error while trying to cancel reading operation");
            
            this.establishGuidConnection(_currGuid);            
        }

        public int SendMessage(byte[] buffer, int timeout)
        {
            if (buffer.Length > _Client.MaxMsgLen)
                buffer = getSubByteArray(buffer,(int) _Client.MaxMsgLen);

            if (this._asyncMode)
                return SendMessageAsync(buffer, timeout);
            else
            {
                readTimer.Interval = timeout;
                return SendMessageSync(buffer, readTimer);
            }
        }

        public int ReadMessage(ref byte[] buffer, int timeout)
        {
            if (this._asyncMode)
                return ReadMessageAsync(ref buffer, timeout);
            else 
            {
                readTimer.Interval = timeout;
                return ReadMessageSync(ref buffer, readTimer);
            }
        }

        private byte[] getSubByteArray(byte[] originArray, int size)
        {
            byte[] tmp = new byte[size];
            Buffer.BlockCopy(originArray, 0, tmp, 0, size);
            return tmp;

        }
    }

    [StructLayout(LayoutKind.Sequential, Pack = 1)]
    public struct HECI_CLIENT
    {
        public UInt32 MaxMsgLen;
        public byte ProtocolVersion;
    }
    [StructLayout(LayoutKind.Sequential,Pack=1)]
    public struct HECI_VERSION
    {
        public Byte major;
        public Byte minor;
        public Byte hotfix;
        public UInt16 build;
    }
}
