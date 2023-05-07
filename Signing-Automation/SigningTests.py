import re

import EmailReader as er


def CheckPVBit(inbox, data):
    pv_bit_pattern = r"PV Bit:\s*(ON|OFF)"

    css_mails = er.getCSSMail(inbox, data['kit_num'])
    if not css_mails:
        # Cant find CSS mail
        return None
    # print(css_mails.Body)
    for mail in css_mails:
        if data['kit_num'] in mail.Subject:
            match = re.search(pv_bit_pattern, mail.Body)
            if match:
                pv_bit = match.group(1)
                return pv_bit == 'ON'
            else:
                return None
    else:
        return None
