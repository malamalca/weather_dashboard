#!/usr/bin/python
# -*- coding:utf-8 -*-
"""
Weather Dashboard for 4.2inch e-Paper Display (B) V2
Displays weather data from ARSO Slovenia meteorological service
Follows Waveshare e-Paper precautions for optimal display lifetime
"""

import sys
import os
picdir = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'font')
libdir = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'lib')
if os.path.exists(libdir):
    sys.path.append(libdir)

import logging
from waveshare_epd import epd4in2b_V2
import time
from PIL import Image, ImageDraw, ImageFont
import traceback
from datetime import datetime
from weather_sources import WeatherData
from weather_factory import WeatherSourceFactory
import math
import RPi.GPIO as GPIO
import threading
import signal

logging.basicConfig(level=logging.INFO)

# Configuration
# Available sources: 'arso', 'arso_xml', 'vreme', 'vreme_html', 'kamnik', 'srednje-jarse', 'jarse'
WEATHER_SOURCES = ['kamnik', 'jarse', 'arso']  # Sources to cycle through
DEFAULT_SOURCE_INDEX = 0  # Starting source
UPDATE_INTERVAL = 360  # seconds (minimum 180 seconds as per precautions)
FULL_REFRESH_CYCLES = 240  # Full refresh after xxx partial updates (every 12 hours)

# GPIO Configuration
# Note: GPIO17 is used by e-Paper RST, so button uses GPIO22 instead
BUTTON_PIN = 22  # GPIO22 (Physical pin 15) - Push button
LED_PIN = 27     # GPIO27 (Physical pin 13) - Status LED
BUTTON_DEBOUNCE_MS = 300  # Debounce time in milliseconds
LONG_PRESS_DURATION = 2.0  # Long press duration in seconds

# WeatherData class moved to weather_sources.py


