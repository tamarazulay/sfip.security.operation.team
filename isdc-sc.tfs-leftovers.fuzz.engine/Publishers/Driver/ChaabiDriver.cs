using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using PublisherUtils;
using System.IO;
using System.ComponentModel;
using System.Runtime.InteropServices;

namespace Publishers.Driver
{
    public static class MemoryWrapper
    {
        [DllImport("kernel32.dll", EntryPoint = "CopyMemory", SetLastError = false)]
        public static extern void CopyMemory(IntPtr destination, IntPtr source, uint length);

        [DllImport("kernel32.dll", EntryPoint = "MoveMemory", SetLastError = false)]
        public static extern void MoveMemory(IntPtr destination, IntPtr source, uint length);

        [DllImport("kernel32.dll", EntryPoint = "RtlFillMemory", SetLastError = false)]
        public static extern void FillMemory(IntPtr destination, uint length, byte fill);
    }

    public class ChaabiDriver : Driver
    {
        private const string CHAABI_FILE_NAME = "\\\\.\\acpi#int33b4#1#{d21cba1a-76d4-4198-9381-3006bd7dfc98}"; 
        private const uint IOCTL_CHAABI_FVOS_LOCK = 2236424;
	    private const uint IOCTL_CHAABI_SEND_MSG = 2236420;
	    private const uint IOCTL_CHAABI_FVOS_POLL = 2236432;
        private const uint IOCTL_CHAABI_FVOS_UNLOCK = 2236428;

        private uint IOCTL_CHAABI_GPU_CP_MSG = CTL_CODE(FILE_DEVICE_UNKNOWN, 0x840, METHOD_BUFFERED, FILE_ANY_ACCESS);
        private uint IOCTL_CHAABI_GPU_CP_OPEN_SESSION = CTL_CODE(FILE_DEVICE_UNKNOWN, 0x841, METHOD_BUFFERED, FILE_ANY_ACCESS);
        private uint IOCTL_CHAABI_GPU_CP_CLOSE_SESSION = CTL_CODE(FILE_DEVICE_UNKNOWN, 0x842, METHOD_BUFFERED, FILE_ANY_ACCESS);

        private const int SHARED_MEMORY_SIZE = 8 * 1024;

        struct CHAABI_GPU_CP_OPEN_SESSION_OUTPUT
        {
            public uint SessionID; 
        }

        enum GPU_CP_OPCODE : uint
	    {
            GPU_CP_COPY_FROM_IMR_OPCODE	    = 0,
    		GPU_CP_COPY_TO_IMR_OPCODE		= 1,
            GPU_CP_DECRYPT_TO_IMR			= 2,
            GPU_CP_OPEN_SESSION				= 3,
            GPU_CP_SET_SESSION_KEY			= 4,
            GPU_CP_REFRESH_KEY				= 5,
            GPU_CP_CLOSE_SESSION			= 6,
            GPU_CP_SET_DEBUG_PRINTS_OPCODE  = 7,
            GPU_CP_GET_CERT_SIZE			= 8,
    		GPU_CP_GET_CERT					= 9,
    		GPU_CP_GET_FW_VERSION			= 10
        }

        private const int MAX_COPY_IMR_BUFF = 4 * 1024;
        private const int GPU_CP_KEY_MAX_SIZE_IN_BITS	= 2048;
        private const int GPU_CP_KEY_MAX_SIZE_IN_BYTES	= GPU_CP_KEY_MAX_SIZE_IN_BITS/8;
        private const int GPU_CP_CERT_MAX_SIZE_IN_BYTES =	4 * 1024;
        
        private const uint CHAABI_TOKEN = 0X02558808;
        private const uint DX_SEP_HOST_SEP_PROTOCOL_GPU_CP_OP_CODE = 0xbc0;

        struct CHAABI_MESSAGE_HEADER 
        {
	        public uint token;
	        public uint length;
	        public uint opcode;
        }
 
        struct CHAABI_REPLY_MESSAGE_HEADER 
        {
            public uint token; 
            public uint length;
	        public uint opCode;
	        public uint retCode;
        } 

        struct CHAABI_GPU_CP_MESSAGE_HEADER 
        {
	        public CHAABI_MESSAGE_HEADER header;
	        public uint gpucpMinorOpCode;
        } 

        struct CHAABI_GPU_CP_REPLY_MESSAGE_HEADER 
        {
	        public CHAABI_REPLY_MESSAGE_HEADER header;
	        public uint GPUCPRetCode;
        }

        [StructLayout(LayoutKind.Sequential, Pack=1)]
        unsafe struct CHAABI_GPU_CP_COPY_DATA_TO_IMR_MESSAGE 
        {
	        public CHAABI_GPU_CP_MESSAGE_HEADER header;
	        public uint IMROffset;
	        public uint cbInputBuf;
	        public fixed byte pInputBuf[MAX_COPY_IMR_BUFF];
        }

        struct CHAABI_GPU_CP_COPY_DATA_TO_IMR_MESSAGE_REPLY 
        {
	        public CHAABI_GPU_CP_REPLY_MESSAGE_HEADER header;
	        public uint bytesCopied;
        } 

