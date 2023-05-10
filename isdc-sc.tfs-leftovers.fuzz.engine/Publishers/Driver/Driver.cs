using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using PublisherUtils;
using System.IO;
using System.ComponentModel;
using System.Runtime.InteropServices;
using System.Threading;
using Microsoft.Win32.SafeHandles;

namespace Publishers.Driver
{
   
    public class Driver : IPublisher
    {
        #region dllimports

        // P/Invoke:
        [DllImport("kernel32.dll", CharSet = CharSet.Auto, SetLastError = true)]
        protected static extern IntPtr CreateFile(string filename, FileAccess access, FileShare sharing,
                                                    IntPtr SecurityAttributes, FileMode mode, FileOptions options, IntPtr template
        );

        [DllImport("kernel32.dll")]
        [return: MarshalAs(UnmanagedType.Bool)]
        protected static extern bool CancelIoEx(IntPtr hFile, IntPtr lpOverlapped);


        [DllImport("kernel32.dll", ExactSpelling = true, SetLastError = true, CharSet = CharSet.Auto)]
        protected static extern bool DeviceIoControl(IntPtr hDevice, uint dwIoControlCode,
                                                    IntPtr lpInBuffer, uint nInBufferSize,
                                                    IntPtr lpOutBuffer, uint nOutBufferSize,
                                                    out uint lpBytesReturned, IntPtr lpOverlapped);

        [DllImport("Kernel32.dll", SetLastError = true, CharSet = CharSet.Auto)]
        protected static extern bool DeviceIoControl(
            Microsoft.Win32.SafeHandles.SafeFileHandle hDevice,
            uint IoControlCode,
            [MarshalAs(UnmanagedType.AsAny)]
            [In] object InBuffer,
            uint nInBufferSize,
            [MarshalAs(UnmanagedType.AsAny)]
            [Out] object OutBuffer,
            uint nOutBufferSize,
            ref uint pBytesReturned,
            [In] ref System.Threading.NativeOverlapped Overlapped
            );

        [DllImport("Kernel32.dll", SetLastError = true, CharSet = CharSet.Auto)]
        protected static extern bool DeviceIoControl(
            Microsoft.Win32.SafeHandles.SafeFileHandle hDevice,
            uint IoControlCode,
            [MarshalAs(UnmanagedType.AsAny)]
            [In] object InBuffer,
            uint nInBufferSize,
            [MarshalAs(UnmanagedType.AsAny)]
            [Out] object OutBuffer,
            uint nOutBufferSize,
            ref uint pBytesReturned,
            IntPtr overlapped
            );



        [DllImport("kernel32.dll")]
        protected static extern void CloseHandle(IntPtr hdl);

        // Device interface data
        [StructLayout(LayoutKind.Sequential)]
        public struct SP_DEVICE_INTERFACE_DATA
        {
            public UInt32 cbSize;
            public Guid InterfaceClassGuid;
            public UInt32 Flags;
            public UIntPtr Reserved;
        }

