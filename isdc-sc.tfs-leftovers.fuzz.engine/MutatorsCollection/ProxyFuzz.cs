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
    /// ProxyFuzze - By Rodrigo Marcos - http://www.secforce.co.uk
    /// ProxyFuzz is a man-in-the-middle non-deterministic network fuzzer written in Python. ProxyFuzz randomly changes (fuzzes) contents on the network traffic. 
    /// It supports TCP and UDP protocols and can also be configured to fuzz only one side of the communication. 
    /// ProxyFuzz is protocol agnostic so it can randomly fuzz any network communication.
    /// http://www.secforce.com/media/tools/proxyfuzz.py.txt
    */
    [Peach.Core.Mutator("ProxyFuzzMutator")]
    public class ProxyFuzz : Peach.Core.Mutator
    {
        private List<string> OverflowStringTests = new List<string>();

        private uint stringOFMaxCount;
        private uint CurrentStringOFIndex=0;

        private uint bitFlippingMaxCount;
        private uint CurrentbitFlippingIndex = 0;

        private uint BofInjectioMaxCount;
        private uint CurrentBofInjectioIndex = 0;

        private uint _count=0;

        public ProxyFuzz(DataElement obj)
        {
            initOverflowStringTests();
            stringOFMaxCount = (uint)OverflowStringTests.Count;
            
            float range = (((float)obj.CalcLengthBits()/8)* 7)/ 250;
            double flat = Math.Ceiling(range);

            bitFlippingMaxCount = BofInjectioMaxCount = (uint)flat;


            _count = (uint)(bitFlippingMaxCount + BofInjectioMaxCount + stringOFMaxCount);          
        }

        // SUPPORTED
        //
        public new static bool supportedDataElement(DataElement obj)
        {
            if (obj is DataModel && obj.isMutable)
                return true;

            return false;
        }

        public override int count
        {
            get { return (int)_count; }
        }

        public override uint mutation
        {
            get
            {
                return (uint)(CurrentbitFlippingIndex + CurrentBofInjectioIndex + CurrentStringOFIndex); ;
            }
            set
            {
                //doesn't do anything
                uint tmp = value;
            }
        }

        public override void sequentialMutation(Peach.Core.Dom.DataElement obj)
        {
            byte[] data = DMUtils.GetSerializedData(obj);

            if (stringOFMaxCount <= CurrentStringOFIndex)
            {
                if (BofInjectioMaxCount <= CurrentBofInjectioIndex )
                {
                    data = GetBofInjectionTest(data);
                    CurrentBofInjectioIndex++;
                }
                else// (bitFlippingMaxCount <= CurrentbitFlippingIndex)
                {
                    data = GetBitFlippingTest(data);
                    CurrentbitFlippingIndex++;
                }

                obj.MutatedValue = new Variant(data);
            }
            else
            {
                obj.MutatedValue = new Variant(System.Text.ASCIIEncoding.ASCII.GetBytes(OverflowStringTests[(int)CurrentStringOFIndex]));
                CurrentStringOFIndex++;
            }

            obj.mutationFlags = MutateOverride.Default;
            obj.mutationFlags |= MutateOverride.TypeTransform;
        }

        public override void randomMutation(Peach.Core.Dom.DataElement obj)
        {
            if (stringOFMaxCount <= CurrentStringOFIndex)
            {
                byte[] data = DMUtils.GetSerializedData(obj);
                int mutationType = context.Random.Next(0, 2);

                switch (mutationType)
                {
                    case 0:
                        data = GetBitFlippingTest(data);
                        break;
                    case 1:
                        data = GetBofInjectionTest(data);
                        break;
                    default:
                        throw new Exception("This shouldn't have happened!! ProxyFuzz random more than 2?!");
                }

                obj.MutatedValue = new Variant(data);
            }
            else
            {
                obj.MutatedValue = new Variant(System.Text.ASCIIEncoding.ASCII.GetBytes(OverflowStringTests[(int)CurrentStringOFIndex]));
                CurrentStringOFIndex++;
            }

            obj.mutationFlags = MutateOverride.Default;
            obj.mutationFlags |= MutateOverride.TypeTransform;
        }

        private void initOverflowStringTests()
        {
            OverflowStringTests.Add(RepeatString("A", 255));
            OverflowStringTests.Add(RepeatString("A", 256));
            OverflowStringTests.Add(RepeatString("A", 420));
            OverflowStringTests.Add(RepeatString("A", 511));
            OverflowStringTests.Add(RepeatString("A", 512));
            OverflowStringTests.Add(RepeatString("A", 1023));
            OverflowStringTests.Add(RepeatString("A", 1024));
            OverflowStringTests.Add(RepeatString("A", 2047));
            OverflowStringTests.Add(RepeatString("A", 2048));
            OverflowStringTests.Add(RepeatString("A", 4096));
            OverflowStringTests.Add(RepeatString("A", 4097));
            //OverflowStringTests.Add(RepeatString("A", 5000));
            //OverflowStringTests.Add(RepeatString("A", 10000));
            //OverflowStringTests.Add(RepeatString("A", 20000));
            //OverflowStringTests.Add(RepeatString("A", 32762));
            //OverflowStringTests.Add(RepeatString("A", 32763));
            //OverflowStringTests.Add(RepeatString("A", 32764));
            //OverflowStringTests.Add(RepeatString("A", 32765));
            //OverflowStringTests.Add(RepeatString("A", 32766));
            //OverflowStringTests.Add(RepeatString("A", 32767));
            //OverflowStringTests.Add(RepeatString("A", 32768));
            //OverflowStringTests.Add(RepeatString("A", 65534));
            //OverflowStringTests.Add(RepeatString("A", 65535));
            //OverflowStringTests.Add(RepeatString("A", 65536));
            //OverflowStringTests.Add(RepeatString("A", 65536));
            //OverflowStringTests.Add(RepeatString("%x", 1024));
            //OverflowStringTests.Add(RepeatString("%n", 1025));
            //OverflowStringTests.Add(RepeatString("%s", 2048));
            //OverflowStringTests.Add(RepeatString("%s%n%x%d", 5000));
            //OverflowStringTests.Add(RepeatString("%s", 30000));
            //OverflowStringTests.Add(RepeatString("%s", 40000));
            //OverflowStringTests.Add("%.1024d");
            //OverflowStringTests.Add("%.4096d");
            //OverflowStringTests.Add("%.8200d");
            //OverflowStringTests.Add("%99999999999s");
            //OverflowStringTests.Add("%.2048d");
            //OverflowStringTests.Add("%.4096d");
            //OverflowStringTests.Add("%.8200d");
            //OverflowStringTests.Add("%99999999999s");
            //OverflowStringTests.Add("%99999999999d");
            //OverflowStringTests.Add("%99999999999x");
            //OverflowStringTests.Add("%99999999999n");
            //OverflowStringTests.Add(RepeatString("%99999999999s", 1000));
            //OverflowStringTests.Add(RepeatString("%99999999999d", 1000));
            //OverflowStringTests.Add(RepeatString("%99999999999x", 1000));
            //OverflowStringTests.Add(RepeatString("%99999999999n", 1000));
            //OverflowStringTests.Add(RepeatString("%08x", 1000));
            //OverflowStringTests.Add(RepeatString("%%20s", 1000));
            //OverflowStringTests.Add(RepeatString("%%20x", 1000));
            //OverflowStringTests.Add(RepeatString("%%20n", 1000));
            //OverflowStringTests.Add(RepeatString("%%20d", 1000));
            //OverflowStringTests.Add("%#0123456x%08x%x%s%p%n%d%o%u%c%h%l%q%j%z%Z%t%i%e%g%f%a%C%S%08x%%#0123456x%%x%%s%%p%%n%%d%%o%%u%%c%%h%%l%%q%%j%%z%%Z%%t%%i%%e%%g%%f%%a%%C%%S%%08x");
        }

        private byte[] GetBitFlippingTest(byte[] data)
        {
            int dataLen = data.Length;
            int amount = (int)((dataLen*7)/100);

            for (int i = 0; i < amount; i++)
            {
                var rndOffset = context.Random.Next(0, amount);
                data[rndOffset] = (byte)context.Random.Next(0, 256);
            }            

            return data;
        }

        private byte[] GetBofInjectionTest(byte[] data)
        {
            int len = data.Length;
            int offsetCut = context.Random.Next(1,  MIN(OverflowStringTests.Count,len));

            byte[] newData = new byte[data.Length + OverflowStringTests[offsetCut].Length];

            //copy the pre-data
            System.Array.Copy(data, 0, newData, 0, offsetCut);
            
            //copy the string buffer in the middel
            System.Array.Copy(System.Text.ASCIIEncoding.ASCII.GetBytes(OverflowStringTests[offsetCut]), 0, newData, offsetCut , OverflowStringTests[offsetCut].Length);

            //paste the rest of data
            System.Array.Copy(data, offsetCut + 1, newData, (offsetCut + 1 + OverflowStringTests[offsetCut].Length), data.Length - offsetCut-1);

            return newData;
        }
 
        private int MIN(int x, int y)
        {
            if(x < y)
                return x;
            
            return y;
        }

        private string RepeatString(string Value, uint Amount=1)
        {
            string newValue = Value;

            for (int i = 0; i < Amount; i++)
            {
                newValue += Value;
            }

            return newValue;
        }
    }
}

