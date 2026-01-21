# Complete Wiring Guide for Weather Dashboard
## e-Paper Display + Push Button Control

## Overview
This comprehensive guide shows how to wire the 4.2inch e-Paper Module (B) V2 display AND add a push button with status LED to your Raspberry Pi Zero 2 for controlling the weather dashboard.

## Components Needed

### e-Paper Display Components
- 1x Waveshare 4.2inch e-Paper Module (B) V2 (400x300, Black/White/Red)
- 8-pin ribbon cable (usually included with e-Paper module)
- OR use the 40-pin header for direct connection

### Button Control Components
- 1x Tactile push button (momentary switch)
- 1x LED (any color, recommended: green or blue)
- 1x 220Ω - 1kΩ resistor (for LED current limiting)
- Jumper wires
- Breadboard (optional, for easier prototyping)

**Note:** No external pull-up resistor needed - the Raspberry Pi Zero 2 W has internal pull-up resistors that are enabled in software.

## GPIO Pin Configuration

### e-Paper Display Pins (SPI Interface):
- **VCC (Physical Pin 1)** - 3.3V Power
- **GND (Physical Pin 6, 9, 14, 20, 25)** - Ground
- **DIN/MOSI (Physical Pin 19)** - SPI Data Input (GPIO10)
- **CLK/SCLK (Physical Pin 23)** - SPI Clock (GPIO11)
- **CS/CE0 (Physical Pin 24)** - SPI Chip Select (GPIO8)
- **DC (Physical Pin 22)** - Data/Command Control (GPIO25)
- **RST (Physical Pin 11)** - Reset (GPIO17)
- **BUSY (Physical Pin 18)** - Busy Status (GPIO24)

### Push Button & LED Pins:
- **GPIO22 (Physical Pin 15)** - Push Button Input
- **GPIO27 (Physical Pin 13)** - Status LED Output
- **GND (Physical Pin 9 or 14)** - Ground for button and LED

## Complete Pinout Diagram

```
Raspberry Pi Zero 2 W - 40-Pin GPIO Header (Top View)
┌─────────────────────────────────────────────────────┐
│ 3.3V  [1] [2]  5V                                   │ ◄── e-Paper VCC
│ GPIO2 [3] [4]  5V                                   │
│ GPIO3 [5] [6]  GND ◄── e-Paper GND, Button GND, LED│
│ GPIO4 [7] [8]  GPIO14                               │
│ GND   [9] [10] GPIO15                               │
│ GPIO17[11][12] GPIO18                               │ ◄── e-Paper RST
│ GPIO27[13][14] GND                                  │ ◄── Status LED
│ GPIO22[15][16] GPIO23                               │ ◄── Push Button
│ 3.3V [17][18] GPIO24 ◄── e-Paper BUSY               │
│ GPIO10[19][20] GND                                  │ ◄── e-Paper DIN (MOSI)
│ GPIO9 [21][22] GPIO25 ◄── e-Paper DC                │
│ GPIO11[23][24] GPIO8  ◄── e-Paper CS (CE0)          │ ◄── e-Paper CLK (SCLK)
│ GND  [25][26] GPIO7                                 │
└─────────────────────────────────────────────────────┘

Legend:
  ═══ e-Paper Display (SPI)
  ─── Button/LED Control
```

## Pin Mapping Tables

### e-Paper Display to Raspberry Pi

| e-Paper Pin | Function | RPi BCM | Physical Pin | Wire Color* |
|-------------|----------|---------|--------------|-------------|
| VCC         | Power    | 3.3V    | Pin 1        | Red         |
| GND         | Ground   | GND     | Pin 6        | Black       |
| DIN         | SPI MOSI | GPIO10  | Pin 19       | Blue        |
| CLK         | SPI CLK  | GPIO11  | Pin 23       | Yellow      |
| CS          | SPI CS0  | GPIO8   | Pin 24       | Orange      |
| DC          | Data/Cmd | GPIO25  | Pin 22       | Green       |
| RST         | Reset    | GPIO17  | Pin 11       | White       |
| BUSY        | Busy     | GPIO24  | Pin 18       | Purple      |

*Wire colors are suggested for 8-pin cable connection

### Button & LED to Raspberry Pi

| Component      | Function | RPi BCM | Physical Pin | Notes                 |
|----------------|----------|---------|--------------|------------------------|
| Button         | Input    | GPIO22  | Pin 15       | With internal pull-up  |
| Button (GND)   | Ground   | GND     | Pin 9/14     | Common ground         |
| LED Anode (+)  | Output   | GPIO27  | Pin 13       | Through 220Ω resistor |
| LED Cathode(-) | Ground   | GND     | Pin 9/14     | Common ground         |

