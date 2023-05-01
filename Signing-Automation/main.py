import os
import sys
import time

import GetLatestCode as glc
import EmailReader as er
import EmailParser as ep
import RemoveExpired as rme
import logger as log


DO_NOT_REMOVE = [r'firmware.security.cse.main']

log_path = os.path.join('signing_automation.log')
log.init_logger(log_path)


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

        messages = er.readEmail(inbox)

        if len(messages):
            print()
            log.info(f'Received {len(messages)} new Requests.')
        else:
            # log.info('No new Requests.')
            continue

        data = ep.parseEmail(messages)
        glc.create_worktree(data)

        messages = []
        print('\n| [-] Waiting for more requests', end='')

    print('\n')
    print('-----------------------')
    print("DON'T CLOSE THIS WINDOW")
    print('-----------------------')
    print('Next Loop will run in 3 minutes\n')
    exit(0)
