using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;

namespace MutatorsCollection
{
    /*
    /// IOCTL Fuzzer is a tool designed to automate the task of searching vulnerabilities in Windows kernel drivers by performing fuzz tests on them.
    /// https://code.google.com/p/ioctlfuzzer/
    ///
    */
    [Peach.Core.Mutator("IOCTLFuzzerMutator")]
    public class IOCTLFuzzer : Peach.Core.Mutator
    {
        public override int count
        {
            get { throw new NotImplementedException(); }
        }

        public override uint mutation
        {
            get
            {
                throw new NotImplementedException();
            }
            set
            {
                throw new NotImplementedException();
            }
        }

        public override void sequentialMutation(Peach.Core.Dom.DataElement obj)
        {
            throw new NotImplementedException();
        }

        public override void randomMutation(Peach.Core.Dom.DataElement obj)
        {
            throw new NotImplementedException();
        }
    }
}
