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
from html.parser import HTMLParser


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
    
    def _direction_text_to_degrees(self, direction_text):
        """Convert direction text (N, NE, E, etc.) to degrees (0-360)"""
        # Map Slovenian abbreviations to standard English ones
        slovenian_map = {
            'S': 'N', 'J': 'S', 'V': 'E', 'Z': 'W',
            'SV': 'NE', 'SZ': 'NW', 'JV': 'SE', 'JZ': 'SW'
        }
        
        direction = direction_text.upper().strip()
        if direction in slovenian_map:
            direction = slovenian_map[direction]
        
        # Convert to degrees
        direction_map = {
            'N': 0, 'NNE': 22.5, 'NE': 45, 'ENE': 67.5,
            'E': 90, 'ESE': 112.5, 'SE': 135, 'SSE': 157.5,
            'S': 180, 'SSW': 202.5, 'SW': 225, 'WSW': 247.5,
            'W': 270, 'WNW': 292.5, 'NW': 315, 'NNW': 337.5
        }
        
        return direction_map.get(direction, None)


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
            with urllib.request.urlopen(self.url, timeout=10) as response:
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
                try:
                    weather_data.temperature = float(temp_elem.text)
                except (ValueError, TypeError):
                    weather_data.temperature = None
            
            # Parse humidity
            humid_elem = root.find('.//rh')
            if humid_elem is not None:
                try:
                    weather_data.humidity = float(humid_elem.text)
                except (ValueError, TypeError):
                    weather_data.humidity = None
            
            # Parse pressure
            press_elem = root.find('.//msl')
            if press_elem is not None:
                try:
                    weather_data.pressure = float(press_elem.text)
                except (ValueError, TypeError):
                    weather_data.pressure = None
            
            # Parse wind speed
            wind_elem = root.find('.//ff_val')
            if wind_elem is not None:
                try:
                    weather_data.wind_speed = float(wind_elem.text)
                except (ValueError, TypeError):
                    weather_data.wind_speed = None
            
            # Parse wind direction - use dd_val for numeric degrees
            wind_dir_elem = root.find('.//dd_val')
            if wind_dir_elem is not None and wind_dir_elem.text:
                try:
                    weather_data.wind_direction = float(wind_dir_elem.text)
                except (ValueError, TypeError):
                    weather_data.wind_direction = None
            else:
                weather_data.wind_direction = None
            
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
                    with urllib.request.urlopen(weather_data.icon_url, timeout=10) as icon_response:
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
                    import traceback as tb
                    logging.error(tb.format_exc())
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
            import traceback
            logging.error(traceback.format_exc())
            return False


