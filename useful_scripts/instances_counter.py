import subprocess
import time

instance_identifiers = {'ese1': False,
                       'ese2': False,
                       'ese3': False,
                       'ese4': False,
                       'ese5': False,
                       'ese6': False,
                       'ese7': False,
                       'ese8': False,
                       'ese9': False,
                       'ese10': False,
                       'ese11': False,
                       'ese12': False}

def get_running_instances():
    docker_ps_output = subprocess.check_output(['docker', 'ps'], universal_newlines=True)

    running_instances = [identifier for identifier in instance_identifiers.keys() if identifier in docker_ps_output]

    return running_instances

for _ in range(5):
    running_instances = get_running_instances()
    for instance in running_instances:
        instance_identifiers[instance] = True
    
    time.sleep(0.8)

count = sum(instance_identifiers.values())
print(count)
