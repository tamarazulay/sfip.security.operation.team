using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using PublisherUtils;
using InterfaceNAL;
using System.Runtime.InteropServices;
using System.Threading;

namespace Publishers
{
    public class Heci : IPublisher
    {
        public static InterfaceHandler NalInterfaceHandler;
        private static AutoResetEvent _autoResetEvent;
        private static byte[] receivedData;
        
        public struct ClientGUID
        {
            public ulong data1;
            public ushort data2;
            public ushort data3;
            public UInt64 data4;
        } ;

        public const int TESTAPP_MODE_MEI = 0x00;

        public Heci(ClientGUID guid)
        {
            NalInterfaceHandler = new InterfaceHandler();
            NalInterfaceHandler.setMode(TESTAPP_MODE_MEI, getBytes(guid));
        }

        private byte[] getBytes(ClientGUID guid)
        {
            int size = Marshal.SizeOf(guid);
            byte[] arr = new byte[size];
            IntPtr ptr = Marshal.AllocHGlobal(size);

            Marshal.StructureToPtr(guid, ptr, false);
            Marshal.Copy(ptr, arr, 0, size);
            Marshal.FreeHGlobal(ptr);

            return arr;
        } 

        #region IPublisher Members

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
            Heci_Write(data);
            Thread.Sleep(500);
        }

        private bool Heci_Write(byte[] heciMessage)
        {
            bool result;

            unsafe
            {
                fixed (byte* pArry = heciMessage)
                {
                    result = NalInterfaceHandler.heciWrite(pArry, heciMessage.Length);
                }
            }

            return result;
        }


        public void output(string data)
        {
            throw new NotImplementedException();
        }

        public byte[] input()
        {
            NalInterfaceHandler.startInput();
            
            if (setInputThread(true))
            {
                _autoResetEvent = new AutoResetEvent(false); 
                _autoResetEvent.WaitOne(); 
            }
            else
                throw new Exception("Error on starting Heci input loop !");

            return receivedData;

        }


        private static bool setInputThread(bool start)
        {
            if (NalInterfaceHandler != null) //mode was set already
            {

                if (NalInterfaceHandler.getMode() == TESTAPP_MODE_MEI)
                {
                    if (start)
                    {
                        unsafe // move to unmanage code.
                        {
                            //unregister local method if already was registered
                            InterfaceHandler.OnHeciInputArrived -= new InterfaceHandler.HeciInputHandler(InterfaceHandler_OnHeciInputArrived);

                            //register local method to inputArrived event
                            InterfaceHandler.OnHeciInputArrived += new InterfaceHandler.HeciInputHandler(InterfaceHandler_OnHeciInputArrived);


                            //start the thread
                            if (NalInterfaceHandler.startInput())
                            {
                                Console.WriteLine("Heci input thread loop is now running !");
                                return true;
                            }
                            else
                            {
                                Console.WriteLine("Error on starting Heci input loop !");
                                return false;
                            }
                        }
                    }
                    else
                    {
                        unsafe // move to unmanage code.
                        {
                            //unregister local method if already was registered
                            InterfaceHandler.OnHeciInputArrived -= new InterfaceHandler.HeciInputHandler(InterfaceHandler_OnHeciInputArrived);
                        }
                        if (NalInterfaceHandler.stopInput())
                        {
                            Console.WriteLine("Heci input thread loop is now stopped !");
                            return true;
                        }
                        else
                        {
                            Console.WriteLine("Error on stoping Heci input loop !");
                            return false;
                        }
                    }

                }

            }
            return false;
        }

        //Callback function - init on event.
        static unsafe void InterfaceHandler_OnHeciInputArrived(byte* value, int length)
        {
            Console.WriteLine("Hechi buffer has arrived with data :\n");
            for (int i = 0; i < length; i++)
                Console.Write(value[i].ToString("X") + " ");

            receivedData = new byte[length];

            for (int i = 0; i < length; i++)
                receivedData[i] = value[i];
           
            _autoResetEvent.Set();
        }

        public void accept()
        {
            throw new NotImplementedException();
        }

        #endregion
    }
}
