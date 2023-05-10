using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using Peach.Core.Dom;
using DataModelTestController;

namespace MutatorsCollection
{
    /*
     * Luigi Auriemma CEO at ReVuln - http://revuln.com 
    /// Dumb mutation fuzzing facts 1) aluigifuzz found almost all my Shockwave, QuickTime, RealPlayer bugs reported to ZDI... while I was sleeping
    /// Dumb mutation fuzzing facts 2) MS12-020 (MS RDP) was found in less than one minute. I almost missed the BSOD+rebooting on the target PC :)
    /// Dumb mutation fuzzing facts 3) for 8/16/32bits int fields, < 20 fixed values per offset are enough to find the most common issues quickly
    /// Dumb mutation fuzzing facts 4) if you have a super cluster who cares about fact 3, but if you have a laptop/old desktop speed is a priority
    /// Dumb mutation fuzzing facts 5) I give you facts of old technology so you'll not disconnect to the Internet if you know those of current ones
    /// this is the dumb file mutation fuzzer I wrote in 2011 for my personal usage and was incredibly useful at that time.
    /// I have decided to release it because I no longer use it, read aluigifuzz.txt for additional information and examples.
    */
    [Peach.Core.Mutator("AluigiFuzzMutator")]
    public class AluigiFuzz : Peach.Core.Mutator
    {
        static int MaxCount;
        static UInt32 _testNum;
        static UInt32 _index;
        static Byte[] _data;
        static Byte[] _original_data;
        static uint _mode;
        static int _step;
        static bool _initialized = false;

        public AluigiFuzz(DataElement obj)
        {
            name = "AluigiFuzzMutator";
            _testNum = 0;
            _index = 0;

            //perform the same number of iterations as bytes. This completly arbitary decision was taken after much research
            float range = (obj.CalcLengthBits() / 8);
            double flat = Math.Ceiling(range);

            byte[] data = DMUtils.GetSerializedData(obj);
            init(0, ref data);

            //This needs to be changed and maintained as more modes and variations are added. calculated from one run on 4-byte aligned data
            //MaxCount = (int)Math.Ceiling((double)data.Length * 57506.75);
            //MaxCount = (data.Length) * 5000  + 1;
            MaxCount = 0;
            foreach(uint size in _gen_size)
            {
                MaxCount += (int)size;
            }


        }

        public override int count
        {
            get { return MaxCount; }
        }

        public override uint mutation
        {
            get
            {
                return (uint)_testNum;
            }
            set
            {
                uint sum = 0, i;
                uint tmp = (uint)value;
                if (tmp == _testNum || _testNum + 1 == tmp)
                {
                    _testNum = tmp;
                    return;
                }
                if(tmp < _testNum)
                {
                    return;
                    //throw new Exception("Can only increment test number. Can not decrement it!");
                }
                for(i=0; i<_gen_size.Length; i++)
                {
                    sum += _gen_size[i];
                    if(tmp <= sum)
                    {
                        sum -= _gen_size[i];
                        break;
                    }
                }
                try
                {
                    if (_mode == i)
                    {
                        while ((_index + sum) < tmp)
                        {
                            _gens[_mode].MoveNext();
                            _index++;
                        }

                    }
                    else
                    {
                        _mode = i;
                        _index = 0;// (UInt32)(tmp - sum);
                        while (sum + _index < tmp)
                        {
                            _gens[_mode].MoveNext();
                            _index++;
                        }
                    }
                    restore();
                    _testNum = tmp;
                }
                catch (IndexOutOfRangeException ex)
                {
                    restore();
                    //throw new Exception("Something went wrong when changing mutation test number\n");
                }
            }
        }

        public new static bool supportedDataElement(DataElement obj)
        {
            if (obj is DataModel && obj.isMutable)
                return true;

            return false;
        }

        private static Byte md(UInt32 mod, int size, bool swap_endianess = false)
        {
            for (int i = 0; i < size; ++i)
            {
                int ind = i;
                if (swap_endianess)
                {
                    ind = size - i - 1;
                }
                int modChange = (int)(_index / _data.Length);
                _data[(_index + ind)% _data.Length] = (Byte)((mod ^ modChange) & 0xFF);
                mod >>= 8;
            }
            return 0;
        }
        private static Byte pm(int iterations)
        {
            UInt32 MAGIC_SIZE = 16;
            UInt32 num = _index;
            Byte[] tmp = new Byte[16 + 1];
            for (int j = 0; j < iterations; ++j)
            {
                for (int x = 0; x < MAGIC_SIZE; ++x)
                {
                    num = (num * 0x343FD) + 0x269EC3;
                    num = (num >> 1) + 1;
                    tmp[x] = _data[num % MAGIC_SIZE];

                }
            }
            return 0;
        }

        //If function is changed MUST change the _gen_size accordingly!!!!!!
        private static IEnumerable<Byte> mode0Gen()
        {
            yield return md((UInt32)_data[_index%_data.Length] - 1, 1);
            yield return md((UInt32)_data[_index % _data.Length] + 1, 1);
            yield return md(0x01, 1);
            yield return md(0x04, 1);
            yield return md(0x10, 1);
            yield return md(0x20, 1);
            yield return md(0x40, 1);
            yield return md(0x7f, 1);
            yield return md(0x80, 1);
            yield return md(0xac, 1);
            yield return md(0xff, 1);
            yield return md(0x0000, 2);
            yield return md(0x4000, 2);
            yield return md(0x8000, 2);
            yield return md(0xffff, 2);
            yield return md(0x00000000, 4);
            yield return md(0xffffffff, 4);
            yield return md(0xffffff8f, 4);
            yield return md(0x73257325, 4);
            yield break;

        }