        struct CHAABI_GPU_CP_COPY_DATA_FROM_IMR_MESSAGE 
        {
	        public CHAABI_GPU_CP_MESSAGE_HEADER header;
	        public uint IMROffset;
	        public uint cbOutputBuf;
        }

        [StructLayout(LayoutKind.Sequential, Pack = 1)]
        unsafe struct CHAABI_GPU_CP_COPY_DATA_FROM_IMR_MESSAGE_REPLY 
        {
	        public CHAABI_GPU_CP_REPLY_MESSAGE_HEADER header;
	        public uint bytesCopied;
	        public fixed byte data[MAX_COPY_IMR_BUFF];
        }

        [StructLayout(LayoutKind.Sequential, Pack = 1)]
        unsafe struct CHAABI_GPU_CP_SET_SESSION_KEY_MESSAGE 
        //struct CHAABI_GPU_CP_SET_SESSION_KEY_MESSAGE 
        {
	        public CHAABI_GPU_CP_MESSAGE_HEADER header;
	        public uint sessionID;
	        public uint cbKey;
	        public fixed byte key[GPU_CP_KEY_MAX_SIZE_IN_BYTES];
            //public byte[] key;
        }

        [StructLayout(LayoutKind.Sequential, Pack = 1)]
        unsafe struct CHAABI_GPU_CP_DECRYPT_TO_IMR_MESSAGE 
        {
	        public CHAABI_GPU_CP_MESSAGE_HEADER header;
	        public uint sessionID;
	        public uint IMROffset;
	        public uint cbDataIn;
	        public uint cbIV;
	        public fixed uint pIV[4];
	        public uint cbTail;
	        public fixed uint tailData[4];
        } 

        struct CHAABI_GPU_CP_DECRYPT_TO_IMR_MESSAGE_REPLY 
         {
	        public CHAABI_GPU_CP_REPLY_MESSAGE_HEADER header;
         } 

        struct CHAABI_SEND_MESSAGE_INPUT {
	        // Input Data for DMA Table (Can Be NULL)
            public IntPtr DMAInputData;
            public uint DMAInputDataLen;	

	        // Output Data for DMA Table (Can Be NULL)
            public IntPtr DMAOutputData;
            public uint DMAOutputDataLen;

	        // Message to Send
            public IntPtr Message;
            public uint MessageLen;

            public uint blockSize;
        }

        struct CHAABI_GPU_CP_MSG_INPUT
        {
            // Input Data for DMA Table (Can Be NULL)
            public IntPtr DMAInputData;
            public uint DMAInputDataLen;

            // Message to Send
            public IntPtr Message;
            public uint MessageLen;


            // Output Data for DMA Table (Can Be NULL)
            public IntPtr OutMessage;
            public uint OutMessageLen;

            public uint blockSize;
        }

        struct CHAABI_POLL_MESSAGE_INPUT
        {
            // Buffer to receive the message to
            public IntPtr Message;
            public uint MessageLen;

        }

        CHAABI_SEND_MESSAGE_INPUT _chaabiInput = new CHAABI_SEND_MESSAGE_INPUT();
        private IntPtr _chaabiInputPtr = IntPtr.Zero;

        CHAABI_POLL_MESSAGE_INPUT _pollInput = new CHAABI_POLL_MESSAGE_INPUT();
        private IntPtr _pollInputPtr = IntPtr.Zero;

        CHAABI_GPU_CP_OPEN_SESSION_OUTPUT _gpucpSession = new CHAABI_GPU_CP_OPEN_SESSION_OUTPUT();
        private IntPtr _gpucpSessionPtr = IntPtr.Zero;

        private IntPtr _sharedMemory = IntPtr.Zero;
        private int _sharedMemorySize = 0;
        private bool _sendStatus = false;

        private enum POLL_RESULT : uint
        {
	        NOREPLY,
	        SEPREPLY,
	        SEPREQUEST,
	        SEPERROR,
	        PRINTFREQUEST
        }

        public bool SendStatus
        {
            get { return _sendStatus; }
            set { _sendStatus = value; }
        }

