import os
import sys
import time
import yaml

import GetLatestCode as glc
import EmailReader as er
import EmailParser as ep
import RemoveExpired as rme
import SigningTests as st
import logger as log
import send_email as email


DO_NOT_REMOVE = [r'firmware.security.cse.main']

log_path = os.path.join('signing_automation.log')
log.init_logger(log_path)
result = None


if __name__ == '__main__':
    log.info('Searching for old folders to remove...')
    rme.removeExpired(DO_NOT_REMOVE)

    log.info('Pruning deleted worktrees...')
    cmd = 'git worktree prune'
    glc.execute_cmd(cmd, glc.PATH_TEMPLATE)

    log.info('Starting new Outlook session...')
    inbox = er.startSession()
    log.info('New session created successfully')
    print('| [-] Waiting for requests', end='')

    for i in range(30):
        time.sleep(2)
        print('.', end='')
        sys.stdout.flush()

        message = er.readEmail(inbox)

        if message:
            print()
            log.info(f'Received 1 new Request.')
        else:
            continue

        data = ep.parseEmail(message)

        pr = data['pr_number']
        kit = data['kit_num']
        more_info = f"PR Number: {pr}<br>Kit: {kit}"

        pv_bit = st.CheckPVBit(inbox, data)
        if pv_bit:
            log.info('PV BIT iS ON')

            more_info += "<br>PV Bit: ON"

            result = glc.create_worktree(data)

        elif pv_bit is None:
            log.info("Can't find PV bit status")

            more_info += "<br>Can't find PV bit status. Please check manually."

            result = glc.create_worktree(data)

        elif not pv_bit:
            log.info('PV BIT iS OFF')

            title = 'No Need To Sign!'
            more_info += "<br>PV Bit: OFF"
            error = False

        if result:
            title = result['title']
            error = result['error']
            if 'more_info' in result:
                more_info += result['more_info']

        email.SendInfoEmail(title=title,
                            more_info=more_info,
                            pr=pr,
                            error=error)

        print('\n| [-] Waiting for more requests', end='')

    print('\n')
    print('-----------------------')
    print("DON'T CLOSE THIS WINDOW")
    print('-----------------------')
    print('Next Loop will run in 3 minutes\n')
    exit(0)
