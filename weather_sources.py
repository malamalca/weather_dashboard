#!/usr/bin/python
# -*- coding:utf-8 -*-
"""
Weather Source Classes
Provides different weather data sources with a common interface
"""

import logging
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from PIL import Image, ImageOps
import io
import re
import traceback
from html.parser import HTMLParser

# Constants
NETWORK_TIMEOUT = 10  # seconds
KMH_TO_MS = 3.6  # conversion factor from km/h to m/s
COMPASS_STEP = 45  # degrees per compass direction (8-point)
WIND_LIGHT_THRESHOLD = 1.5  # m/s
WIND_MODERATE_THRESHOLD = 8.0  # m/s
BEAUFORT_LIGHT_MAX = 2
BEAUFORT_MODERATE_MAX = 5


class WeatherData:
    """Store weather data from any source"""
    
    def __init__(self):
        self.temperature = None  # Celsius as float
        self.humidity = None  # Percentage as float
        self.pressure = None  # hPa as float
        self.wind_speed = None  # m/s as float
        self.wind_direction = None  # Degrees 0-360 (0=North) as float
        self.precipitation = "N/A"
        self.description = "N/A"
        self.timestamp = "N/A"
        self.location = "Unknown"
        self.icon_url = None
        self.icon_image = None
        self.wind_speed_icon = None
        self.wind_dir_icon = None
        self.wind_dir_icon_name = None
        self.wind_intensity = None


class WeatherSource:
    """Base class for weather sources"""
    
    # Slovenian to English direction mapping
    SLOVENIAN_DIR_MAP = {
        'S': 'N', 'J': 'S', 'V': 'E', 'Z': 'W',
        'SV': 'NE', 'SZ': 'NW', 'JV': 'SE', 'JZ': 'SW',
        'SSV': 'NNE', 'SVV': 'ENE', 'VJV': 'ESE', 'JJV': 'SSE',
        'JJZ': 'SSW', 'JZZ': 'WSW', 'ZSZ': 'WNW', 'SSZ': 'NNW'
    }
    
    # Compass directions (8-point)
    COMPASS_DIRECTIONS = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW']
    
    def __init__(self, url):
        self.url = url
    
    def fetch_and_parse(self, weather_data):
        """
        Fetch and parse weather data into WeatherData object
        Returns True on success, False on failure
        """
        raise NotImplementedError("Subclasses must implement fetch_and_parse()")
    
    def get_name(self):
        """Return the name of this weather source"""
        raise NotImplementedError("Subclasses must implement get_name()")
    
    @staticmethod
    def _safe_float(value, default=None):
        """Safely convert value to float, return default on failure"""
        try:
            return float(str(value).replace(',', '.'))
        except (ValueError, TypeError, AttributeError):
            return default
    
    @classmethod
    def _slovenian_to_english_direction(cls, direction_text):
        """Convert Slovenian direction text to English abbreviation"""
        direction = direction_text.upper().strip()
        return cls.SLOVENIAN_DIR_MAP.get(direction, direction)
    
    @classmethod
    def _degrees_to_direction(cls, degrees):
        """Convert wind degrees to direction abbreviation (8-point compass)"""
        idx = round(degrees / COMPASS_STEP) % 8
        return cls.COMPASS_DIRECTIONS[idx]
    
    def _direction_text_to_degrees(self, direction_text):
        """Convert direction text (N, NE, E, etc.) to degrees (0-360)"""
        # Map Slovenian abbreviations to standard English ones
        direction = self._slovenian_to_english_direction(direction_text)
        
        # Convert to degrees
        direction_map = {
            'N': 0, 'NNE': 22.5, 'NE': 45, 'ENE': 67.5,
            'E': 90, 'ESE': 112.5, 'SE': 135, 'SSE': 157.5,
            'S': 180, 'SSW': 202.5, 'SW': 225, 'WSW': 247.5,
            'W': 270, 'WNW': 292.5, 'NW': 315, 'NNW': 337.5
        }
        
        return direction_map.get(direction, None)
    
    @staticmethod
    def _calculate_wind_intensity(wind_speed_ms=None, beaufort=None):
        """Calculate wind intensity from wind speed (m/s) or Beaufort scale"""
        if beaufort is not None:
            if beaufort <= BEAUFORT_LIGHT_MAX:
                return 'light'
            elif beaufort <= BEAUFORT_MODERATE_MAX:
                return 'mod'
            else:
                return 'heavy'
        elif wind_speed_ms is not None:
            if wind_speed_ms < WIND_LIGHT_THRESHOLD:
                return 'light'
            elif wind_speed_ms < WIND_MODERATE_THRESHOLD:
                return 'mod'
            else:
                return 'heavy'
        return None