class VremeHtmlWeatherSource(WeatherSource):
    """HTML weather source from http://88.200.53.185/~vreme/"""
    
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
            timestamp_match = re.search(r'page updated\s+(\d+\.\s+\d+\.\s+\d+\s+\d+:\d+:\d+)', html_data)
            if timestamp_match:
                weather_data.timestamp = timestamp_match.group(1).strip()
            
            # Parse temperature - HTML format: <td>Temperatura</td><td>-4,3&nbsp;&deg;C</td>
            temp_match = re.search(r'<td>Temperatura</td>\s*<td>([-+]?\d+[,.]?\d*)(?:&nbsp;)?(?:&deg;|°)C</td>', html_data, re.IGNORECASE)
            if temp_match:
                try:
                    weather_data.temperature = float(temp_match.group(1).replace(',', '.'))
                except (ValueError, TypeError):
                    weather_data.temperature = None
            
            # Parse humidity - HTML format: <td>Vlaga</td><td>79%</td>
            humidity_match = re.search(r'<td>Vlaga</td>\s*<td>(\d+)%</td>', html_data, re.IGNORECASE)
            if humidity_match:
                try:
                    weather_data.humidity = float(humidity_match.group(1))
                except (ValueError, TypeError):
                    weather_data.humidity = None
            
            # Parse pressure - HTML format: <td>Barometer&nbsp;</td><td>1028,16&nbsp;mb</td>
            pressure_match = re.search(r'<td>Barometer(?:&nbsp;)?</td>\s*<td>(\d+[,.]?\d*)(?:&nbsp;)?mb</td>', html_data, re.IGNORECASE)
            if pressure_match:
                try:
                    weather_data.pressure = float(pressure_match.group(1).replace(',', '.'))
                except (ValueError, TypeError):
                    weather_data.pressure = None
            
            # Parse wind speed - HTML format: | Povprečna hitrost vetra | 0,0 km/h |
            wind_speed_match = re.search(r'Povprečna hitrost vetra[^\d]*([\d,\.]+)\s*km/h', html_data, re.IGNORECASE)
            if wind_speed_match:
                try:
                    wind_kmh = float(wind_speed_match.group(1).replace(',', '.'))
                    weather_data.wind_speed = wind_kmh / 3.6  # Convert km/h to m/s
                except (ValueError, TypeError):
                    weather_data.wind_speed = None
            
            # Parse wind direction - HTML format: <td>Smer vetra</td><td>0&deg; ---</td>
            wind_dir_match = re.search(r'<td>Smer vetra</td>\s*<td>(\d+)(?:&deg;|°)?\s*([A-Z\-]*)</td>', html_data, re.IGNORECASE)
            if wind_dir_match:
                try:
                    wind_degrees = int(wind_dir_match.group(1))
                    wind_text = wind_dir_match.group(2).strip() if wind_dir_match.group(2) else ''
                    
                    # Store degrees (0-360)
                    if wind_text == '---' or wind_text == '' or wind_degrees == 0:
                        weather_data.wind_direction = None
                        weather_data.wind_dir_icon_name = None
                    else:
                        weather_data.wind_direction = float(wind_degrees)
                        weather_data.wind_dir_icon_name = self._degrees_to_direction(wind_degrees)
                except (ValueError, TypeError):
                    weather_data.wind_direction = None
                    weather_data.wind_dir_icon_name = None
            
            # Parse precipitation - HTML format: <td>Količina padavin v zadnji uri</td><td>0,0&nbsp;mm</td>
            precip_match = re.search(r'<td>Količina padavin v zadnji uri</td>\s*<td>(\d+[,.]?\d*)(?:&nbsp;)?mm</td>', html_data, re.IGNORECASE)
            if precip_match:
                precip_value = precip_match.group(1).replace(',', '.')
                weather_data.precipitation = f"{precip_value} mm"
            
            # Log what we found for debugging
            logging.info(f"Parsed - Temp: {weather_data.temperature}, Humidity: {weather_data.humidity}, "
                        f"Pressure: {weather_data.pressure}, Wind: {weather_data.wind_speed}")
            
            # Parse weather description - looking for "Vremenska napoved: Jasno."
            desc_match = re.search(r'Vremenska napoved:\s*([^<\n]+)', html_data)
            if desc_match:
                weather_data.description = desc_match.group(1).strip()
            
            # Determine wind intensity from Beaufort scale
            beaufort_match = re.search(r'Beaufort F(\d+)', html_data)
            if beaufort_match:
                beaufort = int(beaufort_match.group(1))
                if beaufort <= 2:
                    weather_data.wind_intensity = 'light'
                elif beaufort <= 5:
                    weather_data.wind_intensity = 'mod'
                else:
                    weather_data.wind_intensity = 'heavy'
            
            logging.info("Weather data fetched successfully from Vreme HTML")
            return True
            
        except Exception as e:
            logging.error(f"Error fetching weather data from Vreme HTML: {e}")
            import traceback
            logging.error(traceback.format_exc())
            return False
    
    def _degrees_to_direction(self, degrees):
        """Convert wind degrees to direction abbreviation"""
        # Standard 8-point compass
        directions = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW']
        idx = round(degrees / 45) % 8
        return directions[idx]


