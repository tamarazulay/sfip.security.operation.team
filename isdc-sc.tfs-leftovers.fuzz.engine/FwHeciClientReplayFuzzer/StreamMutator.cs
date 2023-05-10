using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;

namespace FwHeciClientReplayFuzzer
{

    class StreamMutator
    {
        protected int curr_fuzzed;
        protected int count_stream_parts;
        protected byte[][] orignal_stream;
        protected int attempts;
        protected int attempts_per_stream;
        protected int[] attempts_left_for_stream;
        protected int advance;
        protected bool done;
        protected bool nostop = false;
        protected ImsgMutator msgMutator;


        public StreamMutator(byte[][] stream, ImsgMutator msgMutator, int attempts = 10000, bool reverse = true, uint jumpto = 0)
        {

            this.count_stream_parts = stream.GetLength(0);
            this.orignal_stream = FwHeciClientReplayFuzzer.Utils.deepCopy2db(stream);
            this.attempts = attempts;
            this.attempts_per_stream = (int)this.attempts / this.count_stream_parts;
            this.attempts_left_for_stream = new int[count_stream_parts];
            this.msgMutator = msgMutator;
            this.done = false;


            if (attempts == -1)
            {
                this.nostop = true;
                attempts_per_stream = 1;
            }

            for (int i = 0; i < this.count_stream_parts; i += 1)
            {
                this.attempts_left_for_stream[i] = attempts_per_stream;
            }
           

            this.advance = 1;
            this.curr_fuzzed = 0 + (int)(jumpto % this.count_stream_parts);
            if (reverse)
            {


                this.curr_fuzzed = this.count_stream_parts - 1 - (int)(jumpto % this.count_stream_parts); ;
                this.advance = -1;
            }


        }

        public int getCurrFuzzed()
        {
            return this.curr_fuzzed;
        }
        public byte[][] GetNextStream()
        {
            if (this.done)
                return null;
            byte[][] res = FwHeciClientReplayFuzzer.Utils.deepCopy2db(orignal_stream);
            for (int i = 0; i < this.count_stream_parts; i += 1)
            {
                if (i == this.curr_fuzzed)
                {
                    res[i] = fuzzCurrMsg(res[i], i);
                    if (res[i] == null)
                    {
                        return null;
                    }

                }
                else
                {
                    res[i] = fuzzNonCurrMsg(res[i], i);
                    if (res[i] == null)
                    {
                        return null;
                    }
                }

            }

            if (!this.nostop)
            {
                this.attempts_left_for_stream[curr_fuzzed] -= 1;
            }
            
            this.curr_fuzzed +=  1 * advance;
            if (-1 == this.curr_fuzzed)
            {
                this.curr_fuzzed = this.count_stream_parts - 1;
            }
            else if (this.count_stream_parts == this.curr_fuzzed)
            {
                this.curr_fuzzed = 0;
            }

            if (0 == this.attempts_left_for_stream[curr_fuzzed])
            {
                this.done = true;
                return null;
            }


            return res;
        }

        protected byte[] fuzzCurrMsg(/*in out, modified*/byte[] msg, int i)
        {
            return this.msgMutator.Mutate(msg, i);
        }

        protected byte[] fuzzNonCurrMsg(byte[] msg, int i)
        {
            return msg;
        }

    }
}
