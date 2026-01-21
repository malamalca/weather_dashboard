#!/usr/bin/python
# -*- coding:utf-8 -*-
"""
Weather Source Factory
Creates weather source instances based on configuration
"""

import logging
from weather_sources import ArsoXmlWeatherSource, VremeHtmlWeatherSource, SrednjeJarseWeatherSource


class WeatherSourceFactory:
    """Factory class for creating weather source instances"""
    
    # Available weather sources
    SOURCES = {
        'arso': ArsoXmlWeatherSource,
        'kamnik': VremeHtmlWeatherSource,
        'jarse': SrednjeJarseWeatherSource,
    }
    
    @staticmethod
    def create_source(source_name='arso'):
        """
        Create a weather source instance
        
        Args:
            source_name: Name of the source ('arso', 'kamnik', 'jarse')
        
        Returns:
            WeatherSource instance
        
        Raises:
            ValueError: If source_name is not recognized
        """
        source_name = source_name.lower()
        
        if source_name not in WeatherSourceFactory.SOURCES:
            available = ', '.join(WeatherSourceFactory.SOURCES.keys())
            raise ValueError(f"Unknown weather source '{source_name}'. Available sources: {available}")
        
        source_class = WeatherSourceFactory.SOURCES[source_name]
        source = source_class()
        
        logging.info(f"Created weather source: {source.get_name()}")
        return source
    
    @staticmethod
    def get_available_sources():
        """Return list of available source names"""
        return list(WeatherSourceFactory.SOURCES.keys())
    
    @staticmethod
    def create_all_sources():
        """Create instances of all available weather sources"""
        sources = []
        seen_classes = set()
        
        for source_class in WeatherSourceFactory.SOURCES.values():
            if source_class not in seen_classes:
                sources.append(source_class())
                seen_classes.add(source_class)
        
        return sources
