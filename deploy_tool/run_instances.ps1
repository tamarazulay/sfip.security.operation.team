# Get the start and end numbers for the loop from the command line arguments
$start = [int]$args[0]
$end = [int]$args[1]

# Get the config path from the command line arguments
$file = $args[2]

# Get the is_asan flag from the command line arguments
$is_asan = $args[3]

# Initialize variables for seed, iteration number, and instrument with default values
$seed = $null
$iterationNumber = $null
$instrument = $null

# Check if the instrument is provided (5th argument)
if ($args.Count -gt 4 -and $args[4] -ne $null) {
    $instrument = $args[4]
}

# Check if the seed is provided (6th argument)
if ($args.Count -gt 5 -and $args[5] -ne $null) {
    $seed = [int]$args[5]
}

# Check if the iteration number is provided (7th argument)
if ($args.Count -gt 6 -and $args[6] -ne $null) {
    $iterationNumber = [int]$args[6]
}

for ($i = $start; $i -le $end; $i++) {
    # Construct the base command
    $command = "wt -w 0 --title ese$i -d ~/ese$i/core/fuzzer_gen4 --% wsl python ./runner.py --config_path $file"

    # Append the is_asan flag if equals to 'y'
    if ($is_asan -eq 'y') {
        $command += " --asan"
    }

    # Append the instrument, seed, and iteration number if provided
    if ($null -ne $instrument) {
        $command += " --instrument $instrument"
    }
    if ($null -ne $seed) {
        $command += " --seed $seed"
    }
    if ($null -ne $iterationNumber) {
        $command += " --iter_number $iterationNumber"
    }

    # If the current number is 2 or above, add the --slave argument
    if ($i -ge 2) {
        $command += " --slave"
    }

    # Append the command to keep the shell open
    $command += ' \; $SHELL'

    # Print the command being executed
    Write-Host "Executing command: $command"

    # Run the command
    Invoke-Expression $command

    # Wait for 5 seconds before the next iteration for slaves, 30 seconds for master
    # If iterationNumber is provided, add (iterationNumber / 1000 * 3) to the master's sleep duration
    $sleepDuration = if ($i -ge 2) {
        5
    } else {
        if ($null -ne $iterationNumber) {
            Write-Host "Press any key to continue..."
            while ($true) {
                if ($Host.UI.RawUI.KeyAvailable) {
                    $null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
                    break
                }
                Start-Sleep -Milliseconds 100
            }
            0  # No sleep duration needed after key press
        } else {
            30
        }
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