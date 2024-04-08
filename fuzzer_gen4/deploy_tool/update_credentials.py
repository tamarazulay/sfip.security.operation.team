import yaml

credentials_file = '/home/secop/ese1/core/fuzzer_gen4/config/credentials.yaml'

def ask_for_input(field_name, current_value):
    new_value = input(f"{field_name} [{current_value}]: ").strip()
    return new_value if new_value else current_value

# Load the YAML file
with open(credentials_file, 'r') as file:
    credentials = yaml.safe_load(file)

# Ask the user for input
print("Please confirm or enter new values for the following fields:")
credentials['ip'] = ask_for_input('IP', credentials['ip'])
credentials['host_name'] = ask_for_input('Host Name', credentials['host_name'])
credentials['password'] = ask_for_input('Password', credentials['password'])

# Save the updated YAML file
with open(credentials_file, 'w') as file:
    yaml.safe_dump(credentials, file, default_flow_style=False)

print("Credentials has been updated.")
