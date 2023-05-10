using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using System.IO;

namespace AFL
{
    class Pair
    {
        public AFLTestController Queue;
        public bool Mutate;
        public int Index;

        public Pair(AFLTestController queue, bool mutate, int index)
        {
            Queue = queue;
            Mutate = mutate;
            Index = index;
        }
    }

    public class QueueManager
    {
        Queue<Pair> _lst;
        private Pair _cuurentPair;
        private int _numOfMsgTofuzz = 0;
        private int _maxOfMsgTofuzz = 0;
        private bool[] _listOfFuzz;
        private bool _rand;
        private int _randIndex = 0;
        private int _iteration = 0;
        public QueueManager()
        {
            _lst = new Queue<Pair>();
        }

        public void Add(AFLTestController Queue, bool Mutate)
        {
            _lst.Enqueue(new Pair(Queue, Mutate, _lst.Count + 1));
            if (Mutate)
            {
                _maxOfMsgTofuzz++;
                _numOfMsgTofuzz = _maxOfMsgTofuzz;
                _rand = false;
                SetNumOfMsgTofuzz(_numOfMsgTofuzz, _rand);
            }
        }

        public void SetNumOfMsgTofuzz(int NumOfMsgTofuzz, bool random = true)
        {
            _rand = random;
            if (NumOfMsgTofuzz > _maxOfMsgTofuzz)
            {
                _numOfMsgTofuzz = _maxOfMsgTofuzz;
            }
            else
            {
                _numOfMsgTofuzz = NumOfMsgTofuzz;
            }
            setRandomList(random);
        }

        public byte[] popTestCase(bool remove = true)
        {
            if (_numOfMsgTofuzz <= 0)
            {
                return null;
            }
            if (remove)
            {
                _cuurentPair = _lst.Dequeue();
            }
            if (_cuurentPair.Index == 1)
            {
                setRandomList();
                _iteration++;
                //Console.WriteLine("Start Iteration Number: {0}", _iteration);
                AFLTestController.writeToLog(string.Format("Start Iteration Number: {0}", _iteration));
                if (_iteration % 100 == 0)
                {
                    File.WriteAllText(string.Format(@"C:\Users\ntuser\Desktop\AFLPAVPDir\{0}.txt", _cuurentPair.Index), _cuurentPair.Queue.TreePrintPretty());
                    foreach (var item in _lst)
                    {
                        File.WriteAllText(string.Format(@"C:\Users\ntuser\Desktop\AFLPAVPDir\{0}.txt", item.Index), item.Queue.TreePrintPretty());
                    }
                }
            }
            byte[] testcase;
            if (_cuurentPair.Mutate && _listOfFuzz[_cuurentPair.Index-1])
            {
                //Console.WriteLine("Send Message: ({0}) <-- FUZZ", _cuurentPair.Index);
                AFLTestController.writeToLog(string.Format("Send Message: ({0}) <-- FUZZ", _cuurentPair.Index));
                testcase = _cuurentPair.Queue.popTestCase(true);
            }
            else
            {
                //Console.WriteLine("Send Message: ({0})", _cuurentPair.Index);
                AFLTestController.writeToLog(string.Format("Send Message: ({0})", _cuurentPair.Index));
                testcase = _cuurentPair.Queue.popTestCase(true, true);
            }
            if (testcase != null)
            {
                if (!remove)
                {
                    _randIndex++;
                    if (_randIndex == _lst.Count)
                    {
                        _randIndex = 0;
                        SetNumOfMsgTofuzz(_numOfMsgTofuzz, _rand);
                    }
                }
                return testcase;
            }
            else // update max msg to fuzz
            {
                remove = true;
                _randIndex = 0;
                if (_cuurentPair.Mutate)
                {
                    _maxOfMsgTofuzz--;
                }
                SetNumOfMsgTofuzz(_numOfMsgTofuzz, _rand);
                _cuurentPair.Mutate = false;
                return _cuurentPair.Queue.popTestCase(true, true);
            }
        }

        public void setFeedback(byte[] TestCase, byte[] map)
        {
            if (_cuurentPair.Mutate && _listOfFuzz[_cuurentPair.Index - 1])
            {
                _cuurentPair.Queue.setFeedback(TestCase, map);
            }
            _lst.Enqueue(_cuurentPair);
        }

        public string getTestInformation()
        {
            return _cuurentPair.Queue.GetTestDescription();
        }

        private void setRandomList(bool random = true)
        {
            _listOfFuzz = new bool [_lst.Count + 1];
            int index = 0;
            foreach (var item in _lst)
            {
                if (!item.Mutate || index >= _maxOfMsgTofuzz)
                {
                    _listOfFuzz[item.Index - 1] = false;
                }
                else if (!random && item.Mutate)
                {
                    _listOfFuzz[item.Index - 1] = true;
                    index++;
                }
            }
            while (index < _numOfMsgTofuzz)
            {
                int rand = new Random().Next(_lst.Count);
                if (_listOfFuzz[rand] == false)
                {
                    _listOfFuzz[rand] = true;
                    index++;
                }
            }
        }

        public bool IteretionStart()
        {
            if (_cuurentPair == null)
                return false;
            return _cuurentPair.Index == 1;
        }
    }
}
