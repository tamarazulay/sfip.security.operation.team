using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;

namespace FwHeciClientReplayFuzzer
{
    interface ImsgMutator
    {
        byte[] Mutate(byte[] data, int ind = -1);
    }
}