class ArsoXmlWeatherSource(WeatherSource):
    """ARSO Slovenia XML weather source"""
    
    def __init__(self):
        super().__init__("https://meteo.arso.gov.si/uploads/probase/www/observ/surface/text/sl/observationAms_LJUBL-ANA_BEZIGRAD_latest.xml")
    
    def get_name(self):
        return "ARSO Slovenia (XML)"
    
    def fetch_and_parse(self, weather_data):
        """Fetch and parse weather data from ARSO XML"""
        try:
            logging.info(f"Fetching weather data from {self.get_name()}...")
            with urllib.request.urlopen(self.url, timeout=NETWORK_TIMEOUT) as response:
                xml_data = response.read()
            
            root = ET.fromstring(xml_data)
            
            # Parse location name
            location_elem = root.find('.//domain_title')
            if location_elem is not None:
                weather_data.location = location_elem.text
            
            # Parse observation time
            time_elem = root.find('.//valid')
            if time_elem is not None:
                try:
                    # Parse timestamp and convert to UTC+1
                    dt = datetime.fromisoformat(time_elem.text.replace('Z', '+00:00'))
                    utc_plus_1 = timezone(timedelta(hours=1))
                    dt_utc1 = dt.astimezone(utc_plus_1)
                    weather_data.timestamp = dt_utc1.strftime('%d.%m.%Y %H:%M')
                except:
                    weather_data.timestamp = time_elem.text
            
            # Parse temperature
            temp_elem = root.find('.//t')
            if temp_elem is not None:
                weather_data.temperature = self._safe_float(temp_elem.text)
            
            # Parse humidity
            humid_elem = root.find('.//rh')
            if humid_elem is not None:
                weather_data.humidity = self._safe_float(humid_elem.text)
            
            # Parse pressure
            press_elem = root.find('.//msl')
            if press_elem is not None:
                weather_data.pressure = self._safe_float(press_elem.text)
            
            # Parse wind speed
            wind_elem = root.find('.//ff_val')
            if wind_elem is not None:
                weather_data.wind_speed = self._safe_float(wind_elem.text)
            
            # Parse wind direction - use dd_val for numeric degrees
            wind_dir_elem = root.find('.//dd_val')
            if wind_dir_elem is not None and wind_dir_elem.text:
                weather_data.wind_direction = self._safe_float(wind_dir_elem.text)
            
            # Store text direction for reference
            wind_dir_text_elem = root.find('.//dd_shortText')
            if wind_dir_text_elem is not None and wind_dir_text_elem.text:
                weather_data.wind_dir_icon_name = wind_dir_text_elem.text
            else:
                weather_data.wind_dir_icon_name = None
            
            # Parse precipitation
            precip_elem = root.find('.//tp_1h_bg')
            if precip_elem is not None:
                weather_data.precipitation = f"{precip_elem.text} mm"
            
            # Parse weather description
            desc_elem = root.find('.//nn_shortText')
            if desc_elem is not None:
                weather_data.description = desc_elem.text
            
            # Parse and download weather icon
            icon_base = root.find('.//icon_url_base')
            nn_icon = root.find('.//nn_icon-wwsyn_icon')
            icon_format = root.find('.//icon_format')
            
            if icon_base is not None and nn_icon is not None and icon_format is not None:
                weather_data.icon_url = f"{icon_base.text}{nn_icon.text}.{icon_format.text}"
            elif nn_icon is not None and icon_format is not None:
                # Fallback: use known ARSO icon base URL
                base_url = "https://meteo.arso.gov.si/uploads/probase/www/obs/icon/"
                weather_data.icon_url = f"{base_url}{nn_icon.text}.{icon_format.text}"
            else:
                weather_data.icon_url = None
            
            if weather_data.icon_url is not None:
                try:
                    with urllib.request.urlopen(weather_data.icon_url, timeout=NETWORK_TIMEOUT) as icon_response:
                        icon_data = icon_response.read()
                        # Open the image and convert to 1-bit BMP
                        icon_img = Image.open(io.BytesIO(icon_data))
                        # Convert palette images with transparency to RGBA first to avoid warnings
                        if icon_img.mode == 'P' and 'transparency' in icon_img.info:
                            icon_img = icon_img.convert('RGBA')
                        # Convert to grayscale first, then to 1-bit
                        icon_img = icon_img.convert('L').convert('1')
                        # Invert the image (black background to white, white lines to black)
                        icon_img = ImageOps.invert(icon_img.convert('L')).convert('1')
                        weather_data.icon_image = icon_img
                except Exception as icon_error:
                    logging.error(f"Error downloading weather icon: {icon_error}")
                    logging.error(traceback.format_exc())
                    weather_data.icon_image = None
            
            # Parse wind direction icon name (already set above in wind direction parsing)
            # ddavg_icon is handled when parsing wind direction
            
            # Store wind intensity (light, mod, heavy)
            ff_icon = root.find('.//ff_icon')
            if ff_icon is not None:
                weather_data.wind_intensity = ff_icon.text
            else:
                weather_data.wind_intensity = None
            
            logging.info("Weather data fetched successfully from ARSO XML")
            return True
            
        except Exception as e:
            logging.error(f"Error fetching weather data from ARSO XML: {e}")
            logging.error(traceback.format_exc())
            return False


