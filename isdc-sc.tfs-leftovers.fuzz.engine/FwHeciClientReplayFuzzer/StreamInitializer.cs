using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using System.IO;

namespace FwHeciClientReplayFuzzer
{
    class StreamInitializer
    {
        public byte [][] stream;
        public StreamInitializer(string stream_file)
        {
            StreamReader sr = new StreamReader(stream_file);
            string[] stringSeparators = new string[] { "__STREAM__" };
            string data = sr.ReadToEnd();
            string[] stream_parts = data.Split(stringSeparators, StringSplitOptions.RemoveEmptyEntries);
            this.stream =  new byte[stream_parts.Length][];
            /* split generates empty streams between parts*/
            for (int i = 0; i< stream_parts.Length; i+=1)
            {
                this.stream[i] = new byte[stream_parts[i].Length];
                System.Buffer.BlockCopy(Encoding.ASCII.GetBytes(stream_parts[i]), 0, this.stream[i], 0, this.stream[i].Length);
            }



        }
    }
}
