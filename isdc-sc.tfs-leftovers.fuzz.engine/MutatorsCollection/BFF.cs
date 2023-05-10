using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;

namespace MutatorsCollection
{
    /*
    /// CERT Basic Fuzzing Framework
    /// CERT Basic Fuzzing Framework (BFF) made its debut on Valentine's Day at the 2011 CERT Vendor Meeting in San Francisco.
    /// http://www.cert.org/vulnerability-analysis/tools/bff.cfm
    */
    [Peach.Core.Mutator("BFFMutator")]
    public class BFF : Peach.Core.Mutator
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
