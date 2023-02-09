import os
from . elf_cfi_test_ctx import *
# region full_cfi_instrumentation_report

CFI_INSTRUMENTATION_FULL_REPORT_HTML_START = """
<!doctype html>
<html class="no-js" lang="en" dir="ltr">
    <head>
        <!-- <meta http-equiv="Refresh" content="1"> -->
        <meta charset="utf-8">
        <meta http-equiv="x-ua-compatible" content="ie=edge">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>CFI Instrumentation - CFI ANALYZER</title>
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
                            <li>CFI INSTRUMENTATION REPORT</li>
                    </ul>
                </nav>        
                
                    
                <!-- navigation bar end -->
                        <h1>RESULT OF CFI Instrumentation</h1>
            </div>
        </div>
    
            <!-- test overview start -->
        <div class="row">
            <b style="font-size:24px;">Tests Overview</b>
            <table>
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
                                    <td>!TOTAL_TESTS!</td>
                                    <td>!TOTAL_TESTS_PASSED!</td>
                                    <td>!TOTAL_TESTS_FAIL!</td>
                                    <td style="background-color:!TESTS_RESULT_COLOR!;color:white">!TESTS_RESULT!</td>
                            </tr>
                    </tbody>

            </table>
        </div>
        <!-- test overview end -->
    
    
            <!-- test description start -->
        <div class="row">
                <div class="callout ">
                    <h4>
                        TEST DESCRIPTION
                    </h4>
                    <p>
                        Checks for CFI Instrumentation at each indirect call, there is the TAG check
                    </p>
                    <p>
                        All indirect function calls should be on the code in the following way:

                        <br/><b>if( *(functPtr - 4) == TAG - 1)
                        <br/>{funcPtr()} //call function
                        <br/>else
                        <br/>{panic()}</b>

                    </p>
                </div>
        </div>

            <div class="row">

            <table class="unstriped" style="border:1px">
                <thead>
                    <tr>
                        <th>File Name</th>
                        <th>Test Status</th>
                        <th>Link</th>
                    </tr>
                </thead>
                
                <tbody>

"""

CFI_INSTRUMENTATION_FULL_REPORT_LIST_TEMPLATE = """
                    <tr>
                        <td width="50%">!TEST_ELF_NAME!</td>
                        <td style="background-color:!TEST_ELF_RESULT_COLOR!;color:white">!TEST_ELF_RESULT!</td>
                        <td>
                            <a href=".\!TEST_ELF_LINK!" class="button expanded" style="margin:0px;">Open full report</a>
                        </td>
                    </tr>
"""

CFI_INSTRUMENTATION_FULL_REPORT_HTML_END = """
                </tbody>
            </table>
        </div>
            </body>
    </html>
    
"""


def generate_full_cfi_instrumentation_report(path, list_elf_cfi_ctx):
    """Generates the full report of cfi instrumentation, it call the function to generate single report for all files
    and then creates a index page for all the reports

    :arg path: the path to save the report
    :arg list_elf_cfi_ctx: list containing the ctx with the result of the cfi instrumentation tests"""

    num_of_tests = 0
    num_test_that_passed = 0
    num_test_that_fail = 0

    full_html = CFI_INSTRUMENTATION_FULL_REPORT_HTML_START
    html_list_of_test = ""

    for elf_cfi_ctx in list_elf_cfi_ctx:

        # call individual test
        generate_individual_cfi_instrumentation_report(path, elf_cfi_ctx)

        # populate the main
        if not elf_cfi_ctx.ignored:
            num_of_tests += 1
            if elf_cfi_ctx.cfi_test_result:
                num_test_that_passed += 1
            else:
                num_test_that_fail += 1

        html_list_of_test_temp = CFI_INSTRUMENTATION_FULL_REPORT_LIST_TEMPLATE
        html_list_of_test_temp = html_list_of_test_temp.replace("!TEST_ELF_NAME!", elf_cfi_ctx.name)

        test_result_msg = "Passed" if elf_cfi_ctx.cfi_test_result else "Fail"
        result_color = "green" if elf_cfi_ctx.cfi_test_result else "red"

        if elf_cfi_ctx.ignored:
            result_color = "grey"
            test_result_msg = "Ignored"

        html_list_of_test_temp = html_list_of_test_temp.replace("!TEST_ELF_RESULT!", test_result_msg)
        html_list_of_test_temp = html_list_of_test_temp.replace("!TEST_ELF_RESULT_COLOR!", result_color)
        html_list_of_test_temp = html_list_of_test_temp.replace("!TEST_ELF_LINK!", elf_cfi_ctx.name + ".html")

        html_list_of_test += html_list_of_test_temp

    full_html = full_html.replace("!TOTAL_TESTS!", str(num_of_tests))
    full_html = full_html.replace("!TOTAL_TESTS_PASSED!", str(num_test_that_passed))
    full_html = full_html.replace("!TOTAL_TESTS_FAIL!", str(num_test_that_fail))

    test_result_msg = "Passed" if not num_test_that_fail else "Fail"
    test_result_color = "green" if not num_test_that_fail else "red"
    full_html = full_html.replace("!TESTS_RESULT!", test_result_msg)
    full_html = full_html.replace("!TESTS_RESULT_COLOR!", test_result_color)

    full_html += html_list_of_test

    full_html += CFI_INSTRUMENTATION_FULL_REPORT_HTML_END

    try:
        with open(os.path.join(path + "/cfi_instrumentation_report.html"), "w+") as report_index_fd:
            report_index_fd.write(full_html)
    except IOError as err:
        print("[!] Error: {}".format(err))
        return False
    except Exception as err:
        print("[!] Error: {}".format(err))
        return False

    return True


