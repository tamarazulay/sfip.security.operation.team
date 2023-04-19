import datetime
import time
import os
from . xml_parser_n_canary_ds import Module

# generate a dictionary the count of each value in the dictionary
def count_values_in_dic(dictionary):
    """Return a dictionary with the count of the values from a dictionary
    Arguments: [1] The dictionary to be analyzed

    Return: A dictionary with the key: Value, data: #"""
    counts = dict()
    for _, value in dictionary.items():
        counts[value] = counts.get(value, 0) + 1

    return counts


#region ELF REPORT

def elf_report_html_start(elf_file_name):
    """Return the start of the html of a certain elf file
    :arg the name of the elf file in case
    :return str with the start of the html"""

    elf_report_header = """
    <!doctype html>
    <html class="no-js" lang="en" dir="ltr">
        <head>
            <!-- <meta http-equiv="Refresh" content="3"> -->
            <meta charset="utf-8">
            <meta http-equiv="x-ua-compatible" content="ie=edge">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Full Report - CANARY ANALYZER - #ELF_FILE_NAME# </title>
            <link rel="stylesheet" href="../css/foundation.css">
            <link rel="stylesheet" href="../css/app.css">
            <script src="../js/app.js"></script>
            <script src="../js/jquery.min.js"></script>
        </head>

        <body>
            <!-- top bar start -->
            <div class="top-bar">
                <div class="top-bar-left">
                    <div class="row expanded">
                        <div class="column">
                            <img src="../img/logo-white.png" / width="70px" style="padding:3px;">
                        </div>
                    </div>
                </div>
            </div>
            <!-- top bar end -->

            <div class="row collapse" style="margin-top:40px;">

                <div class="columns" >

                <!-- navigation bar start -->

                <nav aria-label="You are here:" role="navigation">
                    <ul class="breadcrumbs">
                        <li><a href="../full_report.html">Full Report</a></li>
                        <li>
                            #ELF_FILE_NAME#.html
                        </li>
                    </ul>
                </nav>

                <!-- navigation bar end -->
                    <h1>RESULT OF: #ELF_FILE_NAME#</h1>
                </div>
            </div>
    """

    return elf_report_header.replace("#ELF_FILE_NAME#", elf_file_name)

def elf_report_html_test_overview_table(resutl_dict):
    """Receive a dictionary containing all the result and generate the test overview table"
    :arg dictionary with the name of the fucntions and the canary type
    :return html for the test overview tables"""

    test_overview = """
            <!-- test overview start -->
            <div class="row">
                    <div class="callout ">
                        <b style="font-size:24px;">Tatal number of function: %s</b>
                        """ % str(len(resutl_dict))



    #count the types of canary
    canary_type_and_val_list = count_values_in_dic(resutl_dict).items()


    test_overview += """
                        <table class="hover" style="border:1px">
                                <thead>
                                        <tr>
    """

    for canary_type_and_val in canary_type_and_val_list:
        test_overview += "<th>%s</th>" % canary_type_and_val[0]

    test_overview += """
                                        </tr>
                                </thead>

                                <tbody>
                                        <tr>"""

    for canary_type_and_val in canary_type_and_val_list:
        test_overview += "<th>%s</th>" % canary_type_and_val[1]


    test_overview += """
                                        </tr>
                                </tbody>
                        </table>
                    </div>
                </div>
                <!-- test overview end -->"""

    return test_overview

def elf_report_html_filter_box():
    """Return the html for the filter box"""
    elf_report_filter_box = """
            <!-- filter box start -->

            <div class="row">
                    <fieldset class="fieldset">
                        <legend style="font-size:24px;">Filter: [you can use regex]</legend>
                        <form id="filter-form">
                            <label for="f_func_name">Function(s) name</label><input id="f_func_name" type="text">
                            <input id="f_xor_call" type="checkbox" checked><label for="f_xor_call">XOR-Call</label>
                            <input id="f_xor_inline" type="checkbox" checked><label for="f_xor_inline">XOR-Inline</label>
                            <input id="f_gcc_scrub" type="checkbox" checked><label for="f_gcc_scrub">GCC-Scrubbing</label>
                            <input id="f_gcc_inline" type="checkbox" checked><label for="f_gcc_inline">GCC-Inline</label>
                            <input id="f_whitelist" type="checkbox" checked><label for="f_whitelist">White-listed functions</label>
                            <input id="f_none" type="checkbox" checked><label for="f_none">No Canary</label>
                            <input id="f_error" type="checkbox" checked><label for="f_error">ERROR</label><br>
                            <input id="f_double_exit" type="checkbox" checked><label for="f_double_exit">Double_Exit</label><br>
                            <input id="f_notype" type="checkbox"><label for="f_notype">NOTYPE (Not a fucntion: DEBUG ONLY)</label>
                            <br><input class="button" type="submit" value="FILTER">
                        </form>
                    </fieldset>
            </div>

            <!-- filter box end -->
    """
    return elf_report_filter_box

