# Get the start and end numbers for the loop from the command line arguments
$start = $args[0]
$end = $args[1]

$start = [int]$start
$end = [int]$end

# Get the config path from the command line arguments
$file = $args[2]

for ($i=$start; $i -le $end; $i++)
{
    # If the current number is 2 or above, add the --slave argument
    if ($i -ge 2)
    {
        $command = 'wt -w 0 --title ese' + $i + ' -d ~/ese' + $i + '/core/fuzzer_gen4 --% wsl python ./runner.py --config_path ' + $file + ' --slave \; $SHELL'
        # Run the command with the --slave argument
        # wt -w 0 --title ese$i -d ~/ese$i/core/fuzzer_gen4 --% wsl python ./runner.py --config_path config/bpdt/bpdt_bitflip_random.yaml --slave \; $SHELL
        
        Invoke-Expression $command
        
        # Wait for 5 seconds before the next iteration
        Start-Sleep -Seconds 5
    }
    else
    {
        $command = 'wt -w 0 --title master_ese' + $i + ' -d ~/ese' + $i + '/core/fuzzer_gen4 --% wsl python ./runner.py --config_path ' + $file + ' \; $SHELL'
        # Run the command without the --slave argument
        # wt -w 0 --title master_ese$i -d ~/ese$i/core/fuzzer_gen4 --% wsl python ./runner.py --config_path config/bpdt/bpdt_bitflip_random.yaml \; $SHELL
        
        Invoke-Expression $command  
        
        # Wait for 5 seconds before the next iteration
        Start-Sleep -Seconds 30
    }
}