class SrednjeJarseWeatherSource(WeatherSource):
    """HTML weather source from https://srednje-jarse.zevs.si/"""
    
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
            timestamp_match = re.search(r'(\d{2}\.\s*\d{2}\.\s*\d{4}\s+\d{2}:\d{2}:\d{2})\s*CET', html_data)
            if timestamp_match:
                weather_data.timestamp = timestamp_match.group(1).strip()
            
            # Parse temperature from table - format: <td>Temperatura</td><td>-4,4°C</td>
            temp_match = re.search(r'<td>Temperatura</td>\s*<td>([-+]?\d+[,.]?\d*)°C</td>', html_data, re.IGNORECASE)
            if temp_match:
                try:
                    weather_data.temperature = float(temp_match.group(1).replace(',', '.'))
                except (ValueError, TypeError):
                    weather_data.temperature = None
            
            # Parse humidity - format: <td>Relativna vlažnost</td><td>83%</td>
            humidity_match = re.search(r'<td>Relativna vlažnost</td>\s*<td>(\d+)%</td>', html_data, re.IGNORECASE)
            if humidity_match:
                try:
                    weather_data.humidity = float(humidity_match.group(1))
                except (ValueError, TypeError):
                    weather_data.humidity = None
            
            # Parse pressure - format: <td>Zračni tlak</td><td>1022 mbar</td>
            pressure_match = re.search(r'<td>Zračni tlak</td>\s*<td>(\d+)\s*mbar</td>', html_data, re.IGNORECASE)
            if pressure_match:
                try:
                    weather_data.pressure = float(pressure_match.group(1))
                except (ValueError, TypeError):
                    weather_data.pressure = None
            
            # Parse wind speed and direction - format: <td>Hitrost vetra</td><td>4,8 km/h JJV (158°)</td> or <td>0,0 km/h N/A (Ni podatka)</td>
            # First try to parse with direction in degrees
            wind_match = re.search(r'<td>Hitrost vetra</td>\s*<td>([\d,\.]+)\s*km/h\s*([A-ZŽŠČ]+)?\s*\((\d+)°\)</td>', html_data, re.IGNORECASE)
            if wind_match:
                try:
                    wind_kmh = float(wind_match.group(1).replace(',', '.'))
                    weather_data.wind_speed = wind_kmh / 3.6  # Convert km/h to m/s
                    
                    wind_degrees = int(wind_match.group(3))
                    weather_data.wind_direction = float(wind_degrees)
                    
                    # Get wind direction text if available
                    wind_text = wind_match.group(2).strip() if wind_match.group(2) else ''
                    if wind_text:
                        weather_data.wind_dir_icon_name = self._slovenian_dir_to_english(wind_text)
                    else:
                        weather_data.wind_dir_icon_name = self._degrees_to_direction(wind_degrees)
                except (ValueError, TypeError):
                    weather_data.wind_speed = None
                    weather_data.wind_direction = None
            else:
                # Try simpler pattern for when there's no wind direction (N/A)
                wind_speed_only = re.search(r'<td>Hitrost vetra</td>\s*<td>([\d,\.]+)\s*km/h', html_data, re.IGNORECASE)
                if wind_speed_only:
                    try:
                        wind_kmh = float(wind_speed_only.group(1).replace(',', '.'))
                        weather_data.wind_speed = wind_kmh / 3.6  # Convert km/h to m/s
                    except (ValueError, TypeError):
                        weather_data.wind_speed = None
            
            # Parse precipitation - format: <td>Padavine danes</td><td>0,0 mm</td>
            precip_match = re.search(r'<td>Padavine danes</td>\s*<td>([\d,\.]+)\s*mm</td>', html_data, re.IGNORECASE)
            if precip_match:
                precip_value = precip_match.group(1).replace(',', '.')
                weather_data.precipitation = f"{precip_value} mm"
            
            # Log what we found for debugging
            logging.info(f"Parsed - Temp: {weather_data.temperature}, Humidity: {weather_data.humidity}, "
                        f"Pressure: {weather_data.pressure}, Wind: {weather_data.wind_speed}")
            
            # Determine wind intensity based on wind speed (m/s)
            if weather_data.wind_speed is not None:
                if weather_data.wind_speed < 1.5:  # < 5.4 km/h
                    weather_data.wind_intensity = 'light'
                elif weather_data.wind_speed < 8.0:  # < 28.8 km/h
                    weather_data.wind_intensity = 'mod'
                else:
                    weather_data.wind_intensity = 'heavy'
            
            logging.info("Weather data fetched successfully from Srednje Jarše HTML")
            return True
            
        except Exception as e:
            logging.error(f"Error fetching weather data from Srednje Jarše HTML: {e}")
            import traceback
            logging.error(traceback.format_exc())
            return False
    
    def _degrees_to_direction(self, degrees):
        """Convert wind degrees to direction abbreviation"""
        # Standard 8-point compass
        directions = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW']
        idx = round(degrees / 45) % 8
        return directions[idx]
    
    def _slovenian_dir_to_english(self, direction_text):
        """Convert Slovenian direction text to English abbreviation"""
        slovenian_map = {
            'S': 'N', 'J': 'S', 'V': 'E', 'Z': 'W',
            'SV': 'NE', 'SZ': 'NW', 'JV': 'SE', 'JZ': 'SW',
            'SSV': 'NNE', 'SVV': 'ENE', 'VJV': 'ESE', 'JJV': 'SSE',
            'JJZ': 'SSW', 'JZZ': 'WSW', 'ZSZ': 'WNW', 'SSZ': 'NNW'
        }
        direction = direction_text.upper().strip()
        return slovenian_map.get(direction, direction)
