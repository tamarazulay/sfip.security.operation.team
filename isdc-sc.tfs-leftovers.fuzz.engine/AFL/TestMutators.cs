using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;

namespace AFL
{
    public static class TestMutation
    {
        private static int FuzzFactor = 10; //taken from his slides

        private static List<string> OverflowStringTests = new List<string>();

        private static Random rnd = new Random((int)DateTime.Now.Ticks);
        static public byte[] ProxyFuzzMutate(byte[] buffer)
        {
            byte[] data = buffer;
            if (OverflowStringTests.Count == 0)
                initOverflowStringTests();

            int mutationType = rnd.Next(0, 2);

            switch (mutationType)
            {
                case 0:
                    data = GetBitFlippingTest(data);
                    break;
                case 1:
                    data = GetBofInjectionTest(data);
                    break;
            }

            return data;
        }
        static private void initOverflowStringTests()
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
            OverflowStringTests.Add(RepeatString("%x", 1024));
            OverflowStringTests.Add(RepeatString("%n", 1025));
            //OverflowStringTests.Add(RepeatString("%s", 2048));
            OverflowStringTests.Add(RepeatString("%s%n%x%d", 5000));
            //OverflowStringTests.Add(RepeatString("%s", 30000));
            //OverflowStringTests.Add(RepeatString("%s", 40000));
            OverflowStringTests.Add("%.1024d");
            OverflowStringTests.Add("%.4096d");
            OverflowStringTests.Add("%.8200d");
            OverflowStringTests.Add("%99999999999s");
            OverflowStringTests.Add("%.2048d");
            OverflowStringTests.Add("%.4096d");
            OverflowStringTests.Add("%.8200d");
            OverflowStringTests.Add("%99999999999s");
            //OverflowStringTests.Add("%99999999999d");
            OverflowStringTests.Add("%99999999999x");
            //OverflowStringTests.Add("%99999999999n");
            OverflowStringTests.Add(RepeatString("%99999999999s", 1000));
            OverflowStringTests.Add(RepeatString("%99999999999d", 1000));
            //OverflowStringTests.Add(RepeatString("%99999999999x", 1000));
            //OverflowStringTests.Add(RepeatString("%99999999999n", 1000));
            OverflowStringTests.Add(RepeatString("%08x", 1000));
            OverflowStringTests.Add(RepeatString("%%20s", 1000));
            OverflowStringTests.Add(RepeatString("%%20x", 1000));
            OverflowStringTests.Add(RepeatString("%%20n", 1000));
            OverflowStringTests.Add(RepeatString("%%20d", 1000));
            OverflowStringTests.Add("%#0123456x%08x%x%s%p%n%d%o%u%c%h%l%q%j%z%Z%t%i%e%g%f%a%C%S%08x%%#0123456x%%x%%s%%p%%n%%d%%o%%u%%c%%h%%l%%q%%j%%z%%Z%%t%%i%%e%%g%%f%%a%%C%%S%%08x");
        }
        static private int MIN(int x, int y)
        {
            if (x < y)
                return x;

            return y;
        }
        static private string RepeatString(string Value, uint Amount = 1)
        {
            string newValue = Value;

            for (int i = 0; i < Amount; i++)
            {
                newValue += Value;
            }

            return newValue;
        }

        static private byte[] GetBitFlippingTest(byte[] buffer)
        {
            byte[] data = buffer;
            float range = data.Length / FuzzFactor;
            double flat = Math.Ceiling(range);

            int num_of_writes = rnd.Next((int)flat) + 1;

            for (int i = 0; i < num_of_writes; i++)
            {
                var byteVal = rnd.Next(256);
                var rndOffset = rnd.Next(data.Length);

                data[rndOffset] = (byte)byteVal;
            }

            return data;
        }
        static private byte[] GetBofInjectionTest(byte[] buffer)
        {
            byte[] data = buffer;

            int len = data.Length;
            int offsetCut = rnd.Next(1, MIN(OverflowStringTests.Count, len));

            byte[] newData = new byte[data.Length + OverflowStringTests[offsetCut].Length];

            //copy the pre-data
            System.Array.Copy(data, 0, newData, 0, offsetCut);

            //copy the string buffer in the middel
            System.Array.Copy(System.Text.ASCIIEncoding.ASCII.GetBytes(OverflowStringTests[offsetCut]), 0, newData, offsetCut, OverflowStringTests[offsetCut].Length);

            //paste the rest of data
            System.Array.Copy(data, offsetCut + 1, newData, (offsetCut + 1 + OverflowStringTests[offsetCut].Length), data.Length - offsetCut - 1);

            return newData;
        }
    }
}