class VremeHtmlWeatherSource(WeatherSource):
    """HTML weather source from http://88.200.53.185/~vreme/"""
    
    # Pre-compile regex patterns for better performance
    TIMESTAMP_PATTERN = re.compile(r'page updated\s+(\d+\.\s+\d+\.\s+\d+\s+\d+:\d+:\d+)')
    TEMP_PATTERN = re.compile(r'<td>Temperatura</td>\s*<td>([-+]?\d+[,.]?\d*)(?:&nbsp;)?(?:&deg;|°)C</td>', re.IGNORECASE)
    HUMIDITY_PATTERN = re.compile(r'<td>Vlaga</td>\s*<td>(\d+)%</td>', re.IGNORECASE)
    PRESSURE_PATTERN = re.compile(r'<td>Barometer(?:&nbsp;)?</td>\s*<td>(\d+[,.]?\d*)(?:&nbsp;)?mb</td>', re.IGNORECASE)
    WIND_SPEED_PATTERN = re.compile(r'Povprečna hitrost vetra[^\d]*([\d,\.]+)\s*km/h', re.IGNORECASE)
    WIND_DIR_PATTERN = re.compile(r'<td>Smer vetra</td>\s*<td>(\d+)(?:&deg;|°)?\s*([A-Z\-]*)</td>', re.IGNORECASE)
    PRECIP_PATTERN = re.compile(r'<td>Količina padavin v zadnji uri</td>\s*<td>(\d+[,.]?\d*)(?:&nbsp;)?mm</td>', re.IGNORECASE)
    DESC_PATTERN = re.compile(r'Vremenska napoved:\s*([^<\n]+)')
    BEAUFORT_PATTERN = re.compile(r'Beaufort F(\d+)')
    
    def __init__(self):
        super().__init__("http://88.200.53.185/~vreme/")
    
    def get_name(self):
        return "Vreme Kamnik (HTML)"
    
    def fetch_and_parse(self, weather_data):
        """Fetch and parse weather data from HTML source"""
        try:
            logging.info(f"Fetching weather data from {self.get_name()}...")
            with urllib.request.urlopen(self.url, timeout=10) as response:
                html_data = response.read().decode('utf-8', errors='ignore')
            
            # Set location
            weather_data.location = "Kamnik"
            
            # Parse timestamp from page update time
            timestamp_match = self.TIMESTAMP_PATTERN.search(html_data)
            if timestamp_match:
                weather_data.timestamp = timestamp_match.group(1).strip()
            
            # Parse temperature - HTML format: <td>Temperatura</td><td>-4,3&nbsp;&deg;C</td>
            temp_match = self.TEMP_PATTERN.search(html_data)
            if temp_match:
                weather_data.temperature = self._safe_float(temp_match.group(1))
            
            # Parse humidity - HTML format: <td>Vlaga</td><td>79%</td>
            humidity_match = self.HUMIDITY_PATTERN.search(html_data)
            if humidity_match:
                weather_data.humidity = self._safe_float(humidity_match.group(1))
            
            # Parse pressure - HTML format: <td>Barometer&nbsp;</td><td>1028,16&nbsp;mb</td>
            pressure_match = self.PRESSURE_PATTERN.search(html_data)
            if pressure_match:
                weather_data.pressure = self._safe_float(pressure_match.group(1))
            
            # Parse wind speed - HTML format: | Povprečna hitrost vetra | 0,0 km/h |
            wind_speed_match = self.WIND_SPEED_PATTERN.search(html_data)
            if wind_speed_match:
                wind_kmh = self._safe_float(wind_speed_match.group(1))
                if wind_kmh is not None:
                    weather_data.wind_speed = wind_kmh / KMH_TO_MS  # Convert km/h to m/s
            
            # Parse wind direction - HTML format: <td>Smer vetra</td><td>0&deg; ---</td>
            wind_dir_match = self.WIND_DIR_PATTERN.search(html_data)
            if wind_dir_match:
                wind_degrees = self._safe_float(wind_dir_match.group(1))
                wind_text = wind_dir_match.group(2).strip() if wind_dir_match.group(2) else ''
                
                # Store degrees (0-360)
                if wind_text == '---' or wind_text == '' or wind_degrees == 0 or wind_degrees is None:
                    weather_data.wind_direction = None
                    weather_data.wind_dir_icon_name = None
                else:
                    weather_data.wind_direction = wind_degrees
                    weather_data.wind_dir_icon_name = self._degrees_to_direction(wind_degrees)
            
            # Parse precipitation - HTML format: <td>Količina padavin v zadnji uri</td><td>0,0&nbsp;mm</td>
            precip_match = self.PRECIP_PATTERN.search(html_data)
            if precip_match:
                precip_value = precip_match.group(1).replace(',', '.')
                weather_data.precipitation = f"{precip_value} mm"
            
            # Log what we found for debugging
            logging.info(f"Parsed - Temp: {weather_data.temperature}, Humidity: {weather_data.humidity}, "
                        f"Pressure: {weather_data.pressure}, Wind: {weather_data.wind_speed}")
            
            # Parse weather description - looking for "Vremenska napoved: Jasno."
            desc_match = self.DESC_PATTERN.search(html_data)
            if desc_match:
                weather_data.description = desc_match.group(1).strip()
            
            # Determine wind intensity from Beaufort scale
            beaufort_match = self.BEAUFORT_PATTERN.search(html_data)
            if beaufort_match:
                beaufort = int(beaufort_match.group(1))
                weather_data.wind_intensity = self._calculate_wind_intensity(beaufort=beaufort)
            
            logging.info("Weather data fetched successfully from Vreme HTML")
            return True
            
        except Exception as e:
            logging.error(f"Error fetching weather data from Vreme HTML: {e}")
            logging.error(traceback.format_exc())
            return False


