using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using PublisherUtils;
using System.Diagnostics;

namespace Publishers
{
    public class ProcessLauncher:IPublisher
    {
        string _executablePath, _cmdArg;
        bool _wait;

        Process proc;

        public ProcessLauncher(string executablePath, string cmdArg,bool waitForExit)
        {
            _executablePath = executablePath;
            _cmdArg = cmdArg;
            _wait = waitForExit;
        }

        #region IPublisher Members

        public void open()
        {
            proc = new Process();
            proc.StartInfo.FileName = _executablePath;
            proc.StartInfo.Arguments = _cmdArg;
            proc.StartInfo.UseShellExecute = false;
            proc.StartInfo.WorkingDirectory = _executablePath.Substring(0, _executablePath.LastIndexOf("\\"));
            proc.Start();

            if (_wait)
            {
                proc.WaitForExit();
            }
        }

        public void close()
        {
            if (proc != null && !proc.HasExited)
            {
                proc.Kill();
            }
        }

        public void output(byte[] data)
        {
            throw new NotImplementedException();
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

        #endregion
    }
}
