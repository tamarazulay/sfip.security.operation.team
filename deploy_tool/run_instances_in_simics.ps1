# Get the start and end numbers for the loop from the command line arguments
$start = [int]$args[0]
$end = [int]$args[1]

# Get the simics script from the command line arguments
$simics_script = $args[2]

# Get the is_asan flag from the command line arguments
$is_asan = $args[3]

$base_port = 1235
for ($i = $start; $i -le $end; $i++) {
    $port = $base_port + $i

    # Construct the base command
    $command = "wt -w 0 --title ese$i -d ~/ese$i/cicd/simics --% wsl python start_simics_docker.py"
    $command += " --script $simics_script"
    $command += " --container_name ese$i"
    $command += " --port $port"
    $command += " --extra_args 'INSTANCE=ese$i'"

    # Append the is_asan flag if equals to 'y'
    if ($is_asan -eq 'y') {
        $command += " --asan"
    }

    # Append the command to keep the shell open
    $command += ' \; $SHELL'

    # Run the command
    Invoke-Expression $command

    # Wait for 5 seconds before the next iteration for slaves, 30 seconds for master
    # If iterationNumber is provided, add (iterationNumber / 1000 * 3) to the master's sleep duration
    $sleepDuration = if ($i -ge 2) {
        5
    } else {
        30
    }

    # Print the number of seconds to wait
    Write-Host "Waiting for $sleepDuration seconds... (Press any key to skip)"

    # Wait with a countdown on the same line and allow skipping by pressing any key
    for ($countdown = $sleepDuration; $countdown -gt 0; $countdown--) {
        if ($Host.UI.RawUI.KeyAvailable) {
            Write-Host -NoNewline "`rSkipping wait time...    "
            break
        }
        Write-Host -NoNewline "`rRemaining wait time: $countdown second(s)...    "
        Start-Sleep -Seconds 1
    }

    # Clear the line after the countdown is complete
    Write-Host -NoNewline "`r" + (' ' * 50) + "`r"
}