        //I have pooled this code from: 
        //http://www.codeproject.com/Articles/36747/Quick-and-Dirty-HexDump-of-a-Byte-Array
        //this could be our new publisher for stdoutHex :-)
        private static string HexDump(byte[] bytes, int bytesPerLine = 16)
        {
            if (bytes == null) return "<null>";
            int bytesLength = bytes.Length;

            char[] HexChars = "0123456789ABCDEF".ToCharArray();

            int firstHexColumn =
                  8                   // 8 characters for the address
                + 3;                  // 3 spaces

            int firstCharColumn = firstHexColumn
                + bytesPerLine * 3       // - 2 digit for the hexadecimal value and 1 space
                + (bytesPerLine - 1) / 8 // - 1 extra space every 8 characters from the 9th
                + 2;                  // 2 spaces 

            int lineLength = firstCharColumn
                + bytesPerLine           // - characters to show the ascii value
                + Environment.NewLine.Length; // Carriage return and line feed (should normally be 2)

            char[] line = (new System.String(' ', lineLength - 2) + Environment.NewLine).ToCharArray();
            int expectedLines = (bytesLength + bytesPerLine - 1) / bytesPerLine;
            StringBuilder result = new StringBuilder(expectedLines * lineLength);

            for (int i = 0; i < bytesLength; i += bytesPerLine)
            {
                line[0] = HexChars[(i >> 28) & 0xF];
                line[1] = HexChars[(i >> 24) & 0xF];
                line[2] = HexChars[(i >> 20) & 0xF];
                line[3] = HexChars[(i >> 16) & 0xF];
                line[4] = HexChars[(i >> 12) & 0xF];
                line[5] = HexChars[(i >> 8) & 0xF];
                line[6] = HexChars[(i >> 4) & 0xF];
                line[7] = HexChars[(i >> 0) & 0xF];

                int hexColumn = firstHexColumn;
                int charColumn = firstCharColumn;

                for (int j = 0; j < bytesPerLine; j++)
                {
                    if (j > 0 && (j & 7) == 0) hexColumn++;
                    if (i + j >= bytesLength)
                    {
                        line[hexColumn] = ' ';
                        line[hexColumn + 1] = ' ';
                        line[charColumn] = ' ';
                    }
                    else
                    {
                        byte b = bytes[i + j];
                        line[hexColumn] = HexChars[(b >> 4) & 0xF];
                        line[hexColumn + 1] = HexChars[b & 0xF];
                        line[charColumn] = (b < 32 ? '·' : (char)b);
                    }
                    hexColumn += 3;
                    charColumn++;
                }
                result.Append(line);
            }
            return result.ToString();
        }

        public ChaabiDriver() : base(CHAABI_FILE_NAME)
        {
            Console.WriteLine("calling open");
            open();
        }

        public uint GPUCP_Open()
        {
            _gpucpSession.SessionID = 0xFFFFFFFF;
            uint lpBytesReturned = 0;

            _gpucpSessionPtr = Marshal.AllocHGlobal(sizeof(uint));
            MemoryWrapper.FillMemory(_gpucpSessionPtr, (uint)sizeof(uint), 0);

            Marshal.StructureToPtr(_gpucpSession, _gpucpSessionPtr, false);

            Console.WriteLine("Calling DeviceIoControl(IOCTL_CHAABI_GPU_CP_OPEN_SESSION)");

            bool ok = DeviceIoControl(_hdl, IOCTL_CHAABI_GPU_CP_OPEN_SESSION, IntPtr.Zero, 0, _gpucpSessionPtr, 4, out lpBytesReturned, IntPtr.Zero);

            if (!ok) throw new Win32Exception();
            Console.WriteLine("Result is " + ok);

            _gpucpSession = (CHAABI_GPU_CP_OPEN_SESSION_OUTPUT)Marshal.PtrToStructure(_gpucpSessionPtr, typeof(CHAABI_GPU_CP_OPEN_SESSION_OUTPUT));

            Console.WriteLine("Session ID = " + _gpucpSession.SessionID);

            return _gpucpSession.SessionID;
        }

        public void GPUCP_EnableDebugPrint()
        {
            uint lpBytesReturned = 0;
            CHAABI_GPU_CP_REPLY_MESSAGE_HEADER reply = new CHAABI_GPU_CP_REPLY_MESSAGE_HEADER();
            CHAABI_GPU_CP_MESSAGE_HEADER dbgMsg = new CHAABI_GPU_CP_MESSAGE_HEADER();
            CHAABI_GPU_CP_MSG_INPUT msg = new CHAABI_GPU_CP_MSG_INPUT();
            IntPtr dbgmsgPtr = IntPtr.Zero;
            IntPtr replyPtr = IntPtr.Zero;
            IntPtr msgPtr = IntPtr.Zero;

            try
            {
                
                dbgMsg.header.token = CHAABI_TOKEN;
                dbgMsg.header.length = (uint)Marshal.SizeOf(dbgMsg);
                dbgMsg.header.opcode = DX_SEP_HOST_SEP_PROTOCOL_GPU_CP_OP_CODE;
                dbgMsg.gpucpMinorOpCode = (uint)GPU_CP_OPCODE.GPU_CP_SET_DEBUG_PRINTS_OPCODE;

                dbgmsgPtr = Marshal.AllocHGlobal(Marshal.SizeOf(dbgMsg));
                MemoryWrapper.FillMemory(dbgmsgPtr, (uint)Marshal.SizeOf(dbgMsg), 0);
                Marshal.StructureToPtr(dbgMsg, dbgmsgPtr, false);
                
                byte[] input = new byte[Marshal.SizeOf(dbgMsg)];
                Marshal.Copy(dbgmsgPtr, input, 0, input.Length);

                replyPtr = Marshal.AllocHGlobal(Marshal.SizeOf(reply));
                MemoryWrapper.FillMemory(replyPtr, (uint)Marshal.SizeOf(reply), 0);
                Marshal.StructureToPtr(reply, replyPtr, false);

                msg.Message = dbgmsgPtr;
                msg.MessageLen = (uint)Marshal.SizeOf(msg);
                //Console.WriteLine("msg.MessageLen=" + msg.MessageLen);
                msg.OutMessage = replyPtr;
                msg.OutMessageLen = (uint)Marshal.SizeOf(reply);
                //Console.WriteLine("msg.OutMessageLen=" + msg.OutMessageLen);

                msgPtr = Marshal.AllocHGlobal(Marshal.SizeOf(msg));
                MemoryWrapper.FillMemory(msgPtr, (uint)Marshal.SizeOf(msg), 0);
                Marshal.StructureToPtr(msg, msgPtr, false);

                Console.WriteLine("Data to be sent: \n");
                Console.WriteLine(HexDump(input));

                Console.WriteLine("Calling DeviceIoControl(IOCTL_CHAABI_GPU_CP_MSG)[GPU_CP_SET_DEBUG_PRINTS_OPCODE]");

                bool ok = DeviceIoControl(_hdl, IOCTL_CHAABI_GPU_CP_MSG, msgPtr, (uint)Marshal.SizeOf(msg), IntPtr.Zero, 0, out lpBytesReturned, IntPtr.Zero);

                if (!ok) throw new Win32Exception();
                Console.WriteLine("Result is " + ok);
            }
            finally
            {
                if (msgPtr != IntPtr.Zero)
                {
                    Console.WriteLine("Free msgPtr");
                    Marshal.FreeHGlobal(msgPtr);
                    msgPtr = IntPtr.Zero;
                }

                if (replyPtr != IntPtr.Zero)
                {
                    Console.WriteLine("Free replyPtr");
                    Marshal.FreeHGlobal(_sharedMemory);
                    replyPtr = IntPtr.Zero;
                }

                if (dbgmsgPtr != IntPtr.Zero)
                {
                    Console.WriteLine("Free dbgmsgPtr");
                    Marshal.FreeHGlobal(dbgmsgPtr);
                    replyPtr = IntPtr.Zero;
                }
            }

        }