## Detailed Wiring Instructions

### Part 1: e-Paper Display Connection

#### Method 1: Direct 40-Pin Header Connection (Recommended)

The easiest method is to directly plug the e-Paper HAT onto the Raspberry Pi's 40-pin header:

1. **Power off** your Raspberry Pi completely
2. **Align** the e-Paper module's 40-pin female header with the Pi's 40-pin male header
3. **Ensure correct orientation** - Pin 1 (marked on both boards) must align
4. **Press down firmly** until fully seated
5. The e-Paper module should sit parallel to the Raspberry Pi board

⚠️ **Important:** Check pin alignment carefully - incorrect connection can damage both devices!

#### Method 2: 8-Pin Cable Connection (For Remote Mounting)

If you need to mount the display separately from the Pi:

```
e-Paper Module          8-Pin Cable         Raspberry Pi Zero 2
┌──────────────┐                           ┌──────────────┐
│ VCC   ●──────┼─── Red ─────────────────►│ Pin 1 (3.3V) │
│ GND   ●──────┼─── Black ───────────────►│ Pin 6 (GND)  │
│ DIN   ●──────┼─── Blue ────────────────►│ Pin 19(GPIO10│
│ CLK   ●──────┼─── Yellow ──────────────►│ Pin 23(GPIO11│
│ CS    ●──────┼─── Orange ──────────────►│ Pin 24(GPIO8)│
│ DC    ●──────┼─── Green ───────────────►│ Pin 22(GPIO25│
│ RST   ●──────┼─── White ───────────────►│ Pin 11(GPIO17│
│ BUSY  ●──────┼─── Purple ──────────────►│ Pin 18(GPIO24│
└──────────────┘                           └──────────────┘
```

**Connection Steps:**
1. Connect VCC (red) to Pin 1 (3.3V)
2. Connect GND (black) to Pin 6 (GND) or any GND pin
3. Connect DIN to Pin 19 (MOSI)
4. Connect CLK to Pin 23 (SCLK)
5. Connect CS to Pin 24 (CE0)
6. Connect DC to Pin 22 (GPIO25)
7. Connect RST to Pin 11 (GPIO17)
8. Connect BUSY to Pin 18 (GPIO24)

⚠️ **Cable Length:** Keep the cable under 20cm to prevent data loss

⚠️ **Voltage:** The e-Paper module requires 3.3V. Never connect to 5V!

---

### Part 2: Button & LED Wiring

### Button Wiring (GPIO22, Pin 15)

**Simple 2-Wire Connection (Using Internal Pull-up)**

The Raspberry Pi Zero 2 W has built-in pull-up resistors that are enabled in software - no external resistor needed!

```
Push Button
┌─────┐
│  1  │─────┬──────── Pin 15 (GPIO22)
│     │     │
│  2  │─────┴──────── Pin 14 (GND)
└─────┘
```

**Connection Steps:**
1. Connect one leg of the button to **Pin 15 (GPIO22)**
2. Connect the other leg to **Pin 14 (GND)** or any other GND pin
3. Done! The internal pull-up resistor is enabled automatically in the Python code

### LED Wiring (GPIO27, Pin 13)

```
Pin 13 (GPIO27) ──┬──►|─── LED (Anode +)
                  │      (Cathode -)
                  │         │
                ┌─┴─┐       │
                │220│       │
                └─┬─┘       │
                  │         │
                  └─────────┴──── Pin 14 (GND)
```

1. Connect **Pin 13 (GPIO27)** to the **anode (long leg, +)** of the LED
2. Connect a **220Ω resistor** to the **cathode (short leg, -)** of the LED
3. Connect the other end of the resistor to **Pin 14 (GND)**

**LED Resistor Values:**
- Red LED: 220Ω - 470Ω
- Green/Blue LED: 220Ω - 330Ω
- White LED: 100Ω - 220Ω

## Breadboard Layout (Optional)

### For Button & LED (if not using direct GPIO connection)

```
Raspberry Pi                    Breadboard
Pin 15 (GPIO22) ───────────────► Button Pin 1
                                      │
Pin 14 (GND) ───────────────────┬───► Button Pin 2
                                │
Pin 13 (GPIO27) ───► 220Ω ──►|──┤    LED
                          LED  │
                              └────► Same GND row

Note: No pull-up resistor needed - internal pull-up enabled in software
```

