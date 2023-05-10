//using DigestHttpWebRequest;
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Net;
using System.Text;
using System.Threading.Tasks;
using wsman_fuzzer;


namespace DigestHttpFuzzer
{
    class DigestHttpModel : IModel
    {
        private static string ipAddress;
        private static string port;
        private static string methodname;
        private static string userName;
        private static string password;
        private static NLog.Logger log = NLog.LogManager.GetCurrentClassLogger();

        public DigestHttpModel(string _ip, string _port, string _methodName, string _userName, string _password)
        {
            ipAddress = _ip;
            port = _port;
            methodname = _methodName;
            userName = _userName;
            password = _password;
        }

        public string WebServiceCall(byte[] request)
        {
            try
            {
                string response = string.Empty;

                Uri uri = new Uri(string.Format("http://{0}:{1}/{2}", ipAddress, port, methodname));
                log.Debug("sending digest digest http request to " + string.Format("http://{0}:{1}/{2}", ipAddress, port, methodname));

                DigestHttpWebReq req = new DigestHttpWebReq(userName, password);

                using (HttpWebResponse webResponse = req.GetResponse(uri, request))
                using (Stream responseStream = webResponse.GetResponseStream())
                {
                    if (responseStream != null)
                    {
                        using (StreamReader streamReader = new StreamReader(responseStream))
                        {
                            response = streamReader.ReadToEnd();
                            log.Debug("Received response successfully");
                        }
                    }
                }
                return response;
            }
            catch (WebException caught)
            {
                throw new WebException(string.Format("Exception in WebServiceCall: {0}", caught.Message));
            }
            catch (Exception caught)
            {
                log.Error("Exception...\n" + caught.Message);
                throw new Exception(string.Format("Exception in WebServiceCall: {0}", caught.Message));
            }
        }
    }
}