        //If function is changed MUST change the _gen_size accordingly!!!!!!
        private static IEnumerable<Byte> mode1Gen()
        {
            for (UInt32 j = 0; j <= 0xff; j++)
            {
                yield return md(j, 1);
            }
            yield break;

        }

        //If function is changed MUST change the _gen_size accordingly!!!!!!
        private static IEnumerable<Byte> mode2Gen()
        {
            for (UInt32 j = 1; j != 0; j <<= 1)
            {
                yield return md(j, 4);
            }
            yield break;

        }

        //If function is changed MUST change the _gen_size accordingly!!!!!!
        private static IEnumerable<Byte> mode3Gen()
        {
            for (UInt32 j = 1; j != 0; j <<= 1)
            {
                yield return md(j, 1, true);
            }
            yield break;
        }

        //If function is changed MUST change the _gen_size accordingly!!!!!!
        private static IEnumerable<Byte> mode4Gen()
        {
            for (UInt32 j = 0x0; j <= 0xffff; j++)
            {
                yield return md(j, 2, false);
            }
            yield break;
        }

        //If function is changed MUST change the _gen_size accordingly!!!!!!
        private static IEnumerable<Byte> mode5Gen()
        {
            // effectively duplicate with previous
            /*
            for (UInt32 j = 0x0; j <= 0xffff; j++)
            {
                yield return md(j, 2, true);
            }
             */
            yield break;
        }

        //If function is changed MUST change the _gen_size accordingly!!!!!!
        private static IEnumerable<Byte> mode6Gen()
        {
            //Duplicate with 1
    //        yield return md(0x00, 1);
            yield break;
        }

        //If function is changed MUST change the _gen_size accordingly!!!!!!
        private static IEnumerable<Byte> mode7Gen()
        {
            yield return pm(256);
            yield break;
        }

        //If function is changed MUST change the _gen_size accordingly!!!!!!
        private static IEnumerable<Byte> mode8Gen()
        {
            for (UInt32 j = 0x0; j <= 0xffff; j++)
            {
                yield return md(j, 2, true);
            }
            yield break;
        }

        //If function is changed MUST change the _gen_size accordingly!!!!!!
        private static IEnumerable<Byte> mode9Gen()
        {
            // effectively duplicate with previous
            /*
            for (UInt32 j = 0x0; j <= 0xffff; j++)
            {
                yield return md(j, 2, true);
            }
             */
            yield break;
        }

        static IEnumerable<Byte>[] _pre_gens = { mode0Gen(), mode1Gen(),
                                          mode2Gen(), mode3Gen(),
                                          mode4Gen(), mode5Gen(),
                                          mode6Gen(), mode7Gen(),
                                          mode8Gen(), mode9Gen()};

        static IEnumerator<Byte>[] _gens = { mode0Gen().GetEnumerator(), mode1Gen().GetEnumerator(),
                                          mode2Gen().GetEnumerator(), mode3Gen().GetEnumerator(),
                                          mode4Gen().GetEnumerator(), mode5Gen().GetEnumerator(),
                                          mode6Gen().GetEnumerator(), mode7Gen().GetEnumerator(),
                                          mode8Gen().GetEnumerator(), mode9Gen().GetEnumerator()};
        static uint[] _gen_size = {19, 0xff, 32, 32, 0xffff,0,0,1, 0xffff, 0};
        private void init(uint mode, ref byte[] data, int step = 1)
        {
            if (false == _initialized)
            {
                _mode = mode;
                _testNum = 0;
                _index = 0;
                for (int i = 0; i < mode; i++)
                {
                    _testNum += _gen_size[i];
                }
                _data = data;
                _original_data = (byte[])_data.Clone();
                _step = step;
                _initialized = true;
            }
        }

        private void restore()
        {
            _original_data.CopyTo(_data, 0);
        }


        private bool doMutate(Peach.Core.Dom.DataElement obj, UInt32 index)
        {
            _index = index;
            if (false == _initialized)
            {
                throw new Exception("initialize not called first");
            }
            if (_mode >= _gens.Length || _index > _data.Length * 5000)
            {
                throw new Exception("Done");
            }

            while (true)
            {
                try
                {
                    if (!_gens[_mode].MoveNext())
                    {
                        return false;
                    }
                    _index++;
                    return true;
                }

                catch (IndexOutOfRangeException ex)
                {
                    restore();
                    continue;
                }
            }
        }

        public override void sequentialMutation(Peach.Core.Dom.DataElement obj)
        {
            try
            {

                if (!doMutate(obj, _index))
                {
                    /*dONE FOR INDEX - REINIT EUNMERATOR AND ADVANCE*/
                    //_index++;
                    //_gens[_mode] = _pre_gens[_mode].GetEnumerator();

                    //if (!doMutate(obj, _index))
                    //{
                        _index = 0;
                        _mode++;
                        doMutate(obj, _index);
                    //}
                }
            }

            catch (Exception ex)
            {
                MaxCount = 0;
            }

            obj.MutatedValue = new Peach.Core.Variant(_data);
            obj.mutationFlags = MutateOverride.Default;
            restore();
            return;

        }



        public override void randomMutation(Peach.Core.Dom.DataElement obj)
        {
            while(true)
            {
                _index = context.Random.Next((UInt32)_data.Length);
                _mode = (uint)context.Random.Next(_gens.Length);
                if (doMutate(obj, _index))
                {
                    break;
                }
                _gens[_mode] = _pre_gens[_mode].GetEnumerator();
                
                if (doMutate(obj, _index))
                {
                    break;
                }
                obj.MutatedValue = new Peach.Core.Variant(_data);
                obj.mutationFlags = MutateOverride.Default;
                restore();
                
            }
            

            
        }
    }
}

