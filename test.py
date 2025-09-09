import socket
import re
import MetaTrader5 as mt5
import os

# MetaTrader 5 initialization
if not mt5.initialize():
    print("MetaTrader 5 initialization failed!")
    mt5.shutdown()
    exit()

# Configuration for socket communication
HOST = '127.0.0.1'  # Localhost
PORT = 65432         # Port to listen for incoming messages
POSITION_FILE = "open_positions.txt"  # File to store open positions and signals

# Regular expression pattern to match signal messages
pattern = r"\((\w+),(\w+)\).*Alert: (\w+) signal"

def process_message(message):
    """Process the incoming message and extract trade details."""
    match = re.search(pattern, message)
    if match:
        # Extracted details: currency pair, timeframe, signal (buy/sell)
        currency_pair = match.group(1)
        timeframe = match.group(2)
        signal = match.group(3)

        return currency_pair, signal
    else:
        return None, None


# Function to check if a position exists for a currency pair in the text file
def check_position_in_file(currency_pair):
    """Check if a position for a currency pair is in the position file."""
    if not os.path.exists(POSITION_FILE):
        return None

    with open(POSITION_FILE, "r") as file:
        for line in file:
            if line.strip() == currency_pair:
                return currency_pair
    return None


# Function to close any open position
def close_open_position(symbol):
    # Get the open positions for the symbol
    positions = mt5.positions_get(symbol=symbol)

    # Check if there are any open positions
    if positions is None or len(positions) == 0:
        print(f"No open positions found for {symbol}.")
        return None

    # Close all positions
    for position in positions:
        ticket = position.ticket
        result = mt5.position_close(ticket)

        # Check if the position close was successful
        if result is None:
            print(f"Failed to close position for {symbol}, Ticket: {ticket}")
        elif result.retcode != mt5.TRADE_RETCODE_DONE:
            print(f"Error closing position for {symbol}, Ticket: {ticket}, Retcode: {result.retcode}")
        else:
            print(f"Position closed successfully for {symbol}, Ticket: {ticket}")

    return True


# Function to place a trade
def place_trade(currency_pair, signal, timeframe):
    # Check if there's an open position for this currency pair in the file
    existing_position = check_position_in_file(currency_pair)
    print(f"Existing position check for {currency_pair}: {existing_position}")  # Debug log

    # If an existing position is found, close the previous position first
    if existing_position:
        print(f"Closing existing position for {currency_pair} before placing a new trade.")
        close_open_position(currency_pair)
        # Remove the currency pair entry from the file
        with open(POSITION_FILE, "r") as file:
            lines = file.readlines()

        with open(POSITION_FILE, "w") as file:
            for line in lines:
                if line.strip() != currency_pair:
                    file.write(line)

    # Prepare the request for placing a new trade
    lot_size = 0.1  # Example lot size
    price = mt5.symbol_info_tick(currency_pair).ask  # Get the current ask price

    # Example trade request parameters
    trade_request = {
        'action': mt5.TRADE_ACTION_DEAL,
        'symbol': currency_pair,
        'volume': lot_size,
        'price': price,
        'type': mt5.ORDER_TYPE_BUY if signal == 'buy' else mt5.ORDER_TYPE_SELL if signal == 'sell' else None,
        'deviation': 20,
        'magic': 234000,
        'comment': "Trade placed via Python script",
        'type_filling': mt5.ORDER_FILLING_IOC,
        'type_time': mt5.ORDER_TIME_GTC
    }

    # Place the trade
    result = mt5.order_send(trade_request)

    # Check the result of the trade
    if result is None:
        print(f"Failed to place {signal} trade for {currency_pair}.")
    elif result.retcode != mt5.TRADE_RETCODE_DONE:
        print(f"Trade failed with retcode {result.retcode}.")
    else:
        print(f"Trade placed successfully for {currency_pair} ({signal}), Ticket: {result.order}")

        # After placing the trade, write the currency pair to the file
        with open(POSITION_FILE, "a") as file:
            file.write(f"{currency_pair}\n")


def start_server():
    """Start the server to listen for incoming messages."""
    print("Waiting for messages...")
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_socket:
        server_socket.bind((HOST, PORT))
        server_socket.listen(5)
        while True:
            conn, addr = server_socket.accept()
            with conn:
                print(f"Connected by {addr}")
                while True:
                    data = conn.recv(1024)
                    if not data:
                        break
                    message = data.decode('utf-8')
                    # print(f"Received message: {message}")

                    # Process the message and get trade details
                    currency_pair, signal = process_message(message)

                    # Place the trade based on the processed signal
                    if currency_pair and signal:
                        place_trade(currency_pair, signal, "M1")  # Example: M1 timeframe
                    else:
                        print("Invalid message format received.")


if __name__ == "__main__":
    start_server()
    mt5.shutdown()  # Ensure to shut down MT5 after the server stops
