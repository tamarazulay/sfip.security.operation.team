using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;

namespace FwHeciClientReplayFuzzer
{

    class Utils
    {
        public static byte[][] deepCopy2db (byte[][] orig)
        {
            return orig.Select(a => a.ToArray()).ToArray();
        }
        
    }
}
