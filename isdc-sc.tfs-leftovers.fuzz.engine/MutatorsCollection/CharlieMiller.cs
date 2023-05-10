using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using Peach.Core.Dom;
using DataModelTestController;
using Peach.Core;

namespace MutatorsCollection
{
    /*
    /// Based on Charlie Miller fuzzer from his talk Babysitting on army of monkeys
    */
    [Peach.Core.Mutator("CharlieMillerMutator")]
    public class CharlieMiller:Peach.Core.Mutator
    {
        int iterationFactor = 250;
        int FuzzFactor = 10; //taken from his slides
        int MaxCount;
        int _count;



        public CharlieMiller(DataElement obj)
        {
            name = "CharlieMillerMutator";
            _count = 0;

            

            float range = ((obj.CalcLengthBits()/8)* iterationFactor)/ FuzzFactor;
            double flat = Math.Ceiling(range);

            MaxCount = (int)flat;
        }


        public override int count
        {
            get { return MaxCount; }
        }

        public override uint mutation
        {
            get
            {
                return (uint)_count;
            }
            set
            {
                _count = (int)value;
            }
        }

        // SUPPORTED
        //
        public new static bool supportedDataElement(DataElement obj)
        {
          //  if (obj is DataModel && obj.isMutable)
          //      return true;

            return false;
        }

        public override void sequentialMutation(Peach.Core.Dom.DataElement obj)
        {
            randomMutation(obj);
        }

        public override void randomMutation(Peach.Core.Dom.DataElement obj)
        {
            byte[] data = DMUtils.GetSerializedData(obj);

            float range = data.Length / FuzzFactor;
            double flat = Math.Ceiling(range);

            int num_of_writes = context.Random.Next((int)flat) + 1;

            for (int i = 0; i < num_of_writes; i++)
            {
                var byteVal = context.Random.Next(256);
                var rndOffset = context.Random.Next(data.Length);

                data[rndOffset] = (byte)byteVal;
            }

            obj.MutatedValue = new Variant(data);
            obj.mutationFlags = MutateOverride.Default;
            obj.mutationFlags |= MutateOverride.TypeTransform;
        }
    }
}
