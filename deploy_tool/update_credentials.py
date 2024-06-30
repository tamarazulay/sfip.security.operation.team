import argparse
import yaml

default_credentials_file = '/home/secop/ese1/core/fuzzer_gen4/config/credentials.yaml'


def ask_for_input(field_name, current_value):
    new_value = input(f"{field_name} [{current_value}]: ").strip()
    return new_value if new_value else current_value

def update_credentials(credentials):
    # Ask the user for input
    print("Please confirm or enter new values for the following fields:")
    if args.ip:
        credentials['ip'] = args.ip
    else:
        credentials['ip'] = ask_for_input('IP', credentials['ip'])

    if args.host_name:
        credentials['host_name'] = args.host_name
    else:
        credentials['host_name'] = ask_for_input('Host Name', credentials['host_name'])

    if args.password:
        credentials['password'] = args.password
    else:
        credentials['password'] = ask_for_input('Password', credentials['password'])

def save_credentials(credentials, credentials_file):
    # Save the updated YAML file
    with open(credentials_file, 'w') as file:
        yaml.safe_dump(credentials, file, default_flow_style=False)

def update_log_server_data():
    # Ask the user for input
    print("Please confirm or enter new values for the following fields:")
    credentials['ip'] = ask_for_input('IP', credentials['ip'])
    credentials['host_name'] = ask_for_input('Host Name', credentials['host_name'])
    credentials['password'] = ask_for_input('Password', credentials['password'])

    # Save the updated YAML file
    with open(credentials_file, 'w') as file:
        yaml.safe_dump(credentials, file, default_flow_style=False)

parser = argparse.ArgumentParser(description='Update credentials data.')
parser.add_argument('update_type', choices=['peach', 'log_server'], help='Type of data to update (peach or log_server)')
parser.add_argument('--ip', help='Optional ip')
parser.add_argument('--host_name', help='Optional host name')
parser.add_argument('--password', help='Optional password')

args = parser.parse_args()

# Load the YAML file
with open(default_credentials_file, 'r') as file:
    credentials = yaml.safe_load(file)

if args.update_type == 'peach':
    update_credentials(credentials)
    save_credentials(credentials, default_credentials_file)
elif args.update_type == 'log_server':
    update_log_server_data()

print("Credentials have been updated.")
