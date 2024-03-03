
//
// Copyright (c) Michael Eddington
//
// Permission is hereby granted, free of charge, to any person obtaining a copy 
// of this software and associated documentation files (the "Software"), to deal
// in the Software without restriction, including without limitation the rights 
// to use, copy, modify, merge, publish, distribute, sublicense, and/or sell 
// copies of the Software, and to permit persons to whom the Software is 
// furnished to do so, subject to the following conditions:
//
// The above copyright notice and this permission notice shall be included in	
// all copies or substantial portions of the Software.
//
// THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR 
// IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, 
// FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE 
// AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER 
// LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
// OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
// SOFTWARE.
//

// Authors:
//   Michael Eddington (mike@dejavusecurity.com)

// $Id$

using System;
using System.Collections.Generic;
using System.Text;
using System.IO;
using Peach.Core.Dom;
using Peach.Core.IO;
using NLog;

namespace Peach.Core.Mutators
{
    [Mutator("BlobBitFlipper7PercentMutator")]
    [Description("Flip a % of total bits in a blob. Default is 20%.")]
    //[Hint("BlobBitFlipper7PercentMutator", "Gets N by checking node for hint, or returns default (20).")]
    public class BlobBitFlipper7PercentMutator : Mutator
    {
        // members
        //
        int countMax;
        uint current;
        long length;

        // CTOR
        //
        public BlobBitFlipper7PercentMutator(DataElement obj)
        {
            current = 0;

            length = obj.Value.LengthBits;
            name = "BlobBitFlipper7PercentMutator";
            //according to Coupon collector's problem - statistical number of option to cover all buffer option is n*log(n)
            countMax = 500000;

        }

        // MUTATION
        //
        public override uint mutation
        {
            get { return current; }
            set { current = value; }
        }

        // COUNT
        //
        public override int count
        {
            get { return countMax; }
        }

        // SUPPORTED
        //
        public new static bool supportedDataElement(DataElement obj)
        {
            if (obj.isMutable && !(obj is Flags) && !(obj is DataModel) && !(obj is Block) && !(obj is Peach.Core.Dom.Array))
                //maybe need !(obj is Flag)
                return true;
            return false;
        }

        // SEQUENTIAL_MUTATION
        //
        public override void sequentialMutation(DataElement obj)
        {
            // Only called via the Sequential mutation strategy, which should always have a consistent seed

            randomMutation(obj);
        }

        // RANDOM_MUTAION
        //
        public override void randomMutation(DataElement obj)
        {
            try
            {

                var data = obj.Value;

                if (data.Length == 0)
                    return;

                // pick a random bit

                int bitsToModify = ((int)(data.LengthBits * 0.07)); // 7% of total bits
                //make sure if the 7% of length is equal to 0 (due to int ranoud down) we get atlist one bit to modify
                bitsToModify = bitsToModify == 0 ? 1 : bitsToModify;

                for (int i = 0; i < bitsToModify; i++)
                {
                    long bit = context.Random.Next(data.LengthBits);
                    // seek, read, rewind
                    data.SeekBits(bit, SeekOrigin.Begin);
                    var value = data.ReadBit();
                    data.SeekBits(bit, SeekOrigin.Begin);

                    // flip
                    if (value == 0)
                        data.WriteBit(1);
                    else
                        data.WriteBit(0);

                    data.Seek(0, SeekOrigin.Begin);
                }

                obj.MutatedValue = new Variant(data);
                obj.mutationFlags = MutateOverride.Default;
                obj.mutationFlags |= MutateOverride.TypeTransform;
            }
            catch (Exception err)
            {
                Console.WriteLine($" obj = {obj} \n obj.parent= {obj.parent} obj.name = {obj.name} \n obj.type {obj.elementType} \n obj.Value.ToString() = {obj.Value.ToString()}");
                Console.WriteLine($"err = {err}");
            }

        }


    }
}
// end
