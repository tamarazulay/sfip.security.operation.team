using DataModelTestController;
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading.Tasks;

namespace FwHeciClientReplayFuzzer
{
    class DmtcEnabledMutator : ImsgMutator
    {
        protected string xml_filename = null;
        protected string xml_data;
        protected int max_index;
        protected DMTestController[] test_controllers = new DMTestController[10];
        protected string dm_name = null;
        protected int dmtc_seed;
        protected uint jumpto;
        protected uint part_count;
        public DmtcEnabledMutator(string xml_filename = null, string dm_name =  "TheDataModel" , int dmtc_seed = -1, uint jumpto = 0, uint part_count = 0)
        {
            this.xml_filename = xml_filename;
            this.max_index = -1;
            this.dm_name = dm_name;
            this.jumpto = jumpto;
            this.part_count = part_count;
            if (-1 == dmtc_seed)
            {
                this.dmtc_seed = DateTime.Now.Ticks.GetHashCode();
            }
            this.dmtc_seed = dmtc_seed;
            
        }

        public byte[] Mutate(byte[] data, int ind = 0)
        {
            if (this.test_controllers.Length <= ind)
            {
                System.Array.Resize(ref this.test_controllers, ind + 1);
            }

            if (null == this.test_controllers[ind])
            {
                this.test_controllers[ind] = InitDmtc(data);
                uint skip_to_test = this.jumpto / this.part_count;
                if (ind < this.jumpto % this.part_count)
                {
                    skip_to_test++;
                }
                this.test_controllers[ind].SkipTo(skip_to_test);
                this.test_controllers[ind].popTestCase(); // Skip original test
            }
            var test_case = this.test_controllers[ind].popTestCase();
            if (null == test_case)
            {
                // no more test cases
                return null;
            }
            return this.test_controllers[ind].GetSerializedData(test_case);

            
        }

        DMTestController InitDmtc(byte[] data)
        {
            DMTestController dmtc = null;
            if (null != this.xml_data)
            {
                dmtc = new DMTestController(this.xml_filename, this.dm_name, BufferToCrack: data, Strategy: DMTestController.TestStrategy.Random, Seed:this.dmtc_seed);
            }
            else
            {
                dmtc = new DMTestController(FuzzingType: DMTestController.FuzzingType.Binary, BufferToCrack: data, Strategy: DMTestController.TestStrategy.Random, Seed: this.dmtc_seed); 
            }
            return dmtc;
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