# endregion

# region individual_cfi_instrumentation_report


CFI_INSTRUMENTATION_INDI_REPORT_HTML_START = """
<!doctype html>
<html class="no-js" lang="en" dir="ltr">
    <head>
        <!-- <meta http-equiv="Refresh" content="3"> -->
        <meta charset="utf-8">
        <meta http-equiv="x-ua-compatible" content="ie=edge">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>CFI ANALYZER - amt.elf </title>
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
                        <img src="../img/logo-white.png" width="70px" style="padding:3px;">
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
                    <li><a href="./cfi_instrumentation_report.html">TAG CHECK REPORT</a></li>
                    <li>
                        !TEST_ELF_FILE_NAME!
                    </li>
                </ul>
            </nav>


            <!-- navigation bar end -->
                <h1>RESULT OF: !TEST_ELF_FILE_NAME_2!</h1>
            </div>
        </div>

        <!-- test overview start -->
        <div class="row">
                <div class="callout ">
                    <h3>CFI Instrumentation report:</h3>
                </br>

                    <table class="hover" style="border:1px"">
                            <thead>
                                    <tr>
                                        <th># OF FUNCTIONS</th>
                                        <th># OF INDIRECT CALLS</th>
                                    </tr>
                            </thead>

                            <tbody>
                                    <tr>
                                        <td>!TEST_TOTAL_NUM_OF_FUNC!</td>
                                        <td>!TEST_TOTAL_NUM_OF_INDIRECT_CALL!</td>
                                    </tr>
                            </tbody>

                    </table>
                </div>
            </div>
            <!-- test overview end -->
        <!-- filter box start -->

            <div class="row">
                    <fieldset class="fieldset">
                        <legend style="font-size:24px;">Filter: [you can use regex]</legend>
                        <form id="filter-form">
                            <label for="f_func_name">Function(s) name</label><input id="f_func_name" type="text">
                            <input id="f_cfi_true" type="checkbox" checked><label for="f_cfi_true">
                            Filter function that all indirect call contain CFI instrumentation</label><br/>
                            <input id="f_cfi_false" type="checkbox" checked><label for="f_cfi_false">
                            Filter function that not all indirect call contain CFI instrumentation</label><br/>
                            <input id="f_cfi_none" type="checkbox" checked><label for="f_cfi_none">
                            Filter function that don't have any indirect call</label><br/>

                            <input class="button" type="submit" value="FILTER">
                        </form>
                    </fieldset>
            </div>

            <!-- filter box end -->

            <div class="row">


                <table style="border:1px" class="unstriped" id="table-with-func-names">
                    <thead>
                        <tr>
                            <th>Function Name</th>
                            <th># of indirect calls from the function</th>
                            <th>Does all off them have the CFI instrumentation?</th>
                        </tr>
                    </thead>
                    
                    <tbody>
"""

CFI_INSTRUMENTATION_INDI_REPORT_LIST_TEMPLATE = """


                        <tr "">
                            <td>!TEST_FUNCTION_NAME!</td>
                            <td>!TEST_TOTAL_NUM_OF_INDIRECT_CALL!</td>
                            <td style="background-color:!TESTS_RESULT_COLOR!;color:white;">!TEST_RESUTL!</td>
                        </tr>



"""

