using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using System.IO;
using System.Configuration;

namespace AFL
{
    class CLIHeciPublisher
    {
        //{fbf6fcf1-96cf-4e2e-a6a6-1bab8cbe36b1}
        //static public readonly Guid PAVP_GUID = new Guid(0xfbf6fcf1, 0x96cf, 0x4e2e, 0xa6, 0xa6, 0x1b, 0xab, 0x8c, 0xbe, 0x36, 0xb1);

        //MTU SIZE: 15340

        const string format = @"# Get FW Update Script 
# 19-Nov-2012
# Copyright(R) 2012 Intel Corp.

# Open FullClient Client
OPEN {0}


# Write - Get Version Message
WRITE {1}

# Read up to 0x2800 Bytes - 10KB
READ {2}

# Close Handle
CLOSE";

        string Guid;
        uint ClientMtuSize;
        byte[] returnDataFromFW;
        public CLIHeciPublisher(string Guid, uint ClientMtuSize)
        {
            this.Guid = Guid;
            this.ClientMtuSize = ClientMtuSize;
        }

        private string ByteArrayTostring(byte[] arr)
        {
            StringBuilder sb = new StringBuilder(arr.Length * 3);
            foreach (var item in arr)
            {
                sb.AppendFormat("{0:x2} ", item);
            }
            return sb.ToString().Substring(0, sb.Length-1) ;
        }

        public void output(byte[] Command)
        {
            string folder_path = @".\Dependencies\ConnectClientsNg";
            string str = string.Format(format, Guid, ByteArrayTostring(Command), ClientMtuSize.ToString("X"));
            string heciCmdPath = Path.Combine(@".\Dependencies\ConnectClientsNg", "heci_publisher_out.mei");
            File.WriteAllText(heciCmdPath, str);
            //
            try
            {
                System.Diagnostics.Process proc = new System.Diagnostics.Process();
                proc.StartInfo.FileName = @"cmd.exe";
                proc.StartInfo.Arguments = @"/c  ConnectClientsNg.exe @heci_publisher_out.mei > temp.txt";
                proc.StartInfo.WorkingDirectory = folder_path;
                proc.StartInfo.LoadUserProfile = true;
                proc.StartInfo.WindowStyle = System.Diagnostics.ProcessWindowStyle.Hidden;
                proc.Start();
                proc.WaitForExit();
            }
            catch
            {
                throw new Exception("faild get data from heci");
            }

            // file parsing
            string tmp = File.ReadLines(Path.Combine(folder_path, "temp.txt")).Skip(12).Take(1).First();
            tmp = tmp.Replace(" ", "");
            int size = (tmp.Length / 2);
            byte[] getBitMap = new byte[size];
            for (int i = 0; i < size; i+=2)
            {
                getBitMap[i] = byte.Parse(tmp.Substring(i, 2), System.Globalization.NumberStyles.HexNumber, System.Globalization.CultureInfo.InvariantCulture);
            }
            returnDataFromFW = getBitMap;
        }

        public byte[] input()
        {
            return returnDataFromFW;
        }

    }
}
