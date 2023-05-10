using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using PublisherUtils;
using System.IO;

namespace Publishers
{
    public class File : IPublisher
    {
        protected string _filePath;
        protected FileStream stream = null;

        public File(string filePath)
        {
            _filePath = filePath;
        }

        #region IPublisher Members

        public void open()
        {
            stream = System.IO.File.Open(_filePath, FileMode.Create);
        }

        public void close()
        {
            if (stream != null)
            {
                stream.Close();
                stream = null;
            }
        }

        public void output(byte[] data)
        {
            if (stream == null)
                this.open();

            stream.Write(data, 0, data.Length);
        }

        public void output(string data)
        {
            byte[] bytes = System.Text.Encoding.UTF8.GetBytes(data);

            if (stream == null)
                this.open();

            stream.Write(bytes, 0, bytes.Length);
        }

        public byte[] input()
        {
            throw new NotImplementedException();
        }

        public void accept()
        {
            throw new NotImplementedException();
        }

        #endregion
    }
}