def draw_dashboard(weather, draw_black, draw_red, fonts, black_image, red_image):
    """Draw weather dashboard on the display buffers"""
    font_large = fonts['large']
    font_medium = fonts['medium']
    font_small = fonts['small']
    
    # Header - Location and Time (in red)
    draw_red.text((10, 5), weather.location, font=font_large, fill=0)
    
    # Current time
    current_time = datetime.now().strftime("%d.%m.%Y %H:%M")
    draw_black.text((10, 35), current_time, font=font_small, fill=0)
    
    # Observation time
    if weather.timestamp != "N/A":
        draw_black.text((10, 50), f"Meritev: {weather.timestamp}", font=font_small, fill=0)
    
    # Main temperature display (large, centered)
    temp_y = 85
    draw_red.text((10, temp_y), "TEMPERATURA:", font=font_medium, fill=0)
    temp_text = f"{weather.temperature:.1f}°C" if weather.temperature is not None else "N/A"
    draw_black.text((170, temp_y-5), temp_text, font=font_large, fill=0)
    
    # Weather conditions grid
    y_offset = 120
    line_height = 25
    x_offset = 15
    
    # Humidity
    draw_black.text((x_offset, y_offset), "Vlažnost:", font=font_medium, fill=0)
    humidity_text = f"{weather.humidity:.0f}%" if weather.humidity is not None else "N/A"
    draw_black.text((150, y_offset), humidity_text, font=font_medium, fill=0)
    
    # Pressure
    y_offset += line_height
    draw_black.text((x_offset, y_offset), "Pritisk:", font=font_medium, fill=0)
    pressure_text = f"{weather.pressure:.1f} hPa" if weather.pressure is not None else "N/A"
    draw_black.text((150, y_offset), pressure_text, font=font_medium, fill=0)
    
    # Wind with custom direction indicator
    y_offset += line_height
    draw_black.text((x_offset, y_offset), "Veter:", font=font_medium, fill=0)
    
    # Format wind text
    wind_parts = []
    if weather.wind_speed is not None:
        wind_parts.append(f"{weather.wind_speed * 3.6:.1f} km/h")
    if weather.wind_direction is not None:
        wind_parts.append(f"{weather.wind_direction:.0f}°")
    
    wind_text = " ".join(wind_parts) if wind_parts else "N/A"
    draw_black.text((150, y_offset), wind_text, font=font_medium, fill=0)
    
    # Draw wind direction arrow on the same line, between label and data
    # Only show arrow if we have both direction and non-zero wind speed
    if weather.wind_direction is not None and weather.wind_speed is not None and weather.wind_speed > 0:
        try:
            # Position arrow between label and data
            center_x = 130  # Between "Veter:" label and wind data
            center_y = y_offset + 15  # Vertically centered on the line (adjust based on font size)
            
            # Determine number of arrows based on wind intensity
            num_arrows = 1  # default
            if weather.wind_intensity:
                intensity = weather.wind_intensity.lower()
                if 'light' in intensity:
                    num_arrows = 1
                elif 'mod' in intensity:
                    num_arrows = 2
                elif 'heavy' in intensity or 'strong' in intensity:
                    num_arrows = 3
            
            # Arrow dimensions
            arrow_head_size = 8
            bar_length = 20
            bar_width = 4
            arrow_spacing = 3  # Space between overlapping arrows
            
            # Wind direction: 0°=North, 90°=East, 180°=South, 270°=West (standard compass)
            # Arrow points FROM the wind direction (meteorological convention)
            # In screen coordinates: Y increases downward
            angle_rad = math.radians(weather.wind_direction)
            
            # Draw multiple arrows with slight offset for overlapping effect
            for i in range(num_arrows):
                # Calculate horizontal-only offset for multiple arrows (keep vertical position constant)
                # Offset perpendicular to a horizontal reference line, not the arrow direction
                offset_dist = (i - (num_arrows - 1) / 2) * arrow_spacing
                # For horizontal offset only, use a fixed perpendicular direction
                offset_x = offset_dist
                offset_y = 0  # No vertical offset - keep all arrows at same vertical position
                
                cx = int(center_x + offset_x)
                cy = int(center_y + offset_y)
                
                # Calculate arrow tip position
                # Standard compass: 0°=North (up), 90°=East (right), 180°=South (down), 270°=West (left)
                # Screen coords: Y increases downward, X increases rightward
                # Wind FROM direction → arrow points TO opposite direction
                # For 163° (almost south), arrow should point almost straight up and slightly left
                tip_x = cx - bar_length * math.sin(angle_rad)
                tip_y = cy + bar_length * math.cos(angle_rad)
                
                # Calculate arrow head base points (perpendicular to arrow direction)
                # Points are behind the tip, offset perpendicular to arrow direction
                back_distance = arrow_head_size * 0.7  # How far back from tip
                side_distance = arrow_head_size * 0.5  # How far to the sides
                
                # Base center point (behind the tip)
                base_x = tip_x + back_distance * math.sin(angle_rad)
                base_y = tip_y - back_distance * math.cos(angle_rad)
                
                # Perpendicular direction (90 degrees from arrow direction)
                perp_x = -math.cos(angle_rad)
                perp_y = -math.sin(angle_rad)
                
                # Two base points of the arrow head triangle
                head_x1 = base_x + side_distance * perp_x
                head_y1 = base_y + side_distance * perp_y
                head_x2 = base_x - side_distance * perp_x
                head_y2 = base_y - side_distance * perp_y
                
                # Draw arrow head (filled triangle)
                draw_red.polygon([
                    (int(tip_x), int(tip_y)),
                    (int(head_x1), int(head_y1)),
                    (int(head_x2), int(head_y2))
                ], fill=0)
                
                # Draw arrow shaft (line from center to where head starts)
                shaft_end_x = cx - (bar_length - back_distance) * math.sin(angle_rad)
                shaft_end_y = cy + (bar_length - back_distance) * math.cos(angle_rad)
                draw_red.line([(cx, cy), (int(shaft_end_x), int(shaft_end_y))], fill=0, width=bar_width)
        except Exception as e:
            logging.error(f"Error drawing wind direction indicator: {e}")
            import traceback as tb
            logging.error(tb.format_exc())
    
    # Precipitation
    y_offset += line_height
    draw_black.text((x_offset, y_offset), "Padavine:", font=font_medium, fill=0)
    draw_black.text((150, y_offset), weather.precipitation, font=font_medium, fill=0)
    
    # Weather description
    y_offset += line_height
    if weather.description != "N/A":
        draw_black.text((x_offset, y_offset), f"Opis: {weather.description}", font=font_small, fill=0)
    
    # Weather icon on the right side
    if weather.icon_image is not None:
        try:
            # Resize icon to fit nicely (e.g., 100x100 pixels)
            icon_size = (100, 100)
            icon_resized = weather.icon_image.resize(icon_size, Image.LANCZOS)
            # Position on the right side, vertically centered around temperature area
            icon_x = 280  # Right side of 400px wide display
            icon_y = 80   # Align with temperature area
            black_image.paste(icon_resized, (icon_x, icon_y))
        except Exception as e:
            logging.error(f"Error displaying icon: {e}")
            import traceback as tb
            logging.error(tb.format_exc())
    
    # Footer - Last update indicator
    draw_black.rectangle((x_offset, 280, 390, 282), fill=0)
    # Display data source info with source indicator
    source_text = weather.location if weather.location != "Unknown" else "Weather Data"
    draw_black.text((x_offset, 285), source_text, font=font_small, fill=0)


