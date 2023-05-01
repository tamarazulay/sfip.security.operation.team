import re


area_line = re.compile(r'Area: (.*)')
category_line = re.compile(r'Category: (.*)')

kit_num_line = re.compile(r'Kit\\Image Number: (.*)')
origin_branch_line = re.compile(r'Origin Branch: (.*)')
pr_num_line = re.compile(r'Pull Request URL: (.*)')
last_sec_sign_line = re.compile(r'Last Security Signing: (.*)')


def parseEmail(messages):
    data = {}
    for i, message in enumerate(messages):
        body = message.Body

        area = area_line.search(body)
        if not area or 'Signing' not in area.group():
            continue

        category = category_line.search(body)
        if not category or 'Engineering Image' not in category.group():
            continue

        origin_branch = origin_branch_line.search(body).group(1).strip()
        last_sec_sign = last_sec_sign_line.search(body).group(1).strip()
        kit_num = kit_num_line.search(body).group(1).strip()
        pr = pr_num_line.search(body).group(1).strip()
        pr = int(pr.split('/')[-1])

        data[i] = {
            'kit_num': kit_num,
            'base_branch': origin_branch,
            'pr_number': pr,
            'last_sec_sign': last_sec_sign
        }

    return data
