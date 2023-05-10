using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;

namespace PublisherUtils
{
    interface IPublisher
    {
        void open();

        void close();

        void output(Byte[] data);
        void output(String data);

        Byte[] input();

        void accept();
        
    }
}
