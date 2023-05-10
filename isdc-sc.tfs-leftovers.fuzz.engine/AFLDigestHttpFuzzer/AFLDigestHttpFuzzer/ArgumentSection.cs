using System;
using System.Collections.Generic;
using System.Configuration;
using System.Linq;
using System.Text;
using System.Threading.Tasks;

namespace DigestHttpFuzzer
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

        [ConfigurationProperty("pullEnumerationContext")]
        public string PullEnumerationContext
        {
            get
            {
                return (string)this["pullEnumerationContext"];
            }
            set
            {
                this["pullEnumerationContext"] = value;
            }
        }

        [ConfigurationProperty("emptyFolder")]
        public string EmptyFolder
        {
            get
            {
                return (string)this["emptyFolder"];
            }
            set
            {
                this["emptyFolder"] = value;
            }
        }

        [ConfigurationProperty("afltcLogger")]
        public string AFLtcLogger
        {
            get
            {
                return (string)this["afltcLogger"];
            }
            set
            {
                this["afltcLogger"] = value;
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


            [ConfigurationProperty("enumPullDataModel", IsRequired = true)]
            public String EnumPullDataModel
            {
                get
                { return (String)this["enumPullDataModel"]; }
                set
                { this["enumPullDataModel"] = value; }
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
    }
}
