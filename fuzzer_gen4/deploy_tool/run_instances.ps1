# Get the start and end numbers for the loop from the command line arguments
$start = [int]$args[0]
$end = [int]$args[1]

# Get the config path from the command line arguments
$file = $args[2]

# Initialize variables for seed and iteration number with default values
$seed = $null
$iterationNumber = $null

# Check if the seed is provided (4th argument)
if ($args.Count -gt 3 -and $args[3] -ne $null) {
    $seed = [int]$args[3]
}

# Check if the iteration number is provided (5th argument)
if ($args.Count -gt 4 -and $args[4] -ne $null) {
    $iterationNumber = [int]$args[4]
}

for ($i = $start; $i -le $end; $i++) {
    # Construct the base command
    $command = "wt -w 0 --title ese$i -d ~/ese$i/core/fuzzer_gen4 --% wsl python ./runner.py --config_path $file"

    # Append the seed and iteration number if provided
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

    # Run the command
    Invoke-Expression $command

    # Wait for 5 seconds before the next iteration for slaves, 30 seconds for master
    $sleepDuration = if ($i -ge 2) { 5 } else { 30 }
    Start-Sleep -Seconds $sleepDuration
}
