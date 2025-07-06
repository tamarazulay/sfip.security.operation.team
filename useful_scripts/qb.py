import requests
from requests.auth import HTTPBasicAuth
import json

# Configuration
quickbuild_url = 'https://sfip-qb.intel.com/'
build_id = '35594350'  # Replace with your actual build ID
username = 'imashrik'  # Replace with your QuickBuild username
password = 'your_password'  # Replace with your QuickBuild password

# API endpoint to get build logs
log_url = f'{quickbuild_url}/build/{build_id}/log'

# Make the request
# response = requests.get(log_url, auth=HTTPBasicAuth(username, password))

headers = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
    "Accept-Encoding": "gzip, deflate, br, zstd",
    "Accept-Language": "en-US,en;q=0.9,he-IL;q=0.8,he;q=0.7",
    "Connection": "keep-alive",
    "Cookie": "BadgeType=BB; CNCampusCode=JR; IDSID=imashrik; isManager=N; ajs_user_id=%2237797135%22; ajs_group_id=null; ajs_anonymous_id=%227c234222-a658-4c15-8b0c-2ca59ab3d96b%22; _ga_1EP6SZCC99=GS1.2.1688314362.1.1.1688315068.0.0.0; _ga_5KTC5JJ8TN=GS1.1.1690702771.1.0.1690702779.0.0.0; ELOQUA=GUID=B10B2FD8FE8B48AFB202074786B57DD7; kndctr_AD2A1C8B53308E600A490D4D_AdobeOrg_identity=CiYwNDM1ODczOTE3ODMwMTk3Njk0MjY3MjQ0MDIwMTU5OTg0NzAwNlIRCJX7uZ%2DIMBABGAEqBElSTDHwAefLqOe%5FMQ%3D%3D; _cs_id=d10e5163-4ec7-a23f-ea83-36bb82fb398c.1700755285.1.1700756180.1700755285.1589385054.1734919285642; _ga_1LMP9KTFCW=GS1.2.1715843465.3.1.1715843465.0.0.0; _ga_LX0432QWRB=GS1.1.1717929016.19.0.1717929016.0.0.0; _ga_9R1P12RY7W=GS1.2.1719923031.14.0.1719923031.60.0.0; _ga=GA1.1.788564060.1651481257; _ga_FCV7KMVKVS=GS1.1.1720708550.194.0.1720708550.60.0.0; rxVisitor=1721123936701AKVCAIMGHHOEFCDA1J2BNU8GHPV21PF7; dtSa=-; JSESSIONID_8443=node0k50mgqmot7jk1heghz90m60dg157734.node0; theme=dark; dtCookie=v_4_srv_7_sn_D9607875C641012AFB4F7DDCD9DC059B_app-3Aea7c4b59f27d43eb_1_app-3Afee8e29ce6a1824b_1_app-3A210ab8c36200f18b_1_ol_0_perc_100000_mul_1; rxvt=1721130225104|1721127828323; dtPC=7$323944083_784h-vHEUGAKWLAMAGFAPETMUTIHHUDUPAEAEH-0e0",
    "Host": "sfip-qb.intel.com",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
    "Upgrade-Insecure-Requests": "1",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "sec-ch-ua": "\"Not/A)Brand\";v=\"8\", \"Chromium\";v=\"126\", \"Google Chrome\";v=\"126\"",
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": "\"Windows\""
}

response = requests.get(log_url, headers=headers)

# Check if the request was successful
if response.status_code == 200:
    log_content = response.text
    # Save the log to a file
    with open('build_log.txt', 'w') as log_file:
        log_file.write(log_content)
    print('Log downloaded and saved as build_log.txt')
else:
    print(f'Failed to download log. Status code: {response.status_code}')
    print(f'Response: {response.text}')
