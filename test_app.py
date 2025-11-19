import pytest
import queue
import threading
import time
from unittest.mock import Mock, patch, MagicMock
import sys
import os

# Add the parent directory to the path so we can import our app
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import RealTimeSpeechProcessor, LANGUAGE_NAMES

class TestRealTimeSpeechProcessor:
    """Test suite for the RealTimeSpeechProcessor class"""
    
    def setup_method(self):
        """Set up test fixtures before each test method"""
        self.processor = RealTimeSpeechProcessor()
    
    def teardown_method(self):
        """Clean up after each test method"""
        if hasattr(self.processor, 'is_listening'):
            self.processor.is_listening = False
        if hasattr(self.processor, 'stop_listening'):
            self.processor.stop_listening_process()
    
    def test_initialization(self):
        """Test that the processor initializes correctly"""
        assert not self.processor.is_listening
        assert isinstance(self.processor.audio_queue, queue.Queue)
        assert isinstance(self.processor.result_queue, queue.Queue)
    
    @patch('app.sr.Microphone')
    @patch('app.recognizer')
    def test_listen_continuously(self, mock_recognizer, mock_microphone):
        """Test that continuous listening starts correctly"""
        mock_stop_listening = Mock()
        mock_recognizer.listen_in_background.return_value = mock_stop_listening
        
        self.processor.listen_continuously()
        
        mock_recognizer.listen_in_background.assert_called_once()
        assert hasattr(self.processor, 'stop_listening')
    
    @patch('app.recognizer')
    @patch('app.translator')
    @patch('app.detect')
    def test_process_audio_success(self, mock_detect, mock_translator, mock_recognizer):
        """Test successful audio processing"""
        # Mock audio object
        mock_audio = Mock()
        
        # Mock recognition result
        mock_recognizer.recognize_google.return_value = "Hello world"
        
        # Mock language detection
        mock_detect.return_value = 'en'
        
        # Mock translation
        mock_translation = Mock()
        mock_translation.text = "Hello world"
        mock_translator.translate.return_value = mock_translation
        
        # Add audio to queue
        self.processor.audio_queue.put(mock_audio)
        self.processor.is_listening = True
        
        # Process one item
        self.processor.process_audio()
        
        # Check result
        assert not self.processor.result_queue.empty()
        result = self.processor.result_queue.get()
        assert result['original_text'] == "Hello world"
        assert result['detected_language'] == 'en'
    
    def test_language_names_mapping(self):
        """Test that language names mapping contains expected entries"""
        assert 'en' in LANGUAGE_NAMES
        assert LANGUAGE_NAMES['en'] == 'English'
        assert 'es' in LANGUAGE_NAMES
        assert LANGUAGE_NAMES['es'] == 'Spanish'
        assert 'fr' in LANGUAGE_NAMES
        assert LANGUAGE_NAMES['fr'] == 'French'
    
    @patch('app.recognizer')
    def test_process_audio_recognition_error(self, mock_recognizer):
        """Test handling of speech recognition errors"""
        mock_audio = Mock()
        mock_recognizer.recognize_google.side_effect = Exception("Recognition failed")
        
        self.processor.audio_queue.put(mock_audio)
        self.processor.is_listening = True
        
        # This should not raise an exception
        try:
            self.processor.process_audio()
        except Exception:
            pytest.fail("process_audio should handle recognition errors gracefully")
    
    def test_start_listening(self):
        """Test that start_listening sets the correct state"""
        with patch.object(self.processor, 'listen_continuously') as mock_listen:
            with patch('threading.Thread') as mock_thread:
                mock_thread_instance = Mock()
                mock_thread.return_value = mock_thread_instance
                
                self.processor.start_listening()
                
                assert self.processor.is_listening
                mock_listen.assert_called_once()
                mock_thread.assert_called_once()
                mock_thread_instance.start.assert_called_once()
    
    def test_stop_listening_process(self):
        """Test that stopping the listening process works correctly"""
        # Set up a mock stop_listening function
        mock_stop_listening = Mock()
        self.processor.stop_listening = mock_stop_listening
        self.processor.is_listening = True
        
        self.processor.stop_listening_process()
        
        assert not self.processor.is_listening
        mock_stop_listening.assert_called_once()

class TestUtilityFunctions:
    """Test utility functions from the app"""
    
    def test_language_names_completeness(self):
        """Test that LANGUAGE_NAMES contains a reasonable number of languages"""
        assert len(LANGUAGE_NAMES) >= 30  # Should have at least 30 languages
        
        # Check some common languages
        expected_languages = ['en', 'es', 'fr', 'de', 'it', 'pt', 'ru', 'zh-cn', 'ja', 'ko']
        for lang in expected_languages:
            assert lang in LANGUAGE_NAMES, f"Language {lang} should be in LANGUAGE_NAMES"
    
    def test_language_names_values(self):
        """Test that language names are properly formatted"""
        for code, name in LANGUAGE_NAMES.items():
            assert isinstance(code, str), f"Language code {code} should be a string"
            assert isinstance(name, str), f"Language name {name} should be a string"
            assert len(name) > 0, f"Language name for {code} should not be empty"
            assert name[0].isupper(), f"Language name {name} should start with uppercase"

if __name__ == "__main__":
    pytest.main([__file__])