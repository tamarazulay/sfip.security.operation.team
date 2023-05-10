using DataModelTestController;
using Peach.Core;
using Peach.Core.Dom;
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Net;
using System.Text;
using System.Threading.Tasks;
using System.Text.RegularExpressions;
using AFL;
using NLog;

namespace DigestHttpFuzzer
{
    class DigestHttpVM : IViewModel
    {
        public IModel model;
        private AFLTestController afltc;
        public string Response { get; private set; }
        public string FuzzedFileName { get; private set; }
        public byte[] Request { get; private set; }
        public byte[] UnFuzzed { get { return afltc.getOriginalTestCase(); } }
        public ulong TestIndex { get { return (afltc != null) ? afltc.TestIndex : 0; } }


        public DigestHttpVM()
        {
          
        }

        public DigestHttpVM(IModel _model, string data_model_file, string outfolder, string dmFunction, string DM_Name)
        {
            ArgumentSection config =
                (ArgumentSection)System.Configuration.ConfigurationManager.GetSection(
                "pageAppearanceGroup/pageAppearance");

            model = _model;
            afltc = new AFLTestController(config.EmptyFolder,outfolder,data_model_file,DM_Name, config.AFLtcLogger, Map.GetBmFromFW().Length, null, DMTestController.TestStrategy.Shuffle, AFL.RESUME.NO);
            Request = new byte[0];
            FuzzedFileName = dmFunction;
        }

        public bool PopTestCase()
        {
            bool result = false;
            if (afltc != null)
            {
                Request = afltc.popTestCase();
                if (Request != null)
                {
                    var bm = Map.GetBmFromFW();
                    afltc.setFeedback(Request, bm);
                    result = true;
                }
            }
            return result;
        }

        public string Run()
        {
            if (model == null || Request == null)
                throw new Exception("Something went wrong....\nEither did not receive model or there are no more test cases");
            try
            {
                Response = model.WebServiceCall(Request);
                return Response;
            }
            catch (Exception e)
            {
                if (e.ToString().Contains("(400) Bad Request"))
                {
                    Response = "------------Bat Request (400) ------------";
                }
                else if (e.ToString().Contains("(500) Internal Server Error"))
                {
                    Response = "ERROR!!!\n------------Internal Server Error (500) ------------";
                }
                else if (e.ToString().Contains("(503) Server Unavailable"))
                {
                    Response = "ERROR!!!\n------------(503) Server Unavailable ------------";
                }
                else
                {
                    Response = "ERROR!!!\n Unknown error type!!!\n" + string.Format("Faild because: {0}", e.ToString());
                }
                return Response;
            }
        }

        public void SetTestToUnFuzzed()
        {
            Request = afltc.getOriginalTestCase();
        }
    }
}
