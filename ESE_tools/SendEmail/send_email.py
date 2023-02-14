import os
import smtplib
import ssl
from email.message import EmailMessage


def SendErrorEmail(projname, testname):
    smtp_server = "smtp.intel.com"
    port = 25  # For starttls
    # Create a secure SSL context
    # context = ssl.create_default_context()
    fromaddr = "sys_secore@intel.com"
    # toaddr = ['idan.mashriki@intel.com', 'Idan.Levy@intel.com', 'izhak.haddad@intel.com', 'cse.fw.fox.vc.extended@intel.com'] # TODO restore changes
    toaddr = ['idan.mashriki@intel.com']
    # buildid = os.getenv('UNIQUE_BUILD_ID') # TODO restore changes
    buildid = 'xxxxx'
    qb_link = "https://sfip-qb.intel.com/build/" + buildid
    # build_version = os.getenv('MAJOR_NUMBER') + "." + os.getenv('MINOR_NUMBER') + "." + os.getenv('HOT_FIX_NUMBER') + "." + os.getenv('VER_BUILD') # TODO restore changes
    build_version = 'xxxxx'
    msg = EmailMessage()
    msg['From'] = fromaddr
    msg['To'] = ', '.join(toaddr)
    msg['Subject'] = f"{testname} test failed in {projname}"
    tbl_fmt = '''
    <head style="color:red;font-size:35px;">WARNING</head>
    <body> 
        <br><b style="font-size:20px;">The {} test failed in {} kit</b>
        <p></p>
         <br><b>link to the failure: {}</b>
        <br><b>kit version: {}</b>
    </body>
    '''
    email_content = tbl_fmt.format(testname, projname, qb_link, build_version)
    msg.add_header('Content-Type', 'text/html')
    msg.set_payload(email_content)
    text = msg.as_string()
    # Try to log in to server and send email
    try:
        server = smtplib.SMTP(smtp_server, port)
        server.connect(smtp_server)
        # Send email to all recipients
        for mail_to in toaddr:
            server.sendmail(fromaddr, mail_to, text)
    except Exception as e:
        # Print any error messages to stdout
        print(e)
    finally:
        server.quit()
