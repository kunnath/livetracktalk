"""
Configuration settings for AutoTalk application
"""

# Audio settings
AUDIO_SETTINGS = {
    'CHUNK_SIZE': 1024,
    'FORMAT': 'int16',
    'CHANNELS': 1,
    'RATE': 16000,
    'PHRASE_TIME_LIMIT': 3,  # seconds
    'TIMEOUT': 1,  # seconds
}

# Recognition settings
RECOGNITION_SETTINGS = {
    'LANGUAGE': None,  # Auto-detect
    'SHOW_ALL': False,
    'WITH_CONFIDENCE': True,
}

# Translation settings
TRANSLATION_SETTINGS = {
    'TARGET_LANGUAGE': 'en',  # English
    'TIMEOUT': 5,  # seconds
}

# UI settings
UI_SETTINGS = {
    'MAX_RESULTS_DISPLAY': 5,
    'AUTO_REFRESH_INTERVAL': 0.5,  # seconds
    'EXPORT_DATE_FORMAT': '%Y%m%d_%H%M%S',
}

# Language confidence thresholds
CONFIDENCE_THRESHOLDS = {
    'HIGH': 0.8,
    'MEDIUM': 0.6,
    'LOW': 0.4,
}

# Error messages
ERROR_MESSAGES = {
    'NO_SPEECH': "No speech detected. Please try again.",
    'RECOGNITION_ERROR': "Could not understand the audio. Please speak more clearly.",
    'TRANSLATION_ERROR': "Translation service unavailable. Please try again later.",
    'MICROPHONE_ERROR': "Microphone access denied. Please check your browser settings.",
    'NETWORK_ERROR': "Network connection required for speech recognition and translation.",
}