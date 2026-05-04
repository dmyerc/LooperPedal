import RPi.GPIO as GPIO
import time
import socket
import board
import busio
import adafruit_ads1x15.ads1115 as ADS
# from adafruit_ads1x15.ads1x15 import P3
from adafruit_ads1x15.analog_in import AnalogIn
import time

# Create the I2C bus
i2c = busio.I2C(board.SCL, board.SDA)

# Create the ADC object using the I2C bus
ads = ADS.ADS1115(i2c)
ads.data_rate = 860

# Create single-ended input on channel 3
chan = AnalogIn(ads, 0)

# Known values
R1 = 470000  # 470k ohms pull-up resistor
Vin = 3.3    # Supply voltage, adjust according to your setup

# def read_average(channel, sample_time=0.05):
#     voltages = []
#     start_time = time.time()
    
#     while time.time() - start_time < sample_time:
#         voltages.append(round(channel.voltage, 2))
#         # time.sleep(0.001)  # Delay as you've found beneficial
    
#     avg_voltage = round(sum(voltages) / len(voltages), 2)
    
#     return avg_voltage

def read_average(channel, samples=10):
    total = 0.0
    for _ in range(samples):
        total += channel.voltage
    return total / samples


def calculate_resistance(avg_voltage):
    if avg_voltage >= Vin:
        return "Invalid reading, voltage too high"
    elif avg_voltage <= 0:
        return "Invalid reading, voltage too low"
    else:
        R2 = R1 * (avg_voltage / (Vin - avg_voltage))
        return R2


#Establish Local Socket Connection
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

# Use BCM pin numbering
GPIO.setmode(GPIO.BCM)

# Define keypad layout
KEYPAD = [
    ['1', '2', '3', '12'],
    ['4', '5', '6', '13'],
    ['7', '8', '9', '14'],
    ['10', '0', '11', '15']
]

# GPIO pins
ROW_PINS = [5, 6, 13, 19]
COL_PINS = [21, 20, 16, 12] #12, 16, 20, 21

# Setup rows as outputs
for row_pin in ROW_PINS:
    GPIO.setup(row_pin, GPIO.OUT)
    GPIO.output(row_pin, GPIO.HIGH)

# Setup columns as inputs with pull-up resistors
for col_pin in COL_PINS:
    GPIO.setup(col_pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)

# def get_key():
#     for row_index, row_pin in enumerate(ROW_PINS):
#         GPIO.output(row_pin, GPIO.LOW)

#         for col_index, col_pin in enumerate(COL_PINS):
#             if GPIO.input(col_pin) == GPIO.LOW:
#                 time.sleep(0.3)  # debounce
#                 GPIO.output(row_pin, GPIO.HIGH)
#                 return KEYPAD[row_index][col_index]

#         GPIO.output(row_pin, GPIO.HIGH)
#     return None

def get_key():
    for row_index, row_pin in enumerate(ROW_PINS):
        GPIO.output(row_pin, GPIO.LOW)

        for col_index, col_pin in enumerate(COL_PINS):
            if GPIO.input(col_pin) == GPIO.LOW:
                time.sleep(0.02)  # 20ms debounce (much faster)

                # confirm still pressed
                if GPIO.input(col_pin) == GPIO.LOW:
                    # wait for release (prevents repeats)
                    while GPIO.input(col_pin) == GPIO.LOW:
                        pass

                    GPIO.output(row_pin, GPIO.HIGH)
                    return KEYPAD[row_index][col_index]

        GPIO.output(row_pin, GPIO.HIGH)
    return None


try:
    print("Press keys on the keypad...")
    while True:
        key = get_key()
        out_key = -1
        if key:
            out_key = key
        avg_voltage = read_average(chan)
        scaled_voltage = round(avg_voltage * 3.0303, 2)
        msg_string=f"{out_key} {scaled_voltage}\n"
        print(msg_string)
        msg = msg_string.encode()
        sock.sendto(msg, ("127.0.0.1", 5005))
        # if key:
        #     print("Key pressed:", key)
        #     msg = f"{key};\n".encode()   # semicolon = Pd message ending
        #     sock.sendto(msg, ("127.0.0.1", 5005))
            

except KeyboardInterrupt:
    print("\nExiting program")

finally:
    GPIO.cleanup()