def elf_report_html_generate_table_of_resutl(resutl_dict):
    """Receive a dictionary containing the resuts, and generate an html table
    :arg the result dictionary
    :return an html table with the resutl"""

    table_html = """
    <div class="row">
        <table id="table-with-func-names" class="unstriped" style="border:1px">
            <thead>
                <tr>
                    <th>Function name</th>
                    <th>Type of canary</th>
                </tr>
            </thead>
            <tbody>"""

    for func_name_and_canary_type in resutl_dict.items():
        funct_name = func_name_and_canary_type[0]
        canary_type = func_name_and_canary_type[1]
        table_html += """
                <tr>
                    <td>%s</td>
                    <td>%s</td>
                </tr>""" % (funct_name , canary_type)

    table_html += """
                </tbody>
            </table>
        </div>"""

    return table_html

def elf_report_html_filter_script_and_end():
    """Return the end of the page, with the filter script on it"""
    html_end_of_page = """
        <script>
                $(document).ready(function(){
                    $("#filter-form").submit(function( event ) {

                        //filter functions
                        $("#table-with-func-names tbody tr").each(function(index, tr_member) {

                            var func_name = $(tr_member).children("td").eq(0).text();
                            var canary_type = $(tr_member).children("td").eq(1).text();
                            var regex_func_name = $("#f_func_name").val()

                            //check filter of xor call
                            if(canary_type.toUpperCase() == "XOR-CALL" && !$("#f_xor_call").is(':checked'))
                            {
                                $(tr_member).hide();
                            }
                            

                            //check filter of xor inline
                            else if(canary_type.toUpperCase() == "XOR-INLINE" && !$("#f_xor_inline").is(':checked'))
                            {
                                $(tr_member).hide();
                            }
                            
                            //check filter of gcc  with canary scrubbing call
                            else if(canary_type.toUpperCase() == "GCC-WITH-CANARY-SCRUB" && !$("#f_gcc_scrub").is(':checked'))
                            {
                                $(tr_member).hide();
                            }                            

                            //check filter of gcc call
                            else if(canary_type.toUpperCase() == "GCC-INLINE" && !$("#f_gcc_inline").is(':checked'))
                            {
                                $(tr_member).hide();
                            }

                            //check filter of white-list
                            else if(canary_type.toUpperCase() == "WHITE-LIST" && !$("#f_whitelist").is(':checked'))
                            {
                                $(tr_member).hide();
                            }

                            //check filter of none
                            else if(canary_type.toUpperCase() == "NONE" && !$("#f_none").is(':checked'))
                            {
                                $(tr_member).hide();
                            }

                            //check filter of notype
                            else if(canary_type.toUpperCase() == "NOTYPE" && !$("#f_notype").is(':checked'))
                            {
                                $(tr_member).hide();
                            }
                            
                            else if(canary_type.toUpperCase() == "ERROR" && !$("#f_error").is(':checked'))
                            {
                                $(tr_member).hide();
                            }
							
                            else if(canary_type.toUpperCase() == "DOUBLE_EXIT" && !$("#f_double_exit").is(':checked'))
                            {
                                $(tr_member).hide();
                            }

                            //check the if fucntion name complies with the filter regex
                            else if(! func_name.match(regex_func_name))
                            {
                                    $(tr_member).hide();
                            }
                            else
                            {
                                $(tr_member).show();
                            }

                        });

                        event.preventDefault();
                    });
                });
                </script>

    </body>
</html>

"""
    return html_end_of_page

