using System;
using System.Collections.Generic;
using System.Configuration;
using System.Linq;
using System.Text;
using System.Threading.Tasks;

namespace WSmanFuzzer
{
    class ArgumentSection : ConfigurationSection
    {
        [ConfigurationProperty("address")]
        public AddressElement Address
        {
            get
            {
                return (AddressElement)this["address"];
            }
            set
            {
                this["address"] = value;
            }
        }

        [ConfigurationProperty("credentials")]
        public CredentialElement Credentials
        {
            get
            {
                return (CredentialElement)this["credentials"];
            }
            set
            {
                this["credentials"] = value;
            }
        }

        [ConfigurationProperty("dataModelFolders")]
        public DataModelFolderElement DMFolders
        {
            get
            {
                return (DataModelFolderElement)this["dataModelFolders"];
            }
            set
            {
                this["dataModelFolders"] = value;
            }
        }

        [ConfigurationProperty("testDM")]
        public TestDMElement TestDM
        {
            get
            {
                return (TestDMElement)this["testDM"];
            }
            set
            {
                this["testDM"] = value;
            }
        }

        // mms
        [ConfigurationProperty("pull")]
        public PullElement Pull
        {
            get
            {
                return (PullElement)this["pull"];
            }
            set
            {
                this["pull"] = value;
            }
        }

        [ConfigurationProperty("pullEnumerationContextNameTag")]
        public string PullEnumerationContextNameTag
        {
            get
            {
                return (string)this["pullEnumerationContextNameTag"];
            }
            set
            {
                this["pullEnumerationContextNameTag"] = value;
            }
        }

        [ConfigurationProperty("deleteAddNameTag")]
        public string DeleteAddNameTag
        {
            get
            {
                return (string)this["deleteAddNameTag"];
            }
            set
            {
                this["deleteAddNameTag"] = value;
            }
        }

        // Define the "Address" element
        public class AddressElement : ConfigurationElement
        {
            [ConfigurationProperty("ip", IsRequired = true)]
            public String Ip
            {
                get
                {
                    return (String)this["ip"];
                }
                set
                {
                    this["ip"] = value;
                }
            }

            [ConfigurationProperty("port", IsRequired = true)]
            public String Port
            {
                get
                { return (String)this["port"]; }
                set
                { this["port"] = value; }
            }


            [ConfigurationProperty("method", IsRequired = true)]
            public String Method
            {
                get
                { return (String)this["method"]; }
                set
                { this["method"] = value; }
            }
        }

        // Define the "credentials" element
        public class CredentialElement : ConfigurationElement
        {
            [ConfigurationProperty("userName")]
            public String UserName
            {
                get
                {
                    return (String)this["userName"];
                }
                set
                {
                    this["userName"] = value;
                }
            }

            [ConfigurationProperty("password")]
            public String Password
            {
                get
                { return (String)this["password"]; }
                set
                { this["password"] = value; }
            }
        }

        // Define the "dataModelfolders" element
        public class DataModelFolderElement : ConfigurationElement
        {
            [ConfigurationProperty("regularDataModel", IsRequired = true)]
            public String RegularDataModel
            {
                get
                {
                    return (String)this["regularDataModel"];
                }
                set
                {
                    this["regularDataModel"] = value;
                }
            }

            [ConfigurationProperty("EPRFlowDataModel", IsRequired = true)]
            public String EPRFlowDataModel
            {
                get
                { return (String)this["EPRFlowDataModel"]; }
                set
                { this["EPRFlowDataModel"] = value; }
            }

            [ConfigurationProperty("addRemoveDataModel", IsRequired = true)]
            public String AddRemoveDataModel
            {
                get
                { return (String)this["addRemoveDataModel"]; }
                set
                { this["addRemoveDataModel"] = value; }
            }
        }


        // Define the "testDM" element
        public class TestDMElement : ConfigurationElement
        {
            [ConfigurationProperty("path")]
            public String Path
            {
                get
                {
                    return (String)this["path"];
                }
                set
                {
                    this["path"] = value;
                }
            }

            [ConfigurationProperty("expectedResponsePath")]
            public String ExpectedResponsePath
            {
                get
                { return (String)this["expectedResponsePath"]; }
                set
                { this["expectedResponsePath"] = value; }
            }
        }


        // Define the "testNumber" element
        public class PullElement : ConfigurationElement
        {
            [ConfigurationProperty("maxNumerOfPulls")]
            public int MaxNumOfPulls
            {
                get
                {
                    return (int)this["maxNumerOfPulls"];
                }
                set
                {
                    this["maxNumerOfPulls"] = value;
                }
            }
        }

    }
}
