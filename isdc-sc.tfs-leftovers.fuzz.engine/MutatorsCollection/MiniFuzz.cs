using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;

namespace MutatorsCollection
{
    /*
    /// MiniFuzz - Microsoft
    /// MiniFuzz is a File Fuzzer for a basic testing tool designed to help detect code flaws that may expose security vulnerabilities in file-handling code.
    /// http://technet.microsoft.com/en-us/video/minifuzz-overview-and-demo.aspx
    */
    [Peach.Core.Mutator("MiniFuzzMutator")]
    public class MiniFuzz : Peach.Core.Mutator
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
