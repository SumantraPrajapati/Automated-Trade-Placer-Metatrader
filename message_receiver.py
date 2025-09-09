import sys
import socket

# Configuration for fast communication
HOST = '127.0.0.1'  # Localhost
PORT = 65432        # Port to communicate with the second Python script

def send_message_to_handler(message):
    """Send the message to the second Python script."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.connect((HOST, PORT))
            s.sendall(message.encode('utf-8'))
            print(f"Message forwarded: {message}")
    except ConnectionRefusedError:
        print("Error: Could not connect to the second Python script.")

def main():
    if len(sys.argv) > 1:
        message = sys.argv[1]
        print(f"Received from PowerShell: {message}")
        send_message_to_handler(message)
    else:
        print("No message provided by PowerShell.")

if __name__ == "__main__":
    main()