class SrednjeJarseWeatherSource(WeatherSource):
    """HTML weather source from https://srednje-jarse.zevs.si/"""
    
    # Pre-compile regex patterns for better performance
    TIMESTAMP_PATTERN = re.compile(r'(\d{2}\.\s*\d{2}\.\s*\d{4}\s+\d{2}:\d{2}:\d{2})\s*CET')
    TEMP_PATTERN = re.compile(r'<td>Temperatura</td>\s*<td>([-+]?\d+[,.]?\d*)°C</td>', re.IGNORECASE)
    HUMIDITY_PATTERN = re.compile(r'<td>Relativna vlažnost</td>\s*<td>(\d+)%</td>', re.IGNORECASE)
    PRESSURE_PATTERN = re.compile(r'<td>Zračni tlak</td>\s*<td>(\d+)\s*mbar</td>', re.IGNORECASE)
    WIND_PATTERN = re.compile(r'<td>Hitrost vetra</td>\s*<td>([\d,\.]+)\s*km/h\s*([A-ZŽŠČ]+)?\s*\((\d+)°\)</td>', re.IGNORECASE)
    WIND_SPEED_ONLY_PATTERN = re.compile(r'<td>Hitrost vetra</td>\s*<td>([\d,\.]+)\s*km/h', re.IGNORECASE)
    PRECIP_PATTERN = re.compile(r'<td>Padavine danes</td>\s*<td>([\d,\.]+)\s*mm</td>', re.IGNORECASE)
    
    def __init__(self):
        super().__init__("https://srednje-jarse.zevs.si/")
    
    def get_name(self):
        return "Srednje Jarše (HTML)"
    
    def fetch_and_parse(self, weather_data):
        """Fetch and parse weather data from HTML source"""
        try:
            logging.info(f"Fetching weather data from {self.get_name()}...")
            with urllib.request.urlopen(self.url, timeout=10) as response:
                html_data = response.read().decode('utf-8', errors='ignore')
            
            # Set location
            weather_data.location = "Srednje Jarše"
            
            # Parse timestamp - format: 21. 01. 2026 07:05:00 CET
            timestamp_match = self.TIMESTAMP_PATTERN.search(html_data)
            if timestamp_match:
                weather_data.timestamp = timestamp_match.group(1).strip()
            
            # Parse temperature from table - format: <td>Temperatura</td><td>-4,4°C</td>
            temp_match = self.TEMP_PATTERN.search(html_data)
            if temp_match:
                weather_data.temperature = self._safe_float(temp_match.group(1))
            
            # Parse humidity - format: <td>Relativna vlažnost</td><td>83%</td>
            humidity_match = self.HUMIDITY_PATTERN.search(html_data)
            if humidity_match:
                weather_data.humidity = self._safe_float(humidity_match.group(1))
            
            # Parse pressure - format: <td>Zračni tlak</td><td>1022 mbar</td>
            pressure_match = self.PRESSURE_PATTERN.search(html_data)
            if pressure_match:
                weather_data.pressure = self._safe_float(pressure_match.group(1))
            
            # Parse wind speed and direction - format: <td>Hitrost vetra</td><td>4,8 km/h JJV (158°)</td> or <td>0,0 km/h N/A (Ni podatka)</td>
            # First try to parse with direction in degrees
            wind_match = self.WIND_PATTERN.search(html_data)
            if wind_match:
                wind_kmh = self._safe_float(wind_match.group(1))
                if wind_kmh is not None:
                    weather_data.wind_speed = wind_kmh / KMH_TO_MS  # Convert km/h to m/s
                
                wind_degrees = self._safe_float(wind_match.group(3))
                weather_data.wind_direction = wind_degrees
                
                # Get wind direction text if available
                wind_text = wind_match.group(2).strip() if wind_match.group(2) else ''
                if wind_text and wind_degrees is not None:
                    weather_data.wind_dir_icon_name = self._slovenian_to_english_direction(wind_text)
                elif wind_degrees is not None:
                    weather_data.wind_dir_icon_name = self._degrees_to_direction(wind_degrees)
            else:
                # Try simpler pattern for when there's no wind direction (N/A)
                wind_speed_only = self.WIND_SPEED_ONLY_PATTERN.search(html_data)
                if wind_speed_only:
                    wind_kmh = self._safe_float(wind_speed_only.group(1))
                    if wind_kmh is not None:
                        weather_data.wind_speed = wind_kmh / KMH_TO_MS  # Convert km/h to m/s
            
            # Parse precipitation - format: <td>Padavine danes</td><td>0,0 mm</td>
            precip_match = self.PRECIP_PATTERN.search(html_data)
            if precip_match:
                precip_value = precip_match.group(1).replace(',', '.')
                weather_data.precipitation = f"{precip_value} mm"
            
            # Log what we found for debugging
            logging.info(f"Parsed - Temp: {weather_data.temperature}, Humidity: {weather_data.humidity}, "
                        f"Pressure: {weather_data.pressure}, Wind: {weather_data.wind_speed}")
            
            # Determine wind intensity based on wind speed (m/s)
            if weather_data.wind_speed is not None:
                weather_data.wind_intensity = self._calculate_wind_intensity(wind_speed_ms=weather_data.wind_speed)
            
            logging.info("Weather data fetched successfully from Srednje Jarše HTML")
            return True
            
        except Exception as e:
            logging.error(f"Error fetching weather data from Srednje Jarše HTML: {e}")
            logging.error(traceback.format_exc())
            return False