        public void GPUCP_Close()
        {

            if (_gpucpSession.SessionID == 0xFFFFFFFF)
            {
                Console.WriteLine("No GPU-CP session is open. Nothing to close");
                return;
            }

            uint lpBytesReturned = 0;

            IntPtr sessionIdtPtr = Marshal.AllocHGlobal(sizeof(uint));
            MemoryWrapper.FillMemory(sessionIdtPtr, (uint)sizeof(uint), 0);

            Marshal.StructureToPtr(_gpucpSession, _gpucpSessionPtr, false);

            Console.WriteLine("Calling DeviceIoControl(IOCTL_CHAABI_GPU_CP_CLOSE_SESSION)");

            bool ok = DeviceIoControl(_hdl, IOCTL_CHAABI_GPU_CP_CLOSE_SESSION, _gpucpSessionPtr, 4, IntPtr.Zero, 0, out lpBytesReturned, IntPtr.Zero);

            if (!ok) throw new Win32Exception();
            Console.WriteLine("Result is " + ok);

            Console.WriteLine("Session ID " + _gpucpSession.SessionID + " was close");

            _gpucpSession.SessionID = 0xFFFFFFFF;
        }

        public void GPUCP_Send(byte[] data)
        {
            uint lpBytesReturned = 0;
            _sendStatus = false; 
            
            if (data == null)
                return;

            CHAABI_GPU_CP_REPLY_MESSAGE_HEADER reply = new CHAABI_GPU_CP_REPLY_MESSAGE_HEADER();
            CHAABI_GPU_CP_MSG_INPUT msg = new CHAABI_GPU_CP_MSG_INPUT();
            IntPtr msgPtr = IntPtr.Zero;
            IntPtr replyPtr = IntPtr.Zero;

            if (data.Length != 0) //simepletype (bytearray) to ptr
            {
                _sharedMemory = Marshal.AllocHGlobal(data.Length);
                _sharedMemorySize = data.Length;
                MemoryWrapper.FillMemory(_sharedMemory, (uint)_sharedMemorySize, 0);
                Marshal.Copy(data, 0, _sharedMemory, data.Length);
            }
            else
            {
                Console.WriteLine("Data Length is zero. No need to send the command");
                return;
            }

            replyPtr = Marshal.AllocHGlobal(Marshal.SizeOf(reply)); //complex to ptr
            MemoryWrapper.FillMemory(replyPtr, (uint)Marshal.SizeOf(reply), 0);
            Marshal.StructureToPtr(reply, replyPtr, false);

            msg.Message = _sharedMemory;
            msg.MessageLen = (uint)_sharedMemorySize;
            msg.blockSize = 0;
            msg.DMAInputData = IntPtr.Zero;
            msg.DMAInputDataLen = 0;
            msg.OutMessage = replyPtr;
            msg.OutMessageLen = (uint)Marshal.SizeOf(reply);
            
            msgPtr = Marshal.AllocHGlobal(Marshal.SizeOf(msg));
            MemoryWrapper.FillMemory(msgPtr, (uint)Marshal.SizeOf(msg), 0);
            Marshal.StructureToPtr(msg, msgPtr, false);

            try
            {
                Console.WriteLine("Data to be sent: \n");
                Console.WriteLine(HexDump(data));
                Console.WriteLine("Calling DeviceIoControl(IOCTL_CHAABI_GPU_CP_MSG)");
                _sendStatus = DeviceIoControl(_hdl, IOCTL_CHAABI_GPU_CP_MSG, msgPtr, (uint)Marshal.SizeOf(msg), IntPtr.Zero, 0, out lpBytesReturned, IntPtr.Zero);
                Console.WriteLine("Result is " + _sendStatus);
                if (!_sendStatus) throw new Win32Exception();

                //Console.WriteLine("GPU CP Return Code=" + reply.GPUCPRetCode);

                //if (reply.GPUCPRetCode == 0)
                //{
                //    Console.WriteLine("Sucess was not expecte! Press enter to continue");
                //    Console.ReadLine();
                //}
                    
            }
            catch (Exception e)
            {
                Console.WriteLine("Exception happened when sending Calling DeviceIoControl(IOCTL_CHAABI_SEND_MSG) with message length of " + _sharedMemorySize);
                Console.WriteLine(e.Message);

            }

            finally 
            {
                if (msgPtr != IntPtr.Zero)
                {
                    Console.WriteLine("Free _chaabiInputPtr");
                    Marshal.FreeHGlobal(msgPtr);
                    msgPtr = IntPtr.Zero;
                }

                if (_sharedMemory != IntPtr.Zero)
                {
                    Console.WriteLine("Free _sharedMemory");
                    Marshal.FreeHGlobal(_sharedMemory);
                    _sharedMemory = IntPtr.Zero;
                }
            }
        }