CFI_INSTRUMENTATION_INDI_REPORT_HTML_END = """
                    </tbody>
                </table>
            </div>


        <script>
        
        
                $(document).ready(function(){
                    $("#filter-form").submit(function( event ) {

                        //filter functions
                        $("#table-with-func-names tbody tr").each(function(index, tr_member) {

                            var func_name = $(tr_member).children("td").eq(0).text();
                            var cfi_instrumentation = $(tr_member).children("td").eq(2).text();
                            var regex_func_name = $("#f_func_name").val()

                            //check filter of cfi_true
                            if(cfi_instrumentation.toUpperCase() == "TRUE" && !$("#f_cfi_true").is(':checked'))
                            {
                                $(tr_member).hide();
                            }

                            //check filter of cfi_false
                            else if(cfi_instrumentation.toUpperCase() == "FALSE" && !$("#f_cfi_false").is(':checked'))
                            {
                                $(tr_member).hide();
                            }

                            //check filter of cfi_none
                            else if(cfi_instrumentation.toUpperCase() == "N/A" && !$("#f_cfi_none").is(':checked'))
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


def generate_individual_cfi_instrumentation_report(path, elf_cfi_ctx):
    """Generate an individual report of cfi instrumentation

    :arg path: the path to save the report
    :arg elf_cfi_ctx: the ctx with the result of the cfi instrumentation tests"""

    num_of_function = len(elf_cfi_ctx.list_of_ctx_fucn_cfi_inst_ctx_indirec_calls)

    num_of_indirect_calls = 0

    full_html = CFI_INSTRUMENTATION_INDI_REPORT_HTML_START
    full_html = full_html.replace("!TEST_ELF_FILE_NAME!", elf_cfi_ctx.name)
    full_html = full_html.replace("!TEST_ELF_FILE_NAME_2!", elf_cfi_ctx.name)

    html_function_list = ""

    for func_cfi_instrumentation_ctx in elf_cfi_ctx.list_of_ctx_fucn_cfi_inst_ctx_indirec_calls:

        num_of_indirect_calls += func_cfi_instrumentation_ctx.num_of_instrumentation_on_func

        temp_html_function_list = CFI_INSTRUMENTATION_INDI_REPORT_LIST_TEMPLATE
        temp_html_function_list = temp_html_function_list.replace("!TEST_FUNCTION_NAME!",
                                                                  func_cfi_instrumentation_ctx.__name__)
        temp_html_function_list = \
            temp_html_function_list.replace("!TEST_TOTAL_NUM_OF_INDIRECT_CALL!",
                                            str(func_cfi_instrumentation_ctx.num_of_instrumentation_on_func))

        temp_html_function_list = temp_html_function_list.replace("!TEST_RESUTL!",
                                                                  str(func_cfi_instrumentation_ctx.is_fully_instrumented))

        test_result_color = "green" if func_cfi_instrumentation_ctx.is_fully_instrumented else "red"
        temp_html_function_list = temp_html_function_list.replace("!TESTS_RESULT_COLOR!", test_result_color)


        html_function_list += temp_html_function_list

    full_html = full_html.replace("!TEST_TOTAL_NUM_OF_FUNC!", str(num_of_function))
    full_html = full_html.replace("!TEST_TOTAL_NUM_OF_INDIRECT_CALL!", str(num_of_indirect_calls))
    full_html += html_function_list
    full_html += CFI_INSTRUMENTATION_INDI_REPORT_HTML_END

    try:
        with open(os.path.join(path, elf_cfi_ctx.name + ".html"), "w+") as report_index_fd:
            report_index_fd.write(full_html)
    except IOError as err:
        print("[!] Error: {}".format(err))
        return False
    except Exception as err:
        print("[!] Error: {}".format(err))
        return False

    return True

# endregion

# region full_tag_check_report

TAG_CHECK_FULL_REPORT_HTML_START = """
<!doctype html>
<html class="no-js" lang="en" dir="ltr">
    <head>
        <!-- <meta http-equiv="Refresh" content="1"> -->
        <meta charset="utf-8">
        <meta http-equiv="x-ua-compatible" content="ie=edge">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>TAG Check - CFI ANALYZER</title>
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
                            <li>TAG CHECK REPORT</li>
                    </ul>
                </nav>


                <!-- navigation bar end -->
                        <h1>RESULT OF TAG CHECK</h1>
            </div>
        </div>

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
                                    <th>!TOTAL_TESTS!</th>
                                    <th>!TOTAL_TESTS_PASSED!</th>
                                    <th>!TOTAL_TESTS_FAIL!</th>
                                    <td style="background-color:!TESTS_RESULT_COLOR!;color:white">!TESTS_RESULT!</td>
                            </tr>
                    </tbody>

            </table>
        </div>
        <!-- test overview end -->


            <!-- test description start -->
        <div class="row">
                <div class="callout ">
                    <h4>
                        TEST DESCRIPTION
                    </h4>
                    <p>
                        Check that all function that are in the master list: (fp_db.txt file) have a tag before the
                        declaration:
                        <br/>
                        <b>
                            Example of func with tag:<br/>
                            ...<br/>
                            TAG<br/>
                            DEF Func(a,b):<br/>
                            ...
                        </b>

                    </p>
                </div>
        </div>

            <div class="row">

            <table style="border:1px" class="unstriped">
                <thead>
                    <tr>
                        <th>File Name</th>
                        <th>Test Status</th>
                        <th>Link</th>
                    </tr>
                </thead>

                <tbody>


"""

TAG_CHECK_FULL_REPORT_LIST_TEMPLATE = """
                    <tr>
                        <td width="50%">!TEST_ELF_NAME!</td>
                        <td style="background-color:!TEST_ELF_RESULT_COLOR!;color:white">!TEST_ELF_RESULT!</td>
                        <td>
                            <a href=".\!TEST_ELF_LINK!" class="button expanded" style="margin:0px;">Open full report</a>
                        </td>
                    </tr>
"""

TAG_CHECK_FULL_REPORT_HTML_END = """
                </tbody>
            </table>
        </div>
            </body>
    </html>


