using DataModelTestController;
using Peach.Core.Dom;
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using System.Windows.Input;

namespace WSmanFuzzer
{
    interface IViewModel
    {
        string Response { get; }
        string FuzzedFileName { get; }
        byte[] Request { get; }
        ulong TestIndex { get; }
        ulong TotalTestCount { get; }
        DataModel UnFuzzed { get; }
        DataModel Test { get; }
        List<DMTestController.Elem_And_Mutator> ElementByMutator { get; }
        bool PopTestCase();
        string Run();
        void SetTestToUnFuzzed();
        int CheckRequest();
        void ReplaceByElemName(string elementName, string replacement);
        string GetResponseElementName(string elementName);
        void SkipTo(ulong testNum);
        void reset(int help = -1);

    }
}
