using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;

namespace FwHeciClientReplayFuzzer
{
    class DefaultBitFlipMutator : ImsgMutator
    {
        private float occurence;
        static Random random = new Random();
        public DefaultBitFlipMutator(float occurence = (float)0.03)
        {
            this.occurence = occurence;
        }

        public byte[] Mutate(byte[] data, int ind = -1)
        {
            //double res = Math.Abs((2 * DefaultBitFlipMutator.random.NextDouble()));
            //Console.WriteLine("count flips {0}  ", res);
            int count_flips = (int)(Math.Abs((2 * DefaultBitFlipMutator.random.NextDouble())) * (double)data.Length * occurence);// (int)(2 * (DefaultBitFlipMutator.NextUniformRandomFloat()) * occurence);
            //Console.WriteLine("count flips {0} ", count_flips);
            

            for (int i = 0; i< count_flips;++i)
            {
                int byteloc = (int)(random.NextDouble() * 100.0) % data.Length;
                int bitloc = (int)((random.NextDouble()) * 100.0) % 8;
                data[byteloc] = (byte) (data[byteloc] ^ 1<<bitloc);
                //Console.WriteLine("flip {0} {1}", byteloc, bitloc);
            }
            return data;
        }

        /*
        static float NextUniformRandomFloat()
        {
            double mantissa = (DefaultBitFlipMutator.random.NextDouble() * 2.0) - 1.0;
            double exponent = Math.Pow(2.0, DefaultBitFlipMutator.random.Next(-126, 128));
            return (float)Math.Abs(mantissa * exponent);
        }
         */
    }
}