### Complete System Overview

```
┌─────────────────────────────────────────────────┐
│         Raspberry Pi Zero 2 W                   │
│                                                 │
│  [e-Paper Display mounted on top via 40-pin]   │
│                                                 │
│  Pin 15 (GPIO22) ───┐                           │
│  Pin 13 (GPIO27) ───┼───┐                       │
│  Pin 14 (GND)    ───┼───┼───┐                   │
└─────────────────────┼───┼───┼───────────────────┘
                      │   │   │
                      │   │   └──────┐
                      │   │          │
                 ┌────┴┐  │      ┌───┴───┐
                 │ BTN │  │      │  GND  │
                 └────┬┘  │      └───────┘
                      │   │
                      └───┼──── Common GND
                          │
                        ┌─┴──┐
                        │220Ω│
                        └─┬──┘
                          │
                         ─┴─ LED
                         ─┬─
                          │
                         GND
```

## Complete System Schematic

```
        ┌─────────────────────────────────────┐
        │    Raspberry Pi Zero 2 W            │
        │                                     │
        │  ┌──────────────────────────────┐   │
        │  │   e-Paper 4.2" (B) V2       │   │
        │  │   400x300 Black/White/Red    │   │
        │  └──────────────────────────────┘   │
        │              ↕                      │
        │      40-pin GPIO Header             │
        │  (or 8-pin cable connection)        │
        │                                     │
        │  e-Paper Pins:                      │
        │    VCC  → Pin 1  (3.3V)            │
        │    GND  → Pin 6  (GND)             │
        │    DIN  → Pin 19 (GPIO10/MOSI)     │
        │    CLK  → Pin 23 (GPIO11/SCLK)     │
        │    CS   → Pin 24 (GPIO8/CE0)       │
        │    DC   → Pin 22 (GPIO25)          │
        │    RST  → Pin 11 (GPIO17)          │
        │    BUSY → Pin 18 (GPIO24)          │
        │                                     │
        │  Button & LED Pins:                 │
 Pin 15 ├────┐ GPIO22 (Button)               │
 (GPIO22)│    │                               │
        │    │                               │
 Pin 13 ├────┼────┐ GPIO27 (LED)            │
 (GPIO27)│    │    │                          │
        │    │    │                          │
 Pin 14 ├────┼────┼───┐ GND                 │
 (GND)  │    │    │   │                      │
        └────┼────┼───┼──────────────────────┘
             │    │   │
             │    │   └──────────┐
             │    │              │
        ┌────┴──┐ │         ┌────┴────┐
        │ Button│ │         │   GND   │
        └───┬───┘ │         └─────────┘
            │     │
            └─────┼──── Common Ground
                  │
                ┌─┴──┐
                │220Ω│  Resistor
                └─┬──┘
                  │
                 ─┴─   LED (Anode)
                 ─┬─   LED (Cathode)
                  │
                 GND
```

## Installation Steps

### Step 1: e-Paper Display

1. **Power off your Raspberry Pi completely** - Unplug power!
2. **Enable SPI interface** (if not already enabled):
   ```bash
   sudo raspi-config
   # Navigate to: Interfacing Options → SPI → Yes → OK → Finish
   sudo reboot
   ```
3. **Choose connection method:**
   - **Direct HAT:** Carefully align and press the e-Paper module onto the 40-pin header
   - **Cable:** Connect the 8-pin cable according to the pin mapping table above

### Step 2: Button & LED

4. **Identify the GPIO pins** using the pinout diagram above
5. **Connect the button (2 wires only):**
   - One leg to **Pin 15 (GPIO22)**
   - Other leg to **Pin 14 (GND)**
   - No resistor needed - internal pull-up is enabled in software!
6. **Connect the LED with resistor:**
   - Anode (+, long leg) to **Pin 13 (GPIO27)**
   - Cathode (-, short leg) through **220Ω resistor** to **GND (Pin 9 or 14)**
7. **Double-check all connections** against the diagrams
8. **Power on the Raspberry Pi**

## Software Installation

The button functionality is already coded in the updated `weather_dashboard.py`. No additional installation needed!

## Button Functionality

### Short Press (< 2 seconds)
- **Action:** Cycle to next weather source
- **Feedback:** LED blinks once (0.2s)
- **Display:** Updates immediately with new source
- **Sources:** Cycles through: `jarse` → `kamnik` → `srednje-jarse` → (repeat)

