using Publishers.Driver;
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading;
using System.Runtime.InteropServices;


namespace MonitorUtils
{

    public delegate void FWResetEventHandler();

    /// <summary>
    /// This class designed to monitor the the fwReset counter.
    /// This class support both sync and async monitoring. 
    /// This class assumes that the monitor is running locally (On the DUT) !
    /// In case of a-sync activation of this module, it will raise event when the FW perform a reset.
    /// </summary>

    public class FWResetMonitorLocalOnly
    {
        #region data members 
        private int intervalLen;
        private bool stopMonitoring { get;  set; }
        private HeciDriver HD;
        public event FWResetEventHandler FWReset;
        private System.Threading.Thread monThread;
        private int lastFWResetCounter;
        HECI_FW_STS fwsts;
        object ofwsts;
        #endregion

        #region C-TOR

        public FWResetMonitorLocalOnly(int interval = 100)
        {
            this.intervalLen = interval;
            this.stopMonitoring = false;
            this.HD = new HeciDriver();
            this.fwsts = new HECI_FW_STS();
            this.ofwsts = fwsts;
            this.lastFWResetCounter = getCurrentFWResetValue();
        }

        #endregion
        
        #region public function 
        
        /// <summary>
        /// FOR ASYNC MODE
        /// this fucntion starting a new thread that checks the FW Reset counter. 
        /// in case the counter increased (by one) it will raise a system event.
        /// </summary>
        public void runMonitor()
        {
            this.monThread = new Thread(startMonitor);
            monThread.Start();
        }

        /// <summary>
        /// this function stops the montoring A-SYNC thread 
        /// </summary>
        public void stopMonitor()
        {
            this.stopMonitoring = true;
        }

        /// <summary>
        /// FOR SYNC MODE
        /// this function return the current value of the FW Reset Rgister
        /// </summary>
        public int getCurrentFWResetValue()
        {
            try
            {
                HD.SendIOControl(HeciDriver.IOCTL_HECI_GET_FW_STS, 0, ref ofwsts);
            }
            catch (Exception e)
            {
                throw new Exception("failed to send command to driver :: " +  e.Message + "\n\n", e.InnerException);
            }

            return fetchFWResetCounterValueFromSTSRegister();
        }


        /// <summary>
        /// FOR SYNC MODE 
        /// This function return if fwReset occured on the DUT 
        /// </summary>
        public bool FWRestOccured()
        {
            int currFWResetVal = getCurrentFWResetValue();
            if (lastFWResetCounter < currFWResetVal)
            {
                lastFWResetCounter = currFWResetVal;
                return true;
            }
            else
                return false;
        }

        /// <summary>
        /// this function return the FW status register 
        /// </summary>
        /// <returns></returns>
        public UInt32 getFWSTSRegister()
        {
            try
            {
                HD.SendIOControl(HeciDriver.IOCTL_HECI_GET_FW_STS, IntPtr.Zero, ref ofwsts);
            }
            catch (Exception e)
            {
                throw new Exception("failed to send command to driver ", e.InnerException);
            }

            return ((HECI_FW_STS)ofwsts).sts;
        }

        #endregion

        #region private functions
      
        private int fetchFWResetCounterValueFromSTSRegister()
        {
            UInt32 sts = ((HECI_FW_STS)ofwsts).sts;
            uint res = sts & 0x00f00000;
            var FWResetCurrentConterStatus = res >> 20;
            return (int)FWResetCurrentConterStatus;
        }

        //for a-sync monitoring 
        private void startMonitor()
        {
            while (!stopMonitoring)
            {
                try
                {

                    if (FWRestOccured())
                        FWReset.Invoke();
                }
                catch (Exception e)
                {
                    Thread.Sleep(1000);
                    if (FWRestOccured())
                        FWReset.Invoke();
                }

                Thread.Sleep(intervalLen);
            }
        }

        #endregion
    }

    [StructLayout(LayoutKind.Sequential, Pack = 1)]
    public struct HECI_FW_STS
    {
        public UInt32 sts;
    }
}