class ButtonHandler:
    """Handles button press events for cycling through weather sources"""
    
    def __init__(self, sources, default_index=0):
        self.sources = sources
        self.current_index = default_index
        self.button_pressed = False
        self.force_update = False
        self.press_start_time = None
        self.lock = threading.Lock()
        
    def get_current_source(self):
        """Get the currently selected weather source"""
        with self.lock:
            return self.sources[self.current_index]
    
    def get_current_index(self):
        """Get the current source index"""
        with self.lock:
            return self.current_index
    
    def cycle_source(self):
        """Cycle to the next weather source"""
        with self.lock:
            self.current_index = (self.current_index + 1) % len(self.sources)
            self.button_pressed = True
            logging.info(f"Cycled to source {self.current_index + 1}/{len(self.sources)}: {self.sources[self.current_index]}")
    
    def request_force_update(self):
        """Request an immediate forced update (long press)"""
        with self.lock:
            self.force_update = True
            logging.info("Force update requested (long press)")
    
    def check_and_clear_button_pressed(self):
        """Check if button was pressed and clear the flag"""
        with self.lock:
            pressed = self.button_pressed
            self.button_pressed = False
            return pressed
    
    def check_and_clear_force_update(self):
        """Check if force update was requested and clear the flag"""
        with self.lock:
            force = self.force_update
            self.force_update = False
            return force
    
    def button_callback(self, channel):
        """GPIO button callback - records press start time"""
        if GPIO.input(BUTTON_PIN) == GPIO.LOW:  # Button pressed (pulled low)
            self.press_start_time = time.time()
        else:  # Button released
            if self.press_start_time is not None:
                press_duration = time.time() - self.press_start_time
                if press_duration >= LONG_PRESS_DURATION:
                    self.request_force_update()
                    blink_led(3, 0.1)  # Quick blinks for force update
                else:
                    self.cycle_source()
                    blink_led(1, 0.2)  # Single blink for source change
                self.press_start_time = None


def blink_led(times=1, duration=0.2):
    """Blink the status LED"""
    for _ in range(times):
        GPIO.output(LED_PIN, GPIO.HIGH)
        time.sleep(duration)
        GPIO.output(LED_PIN, GPIO.LOW)
        time.sleep(duration)


# Global stop event for graceful shutdown on signals
stop_event = threading.Event()


def _signal_handler(signum, frame):
    logging.info(f"Received signal {signum}; initiating graceful shutdown...")
    # Trigger stop event for main loop
    stop_event.set()
    # Start an immediate clear in background to ensure display is cleaned promptly
    try:
        t = threading.Thread(target=clear_display, kwargs={}, daemon=True)
        t.start()
    except Exception as e:
        logging.error(f"Failed to start clear_display thread: {e}")


