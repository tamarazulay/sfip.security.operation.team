using DataModelTestController;
using Peach.Core.Dom;
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using System.Windows.Input;

namespace DigestHttpFuzzer
{
    interface IViewModel
    {
        string Response { get; }
        string FuzzedFileName { get; }
        byte[] Request { get; }
        //byte[] UnFuzzed { get; }
        ulong TestIndex { get; }
        bool PopTestCase();
        string Run();
        void SetTestToUnFuzzed();
    }
}