        public void GPUCP_SetSessionKey()
        {
            CHAABI_GPU_CP_SET_SESSION_KEY_MESSAGE setKeyMsg = new CHAABI_GPU_CP_SET_SESSION_KEY_MESSAGE();

            IntPtr setKeyMsgPtr = IntPtr.Zero;
            try
            {
                setKeyMsg.header.header.token = CHAABI_TOKEN;
                setKeyMsg.header.header.length = (uint)Marshal.SizeOf(setKeyMsg);
                setKeyMsg.header.header.opcode = DX_SEP_HOST_SEP_PROTOCOL_GPU_CP_OP_CODE;
                setKeyMsg.header.gpucpMinorOpCode = (uint)GPU_CP_OPCODE.GPU_CP_SET_SESSION_KEY;
                setKeyMsg.sessionID = _gpucpSession.SessionID;

                byte[] encryptedSessionKey = {
	                            0x3C, 0x70, 0x7D, 0x07, 0x9A, 0xCF, 0x31, 0xA6, 0xCA, 0x06, 0x62, 0x74,
	                            0xA6, 0x80, 0x7B, 0x82, 0xB8, 0x08, 0xDC, 0x64, 0x01, 0x3A, 0x07, 0x9D,
	                            0x0A, 0xD4, 0xCB, 0x48, 0xB7, 0x14, 0x7F, 0xA4, 0xE4, 0x5D, 0xA1, 0x39,
	                            0xB7, 0x6A, 0x91, 0x3C, 0xB8, 0x4F, 0xDD, 0xAF, 0xF0, 0x8F, 0x4F, 0x75,
	                            0x6C, 0xEF, 0x24, 0x56, 0x02, 0xD2, 0x17, 0x26, 0x21, 0x02, 0xF9, 0x5F,
	                            0x65, 0xBC, 0xF9, 0xA4, 0xF1, 0x23, 0x8D, 0xDE, 0x14, 0xB2, 0x75, 0x88,
	                            0x47, 0x22, 0xB1, 0x64, 0xB5, 0x2E, 0x2A, 0xC3, 0x27, 0x0D, 0xCD, 0x2E,
	                            0x4C, 0xF3, 0xE3, 0x87, 0xFE, 0x4F, 0x53, 0xDF, 0x43, 0xEF, 0x4B, 0x61,
	                            0x2F, 0x01, 0x01, 0x20, 0xF4, 0xDB, 0xAB, 0x2E, 0x08, 0x8F, 0x7B, 0xFB,
	                            0x51, 0x44, 0xB5, 0x99, 0xBF, 0x92, 0x8E, 0x18, 0x61, 0xC1, 0x1B, 0xBF,
	                            0xA4, 0xD0, 0xE3, 0x18, 0x3D, 0x6F, 0xA3, 0xF9, 0x68, 0x6D, 0xDF, 0xA7,
	                            0xE6, 0xD7, 0x1E, 0x84, 0x1A, 0xCB, 0x18, 0x9B, 0xE6, 0x24, 0x75, 0x05,
	                            0xA3, 0x49, 0x40, 0xD6, 0xCE, 0x33, 0x50, 0x68, 0x8B, 0xE7, 0xD8, 0xAE,
	                            0xF4, 0xA2, 0xA2, 0xC7, 0xC7, 0x83, 0x35, 0xA5, 0xE9, 0x05, 0x3A, 0xCE,
	                            0xFA, 0x7B, 0x72, 0x3B, 0x31, 0xC2, 0x1C, 0x1C, 0x90, 0xA5, 0x25, 0xEA,
	                            0xDA, 0x40, 0x05, 0xBD, 0x03, 0x8F, 0xD7, 0xCE, 0x11, 0xDF, 0x0C, 0x6D,
	                            0x88, 0xFA, 0x82, 0x23, 0xDB, 0x1B, 0xDD, 0xE3, 0x26, 0xDA, 0x82, 0x24,
	                            0x34, 0xF0, 0xE1, 0xEB, 0x3D, 0xE5, 0x53, 0xDA, 0xCD, 0xD6, 0x9D, 0x8E,
	                            0x12, 0x29, 0x44, 0x81, 0xA4, 0xAD, 0xF8, 0xD1, 0x3F, 0x81, 0x66, 0x61,
	                            0x15, 0xC6, 0x66, 0x7A, 0xFE, 0xB6, 0x38, 0x47, 0x94, 0xE1, 0xD1, 0x0E,
	                            0x98, 0x1A, 0x4F, 0x42, 0x56, 0x89, 0x5A, 0xC2, 0xB8, 0x19, 0x24, 0x87,
	                            0x3D, 0x56, 0x09, 0x02
                            };

                setKeyMsg.cbKey = (uint)encryptedSessionKey.Length;


                setKeyMsgPtr = Marshal.AllocHGlobal(Marshal.SizeOf(setKeyMsg));
                MemoryWrapper.FillMemory(setKeyMsgPtr, (uint)Marshal.SizeOf(setKeyMsg), 0);
                Marshal.StructureToPtr(setKeyMsg, setKeyMsgPtr, false);

                unsafe
                {
                    Marshal.Copy(encryptedSessionKey, 0, new IntPtr((int)setKeyMsgPtr + 24), encryptedSessionKey.Length);
                }

                byte[] input = new byte[Marshal.SizeOf(setKeyMsg)];
                Marshal.Copy(setKeyMsgPtr, input, 0, input.Length);

                Console.WriteLine("GPU_CP_SET_SESSION_KEY");

                GPUCP_Send(input);

            }
            catch (Exception e)
            {
                Console.WriteLine(e.Message);
                Console.WriteLine(e.StackTrace);
                Console.WriteLine("Press enter to continue");
                Console.ReadLine();
                return;
            }

        }

