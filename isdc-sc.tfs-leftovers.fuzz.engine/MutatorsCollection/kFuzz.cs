using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using Peach.Core.Dom;
using Peach.Core;

namespace MutatorsCollection
{
    /*
    ///Matthew Bergin - CORE Security 
    ///Uses built-in fuzzing mutators to generate data to be passed into a call to the target driver
    /// Built for personal education with Damn Vulnerable Windows Driver, turned into something useful
     */
    [Peach.Core.Mutator("kFuzzMutator")]
    public class kFuzz : Peach.Core.Mutator
    {

        int MaxCount;
        int _count;

        public kFuzz(DataElement obj)
        {
            name = "kFuzzMutator";
            _count = 0;

            //perform the same number of iterations as bytes. This completly arbitary decision was taken after much research
            float range = (obj.CalcLengthBits()/8);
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

        public new static bool supportedDataElement(DataElement obj)
        {
        if ((obj.isMutable) && (obj is Number || obj is Peach.Core.Dom.String))
            return true;

        return false;
        }

        public override void sequentialMutation(Peach.Core.Dom.DataElement obj)
        {
           randomMutation(obj);
        }

        public override void randomMutation(Peach.Core.Dom.DataElement obj)
        {
            obj.mutationFlags = MutateOverride.Default;


            if (obj is Number)
            {
                Number num = obj as Number;
                
                int newVal = 0;

                if (num.lengthAsBits < 32)
                {
                    newVal = context.Random.Next(0,0xFF) - context.Random.Next(0,0xFF) + (context.Random.Next(0, 1));
                }

                else

                {
                    newVal = 0;
                    var numBytes = context.Random.Next(0, 4);
                    for (int i = 0 ; i < numBytes ; ++i)
                    {
                        newVal  = newVal << 4 ;
                        newVal |= context.Random.Next(0, 0xFF);
                    }
                }
                obj.MutatedValue = new Variant((long)newVal);
            }
            
            else if (obj is Peach.Core.Dom.String)
            {
                var chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwzyz0.321654789!@#$%^&*()_+~?\"[]\\/>:{}<>)!0123456789";
                var random = new System.Random();
                var result = new string(
                    Enumerable.Repeat(chars, 8)
                              .Select(s => s[random.Next(s.Length)])
                              .ToArray());
                obj.MutatedValue = new Variant(result);
            }
            else
            { 
                throw new Exception();
            }
            return;
        }
    }
}