"""


def generate_full_tag_check_report(path, list_elf_cfi_ctx):
    """Generates the full report of cfi instrumentation, it call the function to generate single report for all files
    and then creates a index page for all the reports

    :arg path: the path to save the report
    :arg list_elf_cfi_ctx: list containing the ctx with the result of the cfi instrumentation tests"""

    num_of_tests = 0
    num_test_that_passed = 0
    num_test_that_fail = 0

    full_html = TAG_CHECK_FULL_REPORT_HTML_START
    html_list_of_test = ""

    for elf_cfi_ctx in list_elf_cfi_ctx:

        # call individual test
        generate_individual_tag_check_report(path, elf_cfi_ctx)

        # populate the main
        if not elf_cfi_ctx.ignored:
            num_of_tests += 1
            if elf_cfi_ctx.tag_test_result:
                num_test_that_passed += 1
            else:
                num_test_that_fail += 1

        html_list_of_test_temp = TAG_CHECK_FULL_REPORT_LIST_TEMPLATE
        html_list_of_test_temp = html_list_of_test_temp.replace("!TEST_ELF_NAME!", elf_cfi_ctx.name)

        test_result_msg = "Passed" if elf_cfi_ctx.tag_test_result else "Fail"
        result_color = "green" if elf_cfi_ctx.tag_test_result else "red"

        if elf_cfi_ctx.ignored:
            result_color = "grey"
            test_result_msg = "Ignored"

        html_list_of_test_temp = html_list_of_test_temp.replace("!TEST_ELF_RESULT!", test_result_msg)
        html_list_of_test_temp = html_list_of_test_temp.replace("!TEST_ELF_RESULT_COLOR!", result_color)
        html_list_of_test_temp = html_list_of_test_temp.replace("!TEST_ELF_LINK!", elf_cfi_ctx.name + ".html")

        html_list_of_test += html_list_of_test_temp

    full_html = full_html.replace("!TOTAL_TESTS!", str(num_of_tests))
    full_html = full_html.replace("!TOTAL_TESTS_PASSED!", str(num_test_that_passed))
    full_html = full_html.replace("!TOTAL_TESTS_FAIL!", str(num_test_that_fail))

    test_result_msg = "Passed" if not num_test_that_fail else "Fail"
    result_color = "green" if not num_test_that_fail else "red"

    if elf_cfi_ctx.ignored:
        result_color = "grey"
        test_result_msg = "Ignored"

    full_html = full_html.replace("!TESTS_RESULT!", test_result_msg)
    full_html = full_html.replace("!TESTS_RESULT_COLOR!", result_color)

    full_html += html_list_of_test

    full_html += TAG_CHECK_FULL_REPORT_HTML_END

    try:
        with open(os.path.join(path, "tag_check_report.html"), "w+") as report_index_fd:
            report_index_fd.write(full_html)
    except IOError as err:
        print("[!] Error: {}".format(err))
        return False
    except Exception as err:
        print("[!] Error: {}".format(err))
        return False

    return True


# endregion

# region individual_full_tag_check_report


TAG_CHECK_INDI_REPORT_HTML_START = """
<!doctype html>
<html class="no-js" lang="en" dir="ltr">
    <head>
        <!-- <meta http-equiv="Refresh" content="3"> -->
        <meta charset="utf-8">
        <meta http-equiv="x-ua-compatible" content="ie=edge">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>CFI ANALYZER - amt.elf </title>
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
                    <li><a href="./tag_check_report.html">TAG REPORT</a></li>
                    <li>
                        !TEST_ELF_FILE_NAME!
                    </li>
                </ul>
            </nav>


            <!-- navigation bar end -->
                <h1>RESULT OF: !TEST_ELF_FILE_NAME_2!</h1>
            </div>
        </div>

        <!-- test overview start -->
        <div class="row">
                <div class="callout ">
                    <h3>CFI Instrumentation report:</h3>
                    <table class="hover" style="border:1px">
                            <thead>
                                    <tr>
                                        <th>Total # of fucntions</th>
                                        <th># of fucntion with tag</th>
                                        <th># of fucntion that should have tag</th>
                                        <th># of function that fail</th>
                                    </tr>
                            </thead>

                            <tbody>
                                    <tr>
                                        <td>!TEST_TOTAL_NUM_OF_FUNC!</td>
                                        <td>!TEST_TOTAL_NUM_OF_FUNC_WITH_TAG!</td>
                                        <td>!TEST_TOTAL_NUM_OF_FUNC_SHOULD_HAVE_TAG!</td>
                                        <td>!TEST_TOTAL_NUM_OF_FUNC_THAT_FAIL!</td>
                                    </tr>
                            </tbody>
                    </table>
                </div>
            </div>
            <!-- test overview end -->
        <!-- filter box start -->

            <div class="row">
                    <fieldset class="fieldset">
                        <legend style="font-size:24px;">Filter: [you can use regex]</legend>
                        <form id="filter-form">
                            <label for="f_func_name">Function(s) name</label><input id="f_func_name" type="text">

                            <input id="f_w_tag" type="checkbox" checked><label for="f_w_tag">With tag</label>
                            <input id="f_wo_tag" type="checkbox" checked><label for="f_wo_tag">Without tag</label>

                            <input id="f_should_have_tag" type="checkbox" checked><label for="f_should_have_tag">Should have tag</label>
                            <input id="f_should_not_have_tag" type="checkbox" checked><label for="f_should_not_have_tag">Should not have tag</label>

                            <input id="f_pass" type="checkbox" checked><label for="f_pass">Result pass</label>
                            <input id="f_fail" type="checkbox" checked><label for="f_fail">Result fail</label>

                            <input class="button" type="submit" value="FILTER">
                        </form>
                    </fieldset>
            </div>

            <!-- filter box end -->

            <div class="row">


                    <table style="border:1px" class="unstriped" id="table-with-func-names">
                        <thead>
                            <tr>
                                <th>Function Name</th>
                                <th>HAS TAG</th>
                                <th>Should have TAG?</th>
                                <th>Result (True = Pass)</th>
                            </tr>
                        </thead>
                        <tbody>

"""

TAG_CHECK_INDI_REPORT_LIST_TEMPLATE = """

                                <tr style="background-color:!TESTS_RESULT_COLOR!">
                                    <td>!TEST_FUNCTION_NAME!</td>
                                    <td>!TEST_FUNC_HAS_TAG!</td>
                                    <td>!TEST_FUNC_SHOULD_HAVE_TAG!</td>
                                    <td>!TEST_RESULT!</td>
                                </tr>


