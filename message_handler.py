import socket
import re
import MetaTrader5 as mt5

# MetaTrader 5 initialization
mt5.initialize()

# Configuration for socket communication
HOST = '127.0.0.1'  # Localhost
PORT = 65432         # Port to listen for incoming messages

# Regular expression pattern to match signal messages
pattern = r"\((\w+),(\w+)\).*Alert: (\w+) signal"

# Path to the file where currency pairs are stored
currency_pairs_file = "currency_pairs.txt"

def process_message(message):
    """Process the incoming message and extract trade details."""
    match = re.search(pattern, message)
    if match:
        # Extracted details: currency pair, timeframe, signal (buy/sell)
        currency_pair = match.group(1)
        timeframe = match.group(2)
        signal = match.group(3)

        # Allow all timeframes without restriction
        return currency_pair, signal
    else:
        print("No valid trade details found in the message.")
        return None, None


def check_currency_pair_exists(currency_pair):
    """Check if the currency pair exists in the text file."""
    try:
        with open(currency_pairs_file, 'r') as file:
            pairs = file.readlines()
            return currency_pair + "\n" in pairs
    except FileNotFoundError:
        # If the file doesn't exist, create it
        with open(currency_pairs_file, 'w') as file:
            pass
        return False

def register_currency_pair(currency_pair):
    """Register a new currency pair in the text file."""
    with open(currency_pairs_file, 'a') as file:
        file.write(currency_pair + "\n")

def close_open_positions(currency_pair):
    """Close any open position for the given currency pair."""
    positions = mt5.positions_get(symbol=currency_pair)
    if positions:
        for position in positions:
            ticket = position.ticket
            print(f"Closing position for {currency_pair}, ticket: {ticket}")
            
            tick = mt5.symbol_info_tick(position.symbol)
            price = tick.ask if position.type == 1 else tick.bid

            # Shorten the comment
            comment = "Close position"

            # Send the close request
            result = mt5.order_send({
                "action": mt5.TRADE_ACTION_DEAL,
                "symbol": position.symbol,
                "volume": position.volume,
                "type": mt5.ORDER_TYPE_BUY if position.type == 1 else mt5.ORDER_TYPE_SELL,
                "position": ticket,
                "price": price,
                "deviation": 10,
                "magic": 234000,
                "comment": comment,  # Shortened comment
                "type_filling": mt5.ORDER_FILLING_IOC,
                "type_time": mt5.ORDER_TIME_GTC,
            })
            
            if result is None:
                print(f"Failed to send order for closing position {ticket}. Error: {mt5.last_error()}")
            elif result.retcode != mt5.TRADE_RETCODE_DONE:
                print(f"Failed to close position {ticket}, retcode: {result.retcode}")
            else:
                print(f"Position {ticket} closed successfully")

def place_trade(symbol, signal):
    """Place a trade based on the received signal (buy/sell)."""
    if symbol is None or signal is None:
        print("Invalid trade signal received!")
        return

    # Get symbol info
    symbol_info = mt5.symbol_info(symbol)
    if symbol_info is None or not symbol_info.trade_contract_size:
        print(f"Symbol {symbol} is not valid or tradable.")
        return

    # Validate lot size
    min_lot = symbol_info.volume_min
    max_lot = symbol_info.volume_max
    lot_step = symbol_info.volume_step
    lot_size = 1  # Desired lot size

    # Adjust lot size to fit the broker's constraints
    if lot_size < min_lot:
        lot_size = min_lot
    elif lot_size > max_lot:
        lot_size = max_lot
    else:
        # Round down to the nearest valid increment
        lot_size = round(lot_size / lot_step) * lot_step

    # Determine the price, stop loss, and take profit
    tick_info = mt5.symbol_info_tick(symbol)
    if tick_info is None:
        print(f"Failed to get tick info for {symbol}.")
        return

    price = tick_info.ask if signal.lower() == 'buy' else tick_info.bid
    slippage = 10
    stop_loss = price - 0.0100 if signal.lower() == 'buy' else price + 0.0100
    take_profit = price + 0.0100 if signal.lower() == 'buy' else price - 0.0100

    # Prepare the trade request
    request = {
        "action": mt5.TRADE_ACTION_DEAL,
        "symbol": symbol,
        "volume": lot_size,
        "type": mt5.ORDER_TYPE_BUY if signal.lower() == 'buy' else mt5.ORDER_TYPE_SELL,
        "price": price,
        "slippage": slippage,
        "stoploss": stop_loss,
        "takeprofit": take_profit,
        "deviation": 10,
        "magic": 234000,
        "comment": "Python trade based on signal",
        "type_filling": mt5.ORDER_FILLING_IOC,
        "type_time": mt5.ORDER_TIME_GTC,
    }

    # Send the trade request
    result = mt5.order_send(request)

    # Check the result
    if result is None or result.retcode != mt5.TRADE_RETCODE_DONE:
        print(f"Failed to send trade request. Error: {result}")
    else:
        print("Trade placed successfully!")
        print(f"Ticket: {result.order}")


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
                    print(f"Received message: {message}")

                    # Process the message and get trade details
                    currency_pair, signal = process_message(message)

                    if currency_pair and signal:
                        # Check if the currency pair exists in the text file
                        if check_currency_pair_exists(currency_pair):
                            # If it exists, close the existing position first
                            close_open_positions(currency_pair)
                            print(f"Currency pair {currency_pair} exists. Closing position and placing new trade.")
                        else:
                            # If it doesn't exist, register it
                            register_currency_pair(currency_pair)
                            print(f"Currency pair {currency_pair} registered. Placing new trade.")

                        # Place the trade based on the processed signal
                        place_trade(currency_pair, signal)

if __name__ == "__main__":
    start_server()