def generate_elf_report(elf_file_name, result_dict, html_path):
    """Generate the elf html report and save in the path"""

    elf_html = elf_report_html_start(elf_file_name)
    elf_html += elf_report_html_test_overview_table(result_dict)
    elf_html += elf_report_html_filter_box()
    elf_html += elf_report_html_generate_table_of_resutl(result_dict)
    elf_html += elf_report_html_filter_script_and_end()

    with open(html_path, "w") as html_file:
        html_file.write(elf_html)

#endregion

#region FULL REPORT

def full_report_html_start():
    return """
    <!doctype html>
<html class="no-js" lang="en" dir="ltr">
    <head>
        <!-- <meta http-equiv="Refresh" content="1"> -->
        <meta charset="utf-8">
        <meta http-equiv="x-ua-compatible" content="ie=edge">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Full Report - CANARY ANALYZER</title>
        <link rel="stylesheet" href="css/foundation.css">
        <link rel="stylesheet" href="css/app.css">
        <script src="js/app.js"></script>
        <script src="js/jquery.min.js"></script>
    </head>

    <body>

        <!-- top bar start -->
        <div class="top-bar">
            <div class="top-bar-left">
                <div class="row expanded">
                    <div class="column">
                        <img src="img/logo-white.png" / width="70px" style="padding:3px;">
                    </div>
                </div>
            </div>
        </div>
        <!-- top bar end -->

        <div class="row collapse" style="margin-top:40px;">
            <div class="columns" >
                            <!-- navigation bar start -->

            <nav aria-label="You are here:" role="navigation">
                    <ul class="breadcrumbs">
                        <li>Full Report</li>
                    </ul>
                </nav>


                <!-- navigation bar end -->
                        <h1>RESULT OF CANARY ANALYZER</h1>
            </div>
        </div>
    """

def full_report_html_test_overview(list_of_module):
    """ Receive a list of modules and create the test overview table"""

    count_test = {"TOTAL": 0,
                  "PASS" : 0,
                  "FAIL" : 0}

    for module in list_of_module:
        count_test["TOTAL"] = int(count_test.get("TOTAL", 0)) + 1
        if module.canary_test_result == True:
            count_test["PASS"] = int(count_test.get("PASS", 0)) + 1
        else:
            count_test["FAIL"] = int(count_test.get("FAIL", 0)) + 1

    test_fail = bool(count_test.get("FAIL", 0))

    test_result = "<td style=\"background-color:red;color:white\">Fail</td>" if test_fail \
             else "<td style=\"background-color:green;color:white\">Passed</td>"

    return """
            <!-- test overview start -->
        <div class="row">
            <b style="font-size:24px;">Tests Overview</b>
            <table style="border:1px">
                    <thead>
                            <tr>
                                    <th>Total</th>
                                    <th>Passed</th>
                                    <th>Failed</th>
                                    <th>Test result</th>
                            </tr>
                    </thead>

                    <tbody>
                            <tr>
                                    <th>%s</th>
                                    <th>%s</th>
                                    <th>%s</th>
                                    %s
                            </tr>
                    </tbody>

            </table>
        </div>
        <!-- test overview end -->

    """ % (count_test.get("TOTAL", 0), count_test.get("PASS", 0), count_test.get("FAIL", 0), test_result)

