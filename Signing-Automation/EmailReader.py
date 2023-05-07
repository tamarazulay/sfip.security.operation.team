import re
import win32com.client
import logger as log


new_ticket = re.compile(r'created a new ticket')


def startSession():
    try:
        outlook = win32com.client.GetActiveObject("Outlook.Application")
    except:
        outlook = win32com.client.Dispatch("Outlook.Application")
    mapi = outlook.GetNamespace("MAPI")
    inbox = mapi.GetDefaultFolder(6)
    return inbox


def readEmail(inbox):
    try:
        # mails = []
        messages = inbox.Items
        messages = messages.Restrict("[Unread] = true")
        for message in messages:
            if message.UnRead and new_ticket.search(message.Body.split('\n')[1]):
                # mails.append(message)
                message.UnRead = False  # Mark the email as read
                message.Save()  # Mark the email as read by saving it
                return message

        # return mails
    except Exception as e:
        log.exception(f"Error: {str(e)}")
        return None
        # return []


def getCSSMail(inbox, subject):
    try:
        log.info(subject)
        css_folder = inbox.Folders('CSS-Signing')

        messages = css_folder.Items
        if messages.Count == 0:
            print(0)
            return None
        return messages

    except Exception as e:
        log.exception(f"Error: {str(e)}")
        return None