### Long Press (≥ 2 seconds)
- **Action:** Force immediate weather data refresh
- **Feedback:** LED blinks 3 times rapidly (0.1s each)
- **Display:** Updates with latest data from current source

### Status LED Indicators
- **2 blinks at startup:** System ready, button active
- **Steady ON during update:** Fetching weather data
- **1 blink:** Source changed (short press)
- **3 quick blinks:** Force refresh (long press)
- **OFF:** Idle, display in sleep mode

### Visual Source Indicator
The display shows small dots at the bottom right corner:
- **Filled red dot:** Current active source
- **Empty black circles:** Other available sources

## Testing

1. **Test LED:** LED should blink twice when the script starts
2. **Test Button - Short Press:** Press button briefly, LED blinks once, source changes
3. **Test Button - Long Press:** Hold button for 2+ seconds, LED blinks 3 times quickly
4. **Test Display:** Display should update showing new weather source

## Troubleshooting

### e-Paper Display Issues

**Display not working / blank screen:**
- Verify SPI is enabled: `ls /dev/spi*` (should show spi0.0 and spi0.1)
- Check all 8 connections are secure
- Ensure VCC connected to 3.3V (Pin 1), NOT 5V
- Try running the official test: `cd ~/e-Paper/RaspberryPi_JetsonNano/python/examples/ && python3 epd_4in2b_V2_test.py`
- Check for "BUSY pin stuck" - may indicate SPI communication failure

**Display shows incorrect/garbled image:**
- SPI rate may be too high (data loss)
- Cable too long (keep under 20cm)
- Power supply insufficient or unstable
- Try lower SPI speed in code

**Screen has ghosting/afterimage:**
- This is normal for e-Paper - perform full refresh
- The code does this automatically every 240 cycles
- For severe ghosting, power cycle and clear screen

**ImportError: No module named 'waveshare_epd':**
- Ensure you're in the correct directory
- The library files must be in `../lib/` relative to your script
- Check path: `~/e-Paper/RaspberryPi_JetsonNano/python/lib/waveshare_epd/`

### Button Not Responding
- Check **GPIO22** (Pin 15) connection to button
- Verify button is connected to GND (Pin 14)
- Try pressing harder (tactile switches need firm press)
- Check that button is not faulty with multimeter
- Verify `BUTTON_PIN = 22` in weather_dashboard.py
- Internal pull-up is enabled in code - no external resistor needed

### LED Not Working
- Check LED polarity (long leg to GPIO27, short leg to GND)
- Verify resistor is present (LED will burn out without it)
- Test with multimeter: GPIO27 should output 3.3V when HIGH
- Try a different LED

### Display Not Updating
- Check logs: `journalctl -u weather-dashboard -f`
- Verify weather sources in WEATHER_SOURCES list are valid
- Ensure network connectivity for weather data

### GPIO Already in Use Error
- Another script may be using GPIO22, GPIO27, or e-Paper pins
- SPI pins (GPIO8, 10, 11) used by e-Paper are exclusive
- Run: `sudo lsof | grep GPIO` to find processes
- Stop conflicting services
- Reboot if BCM2835 library was previously used: `sudo reboot`

## Configuration

Edit `weather_dashboard.py` to customize settings:

```python
# GPIO Configuration
BUTTON_PIN = 22  # GPIO22, Physical Pin 15
LED_PIN = 27     # GPIO27, Physical Pin 13
BUTTON_DEBOUNCE_MS = 300  # Adjust debounce (50-500ms)
LONG_PRESS_DURATION = 2.0  # Adjust long press time

# Weather Sources
WEATHER_SOURCES = ['jarse', 'kamnik', 'srednje-jarse']  # Add/remove sources
DEFAULT_SOURCE_INDEX = 0  # Starting source (0 = first in list)
```

### Required Software Setup

```bash
# Enable SPI (required for e-Paper)
sudo raspi-config
# Select: Interfacing Options → SPI → Yes

# Install required Python libraries
sudo apt-get update
sudo apt-get install python3-pip python3-pil python3-numpy
sudo pip3 install RPi.GPIO spidev

# Navigate to the examples directory
cd ~/e-Paper/RaspberryPi_JetsonNano/python/examples/

# Run the weather dashboard
python3 weather_dashboard.py
```

## Safety Notes

### Critical e-Paper Warnings ⚠️

**From Official Waveshare Documentation:**