def full_report_html_test_description_filter_box():
    return """
            <!-- test description start -->
        <div class="row">
                <div class="callout ">
                    <h4>
                        TEST DESCRIPTION
                    </h4>
                    <p>
                        Intel adopted the GCC-Canary as the default canary protection agains buffer overflow with an addition of canary scubbing on Intel CSME
                    </p>
                    <p>
                        This tests check that the canary implementation was implemented how it was suppose to and that it is present where it suppose to it
                        (change the xml configuration file to change how should have canary and in what)
                        Canary types:</br>
                        Canary all: Means that all function on the process should have canary on it</br>
                        XOR-Canary strong: The compiler will chose what functions should have canary on</br>
                        XOR-Canary strong-strong:Special case for RCR: 1305648636 starting from ICL, the majority of the function should have xor-canary</br>
                        GCC: regular gcc canary</br>
                        GCC-SCRUBBING: gcc canary with the addition of canary scrubbing</br>


                    </p>
                </div>
        </div>
        <!-- test description end -->

        <div class="row">
                <div class="callout warning">
                <h6>Observation: NOTYPE are <b>NOT</b> functions but are in the elf file anyway, so they do not need a canary and will be ignored, they are still on the report for debbuging motives</h6>
            </div>
        </div>
        <!-- filter box start -->

        <!--
        <div class="row">
                <fieldset class="fieldset">
                    <legend style="font-size:24px;">Filter: [use * as wildcard]</legend>
                    <form>
                        <label for="xor-call">File name</label><input id="xor-call" type="text">
                        <label for="xor-call">Status</label>
                        <select>
                            <option value=Passed>Passed and Failed</option>
                            <option value="Passed">Passed</option>
                            <option value="Failed">Failed</option>
                        </select>
                        <input id="xor-call" type="checkbox" checked><label for="xor-call">Contain XOR-Call</label>
                        <input id="xor-inline" type="checkbox" checked><label for="xor-inline">Contain XOR-Inline</label>
                        <input id="gcc-inline" type="checkbox" checked><label for="gcc-inline">Contain GCC-Inline</label>
                        <input id="gcc-with-canary-scrub" type="checkbox" checked><label for="gcc-with-canary-scrub">Contain GCC-WITH-CANARY-SCRUB</label>
                        <input id="none" type="checkbox" checked><label for="none">Contain None</label>
                        <input class="button" type="submit" value="FILTER" onclick="alert('The feature was not implemented yet')">
                    </form>
                </fieldset>

        </div>
        -->

        <!-- filter box end -->
    """

def full_report_html_test_table(list_of_module):
    html_test_table = """
            <div class="row">

            <table style="border:1px" class="unstriped">
                <thead>
                    <tr>
                        <th>File Name</th>
                        <th>Test Status</th>
                        <th>Configuration desired</th>
                        <th>Canary configuration found</th>
                        <th># of functions</th>
                        <th>Types of Canaries found + white-lists</th>
                        <th>Link</th>
                    </tr>
                </thead>

                <tbody>
            """

    for module in list_of_module:

        test_fail = not module.canary_test_result

        #generate canary by html
        canary_count_tag_html = ""
        for canary_type, canary_count in count_values_in_dic(module.dic_canary_of_functions).items():
            canary_count_tag_html += "<span class=\"label\">" + str(canary_count) + " " + str(canary_type) + "</span>  "

        canary_found = None
        list_of_canary_type_found = count_values_in_dic(module.dic_canary_of_functions).keys()
        if "XOR-CALL" in list_of_canary_type_found:
            if any(canary_type.startswith("GCC-") for canary_type in list_of_canary_type_found if canary_type != None):
                if None in list_of_canary_type_found:
                    canary_found = "XOR-Canary and GCC-Canary - Strong - BUG?"
                else:
                    canary_found = "XOR-Canary and GCC-Canary - ALL - BUG?"
            else:
                if None in list_of_canary_type_found:
                    canary_found = "XOR-Canary - Strong"
                else:
                    canary_found = "XOR-Canary - All"
        
        elif "GCC-WITH-CANARY-SCRUB" in list_of_canary_type_found and not( "GCC-INLINE" in list_of_canary_type_found or "GCC-CALL" in list_of_canary_type_found):
            if None in list_of_canary_type_found:
                canary_found = "GCC-SCRUBBING - Strong"
            else:
                canary_found = "GCC-SCRUBBING - ALL"
                
        elif "GCC-INLINE" in list_of_canary_type_found or "GCC-CALL" in list_of_canary_type_found:
            if None in list_of_canary_type_found:
                canary_found = "GCC-Canary - Strong"
            else:
                canary_found = "GCC-Canary - ALL"
        else:
            canary_count = "No canaries found"

        test_result = "<td style=\"background-color:red;color:white\">Fail</td>" if test_fail \
            else "<td style=\"background-color:green;color:white\">Passed</td>"

        html_test_table += """
                    <tr>
                        <td>%s</td>
                        %s
                        <td>%s</td>
                        <td>%s</td>
                        <td>%s</td>
                        <td>
                            %s
                        </td>
                        <td>
                            <a href="HTML_RESULTS\%s.html" class="button expanded">Open full report</a>
                        </td>
                    </tr>""" %(module.name, test_result, module.canary_type, canary_found, len(module.dic_canary_of_functions), canary_count_tag_html, module.name)

    html_test_table += """
                </tbody>
            </table>
        </div>"""

    return html_test_table

