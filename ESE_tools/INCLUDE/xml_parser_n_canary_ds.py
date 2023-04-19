import xml.etree.ElementTree as ET

# region Define XML Parser and CanaryDS
# ================================================================================================ #
#                               Define XML Parser and CanaryDS
# ================================================================================================ #

class Module(object):
    def __init__(self, name, canary_type):
        self.name = name
        self.canary_type = canary_type
        self.functions_white_list = {}  # fucntion that should be white listed on the result
        self.not_func_list = []  # list of objects, that their structure is trated as a fuction on the elf file
        self.canary_statis = {}  # hold the statistics about the
        self.dic_canary_of_functions = {}  # hold the information about the function and the canary
        self.canary_test_result = False  # Hold the result of the test of the current analyses

def parse_modules_from_xml(xml_path):
    """parse Modules from the xml config file into a list of Modules"""
    try:
        # please see how to parse from the xml

        modules_list = list()

        # get the root
        xml_tree = ET.parse(xml_path)

        xml_root = xml_tree.getroot()

        # check the XML structure
        if xml_root.tag != "Config":
            return None

        # get all modules:
        all_xml_modules = list(xml_root)

        # check the XML structure
        for xml_module in all_xml_modules:

            if xml_module.tag != "Module":
                return None

            for xml_module_sons in list(xml_module):
                if not xml_module_sons.tag in {"Name", "Canary", "White-list"}:
                    return None

                if xml_module_sons.tag == "White-list":
                    for xml_fucntion in list(xml_module_sons):
                        if xml_fucntion.tag != "Function":
                            return None

        # at this point we trust that the xml is correct

        # for each module extract the
        for xml_module in all_xml_modules:

            xml_module_info = list(xml_module)

            module_name = ""
            module_canary_type = ""
            module_white_list = list()

            # extract the info of the module-sub-tree
            for info in xml_module_info:
                if info.tag == "Name":
                    module_name = info.text
                elif info.tag == "Canary":
                    module_canary_type = info.text
                elif info.tag:
                    for func_name in list(info):
                        module_white_list.append(func_name.text)

                        # create module and append
            temp_module = Module(module_name, module_canary_type)
            temp_module.functions_white_list = module_white_list

            modules_list.append(temp_module)

        return modules_list
    except Exception as inst:
        print("Unexpected error opening %s" % (inst))
        return None

# endregion

if __name__ == "__main__":
    pass
