using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;

namespace MonitorUtils
{
    interface IMonitor
    {
        bool getCurrentStatus();
        void runMonitor();
        void stopMonitor();
    }
}
