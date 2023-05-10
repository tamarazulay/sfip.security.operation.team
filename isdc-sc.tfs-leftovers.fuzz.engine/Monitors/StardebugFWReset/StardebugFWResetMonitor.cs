using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using Publishers;

namespace MonitorUtils
{
    public class StardebugFWResetMonitor : IMonitor
    {
        ProcessLauncher p;
        string filedump, meRstCounter;
        int meRstCounterValue = 0;
        string _fullPath;

        public StardebugFWResetMonitor(string StarDebugfullPath, string luaFile)
        {
            _fullPath = StarDebugfullPath;
            p = new ProcessLauncher(StarDebugfullPath, luaFile, true);
        }

        public bool getCurrentStatus()
        {
            int temp;
            p.open();
            filedump = System.IO.File.ReadAllText( _fullPath.Substring(0, _fullPath.LastIndexOf("\\")) + "\\FWSTS.txt");
            Console.Write("String of FWSTS is " + filedump);
            Int32.TryParse(filedump, System.Globalization.NumberStyles.HexNumber, null, out temp);
            temp = (temp & 0xF00000) >> 20;
            Console.WriteLine("ME reset counter is " + temp);
            if (temp != meRstCounterValue)
            {
                meRstCounterValue = temp;
                return false;
            }

            return true;
        }

        public void runMonitor()
        {
            throw new NotImplementedException();
        }

        public void stopMonitor()
        {
            throw new NotImplementedException();
        }
    }
}
