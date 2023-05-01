import os
import smtplib
import ssl
from email.message import EmailMessage


smtp_server = "smtp.intel.com"
port = 25  # For starttls

# Create a secure SSL context
# context = ssl.create_default_context()

fromaddr = "sys_secop@intel.com"
# toaddr = ['idan.mashriki@intel.com', 'Idan.Levy@intel.com', 'izhak.haddad@intel.com']
toaddr = ['idan.mashriki@intel.com']


def SendInfoEmail(message, error):
    msg = EmailMessage()
    msg['From'] = fromaddr
    msg['To'] = ', '.join(toaddr)

    if error:
        msg['Subject'] = "New Ticket Error"
    else:
        msg['Subject'] = "New Ticket Received"

    tbl_fmt = '''
    <body> 
    <br><b style="font-size:20px;">{}</b>
    </body>
    '''

    email_content = tbl_fmt.format(message)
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
