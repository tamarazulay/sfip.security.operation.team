using System;
using System.Collections.Generic;
using System.Text;
using System.Threading;
using Intel.Manageability.Utils;
using Intel.Manageability.WSManagement;
using Intel.Manageability.Cim.Untyped;
using Intel.Manageability.Cim.Typed;
using Intel.Manageability.Cim;
using System.Threading;


namespace MonitorUtils
{
    public class WSManMonitor:IMonitor
    {
        public enum MethodToExecute
        {
            GetSystemPowerState,
            GeneralSettings
        }
        private enum PowerState
        {
            Other = 1,
            On,
            LightSleep,
            DeepSleep,
            SoftPowerCycle,
            HardOff,
            Hibernate,
            SoftOff,
            HardPowerCycle,
            MasterBusReset,
            DiagnosticInterrupt
        }

        public delegate void NotifyWSManFailure();
        public delegate void NotifyWSManSuccess();
        public static event NotifyWSManFailure WSManFailureEvent;
        public static event NotifyWSManSuccess WSManSuccessEvent;

        private DotNetWSManClient wsmanClient;
        private Thread wsmanMonitorThread;
        private string _dstAddress, _userName, _password;
        private MethodToExecute _method;

        private bool done;
        private bool status;
        int timeFrame;

        /// <summary>
        /// Return the status of the monitor in sync mode
        /// </summary>
        /// <returns>true/false</returns>
        public bool getCurrentStatus()
        {
            evalWSMAN();

            return status;
        }

        /// <summary>
        /// Initialize the parameters to the target platform that we wish to monitor
        /// </summary>
        /// <param name="dstAddress">The destination adderss of the target</param>
        /// <param name="userName">The target user name</param>
        /// <param name="password">The traget password</param>
        /// <param name="method">[Optional] This is by default calling "GeneralSetting"</param>
        public WSManMonitor(string dstAddress,string userName,string password,  MethodToExecute method=MethodToExecute.GeneralSettings, int timeFrame = 1000 )
        {
            this.timeFrame = timeFrame;
            this.done = false;
            this.status = false;
            this._dstAddress = dstAddress;
            this._userName = userName;
            this._password = password;
            this._method = method;
            this.wsmanClient = new DotNetWSManClient(_dstAddress,
                                                _userName,
                                                _password,
                                                false, // is TLS ?
                                                false, // is Kerbrose ?
                                                null,  // certificate
                                                null); // web proxy

        }

        /// <summary>
        /// To start a thread that will run the monitor in an endless loop.
        /// The user now can register to events that will notify him of failurs/success
        /// </summary>
        public void runMonitor()
        {
            wsmanMonitorThread = new Thread(runApplication);
            wsmanMonitorThread.Start();
        }

        /// <summary>
        /// Stop the thread of the WSMan monitor
        /// </summary>
        public void stopMonitor()
        {
            done = true;
            
        }

        private void runApplication()
        {
            while (!done)
            {
                evalWSMAN();

                Thread.Sleep(timeFrame);
            }
        }

        private void evalWSMAN()
        {
            if (_method == MethodToExecute.GetSystemPowerState)
                getSystemPowerState();
            else if (_method == MethodToExecute.GeneralSettings)
                generalSettings();
        }
        private void generalSettings()
        {
            try
            {
                CimReference objRef = AssociationTraversalTypedUtils.DiscoverManagedHost(wsmanClient);
                AMT_GeneralSettings a = new AMT_GeneralSettings(wsmanClient);
                a.Get();

                if (a.InstanceID == "Intel(r) AMT: General Settings")
                {
                    if( null != WSManSuccessEvent)
                        WSManSuccessEvent();

                    status = true;                    
                }
                else
                {
                    if (null != WSManFailureEvent)
                        WSManFailureEvent();
                    status = false;
                }
            }
            catch (Exception exp)
            {
                String x = exp.Message;
                if (exp.Message.Contains("Thread was being aborted."))
                    return;
                //else
                if( null != WSManFailureEvent)
                    WSManFailureEvent();
                status = false;
            }

        }
        private void getSystemPowerState()
        {
            try
            {
                CIM_AssociatedPowerManagementService associatedPowerManagement =
                                            GetCurrentPowerState(wsmanClient);
                PowerState currentPowerState = (PowerState)associatedPowerManagement.PowerState;
                switch (currentPowerState)
                {
                    case PowerState.On:
                    case PowerState.LightSleep:
                    case PowerState.DeepSleep:
                    case PowerState.Hibernate:
                    case PowerState.SoftOff:
                    case PowerState.SoftPowerCycle:
                    case PowerState.MasterBusReset:
                        if( null != WSManFailureEvent)
                            WSManFailureEvent();
                        status = false;
                        done = true;                        
                        break;
                    default:
                        if( null != WSManFailureEvent)
                            WSManFailureEvent();
                        status = false;
                        done = true;                        
                        break;
                }
            }
            catch (Exception)
            {
                if( null != WSManFailureEvent)
                    WSManFailureEvent();

                status = false;
                done = true;
            }
        }
        private CIM_AssociatedPowerManagementService GetCurrentPowerState(IWSManClient wsmanClient)
        {
            CimReference objRef = AssociationTraversalTypedUtils.DiscoverManagedHost(wsmanClient);

            CIM_AssociatedPowerManagementService associatedPowerManagement = (CIM_AssociatedPowerManagementService)
                                    AssociationTraversalTypedUtils.GetAssociation(wsmanClient,
                                                                                 objRef,
                                                                                 typeof(CIM_AssociatedPowerManagementService));

            return associatedPowerManagement;
        }
    }
}