        public void sendChaabiMessageInput(byte[] data)
        {
            uint lpBytesReturned = 0;
            _sendStatus = false;
            try
            {
                if (data == null)
                    return;

                if (data.Length != 0)
                {
                    if (data.Length > SHARED_MEMORY_SIZE)
                    {
                        _sharedMemory = Marshal.AllocHGlobal(data.Length);
                        _sharedMemorySize = data.Length;
                        MemoryWrapper.FillMemory(_sharedMemory, (uint)_sharedMemorySize, 0);
                        
                    }
                    else
                    {
                        _sharedMemory = Marshal.AllocHGlobal(SHARED_MEMORY_SIZE);
                        _sharedMemorySize = SHARED_MEMORY_SIZE;
                        MemoryWrapper.FillMemory(_sharedMemory, (uint)SHARED_MEMORY_SIZE, 0);
                    }
                    
                    
                    Marshal.Copy(data, 0, _sharedMemory, data.Length);
                }
                
                Console.WriteLine("Calling DeviceIoControl(IOCTL_CHAABI_FVOS_LOCK)");

                bool ok = DeviceIoControl(_hdl, IOCTL_CHAABI_FVOS_LOCK, IntPtr.Zero, 0, IntPtr.Zero, 0, out lpBytesReturned, IntPtr.Zero);

                if (!ok) throw new Win32Exception();
                Console.WriteLine("Result is " + ok);

                try
                {
                    Console.WriteLine("Calling DeviceIoControl(IOCTL_CHAABI_SEND_MSG)");
                    _sendStatus = DeviceIoControl(_hdl, IOCTL_CHAABI_SEND_MSG, _sharedMemory, (uint)Marshal.SizeOf(_sharedMemory), IntPtr.Zero, 0, out lpBytesReturned, IntPtr.Zero);
                    Console.WriteLine("Result is " + _sendStatus);
                    if (!_sendStatus) throw new Win32Exception();
                    
                }
                catch (Exception e)
                {
                    Console.WriteLine("Exception happened when sending Calling DeviceIoControl(IOCTL_CHAABI_SEND_MSG) with message length of " + _sharedMemorySize);
                    Console.WriteLine(e.Message);

                    if (_sharedMemorySize < 12 || _sharedMemorySize > SHARED_MEMORY_SIZE)
                    {
                        Console.WriteLine("Exception was excepted...");
                    }
                    else
                    {
                        Console.WriteLine("press enter to continue");
                        Console.ReadLine();
                    }
                }

                Console.WriteLine("Calling DeviceIoControl(IOCTL_CHAABI_FVOS_UNLOCK)"); 
                ok = DeviceIoControl(_hdl, IOCTL_CHAABI_FVOS_UNLOCK, IntPtr.Zero, 0, IntPtr.Zero, 0, out lpBytesReturned, IntPtr.Zero);

                if (!ok) throw new Win32Exception();
                Console.WriteLine("Result is " + ok);

            }
            
            finally 
            {

                if (_sharedMemory != IntPtr.Zero)
                {
                    Console.WriteLine("Free _sharedMemory");
                    Marshal.FreeHGlobal(_sharedMemory);
                    _sharedMemory = IntPtr.Zero;
                }
               
            }
                
        }
       
