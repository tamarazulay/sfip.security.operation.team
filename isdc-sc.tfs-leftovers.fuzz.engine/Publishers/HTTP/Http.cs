using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using PublisherUtils;
using System.Net;
using System.IO;

namespace Publishers
{
    public class HTTP:IPublisher
    {
        protected HttpWebRequest objHttpWebRequest;
        protected HttpWebResponse objHttpWebResponse = null;
        protected Stream objRequestStream = null;


        public HTTP(string ip, string uriPage,string port = "80")
        {
            objHttpWebRequest = (HttpWebRequest)WebRequest.Create("http://" + ip + ":" + port + "/" + uriPage);
            objHttpWebRequest.ServicePoint.Expect100Continue = false;
            objHttpWebRequest.UserAgent = "SomeAgent";
            objHttpWebRequest.Method = "POST";
            objHttpWebRequest.ContentType = "text/xml; encoding='utf-8'";
            objHttpWebRequest.ContentType = "application/x-www-form-urlencoded";
        }

        #region IPublisher Members

        public void open()
        {
            throw new NotImplementedException();
        }

        public void close()
        {
            throw new NotImplementedException();
        }

        public void output(byte[] data)
        {
            objHttpWebRequest.ContentLength = data.Length;

            objRequestStream = objHttpWebRequest.GetRequestStream();
            objRequestStream.Write(data, 0, data.Length);
            objRequestStream.Close();
            
            objHttpWebResponse = (HttpWebResponse)objHttpWebRequest.GetResponse();
        }

        public void output(string data)
        {
            byte[] bytes = new byte[0];
            bytes = System.Text.Encoding.UTF8.GetBytes(data);
            objHttpWebRequest.ContentLength = bytes.Length;

            objRequestStream = objHttpWebRequest.GetRequestStream();
            objRequestStream.Write(bytes, 0, bytes.Length);
            objRequestStream.Close();

            objHttpWebResponse = (HttpWebResponse)objHttpWebRequest.GetResponse();
        }

        public byte[] input()
        {
            string xmlData;
            using (StreamReader sr = new StreamReader(objHttpWebResponse.GetResponseStream()))
            {
                xmlData = sr.ReadToEnd();
            }

            return System.Text.Encoding.UTF8.GetBytes(xmlData);
        }


        public void accept()
        {
            throw new NotImplementedException();
        }

        #endregion
    }

    public class HTTPBasic : HTTP
    {
        public HTTPBasic(string ip, string port, string uriPage,string userName, string password) :
            base(ip, uriPage, port)
        {
            var credentialCache = new CredentialCache();
            credentialCache.Add(new Uri("http://" + ip + ":" + port), "Basic", new NetworkCredential(userName, password));

            objHttpWebRequest.Credentials = credentialCache;
        }

    }

    public class HTTPDigest : HTTP
    {
        public HTTPDigest(string ip, string port, string uriPage, string userName, string password) :
            base(ip, uriPage, port)
        {
            var credentialCache = new CredentialCache();
            credentialCache.Add(new Uri("http://" + ip + ":" + port), "Digest", new NetworkCredential(userName, password, "realm"));

            objHttpWebRequest.Credentials = credentialCache;
        }
    }
}