        // Device interface detail data
        [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Auto)]
        public struct SP_DEVICE_INTERFACE_DETAIL_DATA
        {
            public UInt32 cbSize;
            [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 256)]
            public string DevicePath;
        }

        [StructLayout(LayoutKind.Sequential)]
        public struct SP_DEVINFO_DATA
        {
            public UInt32 cbSize;
            public Guid ClassGuid;
            public UInt32 DevInst;
            public IntPtr Reserved;
        }
        
        [DllImport(@"setupapi.dll", CharSet = CharSet.Auto, SetLastError = true)]
        public static extern Boolean SetupDiGetDeviceInterfaceDetail(
           IntPtr hDevInfo,
           ref SP_DEVICE_INTERFACE_DATA deviceInterfaceData,
           ref SP_DEVICE_INTERFACE_DETAIL_DATA deviceInterfaceDetailData,
           UInt32 deviceInterfaceDetailDataSize,
           out UInt32 requiredSize,
           ref SP_DEVINFO_DATA deviceInfoData
        );

        [DllImport(@"setupapi.dll", CharSet = CharSet.Auto, SetLastError = true)]
        static extern Boolean SetupDiEnumDeviceInterfaces(
           IntPtr hDevInfo,
           IntPtr devInfo,
           ref Guid interfaceClassGuid,
           UInt32 memberIndex,
           ref SP_DEVICE_INTERFACE_DATA deviceInterfaceData
        );


        [DllImport("setupapi.dll", CharSet = CharSet.Auto)]
        static extern IntPtr SetupDiGetClassDevs(           // 1st form using a ClassGUID only, with null Enumerator
           ref Guid ClassGuid,
           IntPtr Enumerator,
           IntPtr hwndParent,
           int Flags
        );

        [DllImport("kernel32.dll",SetLastError = true)]
        static extern IntPtr CreateEvent(IntPtr lpEventAttributes, bool bManualReset, bool bInitialState, string lpName);


        [DllImport("kernel32.dll", SetLastError = true)]
        static extern UInt32 WaitForSingleObject(IntPtr hHandle, UInt32 dwMilliseconds);

        [DllImport("kernel32.dll", SetLastError = true)]
        static extern bool GetOverlappedResult(
            IntPtr hFile,
            [In] ref System.Threading.NativeOverlapped lpOverlapped,
            out uint lpNumberOfBytesTransferred,
            bool bWait);

        [DllImport("kernel32.dll", SetLastError = true)]
        static extern bool WriteFile(
            IntPtr hFile,
            byte[] lpBuffer,
            uint nNumberOfBytesToWrite,
            out uint lpNumberOfBytesWritten,
            [In] ref System.Threading.NativeOverlapped lpOverlapped);

        [DllImport("kernel32.dll", SetLastError = true)]
        static extern bool WriteFile(
            IntPtr hFile,
            byte[] lpBuffer,
            uint nNumberOfBytesToWrite,
            out uint lpNumberOfBytesWritten,
            IntPtr overlapped);


     /*   [DllImport("kernel32.dll", SetLastError = true)]
        static extern bool ReadFile(
            SafeFileHandle hFile,
            [Out] byte[] lpBuffer,
            uint nNumberOfBytesToRead,
            out uint lpNumberOfBytesRead,
            [In] ref System.Threading.NativeOverlapped lpOverlapped);
       */
       /*
        [DllImport("kernel32.dll", SetLastError = true)]
        static extern bool ReadFile(
            SafeFileHandle hFile,
            [Out] byte[] lpBuffer,
            uint nNumberOfBytesToRead,
            out uint lpNumberOfBytesRead,
            IntPtr overlapped);
*/
        [DllImport("kernel32.dll", SetLastError = true)]
        static extern bool ReadFile(
            SafeFileHandle hFile,
            IntPtr lpBuffer,
            uint nNumberOfBytesToRead,
            out uint lpNumberOfBytesRead,
            [In] ref System.Threading.NativeOverlapped lpOverlapped);

        [DllImport("kernel32.dll", SetLastError = true)]
        static extern bool ReadFile(
            SafeFileHandle hFile,
            IntPtr lpBuffer,
            uint nNumberOfBytesToRead,
            out uint lpNumberOfBytesRead,
            IntPtr overlapped);
        
        [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Auto)]
        static extern SafeFileHandle CreateFile(
            string lpFileName,
            [MarshalAs(UnmanagedType.U4)] FileAccess dwDesiredAccess,
            [MarshalAs(UnmanagedType.U4)] FileShare dwShareMode,
            IntPtr lpSecurityAttributes,
            [MarshalAs(UnmanagedType.U4)] FileMode dwCreationDisposition,
            [MarshalAs(UnmanagedType.U4)] FileAttributes dwFlagsAndAttributes,
            IntPtr hTemplateFile);

        [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Auto)]
        static extern SafeFileHandle CreateFile(
           string lpFileName,
           EFileAccess dwDesiredAccess,
           EFileShare dwShareMode,
           IntPtr lpSecurityAttributes,
           ECreationDisposition dwCreationDisposition,
           EFileAttributes dwFlagsAndAttributes,
           IntPtr hTemplateFile);



        #endregion


        #region CreateFileEnunms
        [Flags]
        public enum EFileAccess : uint
        {
            //
            // Standart Section
            //

            AccessSystemSecurity = 0x1000000,   // AccessSystemAcl access type
            MaximumAllowed = 0x2000000,     // MaximumAllowed access type

            Delete = 0x10000,
            ReadControl = 0x20000,
            WriteDAC = 0x40000,
            WriteOwner = 0x80000,
            Synchronize = 0x100000,

            StandardRightsRequired = 0xF0000,
            StandardRightsRead = ReadControl,
            StandardRightsWrite = ReadControl,
            StandardRightsExecute = ReadControl,
            StandardRightsAll = 0x1F0000,
            SpecificRightsAll = 0xFFFF,

            FILE_READ_DATA = 0x0001,        // file & pipe
            FILE_LIST_DIRECTORY = 0x0001,       // directory
            FILE_WRITE_DATA = 0x0002,       // file & pipe
            FILE_ADD_FILE = 0x0002,         // directory
            FILE_APPEND_DATA = 0x0004,      // file
            FILE_ADD_SUBDIRECTORY = 0x0004,     // directory
            FILE_CREATE_PIPE_INSTANCE = 0x0004, // named pipe
            FILE_READ_EA = 0x0008,          // file & directory
            FILE_WRITE_EA = 0x0010,         // file & directory
            FILE_EXECUTE = 0x0020,          // file
            FILE_TRAVERSE = 0x0020,         // directory
            FILE_DELETE_CHILD = 0x0040,     // directory
            FILE_READ_ATTRIBUTES = 0x0080,      // all
            FILE_WRITE_ATTRIBUTES = 0x0100,     // all

            //
            // Generic Section
            //

            GenericRead = 0x80000000,
            GenericWrite = 0x40000000,
            GenericExecute = 0x20000000,
            GenericAll = 0x10000000,

            SPECIFIC_RIGHTS_ALL = 0x00FFFF,
            FILE_ALL_ACCESS =
            StandardRightsRequired |
            Synchronize |
            0x1FF,

            FILE_GENERIC_READ =
            StandardRightsRead |
            FILE_READ_DATA |
            FILE_READ_ATTRIBUTES |
            FILE_READ_EA |
            Synchronize,

            FILE_GENERIC_WRITE =
            StandardRightsWrite |
            FILE_WRITE_DATA |
            FILE_WRITE_ATTRIBUTES |
            FILE_WRITE_EA |
            FILE_APPEND_DATA |
            Synchronize,

            FILE_GENERIC_EXECUTE =
            StandardRightsExecute |
              FILE_READ_ATTRIBUTES |
              FILE_EXECUTE |
              Synchronize
        }

        [Flags]
        public enum EFileShare : uint
        {
            /// <summary>
            /// 
            /// </summary>
            None = 0x00000000,
            /// <summary>
            /// Enables subsequent open operations on an object to request read access. 
            /// Otherwise, other processes cannot open the object if they request read access. 
            /// If this flag is not specified, but the object has been opened for read access, the function fails.
            /// </summary>
            Read = 0x00000001,
            /// <summary>
            /// Enables subsequent open operations on an object to request write access. 
            /// Otherwise, other processes cannot open the object if they request write access. 
            /// If this flag is not specified, but the object has been opened for write access, the function fails.
            /// </summary>
            Write = 0x00000002,
            /// <summary>
            /// Enables subsequent open operations on an object to request delete access. 
            /// Otherwise, other processes cannot open the object if they request delete access.
            /// If this flag is not specified, but the object has been opened for delete access, the function fails.
            /// </summary>
            Delete = 0x00000004
        }

        public enum ECreationDisposition : uint
        {
            /// <summary>
            /// Creates a new file. The function fails if a specified file exists.
            /// </summary>
            New = 1,
            /// <summary>
            /// Creates a new file, always. 
            /// If a file exists, the function overwrites the file, clears the existing attributes, combines the specified file attributes, 
            /// and flags with FILE_ATTRIBUTE_ARCHIVE, but does not set the security descriptor that the SECURITY_ATTRIBUTES structure specifies.
            /// </summary>
            CreateAlways = 2,
            /// <summary>
            /// Opens a file. The function fails if the file does not exist. 
            /// </summary>
            OpenExisting = 3,
            /// <summary>
            /// Opens a file, always. 
            /// If a file does not exist, the function creates a file as if dwCreationDisposition is CREATE_NEW.
            /// </summary>
            OpenAlways = 4,
            /// <summary>
            /// Opens a file and truncates it so that its size is 0 (zero) bytes. The function fails if the file does not exist.
            /// The calling process must open the file with the GENERIC_WRITE access right. 
            /// </summary>
            TruncateExisting = 5
        }

        [Flags]
        public enum EFileAttributes : uint
        {
            Readonly = 0x00000001,
            Hidden = 0x00000002,
            System = 0x00000004,
            Directory = 0x00000010,
            Archive = 0x00000020,
            Device = 0x00000040,
            Normal = 0x00000080,
            Temporary = 0x00000100,
            SparseFile = 0x00000200,
            ReparsePoint = 0x00000400,
            Compressed = 0x00000800,
            Offline = 0x00001000,
            NotContentIndexed = 0x00002000,
            Encrypted = 0x00004000,
            Write_Through = 0x80000000,
            Overlapped = 0x40000000,
            NoBuffering = 0x20000000,
            RandomAccess = 0x10000000,
            SequentialScan = 0x08000000,
            DeleteOnClose = 0x04000000,
            BackupSemantics = 0x02000000,
            PosixSemantics = 0x01000000,
            OpenReparsePoint = 0x00200000,
            OpenNoRecall = 0x00100000,
            FirstPipeInstance = 0x00080000
        }
        #endregion
        
        const int DIGCF_DEFAULT = 0x1;
        const int DIGCF_PRESENT = 0x2;
        const int DIGCF_ALLCLASSES = 0x4;
        const int DIGCF_PROFILE = 0x8;
        const int DIGCF_DEVICEINTERFACE = 0x10;

        

        public const short INVALID_HANDLE_VALUE = -1;


        protected const uint FILE_DEVICE_UNKNOWN = 0x00000022;
        protected const uint METHOD_BUFFERED = 0;
        protected const uint FILE_ANY_ACCESS = 0;

        protected const int ERROR_IO_PENDING = 997;
        protected const int ERROR_TIMEOUT = 258;


        protected static uint CTL_CODE(uint DeviceType, uint Function, uint Method, uint Access)
        {
            return DeviceType << 16 | Access << 14 | Function << 2 | Method;
        }

        public const int MAX_RESP_SIZE = 12 * 1024;

        protected IntPtr _hdl = IntPtr.Zero;
        protected SafeFileHandle _safeHndle;
        private string _filename = string.Empty;
        private uint _ioctl = 0;
        private IntPtr _dataPtr = IntPtr.Zero;

        public uint Ioctl
        {
            get { return _ioctl; }
            set { _ioctl = value; }
        }

        ~Driver()
        {
            _dataPtr = Marshal.AllocHGlobal(8 * 0x400);

            if (_dataPtr != IntPtr.Zero)
            {
                Marshal.FreeHGlobal(_dataPtr);
                _dataPtr = IntPtr.Zero;
            }
            this.close();
        }

        public Driver(string filename)
        {
            _filename = filename;
            _dataPtr = Marshal.AllocHGlobal(MAX_RESP_SIZE);
        }

        public Driver(Guid deviceGuid)
        {
            _filename = GetDevicePath(deviceGuid);
            _dataPtr = Marshal.AllocHGlobal(MAX_RESP_SIZE);
        }

        public void open()
        {
            open(EFileAccess.GenericRead | EFileAccess.GenericWrite, EFileShare.Read | EFileShare.Write, IntPtr.Zero, ECreationDisposition.OpenExisting, EFileAttributes.Normal, IntPtr.Zero);
        }

        public void open(EFileAccess dwDesiredAccess,EFileShare dwShareMode,IntPtr lpSecurityAttributes,ECreationDisposition dwCreationDisposition,EFileAttributes dwFlagsAndAttributes,IntPtr hTemplateFile)
        {
            _safeHndle = CreateFile(_filename, dwDesiredAccess,dwShareMode,lpSecurityAttributes,dwCreationDisposition,dwFlagsAndAttributes,hTemplateFile);
            _hdl = _safeHndle.DangerousGetHandle();
            Win32Exception ex = new Win32Exception();
              
            if (_hdl == (IntPtr)(-1)) throw new Win32Exception();
        }

        public void close()
        {
            _safeHndle.Close();
            //CloseHandle(_hdl);
        }

        public uint SendIOControl(uint ioctlCode, byte[] data, ref byte[] output, IntPtr overlapped )
        {
            IntPtr pData = IntPtr.Zero;
            IntPtr pOutput = IntPtr.Zero;
            uint lpBytesReturned = 0;

            NativeOverlapped o = createOverlapped();



            if (data != null && data.Length != 0)
            {
                pData = Marshal.AllocHGlobal(data.Length);
                Marshal.Copy(data, 0, pData, data.Length);
            }

            if (output != null && output.Length != 0)
            {
                pOutput = Marshal.AllocHGlobal(output.Length);
                Marshal.Copy(output, 0, pOutput, output.Length);
            }


            Console.WriteLine("DeviceIoControl");
            bool ok = DeviceIoControl(_safeHndle.DangerousGetHandle(), ioctlCode, pData, (uint)data.Length, pOutput,(uint)output.Length, out lpBytesReturned, overlapped);
            Win32Exception ex = new Win32Exception();

            Marshal.Copy(pOutput, output, 0, (int)lpBytesReturned);//copy the new data over the old one.

            if (pData != IntPtr.Zero)
            {
                Marshal.FreeHGlobal(pData);
                pData = IntPtr.Zero;
            }

            if (pOutput != IntPtr.Zero)
            {
                Marshal.FreeHGlobal(pOutput);
                pOutput = IntPtr.Zero;
            }

            postCall(o, 10000, ok,ex);

            return lpBytesReturned;           
        }

        public uint SendIOControl(uint ioctlCode, byte[] data, ref byte[] output)
        {
            IntPtr pData = IntPtr.Zero;
            IntPtr pOutput = IntPtr.Zero;
            uint lpBytesReturned = 0;

            if (data != null && data.Length != 0)
            {
                pData = Marshal.AllocHGlobal(data.Length);
                Marshal.Copy(data, 0, pData, data.Length);
            }

            if (output != null && output.Length != 0)
            {
                pOutput = Marshal.AllocHGlobal(output.Length);
                Marshal.Copy(output, 0, pOutput, output.Length);
            }

            bool ok = DeviceIoControl(_safeHndle.DangerousGetHandle(), ioctlCode, pData, (uint)data.Length, pOutput, (uint)output.Length, out lpBytesReturned, IntPtr.Zero);
            
            Marshal.Copy(pOutput, output, 0, (int)lpBytesReturned);//copy the new data over the old one.

            if (pData != IntPtr.Zero)
            {
                Marshal.FreeHGlobal(pData);
                pData = IntPtr.Zero;
            }

            if (pOutput != IntPtr.Zero)
            {
                Marshal.FreeHGlobal(pOutput);
                pOutput = IntPtr.Zero;
            }

            Win32Exception ex = new Win32Exception();
            if (!ok)
            {
                throw ex;
            }
         
            return lpBytesReturned;
        }

        public uint SendIOControl(uint ioctlCode, object data, ref object output)
        { 
            uint lpBytesReturned = 0;
            bool ok = DeviceIoControl(_safeHndle, ioctlCode, data, (data == null) ? 0 : (uint)Marshal.SizeOf(data), output, (uint)Marshal.SizeOf(output), ref lpBytesReturned, IntPtr.Zero);
            Win32Exception ex = new Win32Exception();
            if (!ok)
            {
                throw ex;
            }

            return lpBytesReturned;  
        }

        public uint SendIOControl(uint ioctlCode, object data, uint dataLenght, ref object output, uint outputLenght)
        {
            uint lpBytesReturned = 0;
            bool ok = DeviceIoControl(_safeHndle, ioctlCode, data, dataLenght, output, outputLenght, ref lpBytesReturned, IntPtr.Zero);
            Win32Exception ex = new Win32Exception();
            if (!ok)
            {
                throw ex;
            }

            return lpBytesReturned;
        }

        public int SendMessageSync(byte[] buffer, System.Timers.Timer t)
        {
            if (_safeHndle.IsInvalid || _safeHndle.IsClosed)
            {
                return -1;
            }

            uint bytesWritten;
            Thread.Sleep(1);

            t.Start();
            bool res = WriteFile(_hdl, buffer, (uint)buffer.Length, out bytesWritten, IntPtr.Zero);
            t.Stop();
            if (!res)
            {
                Win32Exception ex = new Win32Exception();
                if (ex.NativeErrorCode == 0x3e3 /* ERROR_OPERATION_ABORTED */ )
                    throw new TimeoutException();

                throw ex;
            }
            return (int)bytesWritten;
        }
        
        public int SendMessageAsync(byte[] buffer, int timeout)
        {
            if (_safeHndle.IsInvalid || _safeHndle.IsClosed) 
            {
                return -1;
            }

            uint bytesWritten;
            NativeOverlapped o = createOverlapped();
            Thread.Sleep(1);

            bool res = WriteFile(_hdl, buffer, (uint)buffer.Length, out bytesWritten,ref o);

            if (!res)
            {
                Win32Exception ex = new Win32Exception();
                Thread.Sleep(1);
                bytesWritten = postCall(o, timeout, res, ex);
            }

            return (int)bytesWritten;
        }

        public int ReadMessageAsync(ref byte[] buffer, int timeout)
        {
            if (_safeHndle.IsInvalid || _safeHndle.IsClosed) //bad init.
            {
                return -1;
            }

          //  Marshal.Copy(buffer, 0, _dataPtr, buffer.Length);

            NativeOverlapped o = createOverlapped();
            uint bytesWritten;
            //Thread.Sleep(1);

            bool res = ReadFile(_safeHndle, _dataPtr, (uint)buffer.Length, out bytesWritten,ref o);

            if (!res)
            {
                Win32Exception ex = new Win32Exception();
                //Thread.Sleep(1);
                //bytesWritten = postCall(o, timeout, res, ex);


                //uint bytesWritten;
                if (!res && ex.NativeErrorCode != ERROR_IO_PENDING)
                {
                    throw ex;
                }

                uint wres = WaitForSingleObject(o.EventHandle, (uint)timeout);
                //Console.WriteLine(wres);
                if (wres != 0)
                {
                    if (wres == ERROR_TIMEOUT)
                    {
                        throw new TimeoutException();
                    }
                    Win32Exception newex = new Win32Exception();
                    throw newex;
                }
                //Console.WriteLine("hi");
                //Thread.Sleep(500);
                res = GetOverlappedResult(o.EventHandle, ref o, out bytesWritten, true);

                if (res == false)
                {
                    Win32Exception newex = new Win32Exception();
                    throw newex;
                }

                //return bytesWritten;

            }

            Marshal.Copy(_dataPtr, buffer,0, buffer.Length);
            return (int)bytesWritten;
        }

        public int ReadMessageSync(ref byte[] buffer, System.Timers.Timer t)
        {
            if (_safeHndle.IsInvalid || _safeHndle.IsClosed) //bad init.
            {
                return -1;
            }

            uint bytesWritten;
            
            t.Start();
            bool res = ReadFile(_safeHndle, _dataPtr, (uint)MAX_RESP_SIZE, out bytesWritten, IntPtr.Zero);
            t.Stop();

            if (!res)
            {
                Win32Exception ex = new Win32Exception();
                if (ex.NativeErrorCode == 0x3e3 /* ERROR_OPERATION_ABORTED */ )
                    throw new TimeoutException();

                throw ex;
            }

            buffer = new byte[bytesWritten];

            Marshal.Copy(_dataPtr, buffer, 0, (int)bytesWritten);
            //Buffer.BlockCopy(lpBuffer, 0, buffer, 0, (int)bytesWritten);


            return (int)bytesWritten;
        }
        
        public void output(string data)
        {
            throw new NotImplementedException();
        }

        public byte[] input()
        {
            throw new NotImplementedException();
        }

        public void accept()
        {
            throw new NotImplementedException();
        }

        public string GetDevicePath(Guid deviceGuid)
        {
            
            SP_DEVICE_INTERFACE_DETAIL_DATA deviceDetail = new SP_DEVICE_INTERFACE_DETAIL_DATA();
            
            Guid guid_HECI_Bin = new Guid(0xE2D1FF34, 0x3458, 0x49A9, 0x88, 0xDA, 0x8E, 0x69, 0x15, 0xCE, 0x9B, 0xE5);//todo: delete this from here.

            uint bufferSize = 256; //max buffer size.
            // Find all devices that have our interface
            IntPtr hDeviceInfo = SetupDiGetClassDevs(ref deviceGuid, IntPtr.Zero, IntPtr.Zero, DIGCF_PRESENT | DIGCF_DEVICEINTERFACE);

            if (hDeviceInfo == (IntPtr)INVALID_HANDLE_VALUE)
            {
                return "";
            }

            // Setup the interface data struct
            SP_DEVICE_INTERFACE_DATA interfaceData = new SP_DEVICE_INTERFACE_DATA();
            interfaceData.cbSize = (uint)Marshal.SizeOf(interfaceData);

            for (uint ui = 0; SetupDiEnumDeviceInterfaces(hDeviceInfo, IntPtr.Zero, ref guid_HECI_Bin, ui, ref interfaceData); ++ui)
            {

                //Can't seem to be able to just pass null here.

                // build a DevInfo Data structure
                SP_DEVINFO_DATA da = new SP_DEVINFO_DATA();
                da.cbSize = (uint)Marshal.SizeOf(da);

                // build a Device Interface Detail Data structure
                deviceDetail = new SP_DEVICE_INTERFACE_DETAIL_DATA();
                if (IntPtr.Size == 8) // for 64 bit operating systems
                    deviceDetail.cbSize = 8;
                else
                    deviceDetail.cbSize = 4 + (uint)Marshal.SystemDefaultCharSize; // for 32 bit systems

                if (!SetupDiGetDeviceInterfaceDetail(hDeviceInfo, ref interfaceData, ref deviceDetail, 256, out bufferSize, ref da))
                {
                    continue;
                }

                break;
            }

            if (Marshal.GetLastWin32Error() != 0)
            {
                Win32Exception ex = new Win32Exception();
                string errMsg = ex.Message;
                Console.WriteLine(errMsg);
                return "";
            }

            return deviceDetail.DevicePath;
        }
        
        public void output(byte[] data)
        {
            throw new NotImplementedException();
        }


        /// <summary>
        /// Called before deviceIOControl and Read\Writefile, to create the overlapped object.
        /// used by the postCall method.
        /// </summary>
        /// <returns> a new overlapped object </returns>
        private NativeOverlapped createOverlapped()
        {
            NativeOverlapped  o= new NativeOverlapped();
            o.EventHandle = CreateEvent(IntPtr.Zero, false, false, String.Empty);
            o.OffsetLow = o.OffsetHigh = 0;
            return o;
        }

        /// <summary>
        /// call this function after a dll call (deviceIOControl or read/write file)
        /// </summary>
        /// <param name="o">the overlapped object created by createOverlapped</param>
        /// <param name="timeout">the timeout for the wait event function</param>
        /// <param name="res">the result of the dll call</param>
        /// <returns>returns the byteswritten by GetOverlappedResult</returns>
        private uint postCall(NativeOverlapped o,int timeout, bool res, Win32Exception ex)
        {
            uint bytesWritten;
            if (!res && ex.NativeErrorCode != ERROR_IO_PENDING)
            {
                throw ex;
            }
   
            uint wres = WaitForSingleObject(o.EventHandle, (uint)timeout);

            if (wres != 0)
            {
                if (wres == ERROR_TIMEOUT)
                {
                    throw new TimeoutException();
                }
                Win32Exception newex = new Win32Exception();
                throw newex;
            }

            res = GetOverlappedResult(o.EventHandle, ref o, out bytesWritten, true);
            
            if (res == false)
            {
                Win32Exception newex = new Win32Exception();
                throw newex;
            }

            return bytesWritten;
        }
    }
}