        public void sendSepMessage(byte[] data)
        {            
            uint lpBytesReturned = 0;
            _sendStatus = false;
         
            try
            {
                if (data == null)
                    return;

                if (data.Length != 0)
                {
                    if (data.Length > SHARED_MEMORY_SIZE)
                    {
                        _sharedMemory = Marshal.AllocHGlobal(data.Length);
                        _sharedMemorySize = data.Length;
                        MemoryWrapper.FillMemory(_sharedMemory, (uint)_sharedMemorySize, 0);
                        
                    }
                    else
                    {
                        _sharedMemory = Marshal.AllocHGlobal(SHARED_MEMORY_SIZE);
                        _sharedMemorySize = SHARED_MEMORY_SIZE;
                        MemoryWrapper.FillMemory(_sharedMemory, (uint)SHARED_MEMORY_SIZE, 0);
                    }
                    
                    
                    Marshal.Copy(data, 0, _sharedMemory, data.Length);
                }
                
                _chaabiInput.Message = _sharedMemory;
                _chaabiInput.MessageLen = (uint)_sharedMemorySize;

                _chaabiInputPtr = Marshal.AllocHGlobal(Marshal.SizeOf(_chaabiInput));
                MemoryWrapper.FillMemory(_chaabiInputPtr, (uint)Marshal.SizeOf(_chaabiInput), 0);

                Marshal.StructureToPtr(_chaabiInput, _chaabiInputPtr, false);
                Console.WriteLine("Calling DeviceIoControl(IOCTL_CHAABI_FVOS_LOCK)");

                bool ok = DeviceIoControl(_hdl, IOCTL_CHAABI_FVOS_LOCK, IntPtr.Zero, 0, IntPtr.Zero, 0, out lpBytesReturned, IntPtr.Zero);

                if (!ok) throw new Win32Exception();
                Console.WriteLine("Result is " + ok);

                try
                {
                    Console.WriteLine("Calling DeviceIoControl(IOCTL_CHAABI_SEND_MSG)");
                    _sendStatus = DeviceIoControl(_hdl, IOCTL_CHAABI_SEND_MSG, _chaabiInputPtr, (uint)Marshal.SizeOf(_chaabiInput), IntPtr.Zero, 0, out lpBytesReturned, IntPtr.Zero);
                    Console.WriteLine("Result is " + _sendStatus);
                    if (!_sendStatus) throw new Win32Exception();
                    
                }
                catch (Exception e)
                {
                    Console.WriteLine("Exception happened when sending Calling DeviceIoControl(IOCTL_CHAABI_SEND_MSG) with message length of " + _sharedMemorySize);
                    Console.WriteLine(e.Message);

                    if (_sharedMemorySize < 12 || _sharedMemorySize > SHARED_MEMORY_SIZE)
                    {
                        Console.WriteLine("Exception was excepted...");
                    }
                    else
                    {
                        Console.WriteLine("press enter to continue");
                        Console.ReadLine();
                    }
                }

                Console.WriteLine("Calling DeviceIoControl(IOCTL_CHAABI_FVOS_UNLOCK)"); 
                ok = DeviceIoControl(_hdl, IOCTL_CHAABI_FVOS_UNLOCK, IntPtr.Zero, 0, IntPtr.Zero, 0, out lpBytesReturned, IntPtr.Zero);

                if (!ok) throw new Win32Exception();
                Console.WriteLine("Result is " + ok);

            }
            
            finally 
            {
                if (_chaabiInputPtr != IntPtr.Zero)
                {
                    Console.WriteLine("Free _chaabiInputPtr");
                    Marshal.FreeHGlobal(_chaabiInputPtr);
                    _chaabiInputPtr = IntPtr.Zero;
                }

                if (_sharedMemory != IntPtr.Zero)
                {
                    Console.WriteLine("Free _sharedMemory");
                    Marshal.FreeHGlobal(_sharedMemory);
                    _sharedMemory = IntPtr.Zero;
                }

               
            }
                
        }

        public void sendIoctl(byte[] data)
        {
            uint lpBytesReturned = 0;
            _sendStatus = false;

            try
            {
                if (data == null || data.Length != sizeof(uint))
                    return;

                uint ioctl = BitConverter.ToUInt32(data, 0);

                if (ioctl == IOCTL_CHAABI_FVOS_LOCK || ioctl == IOCTL_CHAABI_FVOS_POLL || ioctl == IOCTL_CHAABI_FVOS_UNLOCK || ioctl == IOCTL_CHAABI_SEND_MSG)
                    return;

                _chaabiInput.Message = IntPtr.Zero;
                _chaabiInput.MessageLen = 0;

                _chaabiInputPtr = Marshal.AllocHGlobal(Marshal.SizeOf(_chaabiInput));
                MemoryWrapper.FillMemory(_chaabiInputPtr, (uint)Marshal.SizeOf(_chaabiInput), 0);
                Marshal.StructureToPtr(_chaabiInput, _chaabiInputPtr, false);
                
                try
                {
                    Console.WriteLine("Calling DeviceIoControl(" + ioctl + ")");
                    _sendStatus = DeviceIoControl(_hdl, ioctl, _chaabiInputPtr, (uint)Marshal.SizeOf(_chaabiInput), IntPtr.Zero, 0, out lpBytesReturned, IntPtr.Zero);
                    Console.WriteLine("Result is " + _sendStatus);
                    if (!_sendStatus) 
                        throw new Win32Exception();
                    else
                    {
                        Console.WriteLine("This is unexpected.... press enter to continue");
                        Console.ReadLine();
                    }


                }
                catch (Exception e)
                {
                   Console.WriteLine(e.Message);
                  
                }


            }

            finally
            {
                if (_chaabiInputPtr != IntPtr.Zero)
                {
                    Console.WriteLine("Free _chaabiInputPtr");
                    Marshal.FreeHGlobal(_chaabiInputPtr);
                    _chaabiInputPtr = IntPtr.Zero;
                }
                
            }

        }

