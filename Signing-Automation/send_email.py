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

# subtitle_layout = """
# <h2 style="font-size: 18px; color: #666; margin-top: 5px; margin-bottom: 0;">
#   {subtitle}
# </h2>
# """

layout = r"""
<body>
  <h1 style="font-size: 24px; margin-top: 20px; margin-bottom: 0; color: {title_color};">
      {title}
  </h1>
  <p style="font-size: 16px; color: #333; line-height: 1.5; margin-top: 10px; margin-bottom: 20px; padding: 0 20px;">
      {more_info}
  </p>
</body>
"""


def SendInfoEmail(title, more_info, pr, error):
    msg = EmailMessage()
    msg['From'] = fromaddr
    msg['To'] = ', '.join(toaddr)

    if error:
        msg['Subject'] = f"New Ticket Error - PR No. {pr}"
        title_color = "red"
    else:
        msg['Subject'] = f"New Ticket Received - PR No. {pr}"
        title_color = r"#333"

    email_content = layout.format(title=title, more_info=more_info, title_color=title_color)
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
        return
    finally:
        server.quit()