def full_report_html_filter_script_and_end():
    return """
            </body>
    </html>
    """

def generate_full_report(list_of_module, html_path):
    """Generate a full report and save on the path"""
    full_html = full_report_html_start()
    full_html += full_report_html_test_overview(list_of_module)
    full_html += full_report_html_test_description_filter_box()
    full_html += full_report_html_test_table(list_of_module)
    full_html += full_report_html_filter_script_and_end()

    with open(html_path, "w") as html_file:
        html_file.write(full_html)

#endregion

#region Generate CI Report
# ================================================================================================ #
#                                        Generate CI Report
# ================================================================================================ #

def generate_ci_report(test_name, report_path, wasFailure, test_time, result_dict):
    """Generate a small test result so the test could be integradet into the ci
    save the file ad: <report_path>/<test_name>_TestResults.xml"""

    report_content = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<testsuite tests="1" name="" timestamp="TIME_STAMP" failures="WAS_FAILURE" errors="0" time="0">
    <testcase time="TEST_TIME" name="TEST_NAME" classname="RUN_TST">
        FAILURE_MESSAGE
        RESULT
        <system-out></system-out>
        <system-err></system-err>
        <domain></domain>
        <component></component>
        <subComponent></subComponent>
        <vmsClass></vmsClass>
        <category></category>
        <excludeFromReport>false</excludeFromReport>
    </testcase>
</testsuite>"""
    FAILURE_MESSAGE = ""
    if wasFailure:
        FAILURE_MESSAGE += "<failure>Not all Ring3 process have xor-canary in all functions"
        FAILURE_MESSAGE += "\nOr the xor canary is not being aplyed correctly on Ring0"
        FAILURE_MESSAGE += "\nMake sure your changes on the build system are correct"
        FAILURE_MESSAGE += "\nPlease open arquifacts for more details (full_report.html)</failure>"
    RESULT = ""
    if "canary" in test_name:
        res = not bool(result_dict)
        if str(res) == "False":
            RESULT += '<results type="failed_modules">\n'
            for key, value in result_dict.items():
                RESULT += ' <module name= "{}" >\n'.format(key)
                for inner_key, inner_val in value.items():
                    RESULT += '     <functName name= "{}">'.format(inner_key)
                    RESULT += '"{}"</functName>\n'.format(inner_val)
                RESULT += " </module>\n"
            RESULT += '</results>\n'
        else:
            RESULT = ""
    else:
        if "pavp" in test_name or "cet" in test_name:
            res = not bool(result_dict)
            if str(res) == "False":
                RESULT += '<result>\n'
                for key in result_dict.items():
                    RESULT += '             <entryMessage> {} </entryMessage>\n'.format(str(key))
                RESULT += '</result>\n'
            else:
                RESULT = ""



    TIME_STAMP = datetime.datetime.fromtimestamp(time.time()).strftime('%H:%M:%S  %Y-%m-%d')

    WAS_FAILURE = 1 if wasFailure == True else 0
    TEST_TIME = test_time
    TEST_NAME = test_name

    report_content = report_content.replace("TIME_STAMP", str(TIME_STAMP))
    report_content = report_content.replace("WAS_FAILURE", str(WAS_FAILURE))
    report_content = report_content.replace("TEST_TIME", str(TEST_TIME))
    report_content = report_content.replace("TEST_NAME", str(TEST_NAME))
    report_content = report_content.replace("FAILURE_MESSAGE", str(FAILURE_MESSAGE))
    report_content = report_content.replace("RESULT", str(RESULT))


    report_dir = os.path.normpath(report_path)
    if not os.path.isdir(report_dir):
        os.makedirs(report_dir)
    report_path = os.path.join(report_dir, test_name + "_TestResults.xml")

    with open(report_path, "w") as report_file:
        report_file.write(report_content)

# endregion


if __name__ == "__main__":
    pass