        public byte[] getSepMessage()
        {
            uint lpBytesReturned = 0;
            uint response = 0;
            byte[] dest = null;

            IntPtr responsePtr = IntPtr.Zero; 

            try
            {
                _sharedMemory = Marshal.AllocHGlobal(SHARED_MEMORY_SIZE);
                _sharedMemorySize = SHARED_MEMORY_SIZE;
                MemoryWrapper.FillMemory(_sharedMemory, (uint)SHARED_MEMORY_SIZE, 0);

                responsePtr = Marshal.AllocHGlobal(4); ;
                MemoryWrapper.FillMemory(responsePtr, 4, 0);

                _pollInput.Message = _sharedMemory;
                _pollInput.MessageLen = (uint)_sharedMemorySize;

                _pollInputPtr = Marshal.AllocHGlobal(Marshal.SizeOf(_pollInput));
                MemoryWrapper.FillMemory(_pollInputPtr, (uint)Marshal.SizeOf(_pollInput), 0);

                Marshal.StructureToPtr(_pollInput, _pollInputPtr, false);

                Console.WriteLine("Calling DeviceIoControl(IOCTL_CHAABI_FVOS_LOCK)");

                bool ok = DeviceIoControl(_hdl, IOCTL_CHAABI_FVOS_LOCK, IntPtr.Zero, 0, IntPtr.Zero, 0, out lpBytesReturned, IntPtr.Zero);

                if (!ok) throw new Win32Exception();
                Console.WriteLine("Result is " + ok);

                try
                {
                    Console.WriteLine("Calling DeviceIoControl(IOCTL_CHAABI_FVOS_POLL)");
                    ok = DeviceIoControl(_hdl, IOCTL_CHAABI_FVOS_POLL, _pollInputPtr, (uint)Marshal.SizeOf(_pollInput), responsePtr, sizeof(uint), out lpBytesReturned, IntPtr.Zero);

                    Console.WriteLine("Result is " + ok);
                    if (!ok) throw new Win32Exception();

                }
                catch (Exception e)
                {
                    Console.WriteLine("Exception happened when sending Calling DeviceIoControl(IOCTL_CHAABI_FVOS_POLL)");
                    Console.WriteLine(e.Message);
                    Console.WriteLine("press enter to continue");
                    Console.ReadLine();
                }

                

                Console.WriteLine("Calling DeviceIoControl(IOCTL_CHAABI_FVOS_UNLOCK)");
                ok = DeviceIoControl(_hdl, IOCTL_CHAABI_FVOS_UNLOCK, IntPtr.Zero, 0, IntPtr.Zero, 0, out lpBytesReturned, IntPtr.Zero);

                if (!ok) throw new Win32Exception();
                Console.WriteLine("Result is " + ok);

                response = (uint)Marshal.ReadInt32(responsePtr);

                Console.WriteLine("Response is " + (POLL_RESULT)response);

                if ((POLL_RESULT)response == POLL_RESULT.SEPERROR ||
                    (POLL_RESULT)response == POLL_RESULT.SEPREQUEST ||
                    (POLL_RESULT)response == POLL_RESULT.NOREPLY || 
                    (POLL_RESULT)response == POLL_RESULT.PRINTFREQUEST)
                {
                    Console.WriteLine("there may be a problem.... Press enter to continue");
                    Console.ReadLine();

                }

                Console.WriteLine("Bytes Returned is " + lpBytesReturned);

            }
            catch (Exception e)
            {
                Console.WriteLine("Exception caught " + e.Message);
                //return dest;
            }
            finally
            {
                Console.WriteLine("input() finally block");

                uint size = (uint)Marshal.ReadInt32(_sharedMemory, 4);

                Console.WriteLine("size is " + size + " DWORD");

                if (size > SHARED_MEMORY_SIZE)
                    throw new Exception("size is too large! size = " + size);

                //if (size == 0)
                //    throw new Exception("size is zero...");

                dest = new byte[size*sizeof(uint) + 3*sizeof(uint)];

                Marshal.Copy(_sharedMemory, dest, 0, dest.Length);
                

                if (_pollInputPtr != IntPtr.Zero)
                {
                    Console.WriteLine("Free _pollInputPtr");
                    Marshal.FreeHGlobal(_pollInputPtr);
                    _pollInputPtr = IntPtr.Zero;
                }

                if (responsePtr != IntPtr.Zero)
                {
                    Console.WriteLine("Free responsePtr");
                    Marshal.FreeHGlobal(responsePtr);
                    responsePtr = IntPtr.Zero;
                }
            }

            return dest;
                
        }
    }
}