"""

TAG_CHECK_INDI_REPORT_HTML_END = """

                        </tbody>
                    </table>
                </div>

            <script>
                    $(document).ready(function(){
                        $("#filter-form").submit(function( event ) {

                            //filter functions
                            $("#table-with-func-names tbody tr").each(function(index, tr_member) {

                                var func_name = $(tr_member).children("td").eq(0).text();
                                var has_tag = $(tr_member).children("td").eq(1).text();
                                var shoudl_have_tag = $(tr_member).children("td").eq(2).text();
                                var resutl = $(tr_member).children("td").eq(3).text();


                                var regex_func_name = $("#f_func_name").val()

                                //check filter of cfi_true
                                if(has_tag.toUpperCase() == "TRUE" && !$("#f_w_tag").is(':checked'))
                                {
                                    $(tr_member).hide();
                                }

                                //check filter of cfi_false
                                else if(has_tag.toUpperCase() == "FALSE" && !$("#f_wo_tag").is(':checked'))
                                {
                                    $(tr_member).hide();
                                }

                                //check filter of cfi_none
                                else if(shoudl_have_tag.toUpperCase() == "TRUE" && !$("#f_should_have_tag").is(':checked'))
                                {
                                    $(tr_member).hide();
                                }

                                //check filter of cfi_none
                                else if(shoudl_have_tag.toUpperCase() == "FALSE" && !$("#f_should_not_have_tag").is(':checked'))
                                {
                                    $(tr_member).hide();
                                }

                                //check filter of cfi_none
                                else if(resutl.toUpperCase() == "TRUE" && !$("#f_pass").is(':checked'))
                                {
                                    $(tr_member).hide();
                                }

                                //check filter of cfi_none
                                else if(resutl.toUpperCase() == "FALSE" && !$("#f_fail").is(':checked'))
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

def generate_individual_tag_check_report(path, elf_cfi_ctx):
    """Generate an individual report of cfi instrumentation

    :arg path: the path to save the report
    :arg elf_cfi_ctx: the ctx with the result of the cfi instrumentation tests"""

    num_of_function = len(elf_cfi_ctx.fucntions_tags)
    num_of_function_with_tag = len([x for x in elf_cfi_ctx.fucntions_tags if x[1] == True])
    num_of_function_should_have_tag = len(elf_cfi_ctx.func_that_should_have_tag)
    num_of_function_that_fail = 0

    full_html = TAG_CHECK_INDI_REPORT_HTML_START
    full_html = full_html.replace("!TEST_ELF_FILE_NAME!", elf_cfi_ctx.name)
    full_html = full_html.replace("!TEST_ELF_FILE_NAME_2!", elf_cfi_ctx.name)

    html_function_list = ""

    # func tag = (func_name, func_has_tag?)
    for func_tag in elf_cfi_ctx.fucntions_tags:


        func_name = func_tag[0]
        func_has_tag = func_tag[1]
        func_should_have_tag = func_name in elf_cfi_ctx.func_that_should_have_tag
        test_result = func_has_tag == func_should_have_tag
        num_of_function_that_fail += int(not test_result)

        temp_html_function_list = TAG_CHECK_INDI_REPORT_LIST_TEMPLATE
        temp_html_function_list = temp_html_function_list.replace("!TEST_FUNCTION_NAME!",
                                                                  func_name)
        temp_html_function_list = \
            temp_html_function_list.replace("!TEST_FUNC_HAS_TAG!",
                                            str(func_has_tag))

        temp_html_function_list = \
            temp_html_function_list.replace("!TEST_FUNC_SHOULD_HAVE_TAG!",
                                            str(func_should_have_tag))


        temp_html_function_list = temp_html_function_list.replace("!TEST_RESULT!",str(test_result))

        test_result_color = "#b3ffb3" if test_result else "#ffb3b3"
        temp_html_function_list = temp_html_function_list.replace("!TESTS_RESULT_COLOR!", test_result_color)

        html_function_list += temp_html_function_list

    full_html = full_html.replace("!TEST_TOTAL_NUM_OF_FUNC!", str(num_of_function))
    full_html = full_html.replace("!TEST_TOTAL_NUM_OF_FUNC_WITH_TAG!", str(num_of_function_with_tag))
    full_html = full_html.replace("!TEST_TOTAL_NUM_OF_FUNC_SHOULD_HAVE_TAG!", str(num_of_function_should_have_tag))
    full_html = full_html.replace("!TEST_TOTAL_NUM_OF_FUNC_THAT_FAIL!", str(num_of_function_that_fail))

    full_html += html_function_list
    full_html += TAG_CHECK_INDI_REPORT_HTML_END

    try:
        with open(os.path.join(path, elf_cfi_ctx.name) + ".html", "w+") as report_index_fd:
            report_index_fd.write(full_html)
    except IOError as err:
        print("[!] Error: {}".format(err))
        return False
    except Exception as err:
        print("[!] Error: {}".format(err))
        return False

    return True


# endregion

# region full_tag_count_report


TAG_COUNT_FULL_REPORT_HTML_START = """
<!doctype html>
<html class="no-js" lang="en" dir="ltr">
    <head>
        <!-- <meta http-equiv="Refresh" content="1"> -->
        <meta charset="utf-8">
        <meta http-equiv="x-ua-compatible" content="ie=edge">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>TAG COUNT - CFI ANALYZER</title>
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
                            <li>TAG COUNT REPORT</li>
                    </ul>
                </nav>        
                
                    
                <!-- navigation bar end -->
                        <h1>RESULT OF TAG COUNT</h1>
            </div>
        </div>
    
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
                                    <td>!TOTAL_TEST!</td>
                                    <td>!TOTAL_TEST_PASSED!</td>
                                    <td>!TOTAL_TEST_FAIL!</td>
                                    <td style="background-color:!TOTAL_TEST_RESULT_COLOR!;color:white">!TOTAL_TEST_RESULT!</td>
                            </tr>
                    </tbody>

            </table>
        </div>
        <!-- test overview end -->
    
    
            <!-- test description start -->
        <div class="row">
                <div class="callout ">
                    <h4>
                        TEST DESCRIPTION
                    </h4>
                    <p>
                        This test checks that the only place there is a TAG is before a function, if a TAG is in places
                        other then before function, it could create gadgets
                    </p>

                </div>
        </div>

            <div class="row">

            <table style="border:1px" class="unstriped">
                <thead>
                    <tr>
                        <th>File Name</th>
                        <th>Test Status</th>
                    </tr>
                </thead>
                
                <tbody>

"""

TAG_COUNT_FULL_REPORT_LIST_TEMPLATE = """
                    <tr>
                        <td width="75%">!TOTAL_FILE_NAME!</td>
                        <td style="background-color:!TOTAL_FILE_TEST_RESULT_COLOR!;color:white">!TOTAL_FILE_TEST_RESULT!</td>

                    </tr>
"""

TAG_COUNT_FULL_REPORT_HTML_END = """
                </tbody>
            </table>
        </div>
            </body>
    </html>
"""

def generate_full_tag_count_report(path, list_elf_cfi_ctx):
    """Generates the full report of cfi instrumentation, it call the function to generate single report for all files
    and then creates a index page for all the reports

    :arg path: the path to save the report
    :arg list_elf_cfi_ctx: list containing the ctx with the result of the cfi instrumentation tests"""

    num_of_tests = 0
    num_test_that_passed = 0
    num_test_that_fail = 0

    full_html = TAG_COUNT_FULL_REPORT_HTML_START
    html_list_of_test = ""

    for elf_cfi_ctx in list_elf_cfi_ctx:

        # populate the main

        # if the file should be ignored, do not count it
        if not elf_cfi_ctx.ignored:
            num_of_tests += 1
            if elf_cfi_ctx.tag_count_test_result:
                num_test_that_passed += 1
            else:
                num_test_that_fail += 1

        html_list_of_test_temp = TAG_COUNT_FULL_REPORT_LIST_TEMPLATE
        html_list_of_test_temp = html_list_of_test_temp.replace("!TOTAL_FILE_NAME!", elf_cfi_ctx.name)

        test_result_msg = "Passed" if elf_cfi_ctx.tag_count_test_result else "Fail"
        result_color = "green" if elf_cfi_ctx.tag_count_test_result else "red"

        if elf_cfi_ctx.ignored:
            result_color = "grey"
            test_result_msg = "Ignored"

        html_list_of_test_temp = html_list_of_test_temp.replace("!TOTAL_FILE_TEST_RESULT!", str(test_result_msg))

        html_list_of_test_temp = html_list_of_test_temp.replace("!TOTAL_FILE_TEST_RESULT_COLOR!", result_color)

        html_list_of_test += html_list_of_test_temp

    full_html = full_html.replace("!TOTAL_TEST!", str(num_of_tests))
    full_html = full_html.replace("!TOTAL_TEST_PASSED!", str(num_test_that_passed))
    full_html = full_html.replace("!TOTAL_TEST_FAIL!", str(num_test_that_fail))

    test_result_msg = "Passed" if not num_test_that_fail else "Fail"
    full_html = full_html.replace("!TOTAL_TEST_RESULT!", test_result_msg)

    test_result_color = "green" if not num_test_that_fail else "red"
    full_html = full_html.replace("!TOTAL_TEST_RESULT_COLOR!", test_result_color)

    full_html += html_list_of_test

    full_html += TAG_CHECK_FULL_REPORT_HTML_END

    try:

        with open(os.path.join(path, "tag_count_report.html"), "w+") as report_index_fd:
            report_index_fd.write(full_html)
    except IOError as err:
        print("[!] Error: {}".format(err))
        return False
    except Exception as err:
        print("[!] Error: {}".format(err))
        return False

    return True


# endregion

# region index_page

INDEX_PAGE_HTML = """

<!doctype html>
<html class="no-js" lang="en" dir="ltr">
    <head>
        <meta charset="utf-8">
        <meta http-equiv="x-ua-compatible" content="ie=edge">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>CFI ANALYZER - Full report</title>
        <link rel="stylesheet" href="./css/foundation.css">
        <link rel="stylesheet" href="./css/app.css">
        <script src="./js/app.js"></script>
        <script src="./js/jquery.min.js"></script>
    </head>
       
    <body>

        <!-- top bar start -->
        <div class="top-bar">
            <div class="top-bar-left">
                <div class="row expanded">
                    <div class="column">
                        <img src="./img/logo-white.png" / width="70px" style="padding:3px;">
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
                        <h1>SW F-CFI ANALYZER - Full report</h1>
            </div>
        </div>
    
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
                                    <th>!TEST_TOTAL_NUM!</th>
                                    <th>!TEST_TOTAL_PASSED!</th>
                                    <th>!TEST_TOTAL_FAIL!</th>
                                    <td style="background-color:!TEST_FINAL_RESULT_COLOR!;color:white">!TEST_FINAL_RESULT!</td>
                            </tr>
                    </tbody>

            </table>
        </div>
        <!-- test overview end -->
    
    
            <!-- test description start -->
        <div class="row">
                <div class="callout ">
                    <h4>
                        TEST DESCRIPTION
                    </h4>
                    <p>
                        This authomation runed 3 difrente types of test that are crutial to make sure the CFI was added to the CSME FW accordingly with the FAS.
                    </p>
                    <br/>
                    <p>
                            <b>Test #1:</b> TAG Check - check that all function that should contain a TAG before the function definition do actually have a tag
                    </p>
                    <p>
                            <b>Test #2:</b> CFI Instrumentation - check that all indirect call has the instrumentation on it
                    </p>
                    <p>
                            <b>Test #3:</b> TAG Count - check that the only place a tag-byte-sequence can be found is before a function and in no other place, it check if number of functions that has a tag, correspondswith the number of times the TAG is found in the binary
                            
                    </p>

                </div>
        </div>

            <div class="row">

            <table style="border:1px" class="unstriped">
                <thead>
                    <tr>
                        <th>Test Name</th>
                        <th>Test Status</th>
                        <th>Link</th>
                    </tr>
                </thead>
                
                <tbody>
            
                    <tr>
                        <td width="50%">TAG CHECK</td>
                        <td style="background-color:!TEST_TAG_CHECK_RESULT_COLOR!;color:white">!TEST_TAG_CHECK_RESULT!</td>
                        <td>
                            <a href="!TEST_TAG_CHECK_LINK!" class="button expanded" style="margin:0px;">Open full report</a>
                        </td>
                    </tr>
                    <tr>
                        <td>CFI INSTRUMENTATION</td>
                        <td style="background-color:!TEST_CFI_INSTRU_RESULT_COLOR!;color:white">!TEST_CFI_INSTRU_RESULT!</td>
                        <td>
                            <a href="!TEST_CFI_INSTRU_LINK!" class="button expanded" style="margin:0px;">Open full report</a>
                        </td>
                    </tr>
                    <tr>
                        <td>TAG COUNT</td>
                        <td style="background-color:!TEST_TAG_COUNT_RESULT_COLOR!;color:white" style="margin:0px;">!TEST_TAG_COUNT_RESULT!</td>
                        
                        <td>
                            <a href="!TEST_TAG_COUNT_LINK!" class="button expanded" style="margin:0px;">Open full report</a>
                        </td>
                    </tr> 
                </tbody>
            </table>
        </div>
            </body>
    </html>
    
"""

def generate_index_page(path,
                        tag_check_result,
                        cfi_instru_result,
                        tag_count_result):
    """Generates the index page for all the tests

    :arg path: the path to save the report
    :arg list_elf_cfi_ctx: list containing the ctx with the result of the cfi instrumentation tests"""

    num_of_tests = 3
    num_test_that_passed = tag_check_result + tag_count_result + cfi_instru_result
    num_test_that_fail = int(not tag_check_result) + int(not tag_count_result) + int(not cfi_instru_result)

    full_html = INDEX_PAGE_HTML

    tag_check_link = os.path.join("TAG_CHECK_RESULTS/tag_check_report.html")
    tag_count_link = os.path.join("TAG_COUNT_RESULT/tag_count_report.html")
    cfi_instru_link = os.path.join("CFI_INS_HTML_RESULTS/cfi_instrumentation_report.html")
    
    full_html = full_html.replace("!TEST_TOTAL_NUM!", str(num_of_tests))
    full_html = full_html.replace("!TEST_TOTAL_PASSED!", str(num_test_that_passed))
    full_html = full_html.replace("!TEST_TOTAL_FAIL!", str(num_test_that_fail))

    final_result_color = "green" if not num_test_that_fail else "red"
    final_result_msg = "Passed" if not num_test_that_fail else "Fail"

    full_html = full_html.replace("!TEST_FINAL_RESULT_COLOR!", final_result_color)
    full_html = full_html.replace("!TEST_FINAL_RESULT!", final_result_msg)


    full_html = full_html.replace("!TEST_TAG_CHECK_LINK!", tag_check_link)
    full_html = full_html.replace("!TEST_CFI_INSTRU_LINK!", cfi_instru_link)
    full_html = full_html.replace("!TEST_TAG_COUNT_LINK!", tag_count_link)

    tag_count_color = "green" if tag_count_result else "red"
    tag_count_result_msg = "Passed" if tag_count_result else "Fail"
    tag_check_color = "green" if tag_check_result else "red"
    tag_check_result_msg = "Passed" if tag_check_result else "Fail"
    cfi_intru_color = "green" if cfi_instru_result else "red"
    cfi_intru_result_msg = "Passed" if cfi_instru_result else "Fail"

    full_html = full_html.replace("!TEST_TAG_CHECK_RESULT_COLOR!", tag_check_color)
    full_html = full_html.replace("!TEST_TAG_CHECK_RESULT!", tag_check_result_msg)

    full_html = full_html.replace("!TEST_TAG_COUNT_RESULT_COLOR!", tag_count_color)
    full_html = full_html.replace("!TEST_TAG_COUNT_RESULT!", tag_count_result_msg)

    full_html = full_html.replace("!TEST_CFI_INSTRU_RESULT_COLOR!", cfi_intru_color)
    full_html = full_html.replace("!TEST_CFI_INSTRU_RESULT!", cfi_intru_result_msg)

    try:
        with open(os.path.join(path, "full_report.html"), "w+") as report_index_fd:
            report_index_fd.write(full_html)
    except IOError as err:
        print("[!] Error: {}".format(err))
        return False
    except Exception as err:
        print("[!] Error: {}".format(err))
        return False

    return True

# endregion


# region index_page_hw_cfi

INDEX_PAGE_HTML_HW_CFI = """

<!doctype html>
<html class="no-js" lang="en" dir="ltr">
    <head>
        <meta charset="utf-8">
        <meta http-equiv="x-ua-compatible" content="ie=edge">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>CFI ANALYZER - Full report</title>
        <link rel="stylesheet" href="./css/foundation.css">
        <link rel="stylesheet" href="./css/app.css">
        <script src="./js/app.js"></script>
        <script src="./js/jquery.min.js"></script>
    </head>

    <body>

        <!-- top bar start -->
        <div class="top-bar">
            <div class="top-bar-left">
                <div class="row expanded">
                    <div class="column">
                        <img src="./img/logo-white.png" / width="70px" style="padding:3px;">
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
                        <h1>HW F-CFI ANALYZER - Full report</h1>
            </div>
        </div>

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
                                    <th>!TEST_TOTAL_NUM!</th>
                                    <th>!TEST_TOTAL_PASSED!</th>
                                    <th>!TEST_TOTAL_FAIL!</th>
                                    <td style="background-color:!TEST_FINAL_RESULT_COLOR!;color:white">!TEST_FINAL_RESULT!</td>
                            </tr>
                    </tbody>

            </table>
        </div>
        <!-- test overview end -->


            <!-- test description start -->
        <div class="row">
                <div class="callout ">
                    <h4>
                        TEST DESCRIPTION
                    </h4>
                    <p>
                        This authomation runed 2 difrente types of test that are crutial to make sure the CFI was added to the CSME FW accordingly with the FAS.
                    </p>
                    <br/>
                    <p>
                            <b>Test #1:</b> TAG Check - check that all function that should contain a TAG before the function definition do actually have a tag
                    </p>
                    <p>
                            <b>Test #2:</b> TAG Count - check that the only place a tag-byte-sequence can be found is before a function and in no other place, it check if number of functions that has a tag, correspondswith the number of times the TAG is found in the binary

                    </p>

                </div>
        </div>

            <div class="row">

            <table style="border:1px" class="unstriped">
                <thead>
                    <tr>
                        <th>Test Name</th>
                        <th>Test Status</th>
                        <th>Link</th>
                    </tr>
                </thead>

                <tbody>

                    <tr>
                        <td width="50%">TAG CHECK</td>
                        <td style="background-color:!TEST_TAG_CHECK_RESULT_COLOR!;color:white">!TEST_TAG_CHECK_RESULT!</td>
                        <td>
                            <a href="!TEST_TAG_CHECK_LINK!" class="button expanded" style="margin:0px;">Open full report</a>
                        </td>
                    </tr>
                    <tr>
                        <td>TAG COUNT</td>
                        <td style="background-color:!TEST_TAG_COUNT_RESULT_COLOR!;color:white" style="margin:0px;">!TEST_TAG_COUNT_RESULT!</td>

                        <td>
                            <a href="!TEST_TAG_COUNT_LINK!" class="button expanded" style="margin:0px;">Open full report</a>
                        </td>
                    </tr> 
                </tbody>
            </table>
        </div>
            </body>
    </html>

"""


def generate_index_page_hw_cfi(path,
                        tag_check_result,
                        tag_count_result):
    """Generates the index page for all the tests

    :arg path: the path to save the report
    :arg list_elf_cfi_ctx: list containing the ctx with the result of the cfi instrumentation tests"""

    num_of_tests = 2
    num_test_that_passed = tag_check_result + tag_count_result
    num_test_that_fail = int(not tag_check_result) + int(not tag_count_result)

    full_html = INDEX_PAGE_HTML_HW_CFI

    tag_check_link = os.path.join("TAG_CHECK_RESULTS", "tag_check_report.html")
    tag_count_link = os.path.join("TAG_COUNT_RESULT", "tag_count_report.html")

    full_html = full_html.replace("!TEST_TOTAL_NUM!", str(num_of_tests))
    full_html = full_html.replace("!TEST_TOTAL_PASSED!", str(num_test_that_passed))
    full_html = full_html.replace("!TEST_TOTAL_FAIL!", str(num_test_that_fail))

    final_result_color = "green" if not num_test_that_fail else "red"
    final_result_msg = "Passed" if not num_test_that_fail else "Fail"

    full_html = full_html.replace("!TEST_FINAL_RESULT_COLOR!", final_result_color)
    full_html = full_html.replace("!TEST_FINAL_RESULT!", final_result_msg)

    full_html = full_html.replace("!TEST_TAG_CHECK_LINK!", tag_check_link)
    full_html = full_html.replace("!TEST_TAG_COUNT_LINK!", tag_count_link)

    tag_count_color = "green" if tag_count_result else "red"
    tag_count_result_msg = "Passed" if tag_count_result else "Fail"
    tag_check_color = "green" if tag_check_result else "red"
    tag_check_result_msg = "Passed" if tag_check_result else "Fail"

    full_html = full_html.replace("!TEST_TAG_CHECK_RESULT_COLOR!", tag_check_color)
    full_html = full_html.replace("!TEST_TAG_CHECK_RESULT!", tag_check_result_msg)

    full_html = full_html.replace("!TEST_TAG_COUNT_RESULT_COLOR!", tag_count_color)
    full_html = full_html.replace("!TEST_TAG_COUNT_RESULT!", tag_count_result_msg)

    try:
        with open(os.path.join(path, "full_report.html"), "w+") as report_index_fd:
            report_index_fd.write(full_html)
    except IOError as err:
        print("[!] Error: {}".format(err))
        return False
    except Exception as err:
        print("[!] Error: {}".format(err))
        return False

    return True

# endregion
