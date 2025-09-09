# Path to the log file
$logFilePath = "C:\Users\Sumantra Prajapati\AppData\Roaming\MetaQuotes\Terminal\F762D69EEEA9B4430D7F17C82167C844\MQL5\Logs\20241226.log"

# Path to the Python script (handle spaces)
$pythonScript = "`"C:\Users\Sumantra Prajapati\Desktop\backtesting\message_receiver.py`""

# Initialize the last known position in the log file
$lastPosition = 0

# Continuously monitor the log file
while ($true) {
    # Get the current size of the log file
    $currentSize = (Get-Item $logFilePath).length

    # Check if the log file has been updated
    if ($currentSize -gt $lastPosition) {
        # Read new content added since the last position
        $newContent = Get-Content $logFilePath -Tail ($currentSize - $lastPosition) | Select-Object -Last 5

        # Update the last known position in the log file
        $lastPosition = $currentSize

        # Check if there are at least 5 lines to process
        if ($newContent.Count -ge 5) {
            # Get the 1st and 5th lines
            $firstLine = $newContent[0]
            $fifthLine = $newContent[4]

            # Prepare the message to send to the Python script
            $message = "1st Line: $firstLine ; 5th Line: $fifthLine"

            # Print the message in PowerShell terminal
            Write-Host "PowerShell: $message"

            # Correctly pass the message to the Python script via stdin using Start-Process
            # Double quotes are handled properly for string arguments
            Start-Process -NoNewWindow -FilePath "python" -ArgumentList $pythonScript, "`"$message`""
        }
    }

    # Pause for a short while before checking again
    Start-Sleep -Seconds 1
}