def clear_display(epd=None):
    """Initialize and clear the e-Paper display, then put it to sleep.

    If an `epd` instance is provided it will be used; otherwise a new
    `EPD()` instance will be created. This is safe to call from a background
    thread during shutdown so systemd stops will clear the screen.
    """
    try:
        logging.info("Clearing display (immediate cleanup)...")
        local_epd = epd
        if local_epd is None:
            try:
                local_epd = epd4in2b_V2.EPD()
                local_epd.init()
            except Exception as e:
                logging.error(f"Could not init e-Paper for immediate clear: {e}")
                local_epd = None

        if local_epd:
            try:
                local_epd.Clear()
                time.sleep(2)
                local_epd.sleep()
                logging.info("Immediate display clear complete")
            except Exception as e:
                logging.error(f"Error clearing display: {e}")
    finally:
        try:
            epd4in2b_V2.epdconfig.module_exit(cleanup=True)
        except Exception:
            pass


def main():
    """Main program loop"""
    epd = None
    update_count = 0
    button_handler = None
    
    try:
        logging.info("Weather Dashboard - Initializing e-Paper display...")
        
        # Initialize GPIO for button and LED
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(BUTTON_PIN, GPIO.IN, pull_up_down=GPIO.PUD_UP)  # Button with pull-up resistor
        GPIO.setup(LED_PIN, GPIO.OUT)
        GPIO.output(LED_PIN, GPIO.LOW)  # LED off initially
        
        # Initialize button handler
        button_handler = ButtonHandler(WEATHER_SOURCES, DEFAULT_SOURCE_INDEX)
        
        # Add button event detection (both press and release)
        GPIO.add_event_detect(BUTTON_PIN, GPIO.BOTH, 
                             callback=button_handler.button_callback, 
                             bouncetime=BUTTON_DEBOUNCE_MS)
        
        # Blink LED to indicate startup
        logging.info("GPIO initialized - button ready on GPIO{}".format(BUTTON_PIN))
        blink_led(2, 0.3)
        
        # Initialize display
        epd = epd4in2b_V2.EPD()
        epd.init()
        
        # PRECAUTION 2: Clear screen before starting
        logging.info("Clearing screen before starting...")
        epd.Clear()
        time.sleep(2)
        
        # Load fonts
        try:
            fonts = {
                'large': ImageFont.truetype(os.path.join(picdir, 'Font.ttc'), 32),
                'medium': ImageFont.truetype(os.path.join(picdir, 'Font.ttc'), 20),
                'small': ImageFont.truetype(os.path.join(picdir, 'Font.ttc'), 14)
            }
        except:
            logging.warning("TrueType font not available, using default")
            fonts = {
                'large': ImageFont.load_default(),
                'medium': ImageFont.load_default(),
                'small': ImageFont.load_default()
            }
        
        # Create weather source using factory (initial source)
        current_source = button_handler.get_current_source()
        weather_source = WeatherSourceFactory.create_source(current_source)
        weather = WeatherData()
        last_source = current_source
        
        # Register signal handlers for graceful shutdown (SIGTERM for services)
        signal.signal(signal.SIGTERM, _signal_handler)
        signal.signal(signal.SIGINT, _signal_handler)

        # Main loop
        while not stop_event.is_set():
            try:
                # Check if source was changed via button
                current_source = button_handler.get_current_source()
                if current_source != last_source:
                    logging.info(f"Switching weather source to: {current_source}")
                    weather_source = WeatherSourceFactory.create_source(current_source)
                    last_source = current_source
                    GPIO.output(LED_PIN, GPIO.HIGH)  # LED on during update
                
                # Check for force update request
                force_update = button_handler.check_and_clear_force_update()
                if force_update:
                    logging.info("Performing forced update...")
                    GPIO.output(LED_PIN, GPIO.HIGH)
                
                # Fetch weather data
                if not weather_source.fetch_and_parse(weather):
                    logging.warning("Failed to fetch weather data, retrying in 60 seconds...")
                    GPIO.output(LED_PIN, GPIO.LOW)
                    time.sleep(60)
                    continue
                
                # Ensure display is initialized (wake from sleep) before drawing
                try:
                    epd.init()
                except Exception as e:
                    logging.warning(f"Could not re-init e-Paper before update: {e}")

                # Create image buffers
                # Display dimensions: 400x300 for 4.2inch e-Paper
                black_image = Image.new('1', (epd.width, epd.height), 255)
                red_image = Image.new('1', (epd.width, epd.height), 255)
                
                draw_black = ImageDraw.Draw(black_image)
                draw_red = ImageDraw.Draw(red_image)
                
                # Draw dashboard
                draw_dashboard(weather, draw_black, draw_red, fonts, black_image, red_image)
                
                # Add source indicator (small dots/circles showing which source is active)
                x_pos = 350
                y_pos = 290
                for i in range(len(WEATHER_SOURCES)):
                    if i == button_handler.get_current_index():
                        # Filled circle for active source
                        draw_red.ellipse([x_pos + i*15, y_pos, x_pos + i*15 + 8, y_pos + 8], fill=0)
                    else:
                        # Empty circle for inactive sources
                        draw_black.ellipse([x_pos + i*15, y_pos, x_pos + i*15 + 8, y_pos + 8], outline=0)
                
                # Display on e-Paper
                logging.info(f"Updating display with source: {current_source}")
                epd.display(epd.getbuffer(black_image), epd.getbuffer(red_image))

                update_count += 1
                logging.info(f"Display updated (cycle {update_count})")

                # Turn off LED after successful update
                GPIO.output(LED_PIN, GPIO.LOW)
                
                # PRECAUTION 3 & 4: Put display to sleep to avoid long-term high voltage
                logging.info("Setting display to sleep mode...")
                epd.sleep()
                
                # PRECAUTION 4: Refresh at least once every 24 hours
                # PRECAUTION 4: Minimum refresh interval of 180 seconds
                logging.info(f"Sleeping for {UPDATE_INTERVAL} seconds...")
                # Sleep in small increments to allow button interruption
                sleep_elapsed = 0
                sleep_increment = 1  # Check every second
                while sleep_elapsed < UPDATE_INTERVAL:
                    time.sleep(sleep_increment)
                    sleep_elapsed += sleep_increment
                    # Check if button was pressed (source change or force update)
                    if button_handler.check_and_clear_button_pressed() or button_handler.check_and_clear_force_update() or stop_event.is_set():
                        logging.info(f"Button press detected - interrupting sleep after {sleep_elapsed} seconds")
                        break
                
                # PRECAUTION 2: Periodically do a full refresh to clear any artifacts
                if update_count >= FULL_REFRESH_CYCLES:
                    logging.info("Performing full refresh cycle...")
                    epd.init()
                    epd.Clear()
                    time.sleep(2)
                    update_count = 0
                
            except KeyboardInterrupt:
                raise
            except Exception as e:
                logging.error(f"Error in update cycle: {e}")
                logging.error(traceback.format_exc())
                time.sleep(60)
                if epd:
                    try:
                        epd.init()
                    except:
                        pass
    
    except KeyboardInterrupt:
        logging.info("Interrupted by user")
    except Exception as e:
        logging.error(f"Fatal error: {e}")
        logging.error(traceback.format_exc())
    finally:
        # PRECAUTION 2 & 3: Clear screen before shutdown and sleep
        try:
            clear_display(epd=epd)
        except Exception as e:
            logging.error(f"Error during cleanup: {e}")
        
        # Cleanup GPIO
        try:
            logging.info("Cleaning up GPIO...")
            GPIO.output(LED_PIN, GPIO.LOW)
            GPIO.cleanup()
        except Exception as e:
            logging.error(f"Error during GPIO cleanup: {e}")
        
        try:
            epd4in2b_V2.epdconfig.module_exit(cleanup=True)
        except:
            pass


if __name__ == '__main__':
    # Support an immediate clear mode for use from systemd ExecStop
    if '--clear' in sys.argv or '--shutdown' in sys.argv:
        # Run clear_display synchronously and exit
        try:
            clear_display()
        except Exception as e:
            logging.error(f"Immediate clear failed: {e}")
        sys.exit(0)
    main()
