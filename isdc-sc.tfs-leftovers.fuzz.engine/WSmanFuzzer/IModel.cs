using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;

namespace WSmanFuzzer
{
    interface IModel
    {
        string WebServiceCall(byte[] request);
    }
}