1. **Never power the e-Paper for extended periods without refreshing!**
   - After refresh, ALWAYS put display to sleep mode
   - Long-term high voltage will permanently damage the display
   - This damage cannot be repaired!

2. **Minimum refresh interval: 180 seconds (3 minutes)**
   - Faster refreshes can damage the display
   - Refresh at least once every 24 hours

3. **Use correct voltage: 3.3V ONLY**
   - Never connect e-Paper VCC to 5V!
   - GPIO logic must be 3.3V
   - The Pi Zero 2 provides correct 3.3V on Pin 1

4. **Handle with care:**
   - FPC cable is fragile - don't bend excessively
   - Don't bend cable toward screen front
   - Avoid dropping or pressing the screen hard
   - Keep cable under 20cm if using 8-pin connection

5. **Before long-term storage:**
   - Clear the screen completely
   - Store facing up
   - Storage temp: below 30°C, humidity below 55%

### General Wiring Safety ⚠️

- Always power off Pi before wiring
- Use correct resistor values (220-330Ω for LED)
- Never connect LED directly to GPIO without resistor
- Don't exceed 3.3V on GPIO pins
- Verify polarity before applying power
- Double-check pin numbers before powering on

## Additional Features

The updated script includes:
- ✅ Thread-safe button handling
- ✅ Debouncing (prevents multiple triggers)
- ✅ Long-press detection (2 seconds)
- ✅ Visual feedback (LED blinks)
- ✅ On-screen source indicator (dots)
- ✅ Graceful shutdown with GPIO cleanup
- ✅ Non-blocking operation (doesn't interfere with display updates)

## Advanced: Permanent Installation

For a permanent installation:

1. **Solder connections** instead of jumper wires
2. **Use a case** with cutouts for button and LED
3. **Mount button** on case front panel
4. **Mount LED** as status indicator
5. **Consider:** Panel-mount button and LED holder
6. **Cable management:** Use ribbon cable for neat wiring

## Support

If you have issues:
1. Check wiring against diagrams
2. Verify GPIO pins match configuration
3. Test components individually
4. Review system logs
5. Ensure Python RPi.GPIO module is installed: `sudo apt-get install python3-rpi.gpio`

---

## Quick Reference Card

### Pin Summary (Save this!)

```
┌────────────────────────────────────────────────┐
│  COMPLETE PIN ASSIGNMENT - WEATHER DASHBOARD  │
├────────────────────────────────────────────────┤
│ e-Paper Display (8 pins via SPI):             │
│   VCC  → Pin 1  (3.3V)                        │
│   GND  → Pin 6  (GND)                         │
│   DIN  → Pin 19 (GPIO10)                      │
│   CLK  → Pin 23 (GPIO11)                      │
│   CS   → Pin 24 (GPIO8)                       │
│   DC   → Pin 22 (GPIO25)                      │
│   RST  → Pin 11 (GPIO17)                      │
│   BUSY → Pin 18 (GPIO24)                      │
│                                               │
│ Button & LED:                                 │
│   Button → Pin 15 (GPIO22) + Pin 14 (GND)    │
│   LED    → Pin 13 (GPIO27) + Pin 14 (GND)    │
│            (with 220Ω resistor)               │
└────────────────────────────────────────────────┘
```

### Software Configuration

```python
# In weather_dashboard.py:
BUTTON_PIN = 22  # GPIO22, Physical Pin 15
LED_PIN = 27     # GPIO27, Physical Pin 13
```

### Startup Commands

```bash
# Enable SPI (one time setup)
sudo raspi-config  # Interface Options → SPI → Yes

# Install dependencies (one time)
sudo apt-get install python3-pip python3-pil python3-numpy
sudo pip3 install RPi.GPIO spidev

# Run the dashboard
cd ~/e-Paper/RaspberryPi_JetsonNano/python/examples/
python3 weather_dashboard.py
```

## Official Documentation

- **Waveshare 4.2" e-Paper (B) V2 Wiki:**  
  https://www.waveshare.com/wiki/4.2inch_e-Paper_Module_(B)_Manual

- **Official Demo Code (GitHub):**  
  https://github.com/waveshare/e-Paper

- **Datasheet:**  
  https://files.waveshare.com/wiki/4.2inch%20e-Paper%20Module%20(B)/4.2inch%20e-Paper%20(B)%20V2.pdf

- **Raspberry Pi GPIO Pinout:**  
  https://pinout.xyz

---

**Enjoy your interactive weather display! 🌤️**
